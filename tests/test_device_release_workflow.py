"""Workflow contracts for device-certified release evidence."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_apk_promotion_binds_release_artifact_source_device_and_archive():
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
        "gh release edit \"$TAG\" --prerelease=false",
    ):
        assert required in workflow


def test_reusable_device_evidence_workflow_validates_archive_and_receipt():
    workflow = (ROOT / ".github/workflows/device-release-evidence.yml").read_text()
    assert "workflow_call:" in workflow
    assert "workflow_dispatch:" in workflow
    assert "evidence_bundle_url:" in workflow
    assert "release-assets.githubusercontent.com" in workflow
    assert "--evidence-bundle" in workflow
    assert "--device-registry" not in workflow or "ops/devices/registry.json" in workflow
    assert "device-release-verdict.json" in workflow
