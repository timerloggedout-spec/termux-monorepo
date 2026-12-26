#!/usr/bin/env python3
"""Manifest-first, content-addressed transport for VM backup exports.

A logical upload commit is capped at 500 MiB; Git blobs are capped at 40 MiB,
well below the host's 100 MB per-blob limit. The transport never checks out or
resets the cache worktree, and it verifies a streamed reconstruction of every
file before writing the completion receipt.
"""
import hashlib
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

MIB = 1024 ** 2
LOGICAL_CHUNK_BYTES = 500 * MIB
MAX_LOGICAL_PUSH_BYTES = 500 * MIB
MAX_GIT_BLOB_BYTES = 40 * MIB
READ_BLOCK_BYTES = 1024 * 1024
REMOTE_BRANCH = "main"
OBJECT_ROOT = "cue/objects/sha256"


def sha256_file(path, block_size=READ_BLOCK_BYTES):
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as stream:
        while True:
            block = stream.read(block_size)
            if not block:
                break
            digest.update(block)
            size += len(block)
    return size, digest.hexdigest()


def _text(value):
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def _safe_source(stage, name):
    stage = Path(stage).resolve()
    relative = Path(name)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise ValueError(f"unsafe staged path: {name!r}")
    source = stage / relative
    resolved = source.resolve(strict=True)
    if not resolved.is_relative_to(stage) or source.is_symlink() or not resolved.is_file():
        raise ValueError(f"staged path is not a regular file under stage: {name!r}")
    return resolved


def plan_upload(stage, files, logical_chunk_bytes=LOGICAL_CHUNK_BYTES,
                max_blob_bytes=MAX_GIT_BLOB_BYTES):
    """Build a deterministic plan; reject duplicate or oversized paths."""
    if (logical_chunk_bytes <= 0 or logical_chunk_bytes > MAX_LOGICAL_PUSH_BYTES or
            max_blob_bytes <= 0 or max_blob_bytes > MAX_GIT_BLOB_BYTES or
            max_blob_bytes > logical_chunk_bytes):
        raise ValueError("chunk sizes exceed the bounded transport policy")
    stage = Path(stage)
    planned_files = []
    seen_names = set()
    total_bytes = 0
    for item in files:
        name = str(item["name"])
        if name in seen_names:
            raise ValueError(f"duplicate staged path: {name}")
        seen_names.add(name)
        source = _safe_source(stage, name)
        size = source.stat().st_size
        if size != item.get("size", size):
            raise ValueError(f"staged size changed for {name}")
        whole_size, whole_sha = sha256_file(source)
        if item.get("sha256") and item["sha256"] != whole_sha:
            raise ValueError(f"staged hash changed for {name}")
        logical_chunks = []
        offset = 0
        chunk_index = 0
        while offset < size:
            logical_size = min(logical_chunk_bytes, size - offset)
            logical_hash = hashlib.sha256()
            chunk_parts = []
            chunk_offset = 0
            part_index = 0
            while chunk_offset < logical_size:
                part_size = min(max_blob_bytes, logical_size - chunk_offset)
                file_offset = offset + chunk_offset
                data = _read_region(source, file_offset, part_size)
                part_hash = hashlib.sha256(data).hexdigest()
                remote_path = f"{OBJECT_ROOT}/{part_hash[:2]}/{part_hash}"
                logical_hash.update(data)
                chunk_parts.append({
                    "part_index": part_index,
                    "offset": file_offset,
                    "size": part_size,
                    "sha256": part_hash,
                    "path": remote_path,
                })
                chunk_offset += part_size
                part_index += 1
            logical_chunks.append({
                "chunk_index": chunk_index,
                "offset": offset,
                "size": logical_size,
                "sha256": logical_hash.hexdigest(),
                "parts": chunk_parts,
            })
            offset += logical_size
            chunk_index += 1
        planned_files.append({
            "name": name,
            "size": whole_size,
            "sha256": whole_sha,
            "chunks": logical_chunks,
        })
        total_bytes += whole_size
    return {
        "schema_version": 1,
        "transport": "git-content-addressed",
        "logical_chunk_bytes": logical_chunk_bytes,
        "max_blob_bytes": max_blob_bytes,
        "remote_branch": REMOTE_BRANCH,
        "total_bytes": total_bytes,
        "files": planned_files,
    }


