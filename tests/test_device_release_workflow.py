"""Workflow contracts for device-certified release evidence."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DeviceReleaseWorkflowTests(unittest.TestCase):
    def test_apk_promotion_binds_release_artifact_source_device_and_archive(self):
        workflow = (ROOT / ".github/workflows/apk-device-release-promote.yml").read_text()
        for required in (
            "OPERATOR_GITHUB_TOKEN",
            "git rev-parse",
            "SOURCE_SHA",
            "TARGET_DEVICE_ID",
            "fleet-*.apk",
            "device-evidence-*.zip",
            "--evidence-bundle",
            "--device-registry ops/devices/registry.json",
            "--artifact-sha256",
            "--source-sha",
            "--environment-class physical_device",
            "SIGNING_MODE: release-keystore",
            'gh release edit "$TAG" --prerelease=false',
        ):
            with self.subTest(required=required):
                self.assertIn(required, workflow)

    def test_reusable_device_evidence_workflow_validates_archive_and_receipt(self):
        workflow = (ROOT / ".github/workflows/device-release-evidence.yml").read_text()
        self.assertIn("workflow_call:", workflow)
        self.assertIn("workflow_dispatch:", workflow)
        self.assertIn("evidence_bundle_url:", workflow)
        self.assertIn("release-assets.githubusercontent.com", workflow)
        self.assertIn("--evidence-bundle", workflow)
        self.assertIn("device-release-verdict.json", workflow)


if __name__ == "__main__":
    unittest.main()
