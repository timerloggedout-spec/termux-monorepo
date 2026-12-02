#!/usr/bin/env python3
"""Local-bare-repository tests for bounded VM backup transport."""
import hashlib
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import cue_backup_transport as transport


def run_git(cwd, *args, input_data=None):
    return subprocess.run(["git", "-C", str(cwd), *args], check=True,
                          input=input_data, capture_output=True,
                          text=input_data is None).stdout.strip()


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="cue-transport-test-")
        self.root = Path(self.temp.name)
        self.remote = self.root / "cue-test.git"
        self.seed = self.root / "seed"
        self.cache = self.root / "cache"
        subprocess.run(["git", "init", "--bare", "--initial-branch=main",
                        str(self.remote)], check=True, capture_output=True)
        subprocess.run(["git", "init", "--initial-branch=main", str(self.seed)],
                       check=True, capture_output=True)
        run_git(self.seed, "config", "user.name", "Cue Backup Test")
        run_git(self.seed, "config", "user.email", "cue-backup-test@example.invalid")
        (self.seed / "seed.txt").write_text("seed\n", encoding="utf-8")
        run_git(self.seed, "add", "seed.txt")
        run_git(self.seed, "commit", "-m", "seed")
        run_git(self.seed, "remote", "add", "origin", str(self.remote))
        run_git(self.seed, "push", "origin", "main")
        subprocess.run(["git", "clone", "--no-checkout", str(self.remote),
                        str(self.cache)], check=True, capture_output=True)
        run_git(self.cache, "config", "user.name", "Cue Backup Test")
        run_git(self.cache, "config", "user.email", "cue-backup-test@example.invalid")
        self.key = self.root / "test-key"
        self.key.write_text("local-test-only\n", encoding="utf-8")
        self.stage = self.root / "stage"
        self.stage.mkdir()

    def tearDown(self):
        self.temp.cleanup()

    def _record(self, name, data):
        path = self.stage / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return {"name": name, "size": len(data),
                "sha256": hashlib.sha256(data).hexdigest()}

    def test_local_publish_is_manifest_first_and_stream_verifies_all_files(self):
        payload = b"abcdabcdWXYZ0123456789tail"
        files = [self._record("workspace/data.bin", payload),
                 self._record("SNAPSHOT.json", b'{"file_payload_exported":false}\n')]
        (self.stage / "EXPORT.json").write_text("{}\n", encoding="utf-8")
        result = transport.publish_manifest_first(
            self.stage, "exp-local-test", files, "state-hash",
            cache=self.cache, ssh_key=self.key, index_dir=self.root / "indexes",
            repository_url=str(self.remote), chunk_bytes=10, part_bytes=4)
        self.assertEqual(result["status"], "published", result)
        self.assertEqual(result["remote_reconstruction"], "verified")
        self.assertEqual(result["verified_files"], 2)
        plan = json.loads((self.stage / "parts.json").read_text())
        planned_part_count = sum(len(chunk["parts"])
                                 for item in plan["files"]
                                 for chunk in item["chunks"])
        self.assertLess(result["uploaded_parts"], planned_part_count)
        self.assertTrue((self.stage / "PUBLISHED.json").is_file())
        receipt = json.loads((self.stage / "PUBLISHED.json").read_text())
        self.assertEqual(receipt["remote_reconstruction"], "verified")
        self.assertEqual(receipt["payload_bytes"], sum(item["size"] for item in files))

        messages = run_git(self.seed, "--git-dir", str(self.remote),
                           "log", "--reverse", "--format=%s", "main").splitlines()
        self.assertEqual(messages[0], "seed")
        self.assertEqual(messages[1], "cue-backup: exp-local-test manifest")
        self.assertTrue(any("chunk workspace/data.bin#0" in line for line in messages))
        self.assertEqual(messages[-1], "cue-backup: exp-local-test complete")

        self.assertLessEqual(plan["max_blob_bytes"], 40 * transport.MIB)
        self.assertLessEqual(plan["logical_chunk_bytes"], 500 * transport.MIB)
        for item in plan["files"]:
            for chunk in item["chunks"]:
                for part in chunk["parts"]:
                    self.assertLessEqual(part["size"], 40 * transport.MIB)

    def test_duplicate_object_path_is_coalesced_but_conflicts_fail(self):
        data = b"same"
        oid = run_git(self.cache, "hash-object", "-w", "--stdin",
                      input_data=data).decode("utf-8").strip()
        self.assertTrue(oid)
        one = ("cue/objects/sha256/aa/repeated", oid, len(data),
               hashlib.sha256(data).hexdigest())
        self.assertEqual(transport._deduplicate_additions([one, one]), [one])
        conflict = (one[0], oid, len(data) + 1, one[3])
        with self.assertRaisesRegex(ValueError, "conflicting duplicate"):
            transport._deduplicate_additions([one, conflict])

    def test_git_blob_and_push_caps_are_enforced(self):
        source = self._record("data", b"x")
        with self.assertRaisesRegex(ValueError, "bounded transport policy"):
            transport.plan_upload(self.stage, [source],
                                  max_blob_bytes=40 * transport.MIB + 1)
        with self.assertRaisesRegex(ValueError, "Git blob exceeds"):
            transport._push_additions(
                self.cache,
                [("path", "deadbeef", 40 * transport.MIB + 1, "0" * 64)],
                "too large", self.root / "indexes", self.key)
        too_many = [
            (f"p/{i}", "deadbeef", transport.MAX_GIT_BLOB_BYTES,
             "0" * 64)
            for i in range(13)
        ]
        with self.assertRaisesRegex(ValueError, "logical Git push exceeds"):
            transport._push_additions(
                self.cache, too_many, "too large", self.root / "indexes", self.key)

    def test_destination_mismatch_is_blocked_before_any_push(self):
        other = self.root / "other.git"
        subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(other)],
                       check=True, capture_output=True)
        result = transport.publish_manifest_first(
            self.stage, "not-published", [], "state", cache=self.cache,
            ssh_key=self.key, index_dir=self.root / "indexes",
            repository_url=str(other))
        self.assertEqual(result["status"], "destination_blocked")
        self.assertIn("origin does not match", result["error"])

    def test_unsafe_and_duplicate_stage_names_are_rejected(self):
        item = self._record("safe.txt", b"safe")
        with self.assertRaisesRegex(ValueError, "unsafe staged path"):
            transport.plan_upload(self.stage, [{**item, "name": "../safe.txt"}])
        with self.assertRaisesRegex(ValueError, "duplicate staged path"):
            transport.plan_upload(self.stage, [item, item])


if __name__ == "__main__":
    unittest.main()
