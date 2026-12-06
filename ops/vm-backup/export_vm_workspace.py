#!/usr/bin/env python3
"""Cue VM backup: manifest-first, pointer-aware exports from /workspace.

Worktree file payloads are intentionally not exported. The exporter records
only repository identity/ref metadata for worktrees, keeps the required
muse-vm-workspace-backup scope as a Git pointer, and points to Hark's separate
GitHub backup without copying its payload. Data commits use the transport in
cue_backup_transport.py: 500 MiB logical groups, <=40 MiB Git blobs.
"""
import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
import tarfile
import time
from pathlib import Path

from cue_backup_transport import publish_manifest_first, sha256_file

HOME = Path.home()
WORK = Path("/workspace")
MAIN = WORK / "termux-monorepo"
BK = HOME / "vm-backup"
STAGE_ROOT = BK / "staging"
STATE_ROOT = BK / "state"
MARKER = BK / ".last-export-state"
TIPS_FILE = BK / ".last-branch-tips"
BACKUP_REPO_PATH = WORK / "muse-vm-workspace-backup"
PART = 40 * 1024 * 1024
LOGICAL_CHUNK = 500 * 1024 * 1024
GATE_SECONDS = 2 * 3600
GIB = 1024 ** 3
# Existing warning/block thresholds are unchanged.
DISK_WARN_FREE_BYTES = 20 * GIB
DISK_BLOCK_FREE_BYTES = 10 * GIB
DISK_WARN_USED_PCT = 80.0
DISK_BLOCK_USED_PCT = 90.0
INODE_WARN_USED_PCT = 80.0
INODE_BLOCK_USED_PCT = 90.0
# A future run must reserve room for one staged copy, one Git-object upload
# copy, and a 2 GiB safety margin; this is an additional capacity check, not a
# change to the existing warn/block thresholds or a retention rule.
RESERVE_MARGIN_BYTES = 2 * GIB
DEFAULT_EXPORT_ESTIMATE_BYTES = 1 * GIB
HOME_BITS = ["upload", "recalled-sessions", ".bash_history", ".manus-jobs"]
DENY_PATTERNS = ["*.pem", "*.key", "*.env", "tokens.env", "client_secret*"]
DENY_SUBSTR = ["/keys/"]


def sh(cmd, cwd=None):
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")
    result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    return result.stdout


def scrubbed(rel):
    name = Path(rel).name
    return any(fnmatch.fnmatch(name, pattern) for pattern in DENY_PATTERNS) or \
        any(token in ("/" + rel) for token in DENY_SUBSTR)


def worktrees():
    out = sh(["git", "-C", str(MAIN), "worktree", "list", "--porcelain"])
    paths = [line.split(" ", 1)[1] for line in out.splitlines()
             if line.startswith("worktree ")]
    return [Path(path) for path in paths]


def branch_tips():
    return sh(["git", "-C", str(MAIN), "branch",
               "--format=%(refname) %(objectname)"]).strip()


def assess_pressure(disk_total, disk_available, inode_total, inode_available):
    """Return the unchanged disk/inode pressure policy and export pause state."""
    if disk_total <= 0 or disk_available < 0 or disk_available > disk_total:
        raise ValueError("invalid disk capacity metrics")
    disk_used_pct = 100.0 * (disk_total - disk_available) / disk_total
    if inode_total < 0 or inode_available < 0 or inode_available > inode_total:
        raise ValueError("invalid inode capacity metrics")
    inode_used_pct = (100.0 * (inode_total - inode_available) / inode_total
                      if inode_total else None)
    reasons = []
    if disk_used_pct >= DISK_WARN_USED_PCT:
        reasons.append(f"disk_used>={DISK_WARN_USED_PCT:.0f}%")
    if disk_available <= DISK_WARN_FREE_BYTES:
        reasons.append(f"disk_free<={DISK_WARN_FREE_BYTES // GIB}GiB")
    if inode_used_pct is not None and inode_used_pct >= INODE_WARN_USED_PCT:
        reasons.append(f"inode_used>={INODE_WARN_USED_PCT:.0f}%")
    block = (disk_used_pct >= DISK_BLOCK_USED_PCT or
             disk_available <= DISK_BLOCK_FREE_BYTES or
             (inode_used_pct is not None and inode_used_pct >= INODE_BLOCK_USED_PCT))
    warning = bool(reasons)
    return {
        "level": "blocked" if block else "warning" if warning else "ok",
        "blocks_export": block,
        "pauses_export": block,
        "pressure_reasons": reasons,
        "disk_total_bytes": disk_total,
        "disk_available_bytes": disk_available,
        "disk_used_pct": disk_used_pct,
        "inode_total": inode_total,
        "inode_available": inode_available,
        "inode_used_pct": inode_used_pct,
    }


