#!/usr/bin/env python3
"""Manual, append-only-writer export and independent restore check for Temporal."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Tuple

CHUNK_BYTES = 8 * 1024 * 1024
SOURCE_METHOD = "sqlite_online_backup+age_chunked_git_data"
READBACK_METHOD = "github_api_contents"
RESTORE_METHOD = "isolated_restore"
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


class ContinuityError(RuntimeError):
    """An expected fail-closed continuity workflow error."""


def canonical_json(value: Any) -> bytes:
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for part in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(part)
    return digest.hexdigest()


def utc_after(previous: Optional[str] = None) -> str:
    now = datetime.now(timezone.utc)
    if previous:
        prior = datetime.fromisoformat(previous.replace("Z", "+00:00"))
        if now <= prior:
            now = prior + timedelta(microseconds=1)
    return now.isoformat(timespec="microseconds").replace("+00:00", "Z")


def require_env(*names: str) -> Dict[str, str]:
    missing = [name for name in names if not os.environ.get(name)]
    if missing:
        raise ContinuityError("required configuration is missing: " + ", ".join(missing))
    return {name: os.environ[name] for name in names}


def validate_repo(repo: str) -> None:
    if not REPO_RE.fullmatch(repo):
        raise ContinuityError("TEMPORAL_STORE_REPO must be owner/repository")


def sqlite_online_backup(source_path: Path, backup_path: Path) -> None:
    if not source_path.is_file():
        raise ContinuityError("configured Temporal SQLite database path is unavailable")
    source_uri = source_path.resolve().as_uri() + "?mode=ro"
    source = sqlite3.connect(source_uri, uri=True, timeout=30)
    destination = sqlite3.connect(str(backup_path), timeout=30)
    try:
        source.backup(destination, pages=1000, sleep=0.01)
        result = destination.execute("PRAGMA integrity_check").fetchone()
        if not result or result[0] != "ok":
            raise ContinuityError("SQLite online backup failed its integrity check")
    finally:
        destination.close()
        source.close()
    if not backup_path.is_file() or backup_path.stat().st_size == 0:
        raise ContinuityError("SQLite online backup produced no data")


def age_encrypt(recipient: str, source: Path, encrypted: Path) -> None:
    if not shutil.which("age"):
        raise ContinuityError("age executable is required on the export runner")
    result = subprocess.run(
        ["age", "--encrypt", "--recipient", recipient, "--output", str(encrypted), str(source)],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0:
        raise ContinuityError("age encryption failed")
    if not encrypted.is_file() or encrypted.stat().st_size == 0:
        raise ContinuityError("age encryption produced no ciphertext")


def age_decrypt(identity: str, encrypted: Path, restored: Path, temp_dir: Path) -> None:
    if not shutil.which("age"):
        raise ContinuityError("age executable is required on the verification runner")
    identity_path = temp_dir / "age-identity.txt"
    descriptor = os.open(identity_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(identity.rstrip("\n") + "\n")
        result = subprocess.run(
            ["age", "--decrypt", "--identity", str(identity_path), "--output", str(restored), str(encrypted)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise ContinuityError("age decryption failed; verify the configured identity")
    finally:
        identity_path.unlink(missing_ok=True)
    if not restored.is_file() or restored.stat().st_size == 0:
        raise ContinuityError("age decryption produced no restored database")


def verify_sqlite_integrity(path: Path) -> None:
    uri = path.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True, timeout=30)
    try:
        result = connection.execute("PRAGMA integrity_check").fetchone()
        if not result or result[0] != "ok":
            raise ContinuityError("isolated restored SQLite database failed integrity_check")
    finally:
        connection.close()


def verify_temporal_server_restore(cli_path: Path, restored_db: Path, temp_dir: Path) -> int:
    if not cli_path.is_file() or not os.access(cli_path, os.X_OK):
        raise ContinuityError("pinned Temporal CLI executable is unavailable")
    log_path = temp_dir / "temporal-restore-server.log"
    with log_path.open("wb") as log_handle:
        process = subprocess.Popen(
            [
                str(cli_path),
                "server",
                "start-dev",
                "--port",
                "7233",
                "--ui-port",
                "8233",
                "--db-filename",
                str(restored_db),
                "--namespace",
                "default",
                "--log-level",
                "warn",
            ],
            stdout=log_handle,
            stderr=subprocess.STDOUT,
        )
        try:
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    raise ContinuityError("Temporal dev server exited before the restored UI became ready")
                try:
                    with urllib.request.urlopen("http://127.0.0.1:8233/", timeout=2) as response:
                        if 200 <= response.status < 400:
                            return response.status
                except (urllib.error.URLError, TimeoutError):
                    pass
                time.sleep(1)
            raise ContinuityError("Temporal dev server did not become ready from the isolated restored database")
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=10)


def iter_chunks(path: Path, prefix: str) -> Iterable[Tuple[str, bytes]]:
    index = 0
    with path.open("rb") as handle:
        while True:
            part = handle.read(CHUNK_BYTES)
            if not part:
                break
            index += 1
            yield f"{prefix}/chunks/chunk-{index:06d}.agepart", part
    if index == 0:
        raise ContinuityError("encrypted payload has no chunks")


class GitHubAPI:
    """Use the session's authenticated gh executable; token is provided only via env."""

    def __init__(self, token: str):
        if not token:
            raise ContinuityError("TEMPORAL_STORE_TOKEN is required")
        executable = os.environ.get("GH_EXECUTABLE", "gh")
        self.command = shutil.which(executable) or executable
        self.env = os.environ.copy()
        self.env["GH_TOKEN"] = token

    def request(self, method: str, route: str, payload: Optional[Dict[str, Any]] = None, accept: Optional[str] = None) -> bytes:
        command = [self.command, "api", "--method", method]
        if accept:
            command.extend(["-H", "Accept:" + accept])
        command.append(route)
        input_bytes = None
        if payload is not None:
            command.extend(["--input", "-"])
            input_bytes = canonical_json(payload)
        result = subprocess.run(command, input=input_bytes, capture_output=True, env=self.env, check=False)
        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", "replace").strip()
            raise ContinuityError("GitHub API request failed: " + detail[:400])
        return result.stdout

    def json(self, method: str, route: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        raw = self.request(method, route, payload)
        try:
            value = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise ContinuityError("GitHub API returned invalid JSON") from error
        if not isinstance(value, dict):
            raise ContinuityError("GitHub API returned an unexpected object")
        return value


def ensure_private_store(api: GitHubAPI, repo: str, branch: str) -> Dict[str, Any]:
    validate_repo(repo)
    metadata = api.json("GET", f"repos/{repo}")
    if metadata.get("private") is not True:
        raise ContinuityError("Temporal continuity destination is not private")
    if metadata.get("default_branch") != branch:
        raise ContinuityError("configured store branch does not match the repository default branch")
    if branch != "main":
        raise ContinuityError("continuity store writes are restricted to the verified main branch")
    return metadata


def branch_head(api: GitHubAPI, repo: str, branch: str) -> str:
    response = api.json("GET", f"repos/{repo}/git/ref/heads/{branch}")
    sha = response.get("object", {}).get("sha")
    if not isinstance(sha, str) or not SHA256_RE.fullmatch(sha):
        # Git commit ids are currently 40 hex characters (Git SHA-1), not payload hashes.
        if not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{40,64}", sha):
            raise ContinuityError("store branch head could not be verified")
    return sha


def append_commit(api: GitHubAPI, repo: str, branch: str, files: Iterable[Tuple[str, bytes]], expected_head: Optional[str] = None) -> str:
    base_sha = branch_head(api, repo, branch)
    if expected_head is not None and base_sha != expected_head:
        raise ContinuityError("store branch changed since the expected append point; refusing the write")
    commit = api.json("GET", f"repos/{repo}/git/commits/{base_sha}")
    base_tree = commit.get("tree", {}).get("sha")
    if not isinstance(base_tree, str):
        raise ContinuityError("store base commit has no readable tree")
    tree_snapshot = api.json("GET", f"repos/{repo}/git/trees/{base_tree}?recursive=1")
    existing_entries = tree_snapshot.get("tree")
    if tree_snapshot.get("truncated") is True or not isinstance(existing_entries, list):
        raise ContinuityError("store tree could not be fully read; refusing an append that might overwrite a path")
    existing_paths = {
        entry.get("path") for entry in existing_entries if isinstance(entry, dict) and isinstance(entry.get("path"), str)
    }

    entries = []
    seen = set()
    for path, content in files:
        normalized = Path(path)
        if normalized.is_absolute() or ".." in normalized.parts or not path.startswith("exports/"):
            raise ContinuityError("append path is outside the exports namespace")
        if path in seen:
            raise ContinuityError("duplicate path in append request")
        if path in existing_paths:
            raise ContinuityError("append path already exists; refusing to overwrite an existing store path")
        seen.add(path)
        blob = api.json(
            "POST",
            f"repos/{repo}/git/blobs",
            {"content": base64.b64encode(content).decode("ascii"), "encoding": "base64"},
        )
        blob_sha = blob.get("sha")
        if not isinstance(blob_sha, str):
            raise ContinuityError("GitHub did not return a blob identity")
        entries.append({"path": path, "mode": "100644", "type": "blob", "sha": blob_sha})
    if not entries:
        raise ContinuityError("append request contains no files")

    tree = api.json("POST", f"repos/{repo}/git/trees", {"base_tree": base_tree, "tree": entries})
    tree_sha = tree.get("sha")
    if not isinstance(tree_sha, str):
        raise ContinuityError("GitHub did not return a tree identity")
    created = api.json(
        "POST",
        f"repos/{repo}/git/commits",
        {"message": "temporal continuity: append verified export records", "tree": tree_sha, "parents": [base_sha]},
    )
    new_sha = created.get("sha")
    if not isinstance(new_sha, str):
        raise ContinuityError("GitHub did not return a commit identity")
    if branch_head(api, repo, branch) != base_sha:
        raise ContinuityError("store branch moved during append; refusing to update it")
    api.json("PATCH", f"repos/{repo}/git/refs/heads/{branch}", {"sha": new_sha, "force": False})
    return new_sha


def proof_record(method: str, repo: str, path: str, payload_sha256: str, previous_time: Optional[str] = None, **extra: Any) -> Tuple[Dict[str, Any], bytes]:
    record = {
        "proof_schema": "temporal-continuity-proof/v1",
        "status": "verified",
        "proof_id": str(uuid.uuid4()),
        "observed_at_utc": utc_after(previous_time),
        "method": method,
        "repo": repo,
        "path": path,
        "sha256": payload_sha256,
        **extra,
    }
    encoded = canonical_json(record)
    return record, encoded


def planner_evidence(repo: str, prefix: str, payload_sha256: str, export: Dict[str, Any], readback: Dict[str, Any], restore: Dict[str, Any], generated_at: str) -> Dict[str, Any]:
    return {
        "schema": "temporal-continuity-evidence/v2",
        "status": "verified",
        "generated_at_utc": generated_at,
        "store": {
            "kind": "private_github_repo_contents",
            "visibility": "private",
            "append_only": True,
            "encryption": "age",
            "repo": repo,
            "path": prefix,
            "append_only_enforcement": "unique-path-writer; Git Data commit parent is current head; ref update force=false; no update/delete operation",
        },
        "payload_sha256": payload_sha256,
        "digest_algorithm": "sha256",
        "source_method": SOURCE_METHOD,
        "export": export,
        "readback": readback,
        "restore_test": restore,
    }


def write_actions_outputs(values: Dict[str, Any]) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as handle:
        for key, value in values.items():
            handle.write(f"{key}={value}\n")


def do_export() -> None:
    config = require_env("TEMPORAL_DB_PATH", "TEMPORAL_STORE_REPO", "TEMPORAL_STORE_TOKEN", "TEMPORAL_AGE_RECIPIENT")
    branch = os.environ.get("TEMPORAL_STORE_BRANCH", "main")
    run_id = os.environ.get("GITHUB_RUN_ID", "manual")
    run_attempt = os.environ.get("GITHUB_RUN_ATTEMPT", "1")
    api = GitHubAPI(config["TEMPORAL_STORE_TOKEN"])
    ensure_private_store(api, config["TEMPORAL_STORE_REPO"], branch)
    initial_head = branch_head(api, config["TEMPORAL_STORE_REPO"], branch)
    stamp = datetime.now(timezone.utc).strftime("%Y/%m/%d")
    prefix = f"exports/{stamp}/{run_id}-{run_attempt}-{uuid.uuid4()}"

    with tempfile.TemporaryDirectory(prefix="temporal-export-") as temp_name:
        temp_dir = Path(temp_name)
        backup = temp_dir / "temporal.sqlite"
        encrypted = temp_dir / "temporal.sqlite.age"
        sqlite_online_backup(Path(config["TEMPORAL_DB_PATH"]), backup)
        age_encrypt(config["TEMPORAL_AGE_RECIPIENT"], backup, encrypted)
        payload_sha = sha256_file(encrypted)
        chunk_count = (encrypted.stat().st_size + CHUNK_BYTES - 1) // CHUNK_BYTES
        payload_commit = append_commit(api, config["TEMPORAL_STORE_REPO"], branch, iter_chunks(encrypted, prefix), expected_head=initial_head)
        export_time = utc_after()
        proof_ref = f"{prefix}/proofs/export.json"
        export_proof, export_proof_bytes = proof_record(
            SOURCE_METHOD,
            config["TEMPORAL_STORE_REPO"],
            prefix,
            payload_sha,
            export_time,
            payload_commit_sha=payload_commit,
            chunk_count=chunk_count,
        )
        proof_commit = append_commit(
            api,
            config["TEMPORAL_STORE_REPO"],
            branch,
            [(proof_ref, export_proof_bytes)],
            expected_head=payload_commit,
        )
        values = {
            "repo": config["TEMPORAL_STORE_REPO"],
            "prefix": prefix,
            "commit_sha": proof_commit,
            "payload_commit_sha": payload_commit,
            "payload_sha256": payload_sha,
            "chunk_count": chunk_count,
            "export_proof_id": export_proof["proof_id"],
            "export_proof_sha256": sha256_bytes(export_proof_bytes),
            "export_proof_ref": proof_ref,
            "export_observed_at_utc": export_proof["observed_at_utc"],
        }
        write_actions_outputs(values)
        print(json.dumps(values, sort_keys=True))


def raw_contents(api: GitHubAPI, repo: str, path: str, ref: str) -> bytes:
    return api.request("GET", f"repos/{repo}/contents/{path}?ref={ref}", accept="application/vnd.github.raw+json")


def do_verify() -> None:
    config = require_env("TEMPORAL_STORE_REPO", "TEMPORAL_STORE_TOKEN", "TEMPORAL_AGE_IDENTITY")
    values = require_env(
        "TEMPORAL_EXPORT_PREFIX",
        "TEMPORAL_EXPORT_COMMIT_SHA",
        "TEMPORAL_EXPORT_PAYLOAD_COMMIT_SHA",
        "TEMPORAL_EXPORT_SHA256",
        "TEMPORAL_EXPORT_CHUNK_COUNT",
        "TEMPORAL_EXPORT_PROOF_ID",
        "TEMPORAL_EXPORT_PROOF_SHA256",
        "TEMPORAL_EXPORT_PROOF_REF",
        "TEMPORAL_EXPORT_OBSERVED_AT",
    )
    repo = config["TEMPORAL_STORE_REPO"]
    if not SHA256_RE.fullmatch(values["TEMPORAL_EXPORT_SHA256"]):
        raise ContinuityError("export payload digest is malformed")
    try:
        chunk_count = int(values["TEMPORAL_EXPORT_CHUNK_COUNT"])
    except ValueError as error:
        raise ContinuityError("export chunk count is malformed") from error
    if chunk_count < 1 or chunk_count > 100000:
        raise ContinuityError("export chunk count is outside the supported range")

    api = GitHubAPI(config["TEMPORAL_STORE_TOKEN"])
    branch = os.environ.get("TEMPORAL_STORE_BRANCH", "main")
    ensure_private_store(api, repo, branch)
    prefix = values["TEMPORAL_EXPORT_PREFIX"]
    if not prefix.startswith("exports/") or ".." in Path(prefix).parts:
        raise ContinuityError("export path is outside the continuity namespace")
    export_commit = values["TEMPORAL_EXPORT_COMMIT_SHA"]
    payload_commit = values["TEMPORAL_EXPORT_PAYLOAD_COMMIT_SHA"]
    if not re.fullmatch(r"[0-9a-f]{40,64}", export_commit) or not re.fullmatch(r"[0-9a-f]{40,64}", payload_commit):
        raise ContinuityError("export commit identity is malformed")
    expected_export_proof_ref = f"{prefix}/proofs/export.json"
    if values["TEMPORAL_EXPORT_PROOF_REF"] != expected_export_proof_ref:
        raise ContinuityError("export proof path does not match the unique export prefix")
    payload_to_proof = api.json(
        "GET",
        f"repos/{repo}/compare/{payload_commit}...{export_commit}",
    )
    if payload_to_proof.get("status") != "ahead":
        raise ContinuityError("export proof commit is not a fast-forward of the encrypted payload commit")
    latest_head = branch_head(api, repo, branch)
    if latest_head != export_commit:
        comparison = api.json(
            "GET",
            f"repos/{repo}/compare/{export_commit}...{latest_head}",
        )
        if comparison.get("status") not in ("ahead", "identical"):
            raise ContinuityError("export commit is not an ancestor of the current private-store branch")

    with tempfile.TemporaryDirectory(prefix="temporal-restore-") as temp_name:
        temp_dir = Path(temp_name)
        cipher = temp_dir / "temporal.sqlite.age"
        export_proof_bytes = raw_contents(api, repo, values["TEMPORAL_EXPORT_PROOF_REF"], export_commit)
        if sha256_bytes(export_proof_bytes) != values["TEMPORAL_EXPORT_PROOF_SHA256"]:
            raise ContinuityError("independent Contents API read-back did not match the export proof digest")
        export_proof = json.loads(export_proof_bytes)
        if (
            export_proof.get("status") != "verified"
            or export_proof.get("method") != SOURCE_METHOD
            or export_proof.get("repo") != repo
            or export_proof.get("path") != prefix
            or export_proof.get("proof_id") != values["TEMPORAL_EXPORT_PROOF_ID"]
            or export_proof.get("sha256") != values["TEMPORAL_EXPORT_SHA256"]
            or export_proof.get("payload_commit_sha") != payload_commit
        ):
            raise ContinuityError("export proof identity or payload digest does not match the workflow output")
        with cipher.open("wb") as output:
            for index in range(1, chunk_count + 1):
                chunk_path = f"{prefix}/chunks/chunk-{index:06d}.agepart"
                output.write(raw_contents(api, repo, chunk_path, export_commit))
        payload_sha = sha256_file(cipher)
        if payload_sha != values["TEMPORAL_EXPORT_SHA256"]:
            raise ContinuityError("independent Contents API read-back payload digest mismatch")

        restored = temp_dir / "restored-temporal.sqlite"
        age_decrypt(config["TEMPORAL_AGE_IDENTITY"], cipher, restored, temp_dir)
        verify_sqlite_integrity(restored)
        temporal_cli = Path(os.environ.get("TEMPORAL_CLI_PATH", ""))
        temporal_http_status = verify_temporal_server_restore(temporal_cli, restored, temp_dir)
        environment_id = "github-hosted-ubuntu-latest/" + os.environ.get("GITHUB_RUN_ID", "local") + "/" + os.environ.get("GITHUB_RUN_ATTEMPT", "1")

        readback_time = utc_after(values["TEMPORAL_EXPORT_OBSERVED_AT"])
        readback_ref = f"{prefix}/proofs/readback.json"
        readback, readback_bytes = proof_record(
            READBACK_METHOD,
            repo,
            prefix,
            payload_sha,
            readback_time,
            source_export_proof_id=values["TEMPORAL_EXPORT_PROOF_ID"],
            export_commit_sha=export_commit,
            chunk_count=chunk_count,
        )
        restore_time = utc_after(readback["observed_at_utc"])
        restore_ref = f"{prefix}/proofs/restore.json"
        restore, restore_bytes = proof_record(
            RESTORE_METHOD,
            repo,
            prefix,
            payload_sha,
            restore_time,
            source_export_proof_id=values["TEMPORAL_EXPORT_PROOF_ID"],
            isolated=True,
            environment_id=environment_id,
            sqlite_integrity_check="ok",
            temporal_dev_server_ui_http_status=temporal_http_status,
        )
        export_record = {
            "status": "verified",
            "proof_id": values["TEMPORAL_EXPORT_PROOF_ID"],
            "proof_sha256": values["TEMPORAL_EXPORT_PROOF_SHA256"],
            "proof_ref": values["TEMPORAL_EXPORT_PROOF_REF"],
            "observed_at_utc": values["TEMPORAL_EXPORT_OBSERVED_AT"],
            "method": SOURCE_METHOD,
            "repo": repo,
            "path": prefix,
            "sha256": payload_sha,
        }
        readback_record = {
            "status": "verified",
            "proof_id": readback["proof_id"],
            "proof_sha256": sha256_bytes(readback_bytes),
            "proof_ref": readback_ref,
            "observed_at_utc": readback["observed_at_utc"],
            "method": READBACK_METHOD,
            "repo": repo,
            "path": prefix,
            "sha256": payload_sha,
            "source_export_proof_id": values["TEMPORAL_EXPORT_PROOF_ID"],
        }
        restore_record = {
            "status": "verified",
            "proof_id": restore["proof_id"],
            "proof_sha256": sha256_bytes(restore_bytes),
            "proof_ref": restore_ref,
            "observed_at_utc": restore["observed_at_utc"],
            "method": RESTORE_METHOD,
            "source_repo": repo,
            "source_path": prefix,
            "sha256": payload_sha,
            "source_export_proof_id": values["TEMPORAL_EXPORT_PROOF_ID"],
            "isolated": True,
            "environment_id": environment_id,
        }
        evidence = planner_evidence(
            repo,
            prefix,
            payload_sha,
            export_record,
            readback_record,
            restore_record,
            utc_after(restore_record["observed_at_utc"]),
        )
        evidence_bytes = canonical_json(evidence)
        evidence_ref = f"{prefix}/temporal-continuity-evidence-v2.json"
        expected_head = branch_head(api, repo, branch)
        final_commit = append_commit(
            api,
            repo,
            branch,
            [(readback_ref, readback_bytes), (restore_ref, restore_bytes), (evidence_ref, evidence_bytes)],
            expected_head=expected_head,
        )
        persisted_evidence = raw_contents(api, repo, evidence_ref, final_commit)
        if persisted_evidence != evidence_bytes:
            raise ContinuityError("planner evidence failed independent Contents API read-back")

        output_path = Path(os.environ.get("TEMPORAL_EVIDENCE_OUTPUT", str(Path(os.environ.get("RUNNER_TEMP", temp_dir)) / "temporal-continuity-evidence-v2.json")))
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(evidence_bytes)
        summary = {
            "status": "verified",
            "repo": repo,
            "prefix": prefix,
            "payload_sha256": payload_sha,
            "evidence_ref": evidence_ref,
            "final_commit_sha": final_commit,
            "evidence_output": str(output_path),
        }
        print(json.dumps(summary, sort_keys=True))


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Export and verify a self-hosted Temporal SQLite continuity snapshot")
    parser.add_argument("command", choices=("export", "verify"))
    args = parser.parse_args(argv)
    try:
        if args.command == "export":
            do_export()
        else:
            do_verify()
    except (ContinuityError, OSError, sqlite3.Error, json.JSONDecodeError) as error:
        print(f"temporal continuity failed closed: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
