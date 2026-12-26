#!/usr/bin/env python3
"""Read-only maintenance checks for Cue VM backup storage.

This tool never deletes, moves, extracts, checks out, resets, or pushes data.
Workspace audit hashes stay local and only summaries/digests are emitted.
"""
import argparse
import gzip
import hashlib
import json
import os
import re
import subprocess
import tarfile
import time
from collections import defaultdict
from pathlib import Path

import export_vm_workspace as cue_backup

BLOCK = 1024 * 1024
CONTROL_FILES = {"MANIFEST.sha256", "EXPORT.json", "PUBLISHED.json"}
REGENERABLE_RE = re.compile(
    r"regenerat|rebuild from|can be rebuilt|generated from|recreate from|source of truth",
    re.IGNORECASE,
)


def _safe_relative(stage, name):
    relative = Path(name)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("unsafe manifest path")
    target = stage / relative
    resolved = target.resolve(strict=True)
    if target.is_symlink() or not resolved.is_relative_to(stage.resolve()):
        raise ValueError("manifest path escapes stage or is a symlink")
    return resolved


def _sha256(path):
    digest = hashlib.sha256()
    size = 0
    with open(path, "rb") as stream:
        while True:
            block = stream.read(BLOCK)
            if not block:
                break
            digest.update(block)
            size += len(block)
    return size, digest.hexdigest()


def _regular_files(root):
    for current, directories, filenames in os.walk(root, followlinks=False):
        current_path = Path(current)
        directories[:] = [name for name in directories
                          if not (current_path / name).is_symlink()]
        for name in filenames:
            path = current_path / name
            if not path.is_symlink() and path.is_file():
                yield path