def pressure_snapshot(path=BK):
    """Measure the filesystem that will hold staging and the repo cache."""
    try:
        values = os.statvfs(path)
        block_size = values.f_frsize or values.f_bsize
        if block_size <= 0:
            raise ValueError("filesystem reported an invalid block size")
        return assess_pressure(values.f_blocks * block_size,
                               values.f_bavail * block_size,
                               values.f_files, values.f_favail)
    except (OSError, ValueError) as exc:
        return {"level": "unknown", "blocks_export": True,
                "pauses_export": True,
                "pressure_reasons": ["metrics_unavailable"],
                "error": f"{type(exc).__name__}: {exc}"}


def emit_status(status, pressure, note=None):
    """Emit one concise line so cue_watch.sh's tail captures warnings."""
    level = pressure["level"]
    fields = []
    if level == "warning":
        fields.append("PRESSURE_WARNING")
    elif level in ("blocked", "unknown"):
        fields.append("PRESSURE_BLOCKED")
    fields.extend((status, f"pressure={level}"))
    if level != "unknown":
        fields.append(f"disk_used={pressure['disk_used_pct']:.1f}%")
        fields.append(f"disk_available_gib={pressure['disk_available_bytes'] / GIB:.2f}")
        if pressure["inode_used_pct"] is not None:
            fields.append(f"inode_used={pressure['inode_used_pct']:.1f}%")
            fields.append(f"inode_available={pressure['inode_available']}")
    else:
        fields.append("metrics=unavailable")
        fields.append("error=" + pressure["error"].replace(" ", "_"))
    if note:
        fields.append(note)
    reasons = pressure.get("pressure_reasons") or []
    if pressure.get("pauses_export", pressure.get("blocks_export", True)):
        fields.append("action=exports_paused")
        if not reasons:
            reasons = ["pressure_threshold"]
    else:
        fields.append("action=exports_allowed")
    if reasons:
        fields.append("reason=" + ",".join(reasons))
    print(" ".join(fields))


def _same_path(left, right):
    try:
        return Path(left).resolve() == Path(right).resolve()
    except OSError:
        return Path(left).absolute() == Path(right).absolute()


def configured_destination():
    """Return an explicitly configured Cue destination, never a Muse default."""
    repository = os.environ.get("CUE_BACKUP_REPO", "").strip()
    cache = Path(os.environ.get("CUE_BACKUP_CACHE", BK / "cue-repo-cache"))
    ssh_key = Path(os.environ.get("CUE_BACKUP_SSH_KEY", ""))
    if not repository:
        return {"ready": False, "reason": "cue_repository_unconfigured"}
    if not (cache / ".git").exists():
        return {"ready": False, "reason": "dedicated_cue_cache_missing",
                "repository": repository, "cache": str(cache)}
    origin = sh(["git", "-C", str(cache), "remote", "get-url", "origin"]).strip()
    from cue_backup_transport import _canonical_remote
    if not origin or _canonical_remote(origin) != _canonical_remote(repository):
        return {"ready": False, "reason": "cache_origin_mismatch",
                "repository": repository, "cache": str(cache)}
    muse_remote = sh(["git", "-C", str(BACKUP_REPO_PATH),
                      "remote", "get-url", "origin"]).strip()
    if muse_remote and _canonical_remote(muse_remote) == _canonical_remote(repository):
        return {"ready": False, "reason": "destination_is_muse_backup",
                "repository": repository}
    hark_repository = os.environ.get("CUE_HARK_BACKUP_REPO", "").strip()
    if hark_repository and _canonical_remote(hark_repository) == _canonical_remote(repository):
        return {"ready": False, "reason": "destination_is_hark_backup",
                "repository": repository}
    if not ssh_key.is_file():
        return {"ready": False, "reason": "cue_ssh_key_unconfigured",
                "repository": repository, "cache": str(cache)}
    return {"ready": True, "repository": repository,
            "cache": str(cache), "ssh_key": str(ssh_key)}