def _read_region(path, offset, size):
    with open(path, "rb") as stream:
        stream.seek(offset)
        data = stream.read(size)
    if len(data) != size:
        raise IOError(f"short read for {path} at offset {offset}")
    return data


def manifest_text(stage, data_files):
    """Return deterministic SHA-256 inventory text for files and parts map."""
    stage = Path(stage)
    names = [str(name) for name in data_files]
    if len(names) != len(set(names)):
        raise ValueError("manifest input contains duplicate paths")
    rows = []
    for name in sorted(names):
        item = _safe_source(stage, name)
        _, digest = sha256_file(item)
        rows.append(f"{digest}  {name}\n")
    return "".join(rows)


def _git(cache, args, *, env=None, check=True, input_data=None):
    merged = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    if env:
        merged.update(env)
    text_mode = input_data is None or isinstance(input_data, str)
    result = subprocess.run(
        ["git", "-C", str(cache), *args], env=merged,
        input=input_data, capture_output=True, text=text_mode)
    if check and result.returncode:
        stderr = _text(result.stderr)
        raise RuntimeError(f"git {' '.join(args)}: {stderr.strip()[:400]}")
    return result


def _ssh_env(ssh_key=None):
    env = {}
    if ssh_key:
        key = Path(ssh_key)
        if key.is_file():
            env["GIT_SSH_COMMAND"] = (
                f"ssh -i {key} -o IdentitiesOnly=yes "
                "-o StrictHostKeyChecking=yes")
    return env


def _canonical_remote(value):
    """Canonicalize GitHub remotes; local paths are resolved for test remotes."""
    value = str(value or "").strip()
    if not value:
        return None
    github_path = None
    if value.startswith("git@github.com:"):
        github_path = value.split(":", 1)[1]
    elif value.startswith("ssh://git@github.com/"):
        github_path = value.split("github.com/", 1)[1]
    elif value.startswith("https://github.com/"):
        github_path = value.split("github.com/", 1)[1]
    elif value.startswith("http://github.com/"):
        github_path = value.split("github.com/", 1)[1]
    elif (value.count("/") == 1 and "://" not in value
          and ":" not in value and "@" not in value):
        github_path = value
    if github_path is not None:
        github_path = github_path.removesuffix(".git").strip("/")
        pieces = github_path.split("/")
        if len(pieces) != 2 or not all(pieces):
            return None
        return "github.com/" + "/".join(piece.lower() for piece in pieces)
    try:
        return "local:" + str(Path(value).expanduser().resolve())
    except OSError:
        return None


def verify_cache_remote(cache, repository_url):
    if not repository_url:
        raise ValueError("destination repository is not configured")
    if not (Path(cache) / ".git").exists():
        raise ValueError(f"dedicated destination cache is missing: {cache}")
    result = _git(cache, ["remote", "get-url", "origin"], check=False)
    if result.returncode:
        raise ValueError("destination cache has no origin remote")
    actual = _canonical_remote(_text(result.stdout).strip())
    expected = _canonical_remote(repository_url)
    if not expected or actual != expected:
        raise ValueError("destination cache origin does not match configured repository")
    return True


def _fetch_parent(cache, ssh_key=None, branch=REMOTE_BRANCH):
    env = _ssh_env(ssh_key)
    _git(cache, ["fetch", "origin", branch], env=env)
    return _text(_git(cache, ["rev-parse", "FETCH_HEAD"], env=env).stdout).strip()


def _blob_oid(cache, parent, remote_path, ssh_env):
    lookup = _git(cache, ["rev-parse", f"{parent}:{remote_path}"],
                  env=ssh_env, check=False)
    if lookup.returncode:
        return None
    return _text(lookup.stdout).strip()