def verify_manifest(stage):
    stage = Path(stage)
    manifest = stage / "MANIFEST.sha256"
    if not manifest.is_file():
        return {"status": "missing", "entries": 0, "verified": 0,
                "mismatches": [], "unlisted_files": []}
    entries = []
    errors = []
    for line_number, line in enumerate(manifest.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        if "  " not in line:
            errors.append(f"line-{line_number}:malformed")
            continue
        expected, name = line.split("  ", 1)
        if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
            errors.append(f"line-{line_number}:invalid-sha256")
            continue
        try:
            path = _safe_relative(stage, name)
        except (OSError, ValueError) as exc:
            errors.append(f"line-{line_number}:{type(exc).__name__}")
            continue
        if not path.is_file():
            errors.append(f"line-{line_number}:not-a-file")
            continue
        _, actual = _sha256(path)
        if actual.lower() != expected.lower():
            errors.append(f"{name}:sha256-mismatch")
        else:
            entries.append(name)
    listed = set(entries)
    unlisted = sorted(
        str(path.relative_to(stage)) for path in _regular_files(stage)
        if str(path.relative_to(stage)) not in listed
        and path.name not in CONTROL_FILES
    )
    status = "valid" if not errors and not unlisted else "mismatch"
    return {"status": status, "entries": len(entries),
            "verified": len(entries) if not errors else None,
            "mismatches": errors, "unlisted_files": unlisted}


def verify_tar_stream(path):
    """Validate gzip CRC and tar/member paths while streaming, without extracting."""
    path = Path(path)
    member_count = 0
    payload_bytes = 0
    unsafe_members = []
    try:
        with gzip.open(path, "rb") as gz:
            with tarfile.open(fileobj=gz, mode="r|") as archive:
                for member in archive:
                    member_count += 1
                    name = member.name
                    candidate = Path(name)
                    if candidate.is_absolute() or ".." in candidate.parts:
                        unsafe_members.append(name)
                    if member.isfile():
                        stream = archive.extractfile(member)
                        if stream is None:
                            raise tarfile.ReadError(f"missing member data: {name}")
                        try:
                            while True:
                                block = stream.read(BLOCK)
                                if not block:
                                    break
                                payload_bytes += len(block)
                        finally:
                            stream.close()
            # Drain compressed bytes through EOF so gzip CRC/truncation is checked.
            while gz.read(BLOCK):
                pass
        return {"status": "unsafe_members" if unsafe_members else "valid",
                "members": member_count, "payload_bytes": payload_bytes,
                "unsafe_members": unsafe_members}
    except (OSError, EOFError, gzip.BadGzipFile, tarfile.TarError) as exc:
        return {"status": "invalid", "error": f"{type(exc).__name__}: {exc}",
                "members": member_count, "payload_bytes": payload_bytes,
                "unsafe_members": unsafe_members}


def audit_staging(stage_root=cue_backup.STAGE_ROOT):
    stage_root = Path(stage_root)
    stages = []
    if not stage_root.is_dir():
        return {"root": str(stage_root), "status": "missing", "stages": []}
    for stage in sorted(path for path in stage_root.glob("exp-*") if path.is_dir()):
        file_records = []
        total = 0
        for path in sorted(_regular_files(stage)):
            size = path.stat().st_size
            total += size
            file_records.append({"path": str(path.relative_to(stage)), "size_bytes": size})
        manifest = verify_manifest(stage)
        archives = []
        for item in file_records:
            if item["path"].endswith((".tar.gz", ".tgz")):
                path = stage / item["path"]
                item["sha256"] = _sha256(path)[1]
                archives.append({"path": item["path"], "size_bytes": item["size_bytes"],
                                 "sha256": item["sha256"],
                                 "stream_check": verify_tar_stream(path)})
        statuses = [item["stream_check"]["status"] for item in archives]
        stage_status = "valid" if manifest["status"] == "valid" and all(
            status == "valid" for status in statuses) else "review_required"
        stages.append({
            "path": str(stage),
            "bytes": total,
            "files": len(file_records),
            "manifest": manifest,
            "archives": archives,
            "status": stage_status,
        })
    return {"root": str(stage_root), "stages": stages,
            "status": "valid" if stages and all(s["status"] == "valid" for s in stages)
            else "review_required" if stages else "empty"}


def _git_output(path, *args):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    result = subprocess.run(["git", "-C", str(path), *args], env=env,
                            capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def _tree_files(root):
    for current, directories, filenames in os.walk(root, followlinks=False):
        current_path = Path(current)
        directories[:] = [name for name in directories
                          if not (current_path / name).is_symlink()
                          and name != ".git"]
        for name in filenames:
            path = current_path / name
            if not path.is_symlink() and path.is_file():
                yield path


def _open_handles(paths):
    counts = {str(Path(path).resolve()): 0 for path in paths}
    proc = Path("/proc")
    if not proc.is_dir():
        return counts
    for pid in proc.iterdir():
        if not pid.name.isdigit():
            continue
        fd_root = pid / "fd"
        try:
            descriptors = list(fd_root.iterdir())
        except OSError:
            continue
        for descriptor in descriptors:
            try:
                target = os.readlink(descriptor)
            except OSError:
                continue
            target = target.removesuffix(" (deleted)")
            for path_key in counts:
                if target == path_key or target.startswith(path_key + os.sep):
                    counts[path_key] += 1
    return counts


def audit_nested_workspaces(workspace_root=cue_backup.WORK):
    """Inventory nested workspace trees and compare same-size files by SHA-256."""
    workspace_root = Path(workspace_root)
    subtrees = []
    for current, directories, _ in os.walk(workspace_root, followlinks=False):
        current_path = Path(current)
        directories[:] = [name for name in directories
                          if not (current_path / name).is_symlink()
                          and name != ".git"]
        if current_path.name == "workspace":
            subtrees.append(current_path)
    subtrees = sorted(set(path.resolve() for path in subtrees))

    metadata = []
    size_to_trees = defaultdict(set)
    files_by_tree = []
    now = time.time()
    repo_cache = {}
    for index, root in enumerate(subtrees):
        files = []
        total = 0
        oldest = None
        newest = None
        recent = {"24h": 0, "7d": 0, "30d": 0}
        docs = []
        for path in _tree_files(root):
            try:
                stat = path.stat(follow_symlinks=False)
            except OSError:
                continue
            size = stat.st_size
            mtime = stat.st_mtime
            total += size
            oldest = mtime if oldest is None else min(oldest, mtime)
            newest = mtime if newest is None else max(newest, mtime)
            age = max(0, now - mtime)
            for label, seconds in (("24h", 86400), ("7d", 7 * 86400),
                                   ("30d", 30 * 86400)):
                if age <= seconds:
                    recent[label] += 1
            files.append((path, size, mtime))
            size_to_trees[size].add(index)
            if path.name.lower() in {"readme", "readme.md", "manifest.sha256",
                                     "export.json", "snapshot.json"}:
                try:
                    text = path.read_text(encoding="utf-8", errors="replace")[:256_000]
                    if REGENERABLE_RE.search(text):
                        docs.append(str(path))
                except OSError:
                    pass
        files_by_tree.append(files)
        owner = _git_output(root, "rev-parse", "--show-toplevel")
        if owner:
            owner = str(Path(owner).resolve())
        git_info = repo_cache.get(owner)
        if owner and git_info is None:
            common = _git_output(owner, "rev-parse", "--git-common-dir")
            branch = _git_output(owner, "branch", "--show-current")
            head = _git_output(owner, "rev-parse", "HEAD")
            status = _git_output(owner, "status", "--porcelain=v1")
            git_info = {
                "git_root": owner,
                "git_common_dir": str((Path(owner) / common).resolve()) if common else None,
                "branch": branch or None,
                "head": head or None,
                "dirty_entry_count": len([line for line in status.splitlines() if line.strip()]),
            }
            repo_cache[owner] = git_info
        metadata.append({
            "path": str(root),
            "bytes": total,
            "file_count": len(files),
            "oldest_mtime_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(oldest)) if oldest else None,
            "newest_mtime_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(newest)) if newest else None,
            "files_modified_recently": recent,
            "owner": git_info or {"git_root": None, "status": "not-in-git-worktree"},
            "regenerability_documents": docs,
            "regenerability_evidence": "documented" if docs else "not-found; do not assume regenerable",
        })

    handles = _open_handles(subtrees)
    for item in metadata:
        item["open_file_descriptors"] = handles.get(item["path"], 0)

    digest_groups = defaultdict(list)
    candidate_sizes = {size for size, tree_ids in size_to_trees.items() if len(tree_ids) > 1}
    hashed_files = 0
    for tree_id, records in enumerate(files_by_tree):
        for path, size, _ in records:
            if size not in candidate_sizes:
                continue
            digest = hashlib.sha256()
            with open(path, "rb") as stream:
                while True:
                    block = stream.read(BLOCK)
                    if not block:
                        break
                    digest.update(block)
            hashed_files += 1
            digest_groups[(size, digest.hexdigest())].append(
                {"tree_id": tree_id, "path": str(path)})
    duplicate_copy_bytes = 0
    duplicate_groups = []
    for (size, digest), records in digest_groups.items():
        by_tree = defaultdict(list)
        for record in records:
            by_tree[record["tree_id"]].append(record["path"])
        if len(by_tree) < 2:
            continue
        duplicate_copy_bytes += size * (len(by_tree) - 1)
        duplicate_groups.append({
            "size_bytes": size,
            "sha256": digest,
            "tree_count": len(by_tree),
            "examples": [paths[0] for paths in list(by_tree.values())[:3]],
        })
    duplicate_groups.sort(key=lambda item: (-item["size_bytes"], item["sha256"]))
    total_bytes = sum(item["bytes"] for item in metadata)
    return {
        "root": str(workspace_root),
        "subtree_count": len(metadata),
        "total_subtree_bytes_including_nested_overlaps": total_bytes,
        "cross_tree_duplicate_copy_bytes": duplicate_copy_bytes,
        "candidate_files_hashed": hashed_files,
        "duplicate_hash_groups": len(duplicate_groups),
        "duplicate_examples": duplicate_groups[:25],
        "repositories": list(repo_cache.values()),
        "subtrees": metadata,
        "read_only": True,
        "worktree_file_payload_exported": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stages", action="store_true",
                        help="verify staged manifests and stream-check tar archives")
    parser.add_argument("--workspace-audit", action="store_true",
                        help="hash equal-size candidates across nested workspace trees")
    parser.add_argument("--json", action="store_true", help="emit full JSON results")
    args = parser.parse_args()
    if not args.stages and not args.workspace_audit:
        args.stages = True
    result = {
        "read_only": True,
        "filesystem_pressure": cue_backup.pressure_snapshot(),
        "export_reservation": cue_backup.export_reservation_bytes(),
    }
    if args.stages:
        result["staging_audit"] = audit_staging()
    if args.workspace_audit:
        result["nested_workspace_audit"] = audit_nested_workspaces()
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
    return 1 if (args.stages and result["staging_audit"]["status"] == "review_required") else 0


if __name__ == "__main__":
    raise SystemExit(main())