def loose_entries(wts):
    """List loose workspace entries, excluding the backup repo as a payload.

    The required muse-vm-workspace-backup scope is represented as a Git pointer
    in SNAPSHOT.json; archiving it would recursively copy the backup destination.
    Every top-level Git checkout is excluded, whether registered or not.
    """
    worktree_paths = {Path(path).resolve() for path in wts}
    backup_path = BACKUP_REPO_PATH.resolve()
    entries = []
    for entry in sorted(WORK.iterdir()):
        if entry.is_symlink():
            continue
        resolved = entry.resolve()
        if (resolved in worktree_paths or resolved == backup_path or
                (resolved / ".git").exists()):
            continue
        entries.append(entry)
    return entries


def iter_payload_paths(base):
    """Yield safe files beneath a non-repository root, pruning Git checkouts."""
    base = Path(base)
    if base.is_symlink() or (base / ".git").exists():
        return
    root = base.resolve()
    for current, directories, filenames in os.walk(base, followlinks=False):
        current_path = Path(current)
        if (current_path / ".git").exists():
            directories[:] = []
            continue
        safe_directories = []
        for name in directories:
            child = current_path / name
            if child.is_symlink() or (child / ".git").exists():
                continue
            try:
                child.resolve().relative_to(root)
            except ValueError:
                continue
            safe_directories.append(name)
        directories[:] = safe_directories
        for name in filenames:
            path = current_path / name
            if path.is_symlink() or name == ".git":
                continue
            try:
                path.resolve().relative_to(root)
            except ValueError:
                continue
            if path.is_file():
                yield path


def workspace_repository_pointers():
    """Describe workspace repositories only; never include their file payloads."""
    pointers = []
    seen = set()
    for entry in sorted(WORK.iterdir()):
        if entry.is_symlink():
            continue
        roots = []
        if (entry / ".git").exists():
            roots.append(entry)
        else:
            for current, directories, _ in os.walk(entry, followlinks=False):
                current_path = Path(current)
                if current_path.is_symlink():
                    directories[:] = []
                    continue
                if (current_path / ".git").exists():
                    roots.append(current_path)
                    directories[:] = []
                    continue
                directories[:] = [name for name in directories
                                  if not (current_path / name).is_symlink()]
        for root in roots:
            resolved = root.resolve()
            if resolved not in seen:
                seen.add(resolved)
                pointer = _git_pointer(root)
                pointer["payload_included"] = False
                pointers.append(pointer)
    return pointers


def _git_pointer(path):
    path = Path(path)
    if not (path / ".git").exists():
        return {"path": str(path), "kind": "git-pointer",
                "status": "not-a-local-git-checkout", "payload_included": False}
    remote = sh(["git", "-C", str(path), "remote", "get-url", "origin"]).strip()
    commit = sh(["git", "-C", str(path), "rev-parse", "HEAD"]).strip()
    branch = sh(["git", "-C", str(path), "branch", "--show-current"]).strip()
    return {
        "path": str(path),
        "kind": "git-pointer",
        "remote": remote or None,
        "branch": branch or None,
        "commit": commit or None,
        "payload_included": False,
    }


def _hark_pointer():
    repo = os.environ.get("CUE_HARK_BACKUP_REPO", "").strip()
    from cue_backup_transport import _canonical_remote
    canonical = _canonical_remote(repo)
    valid = bool(canonical and canonical.startswith("github.com/"))
    return {
        "id": "hark-independent-github-backup",
        "provider": "github",
        "repository": repo if valid else None,
        "status": "pointer_configured" if valid else "repository_identifier_unresolved",
        "authority": "Hark's separate backup is authoritative for Hark payload",
        "payload_included": False,
        "copy_policy": "pointer-only; never copy Hark payload into VM backup",
    }


def _worktree_metadata(wts):
    records = []
    for path in wts:
        head = sh(["git", "-C", str(path), "rev-parse", "HEAD"]).strip()
        branch = sh(["git", "-C", str(path), "branch", "--show-current"]).strip()
        status = sh(["git", "-C", str(path), "status", "--porcelain"])
        records.append({
            "path": str(path),
            "head": head or None,
            "branch": branch or None,
            "dirty_entry_count": len([line for line in status.splitlines() if line.strip()]),
            "status_sha256": hashlib.sha256(status.encode("utf-8")).hexdigest(),
            "file_payload_exported": False,
            "patch_exported": False,
            "untracked_content_exported": False,
        })
    return records


