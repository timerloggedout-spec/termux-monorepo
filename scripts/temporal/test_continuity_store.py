import json
import sqlite3
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "temporal"))
sys.path.insert(0, str(ROOT / "scripts" / "ops"))

import continuity_store as store  # noqa: E402
import service_update_rotation as planner  # noqa: E402


class FakeGitHubAPI:
    def __init__(self):
        self.head = "a" * 40
        self.calls = []
        self.last_commit_payload = None
        self.last_ref_payload = None
        self.blob_count = 0
        self.existing_paths = set()
        self.tree_truncated = False

    def json(self, method, route, payload=None):
        self.calls.append((method, route, payload))
        if method == "GET" and "/git/ref/heads/" in route:
            return {"object": {"sha": self.head}}
        if method == "GET" and "/git/commits/" in route:
            return {"tree": {"sha": "c" * 40}}
        if method == "GET" and "/git/trees/" in route:
            return {"tree": [{"path": path} for path in self.existing_paths], "truncated": self.tree_truncated}
        if method == "POST" and route.endswith("/git/blobs"):
            self.blob_count += 1
            return {"sha": f"{self.blob_count:040x}"}
        if method == "POST" and route.endswith("/git/trees"):
            self.tree_payload = payload
            return {"sha": "d" * 40}
        if method == "POST" and route.endswith("/git/commits"):
            self.last_commit_payload = payload
            return {"sha": "b" * 40}
        if method == "PATCH" and route.endswith("/git/refs/heads/main"):
            self.last_ref_payload = payload
            self.head = payload["sha"]
            return {"object": {"sha": self.head}}
        raise AssertionError((method, route, payload))


class ContinuityStoreTests(unittest.TestCase):
    def test_sqlite_online_backup_is_integrity_checked_and_readable(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "temporal.sqlite"
            backup = root / "snapshot.sqlite"
            connection = sqlite3.connect(source)
            connection.execute("CREATE TABLE executions (id TEXT PRIMARY KEY, status TEXT)")
            connection.execute("INSERT INTO executions VALUES ('wf-1', 'completed')")
            connection.commit()
            connection.close()

            store.sqlite_online_backup(source, backup)

            copied = sqlite3.connect(backup)
            self.assertEqual(copied.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(copied.execute("SELECT status FROM executions WHERE id='wf-1'").fetchone()[0], "completed")
            copied.close()

    def test_chunks_are_bounded_and_numbered(self):
        with tempfile.TemporaryDirectory() as directory:
            payload = Path(directory) / "payload.age"
            payload.write_bytes(b"abcdefghij")
            with patch.object(store, "CHUNK_BYTES", 4):
                chunks = list(store.iter_chunks(payload, "exports/test"))
            self.assertEqual([path for path, _ in chunks], [
                "exports/test/chunks/chunk-000001.agepart",
                "exports/test/chunks/chunk-000002.agepart",
                "exports/test/chunks/chunk-000003.agepart",
            ])
            self.assertEqual(b"".join(data for _, data in chunks), b"abcdefghij")
            self.assertTrue(all(len(data) <= 4 for _, data in chunks))

    def test_append_commit_is_fast_forward_only_and_adds_only_unique_export_paths(self):
        api = FakeGitHubAPI()
        commit = store.append_commit(
            api,
            "timerloggedout-spec/temporal-continuity-store",
            "main",
            [("exports/run-1/chunks/chunk-000001.agepart", b"ciphertext")],
            expected_head="a" * 40,
        )
        self.assertEqual(commit, "b" * 40)
        self.assertEqual(api.last_commit_payload["parents"], ["a" * 40])
        self.assertEqual(api.last_ref_payload, {"sha": "b" * 40, "force": False})
        self.assertEqual(api.tree_payload["base_tree"], "c" * 40)
        self.assertEqual(api.tree_payload["tree"][0]["path"], "exports/run-1/chunks/chunk-000001.agepart")
        self.assertEqual(api.blob_count, 1)

    def test_append_commit_refuses_existing_paths(self):
        api = FakeGitHubAPI()
        api.existing_paths.add("exports/run-1/proofs/export.json")
        with self.assertRaisesRegex(store.ContinuityError, "already exists"):
            store.append_commit(
                api,
                "timerloggedout-spec/temporal-continuity-store",
                "main",
                [("exports/run-1/proofs/export.json", b"replacement")],
            )
        self.assertEqual(api.blob_count, 0)
        self.assertIsNone(api.last_commit_payload)

    def test_append_commit_fails_closed_on_truncated_tree(self):
        api = FakeGitHubAPI()
        api.tree_truncated = True
        with self.assertRaisesRegex(store.ContinuityError, "could not be fully read"):
            store.append_commit(
                api,
                "timerloggedout-spec/temporal-continuity-store",
                "main",
                [("exports/run-2/chunks/chunk-000001.agepart", b"ciphertext")],
            )
        self.assertEqual(api.blob_count, 0)

    def test_planner_v2_evidence_passes_the_current_continuity_validator(self):
        now = datetime.fromisoformat("2026-12-10T18:17:00+00:00")
        repo = "timerloggedout-spec/temporal-continuity-store"
        prefix = "exports/2026/12/10/run-1"
        digest = "d" * 64
        export = {
            "status": "verified",
            "proof_id": "export-proof-1",
            "proof_sha256": "a" * 64,
            "proof_ref": prefix + "/proofs/export.json",
            "observed_at_utc": "2026-12-10T18:00:00Z",
            "method": store.SOURCE_METHOD,
            "repo": repo,
            "path": prefix,
            "sha256": digest,
        }
        readback = {
            "status": "verified",
            "proof_id": "readback-proof-1",
            "proof_sha256": "b" * 64,
            "proof_ref": prefix + "/proofs/readback.json",
            "observed_at_utc": "2026-12-10T18:01:00Z",
            "method": store.READBACK_METHOD,
            "repo": repo,
            "path": prefix,
            "sha256": digest,
            "source_export_proof_id": export["proof_id"],
        }
        restore = {
            "status": "verified",
            "proof_id": "restore-proof-1",
            "proof_sha256": "c" * 64,
            "proof_ref": prefix + "/proofs/restore.json",
            "observed_at_utc": "2026-12-10T18:02:00Z",
            "method": store.RESTORE_METHOD,
            "source_repo": repo,
            "source_path": prefix,
            "sha256": digest,
            "source_export_proof_id": export["proof_id"],
            "isolated": True,
            "environment_id": "github-hosted-ubuntu-latest/run-1/1",
        }
        evidence = store.planner_evidence(
            repo, prefix, digest, export, readback, restore, "2026-12-10T18:03:00Z"
        )
        policy = json.loads((ROOT / "ops/maintenance/service-update-rotation-policy.json").read_text())
        errors = planner._continuity_reasons(evidence, policy, now)
        self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
