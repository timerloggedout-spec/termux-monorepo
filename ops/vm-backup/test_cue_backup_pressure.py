#!/usr/bin/env python3
"""Safe unit tests for cue_backup.py's filesystem-pressure policy."""
import importlib.util
import io
import sys
import tarfile
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

SCRIPT = Path(__file__).with_name("export_vm_workspace.py")
SPEC = importlib.util.spec_from_file_location("cue_backup", SCRIPT)
backup = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(backup)


class PressurePolicyTests(unittest.TestCase):
    def test_healthy_metrics_allow_export(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 30 * backup.GIB, 100_000, 30_000)
        self.assertEqual(pressure["level"], "ok")
        self.assertFalse(pressure["blocks_export"])

    def test_disk_warning_notifies_without_pausing_export(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 19 * backup.GIB, 100_000, 30_000)
        self.assertEqual(pressure["level"], "warning")
        self.assertFalse(pressure["blocks_export"])
        self.assertFalse(pressure["pauses_export"])
        self.assertIn("disk_free<=20GiB", pressure["pressure_reasons"])

    def test_inode_warning_notifies_without_pausing_export(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 30 * backup.GIB, 100_000, 19_000)
        self.assertEqual(pressure["level"], "warning")
        self.assertFalse(pressure["blocks_export"])
        self.assertFalse(pressure["pauses_export"])
        self.assertIn("inode_used>=80%", pressure["pressure_reasons"])

    def test_warning_pressure_does_not_pause_export(self):
        warning = backup.assess_pressure(
            100 * backup.GIB, 19 * backup.GIB, 100_000, 30_000)
        healthy = backup.assess_pressure(
            100 * backup.GIB, 30 * backup.GIB, 100_000, 30_000)
        self.assertFalse(warning["pauses_export"])
        self.assertFalse(healthy["pauses_export"])
        self.assertEqual(healthy["pressure_reasons"], [])

    def test_warning_logs_allowed_action_and_trigger_reason(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 19 * backup.GIB, 100_000, 30_000)
        output = io.StringIO()
        with redirect_stdout(output):
            backup.emit_status("RESERVATION_OK", pressure,
                               note="local_reservation=ok")
        self.assertIn("PRESSURE_WARNING", output.getvalue())
        self.assertIn("action=exports_allowed", output.getvalue())
        self.assertIn("disk_free<=20GiB", output.getvalue())

    def test_main_blocks_critical_pressure_before_worktree_scan_even_with_force(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 9 * backup.GIB, 100_000, 30_000)
        with tempfile.TemporaryDirectory(prefix="cue-pause-test-") as temp:
            test_backup = Path(temp) / "backup"
            with mock.patch.object(backup, "BK", test_backup), \
                 mock.patch.object(backup, "pressure_snapshot", return_value=pressure), \
                 mock.patch.object(backup, "worktrees",
                                   side_effect=AssertionError("worktree scan ran")), \
                 mock.patch.object(sys, "argv", ["cue_backup.py", "--force"]):
                output = io.StringIO()
                with redirect_stdout(output):
                    result = backup.main()
        self.assertEqual(result, 0)
        self.assertIn("BLOCKED_PRESSURE", output.getvalue())
        self.assertIn("action=exports_paused", output.getvalue())
        self.assertFalse((test_backup / "staging").exists())

    def test_main_warns_and_reaches_destination_when_reservation_suffices(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 19 * backup.GIB, 100_000, 30_000)
        with tempfile.TemporaryDirectory(prefix="cue-warning-test-") as temp:
            root = Path(temp)
            test_backup = root / "backup"
            staging = test_backup / "staging"
            with mock.patch.object(backup, "BK", test_backup), \
                 mock.patch.object(backup, "STAGE_ROOT", staging), \
                 mock.patch.object(backup, "pressure_snapshot", return_value=pressure), \
                 mock.patch.object(backup, "export_reservation_bytes",
                                   return_value={"required_free_bytes": 4 * backup.GIB}), \
                 mock.patch.object(backup, "configured_destination",
                                   return_value={"ready": False, "reason": "test_only"}) as destination, \
                 mock.patch.object(backup, "worktrees",
                                   side_effect=AssertionError("export continued past destination gate")), \
                 mock.patch.object(sys, "argv", ["cue_backup.py", "--force"]):
                output = io.StringIO()
                with redirect_stdout(output):
                    result = backup.main()
        self.assertEqual(result, 0)
        destination.assert_called_once_with()
        self.assertIn("RESERVATION_OK", output.getvalue())
        self.assertIn("PRESSURE_WARNING", output.getvalue())
        self.assertIn("action=exports_allowed", output.getvalue())
        self.assertFalse(staging.exists())

    def test_main_still_pauses_when_local_reservation_is_insufficient(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 19 * backup.GIB, 100_000, 30_000)
        with tempfile.TemporaryDirectory(prefix="cue-reserve-test-") as temp:
            root = Path(temp)
            test_backup = root / "backup"
            staging = test_backup / "staging"
            with mock.patch.object(backup, "BK", test_backup), \
                 mock.patch.object(backup, "STAGE_ROOT", staging), \
                 mock.patch.object(backup, "pressure_snapshot", return_value=pressure), \
                 mock.patch.object(backup, "export_reservation_bytes",
                                   return_value={"required_free_bytes": 20 * backup.GIB}), \
                 mock.patch.object(backup, "configured_destination") as destination, \
                 mock.patch.object(sys, "argv", ["cue_backup.py", "--force"]):
                output = io.StringIO()
                with redirect_stdout(output):
                    result = backup.main()
        self.assertEqual(result, 0)
        destination.assert_not_called()
        self.assertIn("PAUSED_RESERVE", output.getvalue())
        self.assertIn("action=exports_paused", output.getvalue())
        self.assertIn("export_reserve<=20.00GiB", output.getvalue())
        self.assertFalse(staging.exists())

    def test_low_disk_space_blocks_export(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 9 * backup.GIB, 100_000, 30_000)
        self.assertEqual(pressure["level"], "blocked")
        self.assertTrue(pressure["blocks_export"])
        self.assertTrue(pressure["pauses_export"])

    def test_high_inode_use_blocks_export(self):
        pressure = backup.assess_pressure(
            100 * backup.GIB, 30 * backup.GIB, 100_000, 9_000)
        self.assertEqual(pressure["level"], "blocked")
        self.assertTrue(pressure["blocks_export"])
        self.assertTrue(pressure["pauses_export"])

    def test_unreadable_filesystem_fails_closed(self):
        with tempfile.TemporaryDirectory(prefix="cue-pressure-test-") as temp:
            pressure = backup.pressure_snapshot(Path(temp) / "not-created")
        self.assertEqual(pressure["level"], "unknown")
        self.assertTrue(pressure["blocks_export"])
        self.assertTrue(pressure["pauses_export"])

    def test_impossible_metrics_are_rejected(self):
        with self.assertRaises(ValueError):
            backup.assess_pressure(100, 101, 100, 10)

    def test_existing_stage_is_preserved_on_id_collision(self):
        timestamp = "20261125T000000Z"
        with tempfile.TemporaryDirectory(prefix="cue-stage-test-") as temp:
            root = Path(temp)
            existing = root / f"exp-{timestamp}-cue"
            existing.mkdir()
            sentinel = existing / "archive-sentinel.txt"
            sentinel.write_text("keep this staging data")
            candidate = backup.unique_export_id(root, timestamp)
            self.assertEqual(candidate, f"exp-{timestamp}-cue-01")
            self.assertEqual(sentinel.read_text(), "keep this staging data")

    def test_registered_unregistered_and_nested_git_payloads_are_excluded(self):
        with tempfile.TemporaryDirectory(prefix="cue-worktree-exclusion-test-") as temp:
            work = Path(temp) / "workspace"
            work.mkdir()
            registered = work / "registered"
            unregistered = work / "unregistered"
            muse_backup = work / "muse-vm-workspace-backup"
            loose = work / "loose"
            nested_repo = loose / "nested-repo"
            for repo in (registered, unregistered, muse_backup, nested_repo):
                (repo / ".git").mkdir(parents=True)
                (repo / "private-worktree-data.txt").write_text("do not archive")
            (loose / "approved-loose.txt").write_text("safe loose file")
            output = Path(temp) / "loose.tar.gz"
            with mock.patch.object(backup, "WORK", work), \
                 mock.patch.object(backup, "BACKUP_REPO_PATH", muse_backup):
                entries = backup.loose_entries([registered])
                self.assertEqual(entries, [loose])
                with tarfile.open(output, "w:gz") as archive:
                    backup.add_tree(archive, loose, "workspace/loose", [])
            with tarfile.open(output, "r:gz") as archive:
                names = archive.getnames()
            self.assertEqual(names, ["workspace/loose/approved-loose.txt"])

    def test_worktree_payload_invariant_and_destination_fail_closed(self):
        self.assertFalse(backup.worktree_payload_bytes_exported())
        with mock.patch.dict(backup.os.environ, {}, clear=True):
            destination = backup.configured_destination()
        self.assertFalse(destination["ready"])
        self.assertEqual(destination["reason"], "cue_repository_unconfigured")

    def test_hark_pointer_is_github_only_and_payload_free(self):
        with mock.patch.dict(backup.os.environ, {
                "CUE_HARK_BACKUP_REPO": "git@github.com:owner/hark-backup.git"},
                clear=True):
            pointer = backup._hark_pointer()
        self.assertEqual(pointer["repository"],
                         "git@github.com:owner/hark-backup.git")
        self.assertFalse(pointer["payload_included"])
        self.assertEqual(pointer["status"], "pointer_configured")
        with mock.patch.dict(backup.os.environ, {
                "CUE_HARK_BACKUP_REPO": "git@gitlab.com:owner/hark-backup.git"},
                clear=True):
            pointer = backup._hark_pointer()
        self.assertIsNone(pointer["repository"])
        self.assertEqual(pointer["status"], "repository_identifier_unresolved")

    def test_hark_repository_cannot_be_cue_destination(self):
        cue_repo = "git@github.com:owner/cue-backup.git"
        with tempfile.TemporaryDirectory(prefix="cue-destination-test-") as temp:
            root = Path(temp)
            cache = root / "cache"
            (cache / ".git").mkdir(parents=True)
            key = root / "id_ed25519"
            key.write_text("test-only placeholder")

            def remote_url(command):
                if command[2] == str(cache):
                    return cue_repo
                if command[2] == str(backup.BACKUP_REPO_PATH):
                    return "git@github.com:owner/muse-backup.git"
                return ""

            with mock.patch.dict(backup.os.environ, {
                    "CUE_BACKUP_REPO": cue_repo,
                    "CUE_BACKUP_CACHE": str(cache),
                    "CUE_BACKUP_SSH_KEY": str(key),
                    "CUE_HARK_BACKUP_REPO": cue_repo,
                    }, clear=True), mock.patch.object(backup, "sh",
                                                      side_effect=remote_url):
                destination = backup.configured_destination()
        self.assertFalse(destination["ready"])
        self.assertEqual(destination["reason"], "destination_is_hark_backup")


if __name__ == "__main__":
    unittest.main()