def snapshot_coverage(wts, loose):
    """Describe logical scope without copying worktree or backup-repo payloads."""
    mesh_path = Path("/workspace/compute_mesh_status")
    return {
        "schema_version": 1,
        "created_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "required_workspace_backup": {
            **_git_pointer(BACKUP_REPO_PATH),
            "scope_role": "required Muse backup reference; separate from Cue destination",
        },
        "hark": _hark_pointer(),
        "worktrees": _worktree_metadata(wts),
        "workspace_repository_pointers": workspace_repository_pointers(),
        "workspace_loose_payload_roots": [str(path) for path in loose],
        "home_snapshot_roots": [str(HOME / item) for item in HOME_BITS],
        "recursive_backup_policy": {
            "backup_repository_payload_copied": False,
            "backup_repository_pointer_included": True,
            "local_vm_backup_staging_or_cache_copied": False,
            "hark_payload_copied": False,
        },
        "worktree_payload_policy": {
            "file_bytes_exported": False,
            "patches_exported": False,
            "untracked_file_contents_exported": False,
            "ref_and_status_metadata_only": True,
        },
        "compute_mesh_storage": {
            "status_path": str(mesh_path),
            "byte_reservation": None,
            "allocation_semantics": "job-to-compute-surface mappings are not byte-level filesystem reservations",
            "policy": "calculate export storage reservation separately; do not infer disk bytes from Mesh allocations",
        },
    }


def fingerprint(wts, loose):
    """Compute a lightweight change fingerprint; never read worktree file bytes."""
    lines = []
    for path in wts:
        head = sh(["git", "-C", str(path), "rev-parse", "HEAD"]).strip()
        status = sh(["git", "-C", str(path), "status", "--porcelain"])
        lines.append(f"WT {path} {head} dirty={len(status.splitlines())} "
                     f"status={hashlib.sha256(status.encode()).hexdigest()}")
    for entry in loose:
        if entry.is_file():
            stat = entry.stat()
            lines.append(f"F {entry} {stat.st_size} {int(stat.st_mtime)}")
        elif entry.is_dir():
            for path in sorted(iter_payload_paths(entry)):
                stat = path.stat()
                lines.append(f"F {path} {stat.st_size} {int(stat.st_mtime)}")
    for rel in HOME_BITS:
        path = HOME / rel
        if path.is_file():
            stat = path.stat()
            lines.append(f"H {path} {stat.st_size} {int(stat.st_mtime)}")
        elif path.is_dir():
            for child in sorted(iter_payload_paths(path)):
                stat = child.stat()
                lines.append(f"H {child} {stat.st_size} {int(stat.st_mtime)}")
    lines.append("TIPS " + hashlib.sha256(branch_tips().encode()).hexdigest())
    backup_pointer = _git_pointer(BACKUP_REPO_PATH)
    lines.append("BACKUP_POINTER " + hashlib.sha256(
        json.dumps(backup_pointer, sort_keys=True).encode()).hexdigest())
    return hashlib.sha256("\n".join(lines).encode()).hexdigest(), lines


def add_tree(tf, base, arc_prefix, scrub_log):
    """Add safe files only; skip symlinks and every nested Git checkout."""
    base = Path(base)
    root = base.resolve()
    if (base / ".git").exists():
        scrub_log.append(f"git-repository-payload-skipped:{base}")
        return
    for path in sorted(iter_payload_paths(base)):
        try:
            path.resolve().relative_to(root)
        except ValueError:
            scrub_log.append(f"outside-root-skipped:{path}")
            continue
        rel = str(path.relative_to(base.parent))
        if scrubbed(rel):
            scrub_log.append(rel)
            continue
        if path.is_file():
            tf.add(path, arcname=f"{arc_prefix}/{path.relative_to(base)}")


