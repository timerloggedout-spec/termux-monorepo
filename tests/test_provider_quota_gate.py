from datetime import datetime, timedelta, timezone
import hashlib
import json
import subprocess

from scripts.ops import provider_quota_gate as gate
from scripts.ops import provider_quota_attestation as attestation
from scripts.provider_quota_scope import credential_scope_ref
from provider_quota_attestation_test_support import (
    OPENROUTER_MODEL, make_record, sign_records, signed_proof,
)

NOW = datetime.now(timezone.utc)
ACCOUNT = "acct-1"


def proof(**changes):
    defaults = {
        "observed_at": (NOW - timedelta(minutes=2)).isoformat(),
        "valid_until": (NOW + timedelta(minutes=10)).isoformat(),
    }
    defaults.update(changes)
    return signed_proof(provider="openrouter", model=OPENROUTER_MODEL,
                        account=ACCOUNT, **defaults)


def test_exact_current_zero_cost_mapped_proof_is_allowed():
    result = gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                           proof(), NOW)
    assert result == {"allowed": True, "reason": None}


def test_missing_or_mismatched_proof_holds():
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT, None, NOW) == {
        "allowed": False, "reason": "quota_proof_missing"}
    assert gate.evaluate("openrouter", "other-model", ACCOUNT, proof(), NOW) == {
        "allowed": False, "reason": "quota_proof_missing"}
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, "other-account", proof(), NOW) == {
        "allowed": False, "reason": "quota_proof_missing"}


def test_signed_aggregate_key_counter_never_satisfies_model_account_gate():
    key_record = {
        "record_type": "provider-key-counter/v1",
        "provider": "openrouter",
        "service_id": "openrouter.key",
        "account_identity_status": "unverified",
        "account_or_project_ref": None,
        "credential_scope_algorithm": "hmac-sha256-v1",
        "credential_scope_ref": credential_scope_ref("synthetic-openrouter-key"),
        "observed_at": (NOW - timedelta(minutes=1)).isoformat(),
        "valid_until": (NOW + timedelta(minutes=1)).isoformat(),
        "source": {"ref": "https://openrouter.ai/api/v1/key"},
        "counter_observation": {
            "key": "free_model_daily_requests", "used": 0,
            "limit": 50, "remaining": 50, "unit": "requests",
            "scope": "credential-key-daily",
        },
    }
    result = gate.evaluate(
        "openrouter", OPENROUTER_MODEL, ACCOUNT,
        sign_records([key_record]), NOW)
    assert result == {"allowed": False, "reason": "quota_proof_missing"}


def test_missing_and_invalid_signatures_hold():
    unsigned = proof()
    unsigned["signatures"] = []
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         unsigned, NOW)["reason"] == "quota_proof_signature_missing"
    invalid = proof()
    invalid["signatures"][0]["sig"] = "c2ln"
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         invalid, NOW)["reason"] == "quota_proof_signature_invalid"


def test_missing_trust_key_holds(monkeypatch):
    envelope = proof()
    monkeypatch.delenv("PROVIDER_QUOTA_PROOF_PUBLIC_KEY", raising=False)
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         envelope, NOW)["reason"] == "quota_proof_trust_key_missing"


def test_unmapped_route_and_unmapped_origin_hold():
    record = make_record(
        provider="openrouter", model=OPENROUTER_MODEL, account=ACCOUNT,
        observed_at=(NOW - timedelta(minutes=2)).isoformat(),
        valid_until=(NOW + timedelta(minutes=10)).isoformat())
    record["route_identity"]["quota_record_id"] = "unknown.route"
    result = gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                           sign_records([record]), NOW)
    assert result["reason"] == "quota_proof_route_unmapped"

    bad_origin = proof(source={
        "type": "provider-origin", "provider": "openrouter",
        "ref": "https://evil.example/api/v1/key", "origin_host": "evil.example",
        "method": "GET", "read_only": True, "status_code": 200,
        "response_sha256": "a" * 64,
    })
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         bad_origin, NOW)["reason"] == "quota_proof_source_unmapped"


