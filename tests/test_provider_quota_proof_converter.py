"""Synthetic-only tests for the private OpenRouter v1-to-v2 converter."""
import base64
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import shutil

import pytest

from scripts import provider_quota_proof_converter as converter
from scripts import quota_counter_reconciliation as reconciliation
from scripts.provider_quota_scope import credential_scope_ref
from scripts.ops import provider_quota_attestation as attestation

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2030, 4, 5, 12, 0, tzinfo=timezone.utc)
API_KEY = "synthetic-openrouter-key"
FINGERPRINT = credential_scope_ref(API_KEY)


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def _root(tmp_path):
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
    _write_json(tmp_path / "ops/tracking/nested-family.json", {"providers": []})
    return tmp_path


def _observation(**changes):
    observed = NOW - timedelta(seconds=2)
    result = {
        "schema": "provider-quota-service-observation/v1",
        "service_id": "openrouter.key",
        "provider_family": "openrouter",
        "source": "https://openrouter.ai/api/v1/key",
        "observed_at": observed.isoformat().replace("+00:00", "Z"),
        "scope": "key:private-alias-must-not-enter-proof",
        "scope_status": "credential_selected_key_account_identity_unverified",
        "status": "observed",
        "reason": "sanitized_key_observation",
        "signals": {
            "free_model_daily_used": 2,
            "free_model_daily_limit": 50,
            "free_model_daily_remaining": 48,
            "openrouter_is_free_tier": False,
            "openrouter_key_limit_remaining_usd": 1.25,
        },
        "valid_until": (NOW + timedelta(seconds=30)).isoformat().replace(
            "+00:00", "Z"),
        "runtime_admission": "unchanged",
        "request_quota": "observed",
        "entitlement": "unknown",
        "credential_scope": {
            "algorithm": "hmac-sha256-v1",
            "ref": FINGERPRINT,
        },
        "source_provenance": {
            "type": "provider-origin",
            "provider": "openrouter",
            "ref": "https://openrouter.ai/api/v1/key",
            "origin_host": "openrouter.ai",
            "method": "GET",
            "read_only": True,
            "status_code": 200,
            "response_sha256": "a" * 64,
        },
    }
    result.update(changes)
    return result


def _statement(envelope):
    payload = base64.b64decode(envelope["payload"], validate=True)
    return json.loads(payload)


def test_converter_builds_private_v2_key_counter_without_account_or_model_entitlement(
        tmp_path):
    root = _root(tmp_path)
    envelope = converter.convert_observation(
        _observation(), api_key=API_KEY, root=root, now=NOW)
    statement = _statement(envelope)
    assert envelope["signatures"] == []
    assert statement["_type"] == attestation.STATEMENT_TYPE
    assert statement["predicateType"] == attestation.PREDICATE_TYPE
    assert statement["predicate"]["schema"] == "provider-quota-proof/v2"
    assert statement["predicate"]["mapping_sha256"] == attestation.mapping_sha256(root)
    record = statement["predicate"]["records"][0]
    assert record["record_type"] == "provider-key-counter/v1"
    assert record["provider"] == "openrouter"
    assert record["service_id"] == "openrouter.key"
    assert record["account_identity_status"] == "unverified"
    assert record["account_or_project_ref"] is None
    assert record["credential_scope_ref"] == FINGERPRINT
    assert record["counter_observation"] == {
        "key": "free_model_daily_requests",
        "used": 2,
        "limit": 50,
        "remaining": 48,
        "unit": "requests",
        "scope": "credential-key-daily",
        "window_start": "2030-04-05T00:00:00Z",
        "window_end": "2030-04-06T00:00:00Z",
        "local_ledger": {
            "coverage": "complete",
            "account_use_scope": "credential-scope",
            "credential_scope_ref": FINGERPRINT,
            "sources": reconciliation.LOCAL_SOURCES,
        },
    }
    assert "model" not in record
    assert "zero_cost_entitlement" not in record
    assert "is_free_tier" not in json.dumps(statement)
    assert "key:private-alias-must-not-enter-proof" not in json.dumps(statement)


def test_converter_rejects_fingerprint_mismatch_and_missing_provenance(tmp_path):
    root = _root(tmp_path)
    observation = _observation()
    observation["credential_scope"]["ref"] = "hmac-sha256-v1:" + "b" * 64
    with pytest.raises(converter.ConversionError, match="fingerprint mismatch"):
        converter.convert_observation(observation, api_key=API_KEY,
                                     root=root, now=NOW)

    observation = _observation()
    observation.pop("source_provenance")
    with pytest.raises(converter.ConversionError, match="source_unverified"):
        converter.convert_observation(observation, api_key=API_KEY,
                                     root=root, now=NOW)


def test_converter_rejects_inconsistent_counters_stale_data_and_bad_window(tmp_path):
    root = _root(tmp_path)
    observation = _observation()
    observation["signals"]["free_model_daily_remaining"] = 47
    with pytest.raises(converter.ConversionError, match="counter invalid"):
        converter.convert_observation(observation, api_key=API_KEY,
                                     root=root, now=NOW)

    with pytest.raises(converter.ConversionError, match="stale"):
        converter.convert_observation(
            _observation(), api_key=API_KEY, root=root,
            now=NOW + timedelta(seconds=61))

    observation = _observation()
    observation["valid_until"] = "2030-04-06T00:00:01Z"
    with pytest.raises(converter.ConversionError, match="validity window"):
        converter.convert_observation(observation, api_key=API_KEY,
                                     root=root, now=NOW)


def test_local_coverage_rejects_unbound_or_mixed_duplicate_receipt(tmp_path):
    root = _root(tmp_path)
    start = "2030-04-05T00:00:00Z"
    observed = "2030-04-05T12:00:00Z"
    row = {
        "provider": "openrouter", "model": "some-model",
        "dispatch_id": "dispatch-1", "ts": "2030-04-05T10:00:00Z",
    }
    intake = root / "ops/3l0/intake.jsonl"
    intake.write_text(json.dumps(row) + "\n", encoding="utf-8")
    coverage = reconciliation.local_ledger_coverage(
        root, FINGERPRINT, start, observed)
    assert coverage["coverage"] == "incomplete"

    row["counter_binding"] = {
        "key": "free_model_daily_requests",
        "credential_scope_ref": FINGERPRINT,
        "model_scope": "all-free-models",
    }
    intake.write_text(json.dumps(row) + "\n", encoding="utf-8")
    duplicate = dict(row)
    duplicate.pop("counter_binding")
    _write_json(root / "experiments/doe/routed-dispatch/records/dispatch-1.json",
                duplicate)
    coverage = reconciliation.local_ledger_coverage(
        root, FINGERPRINT, start, observed)
    assert coverage["coverage"] == "incomplete"


def test_private_writer_requires_private_directory_and_creates_mode_0600(tmp_path):
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    proof_path = private / "proof.json"
    converter.write_private_proof(proof_path, {"private": True})
    assert proof_path.stat().st_mode & 0o777 == 0o600
    assert json.loads(proof_path.read_text()) == {"private": True}
    with pytest.raises(FileExistsError):
        converter.write_private_proof(proof_path, {"private": True})
