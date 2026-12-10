import json
import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
import shutil
import subprocess

from scripts import quota_counter_reconciliation as reconciliation
from scripts.ops import provider_quota_attestation as attestation
from tests.provider_quota_attestation_test_support import (
    OPENROUTER_MODEL, make_record, sign_records,
)
from scripts.ops.provider_quota_attestation import mapping_sha256
from scripts.provider_quota_scope import credential_scope_ref

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 10, 11, 0, tzinfo=timezone.utc)
ACCOUNT = "test-account-alias"
KEY_SCOPE = credential_scope_ref("synthetic-openrouter-key")


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _fixture_root(tmp_path):
    for rel in (
        "ops/quota/registry.json",
        "ops/quota/endpoints-db.csv",
        "ops/telemetry/integration-observability-index.json",
    ):
        target = tmp_path / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, target)
    (tmp_path / "ops/3l0").mkdir(parents=True, exist_ok=True)
    (tmp_path / "ops/3l0/intake.jsonl").write_text("", encoding="utf-8")
    (tmp_path / "experiments/doe/routed-dispatch/records").mkdir(
        parents=True, exist_ok=True)
    (tmp_path / "experiments/doe/routed-dispatch/stamps").mkdir(
        parents=True, exist_ok=True)
    _write_json(tmp_path / "ops/tracking/nested-family.json",
                {"providers": [], "generated_at": NOW.isoformat()})
    return tmp_path


def _signed_counter(root, used=1, *, observed_at=None, valid_until=None,
                    local_scope="dedicated-key",
                    window_start="2026-12-10T00:00:00Z",
                    window_end="2026-12-11T00:00:00Z"):
    observed_at = observed_at or (NOW - timedelta(minutes=2)).isoformat()
    valid_until = valid_until or (NOW + timedelta(minutes=10)).isoformat()
    record = make_record(
        provider="openrouter", model=OPENROUTER_MODEL, account=ACCOUNT,
        observed_at=observed_at, valid_until=valid_until)
    record["counter_observation"] = {
        "key": "free_model_daily_requests",
        "used": used,
        "limit": 50,
        "remaining": 50 - used,
        "unit": "requests",
        "scope": "account-key-daily",
        "window_start": window_start,
        "window_end": window_end,
        "local_ledger": {
            "coverage": "complete",
            "account_use_scope": local_scope,
            "sources": reconciliation.LOCAL_SOURCES,
        },
    }
    envelope = sign_records(
        [record], mapping_digests=mapping_sha256(root))
    _write_json(root / reconciliation.PROOF_PATH, envelope)


