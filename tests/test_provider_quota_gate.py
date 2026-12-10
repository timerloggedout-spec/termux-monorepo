from datetime import datetime, timedelta, timezone
import json

from scripts.ops import provider_quota_gate as gate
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