def test_stale_evidence_holds():
    stale = proof(observed_at=(NOW - timedelta(minutes=61)).isoformat())
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         stale, NOW)["reason"] == "quota_proof_stale"


def test_nonzero_cost_or_missing_remaining_holds():
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         proof(zero_cost_entitlement=False), NOW)["reason"] == (
                             "quota_proof_not_zero_cost")
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         proof(remaining=0), NOW)["reason"] == (
                             "quota_proof_no_remaining")


def test_validity_window_is_bounded():
    too_long = proof(valid_until=(NOW + timedelta(hours=2)).isoformat())
    assert gate.evaluate("openrouter", OPENROUTER_MODEL, ACCOUNT,
                         too_long, NOW)["reason"] == (
                             "quota_proof_validity_window_invalid")


def test_absent_or_malformed_proof_file_holds(tmp_path):
    absent = gate.load_and_evaluate(
        "openrouter", OPENROUTER_MODEL, ACCOUNT,
        str(tmp_path / "missing.json"), NOW)
    assert absent == {"allowed": False, "reason": "quota_proof_missing"}
    malformed = tmp_path / "bad.json"
    malformed.write_text("{", encoding="utf-8")
    result = gate.load_and_evaluate(
        "openrouter", OPENROUTER_MODEL, ACCOUNT, str(malformed), NOW)
    assert result == {"allowed": False, "reason": "quota_proof_missing"}


def test_cli_marks_hold_in_github_output_without_failing_job(
        tmp_path, monkeypatch, capsys):
    output = tmp_path / "github-output"
    output.write_text("", encoding="utf-8")
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    rc = gate.main([
        "--provider", "openrouter", "--model", OPENROUTER_MODEL,
        "--account-ref", ACCOUNT, "--proof", str(tmp_path / "missing.json"),
        "--now", NOW.isoformat(),
    ])
    assert rc == 0
    assert output.read_text(encoding="utf-8").splitlines() == [
        "eligible=false", "reason=quota_proof_missing"]
    assert json.loads(capsys.readouterr().out) == {
        "allowed": False, "reason": "quota_proof_missing"}


def test_keyless_sigstore_bundle_is_pinned_and_binds_exact_proof_bytes(
        tmp_path, monkeypatch):
    envelope = proof()
    envelope["signatures"] = []
    proof_path = tmp_path / "proof.json"
    bundle_path = tmp_path / "proof.sigstore.jsonl"
    raw = json.dumps(envelope, sort_keys=True).encode("utf-8")
    proof_path.write_bytes(raw)
    bundle_path.write_text("{}\n", encoding="utf-8")
    subject_sha = hashlib.sha256(raw).hexdigest()
    monkeypatch.delenv("PROVIDER_QUOTA_PROOF_PUBLIC_KEY", raising=False)
    monkeypatch.setattr(attestation.shutil, "which", lambda name: "/usr/bin/gh")
    calls = {}

    def fake_run(command, **kwargs):
        calls["command"] = command
        result = [{"verificationResult": {
            "statement": {
                "subject": [{"digest": {"sha256": subject_sha}}],
                "predicateType": attestation.KEYLESS_PREDICATE_TYPE,
            },
            "signature": {"certificate": {"subjectAlternativeName": "verified"}},
            "verifiedTimestamps": [{"timestamp": "verified"}],
        }}]
        return subprocess.CompletedProcess(command, 0, json.dumps(result), "")

    monkeypatch.setattr(attestation.subprocess, "run", fake_run)
    result = gate.load_and_evaluate(
        "openrouter", OPENROUTER_MODEL, ACCOUNT, str(proof_path), NOW,
        str(bundle_path))
    assert result == {"allowed": True, "reason": None}
    command = calls["command"]
    expected = {
        "--repo": attestation.KEYLESS_REPO,
        "--signer-workflow": attestation.KEYLESS_SIGNER_WORKFLOW,
        "--source-ref": attestation.KEYLESS_SOURCE_REF,
        "--cert-oidc-issuer": attestation.KEYLESS_OIDC_ISSUER,
        "--predicate-type": attestation.KEYLESS_PREDICATE_TYPE,
        "--bundle": str(bundle_path),
    }
    for flag, value in expected.items():
        assert command[command.index(flag) + 1] == value
    assert "--deny-self-hosted-runners" in command


