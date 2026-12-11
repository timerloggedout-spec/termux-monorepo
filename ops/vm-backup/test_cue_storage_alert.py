#!/usr/bin/env python3
"""Tests for pressure-alert transitions and required backup snapshot scope."""
import importlib.util
import os
import stat
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import export_vm_workspace as cue_backup
import cue_storage_alert as alert


class StorageAlertTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="cue-storage-alert-test-")
        self.state = Path(self.temp.name) / "state.json"
        self.url = "https://api.manus.im/api/webhook/triggers/test-suffix"

    def tearDown(self):
        self.temp.cleanup()

    @staticmethod
    def pressure(level, paused=True):
        return {
            "level": level,
            "pauses_export": paused,
            "blocks_export": level in {"blocked", "unknown"},
            "disk_available_bytes": 5 * (1024 ** 3),
            "disk_used_pct": 92.0,
            "inode_used_pct": 28.0,
            "pressure_reasons": ["disk_free<=20GiB"],
        }

    def test_blocked_transition_sends_and_persists(self):
        sent = []
        result = alert.process_pressure(
            self.pressure("blocked"), self.state, self.url,
            lambda url, payload: sent.append((url, payload)))
        self.assertEqual(result["status"], "sent")
        self.assertEqual(len(sent), 1)
        self.assertEqual(sent[0][1]["level"], "blocked")
        self.assertTrue(sent[0][1]["exports_paused"])
        self.assertEqual(alert.load_previous_level(self.state), "blocked")

    def test_same_level_does_not_repeat_notification(self):
        alert.save_level("blocked", self.state)
        result = alert.process_pressure(
            self.pressure("blocked"), self.state, self.url,
            lambda *_: self.fail("unchanged state must not send"))
        self.assertEqual(result, {"status": "unchanged", "level": "blocked"})

    def test_warning_escalation_and_recovery_are_reported(self):
        sent = []
        sender = lambda url, payload: sent.append(payload)
        alert.process_pressure(self.pressure("warning"), self.state, self.url, sender)
        alert.process_pressure(self.pressure("blocked"), self.state, self.url, sender)
        healthy = self.pressure("ok", paused=False)
        healthy["pressure_reasons"] = []
        alert.process_pressure(healthy, self.state, self.url, sender)
        self.assertEqual([p["level"] for p in sent], ["warning", "blocked", "ok"])
        self.assertEqual(sent[-1]["event"], "storage_recovered")

    def test_failed_delivery_does_not_advance_state(self):
        result = alert.process_pressure(
            self.pressure("blocked"), self.state, self.url,
            lambda *_: (_ for _ in ()).throw(TimeoutError()))
        self.assertEqual(result["status"], "failed")
        self.assertIsNone(alert.load_previous_level(self.state))

    def test_initial_healthy_state_is_recorded_without_noise(self):
        healthy = self.pressure("ok", paused=False)
        result = alert.process_pressure(
            healthy, self.state, self.url,
            lambda *_: self.fail("initial healthy state should not alert"))
        self.assertEqual(result["status"], "initialized")
        self.assertEqual(alert.load_previous_level(self.state), "ok")

    def test_missing_webhook_keeps_alert_retryable(self):
        result = alert.process_pressure(self.pressure("blocked"), self.state, None)
        self.assertEqual(result["reason"], "webhook_url_missing")
        self.assertIsNone(alert.load_previous_level(self.state))

    def test_webhook_file_requires_owner_only_permissions(self):
        path = Path(self.temp.name) / "trigger_url"
        path.write_text(self.url, encoding="utf-8")
        path.chmod(0o600)
        self.assertEqual(alert.read_webhook_url(path), self.url)
        path.chmod(0o640)
        with self.assertRaises(PermissionError):
            alert.read_webhook_url(path)

    def test_webhook_file_rejects_wrong_owner(self):
        path = Path(self.temp.name) / "trigger_url"
        path.write_text(self.url, encoding="utf-8")
        path.chmod(0o600)
        with mock.patch.object(alert.os, "getuid", return_value=os.getuid() + 1):
            with self.assertRaises(PermissionError):
                alert.read_webhook_url(path)

    def test_webhook_file_rejects_symlink(self):
        target = Path(self.temp.name) / "target"
        target.write_text(self.url, encoding="utf-8")
        target.chmod(0o600)
        path = Path(self.temp.name) / "trigger_url"
        path.symlink_to(target)
        with self.assertRaises(PermissionError):
            alert.read_webhook_url(path)

    def test_post_webhook_installs_redirect_rejection_handler(self):
        with mock.patch.object(alert, "build_opener") as build_opener:
            response = mock.MagicMock()
            response.status = 204
            response.getcode.return_value = 204
            build_opener.return_value.open.return_value.__enter__.return_value = response
            self.assertEqual(alert.post_webhook(self.url, {"level": "blocked"}), 204)
            handlers = build_opener.call_args.args
            self.assertEqual(len(handlers), 1)
            self.assertIsInstance(handlers[0], alert.NoRedirectHandler)

    def test_snapshot_includes_workspace_backup_repository(self):
        with tempfile.TemporaryDirectory(prefix="cue-snapshot-scope-test-") as temp:
            work = Path(temp)
            main = work / "termux-monorepo"
            backup_repo = work / "muse-vm-workspace-backup"
            main.mkdir()
            backup_repo.mkdir()
            with mock.patch.object(cue_backup, "WORK", work), \
                 mock.patch.object(cue_backup, "BACKUP_REPO_PATH", backup_repo):
                loose = cue_backup.loose_entries([main])
                coverage = cue_backup.snapshot_coverage([main], loose)
        self.assertNotIn(backup_repo, loose)
        self.assertEqual(coverage["required_workspace_backup"]["path"], str(backup_repo))
        self.assertEqual(coverage["required_workspace_backup"]["scope_role"],
                         "required Muse backup reference; separate from Cue destination")
        self.assertFalse(coverage["required_workspace_backup"]["payload_included"])


if __name__ == "__main__":
    unittest.main()
