"""Offline contract tests for device-targeted release evidence."""
import hashlib
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timezone
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("device_release_gate", ROOT / "scripts/ci/device_release_gate.py")
gate = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(gate)

DEVICE = "tmx-node-primary"
ARTIFACT = "a" * 64
SOURCE = "b" * 40
NOW = datetime(2026, 12, 3, 19, 30, tzinfo=timezone.utc)


def receipt(**overrides):
    value = {
        "schema": gate.SCHEMA,
        "device_id": DEVICE,
        "environment_class": "physical_device",
        "observed_at": "2026-12-03T19:00:00Z",
        "source_sha": SOURCE,
        "artifact_sha256": ARTIFACT,
        "evidence_bundle_sha256": "0" * 64,
        "android_sdk": 35,
        "abi": "arm64-v8a",
        "termux_version": "0.118.3",
        "collector": "termux-device-release-evidence/1",
        "checks": {
            name: {"status": "pass", "evidence_ref": f"evidence/{name}.log"}
            for name in gate.REQUIRED_CHECKS
        },
    }
    value.update(overrides)
    return value


class DeviceReleaseGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.bundle = Path(self.temp.name) / "evidence.zip"
        with zipfile.ZipFile(self.bundle, "w") as archive:
            for name in gate.REQUIRED_CHECKS:
                archive.writestr(f"evidence/{name}.log", f"{name}: pass\\n")
        self.bundle_sha = hashlib.sha256(self.bundle.read_bytes()).hexdigest()
        self.bundle_members = {f"evidence/{name}.log" for name in gate.REQUIRED_CHECKS}

    def validate(self, value, **kwargs):
        value = dict(value)
        receipt_bundle_sha = kwargs.pop("receipt_bundle_sha256", self.bundle_sha)
        value["evidence_bundle_sha256"] = receipt_bundle_sha
        options = {
            "target_device_id": DEVICE,
            "artifact_sha256": ARTIFACT,
            "evidence_bundle_sha256": self.bundle_sha,
            "evidence_bundle_members": self.bundle_members,
            "source_sha": SOURCE,
            "now": NOW,
            "registered_device_status": "active",
        }
        options.update(kwargs)
        return gate.validate_receipt(value, **options)

    def test_exact_physical_receipt_passes(self):
        self.assertEqual(self.validate(receipt()), [])

    def test_target_device_mismatch_fails(self):
        self.assertIn("device_id target mismatch", self.validate(receipt(device_id="tmx-node-secondary")))

    def test_inactive_registry_device_fails(self):
        errors = self.validate(receipt(), registered_device_status="provisioning")
        self.assertIn("target device registry status must equal active", errors)

    def test_artifact_and_source_mismatch_fail(self):
        errors = self.validate(receipt(artifact_sha256="c" * 64, source_sha="d" * 40))
        self.assertIn("artifact_sha256 release mismatch", errors)
        self.assertIn("source_sha release mismatch", errors)

    def test_evidence_bundle_digest_mismatch_fails(self):
        errors = self.validate(receipt(), receipt_bundle_sha256="f" * 64)
        self.assertIn("evidence bundle digest mismatch", errors)

    def test_missing_archive_member_fails(self):
        members = set(self.bundle_members)
        members.remove("evidence/recovery.log")
        errors = self.validate(receipt(), evidence_bundle_members=members)
        self.assertIn("checks.recovery.evidence_ref absent from evidence bundle", errors)

    def test_emulator_receipt_cannot_satisfy_physical_target(self):
        errors = self.validate(receipt(environment_class="emulator"))
        self.assertIn("environment_class must equal physical_device", errors)

    def test_emulator_receipt_passes_only_for_emulator_target(self):
        value = receipt(environment_class="emulator")
        self.assertEqual(self.validate(value, environment_class="emulator"), [])

    def test_failed_or_missing_required_check_fails(self):
        value = receipt()
        value["checks"]["health"]["status"] = "fail"
        del value["checks"]["recovery"]
        errors = self.validate(value)
        self.assertIn("checks.health.status must equal pass", errors)
        self.assertIn("checks.recovery is required", errors)

    def test_stale_and_future_receipts_fail(self):
        stale = receipt(observed_at="2026-12-01T00:00:00Z")
        future = receipt(observed_at="2026-12-03T20:00:00Z")
        self.assertIn("device evidence receipt is stale", self.validate(stale, max_age_hours=24))
        self.assertIn("observed_at is more than five minutes in the future", self.validate(future))

    def test_sensitive_identity_fields_fail(self):
        value = receipt()
        value["hardware_fingerprint"] = "private"
        errors = self.validate(value)
        self.assertTrue(any("sensitive field excluded" in error for error in errors))

    def test_unsafe_evidence_path_fails(self):
        value = receipt()
        value["checks"]["install"]["evidence_ref"] = "../private.log"
        errors = self.validate(value)
        self.assertTrue(any("safe relative path" in error for error in errors))

    def test_naive_timestamp_fails(self):
        self.assertIn("observed_at must include a timezone", self.validate(receipt(observed_at="2026-12-03T19:00:00")))

    def test_cli_reads_receipt_and_emits_json(self):
        value = receipt(evidence_bundle_sha256=self.bundle_sha)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "receipt.json"
            bundle = Path(tmp) / "evidence.zip"
            path.write_text(json.dumps(value), encoding="utf-8")
            bundle.write_bytes(self.bundle.read_bytes())
            rc = gate.main([
                "--receipt", str(path), "--evidence-bundle", str(bundle),
                "--target-device-id", DEVICE, "--artifact-sha256", ARTIFACT,
                "--source-sha", SOURCE, "--json",
            ])
            self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