def test_keyless_sigstore_mismatch_and_missing_bundle_hold(
        tmp_path, monkeypatch):
    envelope = proof()
    envelope["signatures"] = []
    proof_path = tmp_path / "proof.json"
    bundle_path = tmp_path / "proof.sigstore.jsonl"
    proof_path.write_text(json.dumps(envelope), encoding="utf-8")
    monkeypatch.delenv("PROVIDER_QUOTA_PROOF_PUBLIC_KEY", raising=False)
    assert gate.load_and_evaluate(
        "openrouter", OPENROUTER_MODEL, ACCOUNT, str(proof_path), NOW,
        str(bundle_path))["reason"] == "quota_proof_sigstore_bundle_missing"

    bundle_path.write_text("{}\n", encoding="utf-8")
    monkeypatch.setattr(attestation.shutil, "which", lambda name: "/usr/bin/gh")
    fake = [{"verificationResult": {
        "statement": {
            "subject": [{"digest": {"sha256": "0" * 64}}],
            "predicateType": attestation.KEYLESS_PREDICATE_TYPE,
        },
        "signature": {"certificate": {"subjectAlternativeName": "verified"}},
        "verifiedTimestamps": [{"timestamp": "verified"}],
    }}]
    monkeypatch.setattr(attestation.subprocess, "run", lambda command, **kwargs:
                        subprocess.CompletedProcess(command, 0, json.dumps(fake), ""))
    assert gate.load_and_evaluate(
        "openrouter", OPENROUTER_MODEL, ACCOUNT, str(proof_path), NOW,
        str(bundle_path))["reason"] == "quota_proof_attestation_invalid"


def test_remote_keyless_attestation_verification_uses_scoped_token(
        tmp_path, monkeypatch):
    envelope = proof()
    envelope["signatures"] = []
    proof_path = tmp_path / "proof.json"
    raw = json.dumps(envelope, sort_keys=True).encode("utf-8")
    proof_path.write_bytes(raw)
    subject_sha = hashlib.sha256(raw).hexdigest()
    monkeypatch.delenv("PROVIDER_QUOTA_PROOF_PUBLIC_KEY", raising=False)
    monkeypatch.setenv("GH_TOKEN", "synthetic-workflow-token")
    monkeypatch.setattr(attestation.shutil, "which", lambda name: "/usr/bin/gh")
    calls = {}
    result_rows = [{"verificationResult": {
        "statement": {
            "subject": [{"digest": {"sha256": subject_sha}}],
            "predicateType": attestation.KEYLESS_PREDICATE_TYPE,
        },
        "signature": {"certificate": {"subjectAlternativeName": "verified"}},
        "verifiedTimestamps": [{"timestamp": "verified"}],
    }}]

    def fake_run(command, **kwargs):
        calls["command"] = command
        return subprocess.CompletedProcess(command, 0, json.dumps(result_rows), "")

    monkeypatch.setattr(attestation.subprocess, "run", fake_run)
    metadata, error = attestation.verify_envelope(
        envelope, proof_path=str(proof_path))
    assert error is None
    assert metadata["signing_scheme"] == "github-oidc-sigstore"
    assert metadata["sigstore_subject_sha256"] == subject_sha
    command = calls["command"]
    assert "--bundle" not in command
    assert command[command.index("--repo") + 1] == attestation.KEYLESS_REPO
    assert command[command.index("--signer-workflow") + 1] == (
        attestation.KEYLESS_SIGNER_WORKFLOW)
    assert command[command.index("--source-ref") + 1] == attestation.KEYLESS_SOURCE_REF
    assert "--deny-self-hosted-runners" in command