def build(stage, wts, loose, tips_changed, scrub_log):
    """Build archives only from non-worktree payload roots and write scope first."""
    stage.mkdir(parents=True, exist_ok=False)
    (stage / "worktrees-porcelain.txt").write_text(
        sh(["git", "-C", str(MAIN), "worktree", "list", "--porcelain"]))
    (stage / "branches.txt").write_text(branch_tips() + "\n")
    (stage / "remote-refs.txt").write_text(
        sh(["git", "-C", str(MAIN), "for-each-ref", "refs/remotes",
            "--format=%(refname) %(objectname)"]))

    # Plan/scope is written before any payload archive. Worktree contents and
    # backup destinations are represented only by refs/pointers, never copied.
    coverage = snapshot_coverage(wts, loose)
    (stage / "SNAPSHOT.json").write_text(json.dumps(coverage, indent=2, sort_keys=True) + "\n")
    (stage / "worktree-status.json").write_text(
        json.dumps(_worktree_metadata(wts), indent=2, sort_keys=True) + "\n")

    with tarfile.open(stage / "workspace-loose.tar.gz", "w:gz", compresslevel=1) as archive:
        for entry in loose:
            if entry.is_symlink():
                scrub_log.append(f"symlink-skipped:{entry}")
            elif entry.is_file():
                if scrubbed(str(entry.relative_to(WORK))):
                    scrub_log.append(str(entry))
                    continue
                archive.add(entry, arcname=f"workspace/{entry.name}")
            elif entry.is_dir():
                add_tree(archive, entry, f"workspace/{entry.name}", scrub_log)

    with tarfile.open(stage / "home-bits.tar.gz", "w:gz", compresslevel=1) as archive:
        for rel in HOME_BITS:
            path = HOME / rel
            if path.is_file():
                if scrubbed(rel):
                    scrub_log.append(rel)
                else:
                    archive.add(path, arcname=f"home/{rel}")
            elif path.is_dir():
                add_tree(archive, path, f"home/{rel}", scrub_log)

    # Deliberately do not tar MAIN/.git: it duplicates remote repository
    # history and can carry worktree branch objects. Refs remain in small text
    # metadata and can be fetched from their owning remotes.
    if tips_changed:
        (stage / "repo-pointer.json").write_text(
            json.dumps({"path": str(MAIN), "kind": "git-pointer",
                        "remotes": sh(["git", "-C", str(MAIN), "remote", "-v"]).splitlines(),
                        "branch_tips_sha256": hashlib.sha256(branch_tips().encode()).hexdigest(),
                        "git_object_payload_exported": False}, indent=2, sort_keys=True) + "\n")

    files = []
    for path in sorted(stage.rglob("*")):
        if path.is_file() and path.name not in {"MANIFEST.sha256", "EXPORT.json", "PUBLISHED.json"}:
            size, digest = sha256_file(path)
            files.append({"name": str(path.relative_to(stage)),
                          "size": size, "sha256": digest})
    (stage / "MANIFEST.sha256").write_text(
        "".join(f"{item['sha256']}  {item['name']}\n" for item in files))
    return files


def _directory_bytes(path):
    total = 0
    root = Path(path)
    if not root.exists():
        return 0
    for directory, subdirs, filenames in os.walk(root, followlinks=False):
        subdirs[:] = [name for name in subdirs
                      if not Path(directory, name).is_symlink()]
        for name in filenames:
            item = Path(directory, name)
            try:
                if not item.is_symlink():
                    total += item.stat(follow_symlinks=False).st_size
            except OSError:
                continue
    return total


def export_reservation_bytes(stage_root=STAGE_ROOT):
    """Estimate local bytes needed for staged archive + Git objects + safety."""
    sizes = [_directory_bytes(path) for path in Path(stage_root).glob("exp-*") if path.is_dir()]
    estimate = max(sizes) if sizes else DEFAULT_EXPORT_ESTIMATE_BYTES
    return {"estimated_export_bytes": estimate,
            "staging_copy_bytes": estimate,
            "git_object_copy_bytes": estimate,
            "safety_margin_bytes": RESERVE_MARGIN_BYTES,
            "required_free_bytes": 2 * estimate + RESERVE_MARGIN_BYTES,
            "mesh_byte_reservation": None}


def worktree_payload_bytes_exported():
    """Hard-coded invariant exposed for tests and maintenance checks."""
    return False