def _hash_remote_blob(cache, parent, remote_path, ssh_env, aggregate=None):
    """Stream a remote blob through SHA-256 without storing restored bytes."""
    oid = _blob_oid(cache, parent, remote_path, ssh_env)
    if not oid:
        return None
    proc = subprocess.Popen(
        ["git", "-C", str(cache), "cat-file", "blob", oid],
        env=dict(os.environ, GIT_OPTIONAL_LOCKS="0", **ssh_env),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    digest = hashlib.sha256()
    size = 0
    try:
        while True:
            block = proc.stdout.read(READ_BLOCK_BYTES)
            if not block:
                break
            digest.update(block)
            if aggregate:
                for hasher in aggregate:
                    hasher.update(block)
            size += len(block)
    finally:
        proc.stdout.close()
    stderr = proc.stderr.read()
    proc.stderr.close()
    if proc.wait() != 0:
        raise RuntimeError(f"git cat-file failed for {remote_path}: {stderr[:300]!r}")
    return {"oid": oid, "size": size, "sha256": digest.hexdigest()}


def _remote_blob(cache, parent, remote_path, ssh_env):
    return _hash_remote_blob(cache, parent, remote_path, ssh_env)


def _object_oid(result):
    oid = _text(result.stdout).strip()
    if not oid or any(char.isspace() for char in oid):
        raise ValueError("git hash-object returned an invalid object ID")
    return oid


def _hash_region_to_object(cache, source, offset, size, ssh_env):
    data = _read_region(source, offset, size)
    result = _git(cache, ["hash-object", "-w", "--stdin"], env=ssh_env,
                  input_data=data)
    return _object_oid(result)


def _hash_bytes_to_object(cache, data, ssh_env):
    result = _git(cache, ["hash-object", "-w", "--stdin"], env=ssh_env,
                  input_data=data)
    return _object_oid(result)


def _commit_tree(cache, parent, additions, message, index_dir, ssh_env):
    """Create a commit from an isolated temporary index; never checkout/reset."""
    Path(index_dir).mkdir(parents=True, exist_ok=True)
    fd, index_path = tempfile.mkstemp(prefix="cue-backup-index-", dir=index_dir)
    os.close(fd)
    os.unlink(index_path)
    env = dict(ssh_env, GIT_INDEX_FILE=index_path)
    try:
        _git(cache, ["read-tree", parent], env=env)
        for path, oid in additions:
            _git(cache, ["update-index", "--add", "--cacheinfo",
                         f"100644,{oid},{path}"], env=env)
        tree = _text(_git(cache, ["write-tree"], env=env).stdout).strip()
        commit = _text(_git(cache, ["commit-tree", tree, "-p", parent,
                                   "-m", message], env=ssh_env).stdout).strip()
        return commit
    finally:
        for candidate in (index_path, index_path + ".lock"):
            try:
                os.unlink(candidate)
            except FileNotFoundError:
                pass


def _push_commit(cache, commit, ssh_env, branch=REMOTE_BRANCH):
    return _git(cache, ["push", "origin", f"{commit}:refs/heads/{branch}"],
                env=ssh_env, check=False)


def _deduplicate_additions(additions):
    unique = {}
    for path, oid, expected_size, expected_sha in additions:
        prior = unique.get(path)
        current = (oid, expected_size, expected_sha)
        if prior is not None and prior != current:
            raise ValueError(f"conflicting duplicate object path: {path}")
        unique[path] = current
    return [(path, *details) for path, details in unique.items()]


def _push_additions(cache, additions, message, index_dir, ssh_key=None,
                    branch=REMOTE_BRANCH, attempts=3):
    """Push one bounded commit, rechecking the remote parent on each attempt."""
    ssh_env = _ssh_env(ssh_key)
    unique_additions = _deduplicate_additions(additions)
    if any(size < 0 or size > MAX_GIT_BLOB_BYTES for _, _, size, _ in unique_additions):
        raise ValueError("Git blob exceeds the 40 MiB transport cap")
    total_add_bytes = sum(size for _, _, size, _ in unique_additions)
    if total_add_bytes > MAX_LOGICAL_PUSH_BYTES:
        raise ValueError("logical Git push exceeds the 500 MiB transport cap")

    last_error = ""
    for attempt in range(attempts):
        parent = _fetch_parent(cache, ssh_key, branch)
        new_additions = []
        reused = 0
        for path, oid, expected_size, expected_sha in unique_additions:
            remote = _remote_blob(cache, parent, path, ssh_env)
            if remote is not None:
                if remote["size"] != expected_size or remote["sha256"] != expected_sha:
                    raise ValueError(f"content-address collision or corruption at {path}")
                reused += 1
            else:
                new_additions.append((path, oid))
        if not new_additions:
            return {"status": "reused", "commit": parent, "uploaded": 0,
                    "reused": reused, "attempts": attempt + 1}
        commit = _commit_tree(cache, parent, new_additions, message, index_dir, ssh_env)
        push = _push_commit(cache, commit, ssh_env, branch)
        if push.returncode == 0:
            latest = _fetch_parent(cache, ssh_key, branch)
            ancestor = _git(cache, ["merge-base", "--is-ancestor", commit, latest],
                            env=ssh_env, check=False)
            if ancestor.returncode == 0:
                return {"status": "published", "commit": commit,
                        "uploaded": len(new_additions), "reused": reused,
                        "attempts": attempt + 1}
            last_error = "pushed commit is not reachable from remote branch tip"
        else:
            error = _text(push.stderr).strip()
            last_error = error[:400]
            if "non-fast-forward" not in error and "fetch first" not in error:
                break
    return {"status": "push_failed", "error": last_error,
            "attempts": min(attempts, attempt + 1)}


def _read_remote_text(cache, parent, path, ssh_env):
    result = _git(cache, ["show", f"{parent}:{path}"], env=ssh_env, check=False)
    if result.returncode:
        return ""
    return _text(result.stdout)


def verify_remote_plan(cache, parent, plan, ssh_env):
    """Stream remote parts in order and verify part, logical-chunk and file hashes."""
    verified_files = []
    for file_record in plan["files"]:
        file_hash = hashlib.sha256()
        file_size = 0
        for chunk in file_record["chunks"]:
            chunk_hash = hashlib.sha256()
            chunk_size = 0
            for part in chunk["parts"]:
                remote = _hash_remote_blob(cache, parent, part["path"], ssh_env,
                                           aggregate=(chunk_hash, file_hash))
                if (remote is None or remote["size"] != part["size"] or
                        remote["sha256"] != part["sha256"]):
                    return {"status": "failed", "path": part["path"],
                            "reason": "remote_part_hash_mismatch"}
                chunk_size += remote["size"]
                file_size += remote["size"]
            if chunk_size != chunk["size"] or chunk_hash.hexdigest() != chunk["sha256"]:
                return {"status": "failed", "file": file_record["name"],
                        "chunk": chunk["chunk_index"],
                        "reason": "remote_logical_chunk_hash_mismatch"}
        if file_size != file_record["size"] or file_hash.hexdigest() != file_record["sha256"]:
            return {"status": "failed", "file": file_record["name"],
                    "reason": "remote_reconstructed_file_hash_mismatch"}
        verified_files.append({"name": file_record["name"],
                               "size": file_size,
                               "sha256": file_hash.hexdigest()})
    return {"status": "verified", "files": verified_files}


def publish_manifest_first(stage, export_id, files, fingerprint, *, cache,
                           ssh_key, index_dir, repository_url,
                           chunk_bytes=LOGICAL_CHUNK_BYTES,
                           part_bytes=MAX_GIT_BLOB_BYTES):
    """Publish metadata first, then bounded content-addressed chunks and receipt."""
    stage = Path(stage)
    cache = Path(cache)
    try:
        verify_cache_remote(cache, repository_url)
    except ValueError as exc:
        return {"status": "destination_blocked", "error": str(exc)}
    if not ssh_key or not Path(ssh_key).is_file():
        return {"status": "skipped_no_key"}

    plan = plan_upload(stage, files, chunk_bytes, part_bytes)
    parts_path = stage / "parts.json"
    parts_path.write_text(json.dumps(plan, indent=2, sort_keys=True) + "\n",
                          encoding="utf-8")
    manifest_names = [item["name"] for item in files] + ["parts.json"]
    (stage / "MANIFEST.sha256").write_text(
        manifest_text(stage, manifest_names), encoding="utf-8")
    manifest_size, manifest_sha = sha256_file(stage / "MANIFEST.sha256")
    parts_size, parts_sha = sha256_file(parts_path)

    export_path = stage / "EXPORT.json"
    try:
        export_meta = json.loads(export_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        export_meta = {}
    export_meta.update({
        "export_id": export_id,
        "fingerprint": fingerprint,
        "transport": {
            "kind": "git-content-addressed",
            "logical_chunk_bytes": chunk_bytes,
            "max_blob_bytes": part_bytes,
            "manifest_sha256": manifest_sha,
            "parts_sha256": parts_sha,
            "total_bytes": plan["total_bytes"],
            "repository": repository_url,
            "branch": REMOTE_BRANCH,
            "manifest_first": True,
        },
    })
    export_path.write_text(json.dumps(export_meta, indent=2, sort_keys=True) + "\n",
                           encoding="utf-8")

    prefix = f"cue/exports/{export_id}"
    metadata_sources = [
        ("EXPORT.json", export_path),
        ("MANIFEST.sha256", stage / "MANIFEST.sha256"),
        ("parts.json", parts_path),
    ]
    if (stage / "SNAPSHOT.json").is_file():
        metadata_sources.append(("SNAPSHOT.json", stage / "SNAPSHOT.json"))
    metadata_additions = []
    metadata_total = 0
    for name, source in metadata_sources:
        size, digest = sha256_file(source)
        if size > MAX_GIT_BLOB_BYTES:
            return {"status": "metadata_blob_too_large", "path": name,
                    "size": size, "max_blob_bytes": MAX_GIT_BLOB_BYTES}
        metadata_total += size
        oid = _object_oid(_git(cache, ["hash-object", "-w", str(source)]))
        metadata_additions.append((f"{prefix}/{name}", oid, size, digest))
    if metadata_total > MAX_LOGICAL_PUSH_BYTES:
        return {"status": "metadata_push_too_large", "size": metadata_total}

    metadata_result = _push_additions(
        cache, metadata_additions, f"cue-backup: {export_id} manifest",
        index_dir, ssh_key)
    if metadata_result["status"] not in {"published", "reused"}:
        return {**metadata_result, "status": "manifest_push_failed", "prefix": prefix,
                "manifest_sha256": manifest_sha}

    chunk_commits = []
    uploaded_parts = 0
    reused_parts = 0
    for file_record in plan["files"]:
        source = _safe_source(stage, file_record["name"])
        for chunk in file_record["chunks"]:
            additions = []
            for part in chunk["parts"]:
                oid = _hash_region_to_object(
                    cache, source, part["offset"], part["size"], _ssh_env(ssh_key))
                additions.append((part["path"], oid, part["size"], part["sha256"]))
            group_result = _push_additions(
                cache, additions,
                f"cue-backup: {export_id} chunk {file_record['name']}#{chunk['chunk_index']} ({chunk['size']} bytes)",
                index_dir, ssh_key)
            if group_result["status"] not in {"published", "reused"}:
                return {**group_result, "status": "chunk_push_failed", "prefix": prefix,
                        "manifest_sha256": manifest_sha, "chunk_commits": chunk_commits,
                        "uploaded_parts": uploaded_parts, "reused_parts": reused_parts}
            if group_result.get("commit"):
                chunk_commits.append(group_result["commit"])
            uploaded_parts += group_result.get("uploaded", 0)
            reused_parts += group_result.get("reused", 0)

    parent = _fetch_parent(cache, ssh_key)
    ssh_env = _ssh_env(ssh_key)
    reconstruction = verify_remote_plan(cache, parent, plan, ssh_env)
    if reconstruction["status"] != "verified":
        return {"status": "remote_verify_failed", "prefix": prefix,
                "manifest_sha256": manifest_sha, "verification": reconstruction}

    completed_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    published = {
        "schema_version": 1,
        "status": "complete",
        "export_id": export_id,
        "completed_at": completed_at,
        "manifest_sha256": manifest_sha,
        "manifest_bytes": manifest_size,
        "parts_sha256": parts_sha,
        "parts_bytes": parts_size,
        "prefix": prefix,
        "remote_branch": REMOTE_BRANCH,
        "logical_chunk_bytes": chunk_bytes,
        "max_blob_bytes": part_bytes,
        "chunk_commits": chunk_commits,
        "uploaded_parts": uploaded_parts,
        "reused_parts": reused_parts,
        "payload_bytes": plan["total_bytes"],
        "remote_reconstruction": "verified",
        "verified_files": len(reconstruction["files"]),
    }
    published_path = stage / "PUBLISHED.json"
    published_path.write_text(json.dumps(published, indent=2, sort_keys=True) + "\n",
                              encoding="utf-8")
    relay = {
        "kind": "export",
        "export_id": export_id,
        "at": completed_at,
        "state_hash": fingerprint,
        "prefix": prefix,
        "manifest_sha256": manifest_sha,
        "status": "complete",
    }
    relay_path = "cue/relays.jsonl"
    current = _read_remote_text(cache, parent, relay_path, ssh_env)
    if export_id not in current:
        current += json.dumps(relay, separators=(",", ":")) + "\n"
    final_additions = []
    for remote_path, data in (
            (f"{prefix}/PUBLISHED.json", published_path.read_bytes()),
            (relay_path, current.encode("utf-8"))):
        if len(data) > MAX_GIT_BLOB_BYTES:
            return {"status": "completion_metadata_too_large", "path": remote_path,
                    "size": len(data), "max_blob_bytes": MAX_GIT_BLOB_BYTES}
        digest = hashlib.sha256(data).hexdigest()
        existing = _remote_blob(cache, parent, remote_path, ssh_env)
        if existing is not None and existing["sha256"] == digest and existing["size"] == len(data):
            continue
        oid = _hash_bytes_to_object(cache, data, ssh_env)
        final_additions.append((remote_path, oid, len(data), digest))
    final_result = _push_additions(
        cache, final_additions, f"cue-backup: {export_id} complete",
        index_dir, ssh_key)
    if final_result["status"] not in {"published", "reused"}:
        return {**final_result, "status": "completion_push_failed", "prefix": prefix,
                "manifest_sha256": manifest_sha, "chunk_commits": chunk_commits}
    final_parent = _fetch_parent(cache, ssh_key)
    receipt = _remote_blob(cache, final_parent, f"{prefix}/PUBLISHED.json", ssh_env)
    if (receipt is None or receipt["size"] != published_path.stat().st_size or
            receipt["sha256"] != sha256_file(published_path)[1]):
        return {"status": "completion_receipt_verify_failed", "prefix": prefix,
                "manifest_sha256": manifest_sha}
    return {
        "status": "published",
        "commit": final_result.get("commit"),
        "prefix": prefix,
        "manifest_sha256": manifest_sha,
        "payload_bytes": plan["total_bytes"],
        "uploaded_parts": uploaded_parts,
        "reused_parts": reused_parts,
        "chunk_commits": chunk_commits,
        "completion_commit": final_result.get("commit"),
        "remote_reconstruction": "verified",
        "verified_files": len(reconstruction["files"]),
    }