def _write_dispatch(root, *, account=ACCOUNT, at="2026-12-10T10:00:00Z",
                    binding=True, credential_ref=None, cost_class="free-tier",
                    dispatch_id="dispatch-1"):
    row = {
        "provider": "openrouter",
        "model": OPENROUTER_MODEL,
        "dispatch_id": dispatch_id,
        "ts": at,
        "quota": {"cost_class": cost_class},
    }
    if binding and cost_class == "free-tier":
        row["counter_binding"] = ({
            "key": "free_model_daily_requests",
            "credential_scope_ref": credential_ref,
            "model_scope": "all-free-models",
        } if credential_ref else {
            "key": "free_model_daily_requests",
            "account_ref": account,
            "model_scope": "all-free-models",
        })
    with (root / "ops/3l0/intake.jsonl").open(
            "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row) + "\n")


def _signed_key_counter(root, *, used=1, account_ref=None,
                        credential_ref=KEY_SCOPE, local_coverage="complete"):
    observed_at = (NOW - timedelta(minutes=2)).isoformat()
    record = {
        "record_type": "provider-key-counter/v1",
        "provider": "openrouter",
        "service_id": "openrouter.key",
        "account_identity_status": "unverified",
        "account_or_project_ref": account_ref,
        "credential_scope_algorithm": "hmac-sha256-v1",
        "credential_scope_ref": credential_ref,
        "observed_at": observed_at,
        "valid_until": (NOW + timedelta(minutes=10)).isoformat(),
        "source": {
            "type": "provider-origin", "provider": "openrouter",
            "ref": "https://openrouter.ai/api/v1/key",
            "origin_host": "openrouter.ai", "method": "GET",
            "read_only": True, "status_code": 200,
            "response_sha256": "a" * 64,
        },
        "counter_observation": {
            "key": "free_model_daily_requests", "used": used,
            "limit": 50, "remaining": 50 - used, "unit": "requests",
            "scope": "credential-key-daily",
            "window_start": "2026-12-10T00:00:00Z",
            "window_end": "2026-12-11T00:00:00Z",
            "local_ledger": {
                "coverage": local_coverage,
                "account_use_scope": "credential-scope",
                "credential_scope_ref": credential_ref,
                "sources": reconciliation.LOCAL_SOURCES,
            },
        },
    }
    envelope = sign_records([record], mapping_digests=mapping_sha256(root))
    _write_json(root / reconciliation.PROOF_PATH, envelope)
    return record


def test_current_repository_has_missing_counter_and_no_comparison():
    view = reconciliation.build(ROOT, NOW)
    comparison = view["comparison"]
    assert comparison["status"] == "missing"
    assert comparison["provider_observation"]["status"] == "missing"
    assert comparison["local_receipts"]["status"] == "available"
    assert comparison["difference"] is None
    assert view["public_projection"]["status"] == "missing"
    assert view["public_projection"]["used"] is None
    assert view["public_projection"]["limit"] is None
    assert view["public_projection"]["remaining"] is None
    assert view["historical_provider_observation"]["status"] == "stale"
    assert view["historical_provider_observation"]["used"] == 3
    assert view["historical_provider_observation"]["limit"] == 50
    assert view["historical_provider_observation"]["remaining"] == 47
    assert view["historical_provider_observation"]["usable_for_current_decision"] is False
    assert view["historical_dual_ledger"]["status"] == "established"
    assert view["historical_dual_ledger"]["local_usage_ledger"]["status"] == "available"
    assert view["historical_dual_ledger"]["reconciliation_contract"]["path"] == "docs/ops/QUOTA-USAGE-RECORDS.md"


def test_fresh_signed_complete_same_scope_counter_matches_local_receipts(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root)
    _signed_counter(root, used=1)

    view = reconciliation.build(root, NOW)
    comparison = view["comparison"]
    assert comparison["status"] == "match"
    assert comparison["provider_observation"]["status"] == "available"
    assert comparison["local_receipts"]["status"] == "available"
    assert comparison["difference"] is None
    assert "account reference and aliases" in view["policy"]["redacted_fields"]
    assert "used" not in comparison["provider_observation"]
    assert "account_ref" not in json.dumps(view)


def test_keyless_sigstore_counter_sidecar_matches_local_receipts(tmp_path, monkeypatch):
    root = _fixture_root(tmp_path)
    _write_dispatch(root)
    _signed_counter(root, used=1)
    proof_path = root / reconciliation.PROOF_PATH
    envelope = json.loads(proof_path.read_text(encoding="utf-8"))
    envelope["signatures"] = []
    proof_path.write_text(json.dumps(envelope), encoding="utf-8")
    bundle_path = root / reconciliation.PROOF_BUNDLE_PATH
    bundle_path.write_text("{}\n", encoding="utf-8")
    subject_sha = hashlib.sha256(proof_path.read_bytes()).hexdigest()
    monkeypatch.delenv("PROVIDER_QUOTA_PROOF_PUBLIC_KEY", raising=False)
    monkeypatch.setattr(attestation.shutil, "which", lambda name: "/usr/bin/gh")
    result = [{"verificationResult": {
        "statement": {
            "subject": [{"digest": {"sha256": subject_sha}}],
            "predicateType": attestation.KEYLESS_PREDICATE_TYPE,
        },
        "signature": {"certificate": {"subjectAlternativeName": "verified"}},
        "verifiedTimestamps": [{"timestamp": "verified"}],
    }}]
    monkeypatch.setattr(attestation.subprocess, "run", lambda command, **kwargs:
                        subprocess.CompletedProcess(command, 0, json.dumps(result), ""))

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "match"
    assert view["comparison"]["provider_observation"]["status"] == "available"
    assert "account_ref" not in json.dumps(view)


def test_fresh_signed_complete_same_scope_counter_reports_mismatch(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root)
    _signed_counter(root, used=2)

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "mismatch"
    assert view["comparison"]["difference"] is None
    assert "difference" in view["policy"]["redacted_fields"]


def test_unbound_local_receipt_is_not_misreported_as_mismatch(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root, binding=False)
    _signed_counter(root, used=0)

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "not_comparable"
    assert view["comparison"]["local_receipts"]["status"] == "not_comparable"


def test_old_signed_provider_counter_is_stale(tmp_path):
    root = _fixture_root(tmp_path)
    _signed_counter(
        root, used=0,
        observed_at="2026-12-10T09:00:00Z",
        valid_until="2026-12-10T09:55:00Z")

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "stale"
    assert view["comparison"]["provider_observation"]["status"] == "stale"


def test_signed_counter_window_must_start_and_end_at_utc_midnight(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root)
    _signed_counter(
        root, used=1,
        window_start="2026-12-10T01:00:00Z",
        window_end="2026-12-11T01:00:00Z")

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "not_comparable"
    assert view["comparison"]["provider_observation"]["status"] == "not_comparable"
    assert "UTC-midnight daily" in view["comparison"]["reason"]


def test_key_scoped_daily_counter_matches_only_the_same_opaque_fingerprint(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root, credential_ref=KEY_SCOPE)
    _signed_key_counter(root, used=1)

    view = reconciliation.build(root, NOW)
    comparison = view["comparison"]
    assert comparison["status"] == "match"
    assert comparison["provider_observation"]["status"] == "available"
    assert comparison["local_receipts"]["status"] == "available"
    handoff = view["public_projection"]
    assert handoff["schema"] == reconciliation.PUBLIC_COUNTER_SCHEMA
    assert handoff["status"] == "fresh"
    assert (handoff["used"], handoff["limit"], handoff["remaining"]) == (
        1, 50, 49)
    assert handoff["scope"] == "credential-selected-key"
    assert handoff["account_identity_status"] == "unverified"
    assert handoff["source"] == {
        "endpoint": "https://openrouter.ai/api/v1/key",
        "method": "GET", "read_only": True,
    }
    assert "credential_scope_ref" not in json.dumps(view)
    assert "account_ref" not in json.dumps(view)
    assert KEY_SCOPE not in json.dumps(view)
    assert comparison["difference"] is None


def test_known_non_free_openrouter_receipt_is_excluded_from_free_model_counter(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root, credential_ref=KEY_SCOPE)
    _write_dispatch(root, cost_class="metered", dispatch_id="dispatch-paid")
    _signed_key_counter(root, used=1)

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "match"
    assert view["comparison"]["local_receipts"]["status"] == "available"


def test_unknown_openrouter_cost_class_fails_closed_for_free_model_counter(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root, credential_ref=KEY_SCOPE, cost_class="unclassified")
    _signed_key_counter(root, used=1)

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "not_comparable"
    assert view["comparison"]["local_receipts"]["status"] == "not_comparable"


def test_key_scoped_counter_rejects_account_identity_conflation(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root, credential_ref=KEY_SCOPE)
    _signed_key_counter(root, used=1, account_ref=ACCOUNT)

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "not_comparable"
    assert "conflated with account identity" in view["comparison"]["reason"]
    assert view["public_projection"]["status"] == "not_comparable"
    assert view["public_projection"]["used"] is None


def test_key_scoped_counter_rejects_unrecognized_fingerprint_algorithm(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root, credential_ref=KEY_SCOPE)
    record = _signed_key_counter(root, used=1)
    record["credential_scope_algorithm"] = "sha256"
    envelope = sign_records([record], mapping_digests=mapping_sha256(root))
    _write_json(root / reconciliation.PROOF_PATH, envelope)

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "not_comparable"
    assert "credential scope is missing" in view["comparison"]["reason"]


def test_signed_complete_claim_does_not_hide_unbound_duplicate_receipt(tmp_path):
    root = _fixture_root(tmp_path)
    _write_dispatch(root, credential_ref=KEY_SCOPE)
    duplicate = {
        "provider": "openrouter", "model": OPENROUTER_MODEL,
        "dispatch_id": "dispatch-1", "ts": "2026-12-10T10:00:00Z",
    }
    _write_json(root / "experiments/doe/routed-dispatch/records/dispatch-1.json",
                duplicate)
    _signed_key_counter(root, used=1)

    view = reconciliation.build(root, NOW)
    assert view["comparison"]["status"] == "not_comparable"
    assert view["comparison"]["local_receipts"]["status"] == "not_comparable"
    assert "conflicting identity" in view["comparison"]["local_receipts"]["reason"]


def test_stale_signed_key_handoff_keeps_values_and_explicit_timestamps(tmp_path):
    root = _fixture_root(tmp_path)
    record = _signed_key_counter(root, used=4)
    record["observed_at"] = "2026-12-10T09:00:00Z"
    record["valid_until"] = "2026-12-10T09:55:00Z"
    envelope = sign_records([record], mapping_digests=mapping_sha256(root))
    _write_json(root / reconciliation.PROOF_PATH, envelope)

    view = reconciliation.build(root, NOW)
    handoff = view["public_projection"]
    assert handoff["status"] == "stale"
    assert (handoff["used"], handoff["limit"], handoff["remaining"]) == (
        4, 50, 46)
    assert handoff["observed_at"] == "2026-12-10T09:00:00Z"
    assert handoff["valid_until"] == "2026-12-10T09:55:00Z"
    assert view["comparison"]["status"] == "stale"
    assert KEY_SCOPE not in json.dumps(view)


def test_malformed_signed_counter_never_becomes_a_public_handoff(tmp_path):
    root = _fixture_root(tmp_path)
    record = _signed_key_counter(root, used=1)
    record["counter_observation"]["remaining"] = 40
    _write_json(root / reconciliation.PROOF_PATH, sign_records(
        [record], mapping_digests=mapping_sha256(root)))

    view = reconciliation.build(root, NOW)
    assert view["public_projection"]["status"] == "not_comparable"
    assert view["public_projection"]["used"] is None
    assert view["comparison"]["provider_observation"]["status"] == (
        "not_comparable")


def test_unsigned_quota_status_counter_is_not_a_public_handoff(tmp_path):
    root = _fixture_root(tmp_path)
    _write_json(root / "docs/ops/generated/quota-status.json", {
        "generated_at": NOW.isoformat(),
        "readings": [{
            "resource_id": "openrouter.key", "status": "confirmed",
            "used": 12, "limit": 50, "remaining": 38,
            "public_counter": {"scope": "credential-selected-key"},
        }],
    })

    view = reconciliation.build(root, NOW)
    assert view["public_projection"]["status"] == "missing"
    assert view["public_projection"]["used"] is None
    assert "12" not in json.dumps(view["public_projection"])
