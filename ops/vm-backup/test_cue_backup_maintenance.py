#!/usr/bin/env python3
"""Read-only maintenance audit tests using temporary fixtures only."""
import hashlib
import tarfile
import tempfile
import unittest
from pathlib import Path

import cue_backup_maintenance as maintenance


class MaintenanceAuditTests(unittest.TestCase):
    def test_stage_manifest_and_tar_stream_are_verified_without_extracting(self):
        with tempfile.TemporaryDirectory(prefix="cue-maintenance-stage-test-") as temp:
            root = Path(temp) / "staging"
            stage = root / "exp-test"
            stage.mkdir(parents=True)
            source = stage / "payload.txt"
            source.write_text("local fixture only\n", encoding="utf-8")
            archive_path = stage / "home-bits.tar.gz"
            with tarfile.open(archive_path, "w:gz") as archive:
                archive.add(source, arcname="home/payload.txt")
            rows = []
            for path in (source, archive_path):
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                rows.append(f"{digest}  {path.name}\n")
            (stage / "MANIFEST.sha256").write_text("".join(rows), encoding="utf-8")
            (stage / "EXPORT.json").write_text("{}\n", encoding="utf-8")
            before = {path.name: path.stat().st_mtime_ns for path in stage.iterdir()}

            result = maintenance.audit_staging(root)

            self.assertEqual(result["status"], "valid")
            self.assertEqual(result["stages"][0]["manifest"]["status"], "valid")
            self.assertEqual(result["stages"][0]["archives"][0]["stream_check"]["status"],
                             "valid")
            self.assertEqual(before, {path.name: path.stat().st_mtime_ns
                                      for path in stage.iterdir()})

    def test_missing_manifest_is_reported_not_repaired(self):
        with tempfile.TemporaryDirectory(prefix="cue-maintenance-missing-test-") as temp:
            stage = Path(temp) / "exp-missing"
            stage.mkdir()
            (stage / "payload.bin").write_bytes(b"keep")
            before = (stage / "payload.bin").read_bytes()
            result = maintenance.audit_staging(temp)
            self.assertEqual(result["stages"][0]["manifest"]["status"], "missing")
            self.assertEqual((stage / "payload.bin").read_bytes(), before)
            self.assertFalse((stage / "MANIFEST.sha256").exists())

    def test_cross_tree_exact_duplicates_are_hashed_but_not_changed(self):
        with tempfile.TemporaryDirectory(prefix="cue-workspace-audit-test-") as temp:
            root = Path(temp)
            left = root / "left" / "workspace"
            right = root / "right" / "workspace"
            left.mkdir(parents=True)
            right.mkdir(parents=True)
            (left / "same.dat").write_bytes(b"same")
            (right / "copy.dat").write_bytes(b"same")
            (right / "unique.dat").write_bytes(b"different-size")
            before = sorted((str(path), path.stat().st_mtime_ns)
                            for path in root.rglob("*") if path.is_file())

            result = maintenance.audit_nested_workspaces(root)

            self.assertEqual(result["subtree_count"], 2)
            self.assertEqual(result["cross_tree_duplicate_copy_bytes"], 4)
            self.assertEqual(result["duplicate_hash_groups"], 1)
            self.assertEqual(before, sorted((str(path), path.stat().st_mtime_ns)
                                            for path in root.rglob("*") if path.is_file()))
            self.assertTrue(result["read_only"])
            self.assertFalse(result["worktree_file_payload_exported"])


if __name__ == "__main__":
    unittest.main()