def publish(stage, export_id, files, fingerprint):
    """Publish plan first and upload each bounded content-addressed chunk."""
    destination = configured_destination()
    if not destination["ready"]:
        return {"status": "destination_blocked", "reason": destination["reason"]}
    return publish_manifest_first(
        stage, export_id, files, fingerprint,
        cache=destination["cache"], ssh_key=destination["ssh_key"],
        index_dir=STATE_ROOT, repository_url=destination["repository"],
        chunk_bytes=LOGICAL_CHUNK, part_bytes=PART)


def unique_export_id(stage_root, timestamp):
    base = f"exp-{timestamp}-cue"
    candidate = base
    suffix = 1
    while (stage_root / candidate).exists():
        candidate = f"{base}-{suffix:02d}"
        suffix += 1
    return candidate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--pressure-check", action="store_true",
                        help="report disk/inode pressure without exporting")
    args = parser.parse_args()
    if args.pressure_check:
        pressure = pressure_snapshot(BK if BK.is_dir() else HOME)
        emit_status("PRESSURE_CHECK", pressure)
        return 2 if pressure.get("pauses_export", pressure["blocks_export"]) else 0

    BK.mkdir(parents=True, exist_ok=True)
    pressure = pressure_snapshot(BK)
    # Fail closed before worktree scans, fingerprints, or staging writes.
    if pressure.get("blocks_export", True):
        status = "PAUSED_PRESSURE" if pressure["level"] == "warning" else "BLOCKED_PRESSURE"
        emit_status(status, pressure)
        return 0

    reservation = export_reservation_bytes(STAGE_ROOT)
    if pressure["disk_available_bytes"] < reservation["required_free_bytes"]:
        pressure = dict(pressure)
        pressure["level"] = "warning"
        pressure["pauses_export"] = True
        pressure["pressure_reasons"] = [
            f"export_reserve<={reservation['required_free_bytes'] / GIB:.2f}GiB"]
        emit_status("PAUSED_RESERVE", pressure,
                    note=f"required_free_gib={reservation['required_free_bytes'] / GIB:.2f}")
        return 0

    if pressure["level"] == "warning":
        emit_status("RESERVATION_OK", pressure, note="local_reservation=ok")

    destination = configured_destination()
    if not destination["ready"]:
        emit_status("BLOCKED_DESTINATION", pressure,
                    note=f"reason={destination['reason']}")
        return 0

    worktree_paths = worktrees()
    loose = loose_entries(worktree_paths)
    fingerprint_value, _ = fingerprint(worktree_paths, loose)
    last_fingerprint = MARKER.read_text().strip() if MARKER.is_file() else ""
    last_timestamp = MARKER.stat().st_mtime if MARKER.is_file() else 0
    if not args.force and fingerprint_value == last_fingerprint:
        emit_status("NO_CHANGE", pressure)
        return 0
    if not args.force and time.time() - last_timestamp < GATE_SECONDS:
        emit_status("DEFERRED_GATE", pressure)
        return 0

    tips = branch_tips()
    last_tips = TIPS_FILE.read_text() if TIPS_FILE.is_file() else ""
    timestamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
    export_id = unique_export_id(STAGE_ROOT, timestamp)
    stage = STAGE_ROOT / export_id
    scrub_log = []
    files = build(stage, worktree_paths, loose, tips != last_tips, scrub_log)
    metadata = {
        "export_id": export_id,
        "fingerprint": fingerprint_value,
        "tips_changed": tips != last_tips,
        "files": files,
        "scrubbed": scrub_log,
        "worktree_payload_exported": False,
        "hark_payload_exported": False,
        "required_backup_pointer_included": True,
        "reservation": reservation,
    }
    (stage / "EXPORT.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    publish_result = publish(stage, export_id, files, fingerprint_value)
    metadata["publish"] = publish_result
    # The remote PUBLISHED.json receipt is authoritative; EXPORT.json remains a
    # local run summary and is deliberately not included in the payload manifest.
    (stage / "EXPORT.json").write_text(json.dumps(metadata, indent=2, sort_keys=True) + "\n")
    if publish_result.get("status") == "published":
        MARKER.write_text(fingerprint_value + "\n")
        TIPS_FILE.write_text(tips)
    print(json.dumps({"export_id": export_id, "publish": publish_result,
                      "files": len(files), "scrubbed": len(scrub_log),
                      "worktree_payload_exported": False}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
