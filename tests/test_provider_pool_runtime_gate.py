from __future__ import annotations

import json
import socket
import urllib.request
from datetime import datetime, timedelta, timezone

import pytest

from llm_api_hub.server import research_providers
from scripts.ops import provider_pool_runtime_gate as gate


def _candidate(provider: str = "groq", model: str = "openai/gpt-oss-120b") -> dict:
    population, _ = gate.load_population()
    return next(
        row for row in population["model_candidates"]
        if row.get("source_provider_id", "").casefold() == provider.casefold()
        and row.get("model_id") == model
    )


def _stamp(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _valid_receipt(now: datetime) -> dict:
    return {
        "schema": gate.GATE_SCHEMA,
        "generated_at": _stamp(now - timedelta(minutes=1)),
        "expires_at": _stamp(now + timedelta(hours=1)),
        "gate_status": dict(gate.REQUIRED_GATES),
        "evidence_refs": {name: f"fixture:{name}" for name in gate.REQUIRED_GATES},
    }


def _valid_entry(candidate: dict, now: datetime) -> dict:
    provider, model = candidate["source_provider_id"].casefold(), candidate["model_id"]
    return {
        "provider": provider,
        "model": model,
        "pool_candidate_id": candidate["candidate_id"],
        "pool_provider_id": candidate["provider_id"],
        "pool_source_provider_id": candidate["source_provider_id"],
        "quota_evidence": {
            "provider": provider,
            "model": model,
            "horizon": "H0",
            "evidence_status": "confirmed",
            "limit": 100,
            "used": 0,
            "observed_at": _stamp(now),
            "reset_at": _stamp(now + timedelta(hours=1)),
        },
        "cost_evidence": {
            "provider": provider,
            "model": model,
            "evidence_status": "confirmed",
            "price_classification": "free_zero_price",
            "currency": "USD",
            "max_cost_usd": 0,
            "observed_at": _stamp(now),
            "source_url": "https://example.test/verified-zero-price",
        },
    }


def test_canonical_pool_census_and_reference_only_rows_are_preserved(monkeypatch):
    monkeypatch.delenv("LLM_API_HUB_PROVIDER_POLICY", raising=False)
    monkeypatch.delenv("LLM_API_HUB_PROVIDER_RUNTIME_GATES", raising=False)
    monkeypatch.setenv("GROQ_API_KEY", "never-echo-this-credential")

    def no_network(*_args, **_kwargs):
        pytest.fail("runtime projection attempted network access")

    monkeypatch.setattr(urllib.request, "urlopen", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    report = gate.build_report()

    summary = report["summary"]
    assert summary["quota_service_records"] == 172
    assert summary["unique_service_ids"] == 172
    assert summary["distinct_service_provider_keys"] == 118
    assert summary["model_lane_service_records"] == 98
    assert summary["source_scoped_provider_candidates"] == 334
    assert summary["model_candidates"] == 13_829
    assert summary["reference_only_model_candidates"] == 4_241
    assert summary["reference_only_designated_model_candidates"] == 4_241
    assert summary["g4f_universe_candidates"] == 9_588
    assert summary["route_registered_model_candidates"] == 1_223
    assert summary["model_lane_services"] == summary["model_lane_service_records"]
    assert summary["historical_provider_evidence_records"] > 0
    assert summary["network_requests"] == 0
    assert summary["credential_values_read"] == 0
    assert summary["inference_calls"] == 0
    assert any(row["reference_only"] for row in report["model_candidates"])
    assert report["policy"]["reference_only_candidates_retained"] is True
    assert report["policy"]["reference_only_designations_are_provenance_not_admission"] is True
    assert all(
        row["reference_only_designations"]
        and all(item["source"] in row["sources"] and item["admission_effect"].startswith("none;")
                for item in row["reference_only_designations"])
        for row in report["model_candidates"] if row["reference_only"]
    )
    assert all(row["credential_state"] == "not_read" for row in report["model_candidates"])
    assert all(row["inference_attempted"] is False for row in report["model_candidates"])
    openrouter = next(row for row in report["service_records"] if row["service_id"] == "openrouter.free_models")
    assert openrouter["runtime_route_registered"] is True
    assert openrouter["pool_candidate_count"] == 452
    assert openrouter["exact_policy_candidate_count"] == 0
    assert openrouter["current_model_admission_status"] == "no_exact_policy"
    openrouter_key = next(row for row in report["service_records"] if row["service_id"] == "openrouter.key")
    assert openrouter_key["pool_candidate_count"] == 0
    assert openrouter_key["current_model_admission_status"] == "not_applicable"
    historical = report["historical_inference_evidence"]
    assert historical["current_quota_asserted"] is False
    assert historical["current_model_admission_inferred"] is False
    assert historical["scope"].startswith("historical provider/service outcomes")
    assert any(row["service_id"] == "cohere.trial_calls" for row in historical["records"])
    assert all(row["historical_evidence_scope"].startswith("provider/service-level") for row in report["service_records"])
    assert "never-echo-this-credential" not in json.dumps(report, sort_keys=True)


def test_source_scoped_candidate_lookup_is_exact_and_cached():
    candidate = _candidate()
    assert gate.find_candidate(candidate["candidate_id"], "GROQ", candidate["model_id"]) == candidate
    assert gate.find_candidate(candidate["candidate_id"], "groq-shadow", candidate["model_id"]) is None
    assert gate.find_candidate(candidate["candidate_id"], "groq", candidate["model_id"] + "-other") is None
    assert gate.find_candidate("not-a-candidate", "groq", candidate["model_id"]) is None


def test_full_entry_semantics_allow_only_that_candidate_with_test_only_verifier(monkeypatch):
    now = datetime.now(timezone.utc)
    candidate = _candidate()
    entry = _valid_entry(candidate, now)
    receipt = _valid_receipt(now)

    # Isolate the future trusted-verifier contract; production defaults to deny.
    monkeypatch.setattr(gate, "_receipt_provenance_verified", lambda _receipt: True)
    assert gate.get_runtime_blockers(entry, "groq", candidate["model_id"], now,
                                     gate_receipt=receipt) == []
    assert gate.find_candidate(entry["pool_candidate_id"], "groq", candidate["model_id"])


def test_readiness_report_denies_duplicate_exact_policy_identities(monkeypatch):
    now = datetime.now(timezone.utc)
    candidate = _candidate()
    entry = _valid_entry(candidate, now)
    entry.update({
        "free_account_verified": True,
        "terms_accepted": True,
        "data_class": "public",
        "expires_at": _stamp(now + timedelta(hours=1)),
    })
    receipt = _valid_receipt(now)
    monkeypatch.setattr(gate, "_receipt_provenance_verified", lambda _receipt: True)

    report = gate.build_report(policy_entries=[entry, dict(entry)], gate_receipt=receipt, now=now)
    row = next(row for row in report["model_candidates"] if row["candidate_id"] == candidate["candidate_id"])

    assert row["exact_policy_present"] is True
    assert row["runtime_gate_clear"] is False
    assert "duplicate_policy_identity" in row["blockers"]
    assert report["summary"]["runtime_gate_clear_model_candidates"] == 0


def test_complete_json_statuses_do_not_authenticate_release_receipt():
    now = datetime.now(timezone.utc)
    receipt = _valid_receipt(now)

    assert gate._receipt_provenance_verified(receipt) is False
    assert gate._gate_reason(receipt, now) == "runtime_release_gates_untrusted"


def test_missing_or_stale_exact_model_h0_evidence_blocks_admission():
    now = datetime.now(timezone.utc)
    candidate = _candidate()
    entry = _valid_entry(candidate, now)
    receipt = _valid_receipt(now)

    entry.pop("quota_evidence")
    assert "h0_evidence_missing" in gate.get_runtime_blockers(
        entry, "groq", candidate["model_id"], now, gate_receipt=receipt
    )

    entry = _valid_entry(candidate, now)
    entry["quota_evidence"]["observed_at"] = _stamp(now - timedelta(seconds=301))
    assert "h0_evidence_stale" in gate.get_runtime_blockers(
        entry, "groq", candidate["model_id"], now, gate_receipt=receipt
    )


def test_missing_stale_or_nonzero_cost_evidence_blocks_admission():
    now = datetime.now(timezone.utc)
    candidate = _candidate()
    entry = _valid_entry(candidate, now)
    receipt = _valid_receipt(now)

    entry.pop("cost_evidence")
    assert "zero_cost_evidence_missing" in gate.get_runtime_blockers(
        entry, "groq", candidate["model_id"], now, gate_receipt=receipt
    )

    entry = _valid_entry(candidate, now)
    entry["cost_evidence"]["max_cost_usd"] = 0.01
    assert "zero_cost_unconfirmed" in gate.get_runtime_blockers(
        entry, "groq", candidate["model_id"], now, gate_receipt=receipt
    )

    entry = _valid_entry(candidate, now)
    entry["cost_evidence"]["observed_at"] = _stamp(now - timedelta(days=1, seconds=1))
    assert "zero_cost_evidence_stale" in gate.get_runtime_blockers(
        entry, "groq", candidate["model_id"], now, gate_receipt=receipt
    )


def test_missing_or_incomplete_release_gate_receipt_blocks_admission():
    now = datetime.now(timezone.utc)
    candidate = _candidate()
    entry = _valid_entry(candidate, now)

    assert "runtime_release_gates_missing" in gate.get_runtime_blockers(
        entry, "groq", candidate["model_id"], now, gate_receipt=None
    )

    receipt = _valid_receipt(now)
    receipt["gate_status"]["T15"] = "pending"
    assert "runtime_release_gates_incomplete" in gate.get_runtime_blockers(
        entry, "groq", candidate["model_id"], now, gate_receipt=receipt
    )


def test_reference_only_is_retained_and_not_an_automatic_exclusion():
    population, _ = gate.load_population()
    candidate = next(
        row for row in population["model_candidates"]
        if "REFERENCE_ONLY" in row.get("evidence_classes", [])
        and row.get("source_provider_id", "").casefold() in research_providers.ENDPOINTS
    )
    now = datetime.now(timezone.utc)
    provider = candidate["source_provider_id"].casefold()
    blockers = gate.get_runtime_blockers(
        _valid_entry(candidate, now), provider, candidate["model_id"], now,
        gate_receipt=_valid_receipt(now),
    )
    assert "pool_candidate_missing_or_mismatched" not in blockers
    assert "runtime_release_gates_untrusted" in blockers
    assert "REFERENCE_ONLY" in candidate["evidence_classes"]
    designation = candidate["reference_only_designations"][0]
    assert designation["designation"] == "g4f_catalog_reference_only"
    assert designation["source"] == "g4f-working-catalog"
    assert designation["catalog_runtime_eligible"] is False
    assert designation["admission_effect"] == "none; exact runtime gates apply independently"


# --- FLY-017 F1: one-snapshot binding regression tests ---

import hashlib


def _registry_relative() -> str:
    return gate.provider_catalog_population.DEFAULTS["quota_registry"]


def _write_source_root(tmp_path, registry_doc, marker: str):
    root = tmp_path / "source-root"
    docs = {
        "desk_feed": {"marker": marker, "dispatch": {"provider_catalog": {}}},
        "quota_registry": registry_doc,
        "g4f_catalog": {"marker": marker},
        "g4f_universe": {"marker": marker},
    }
    for name, relative in gate.provider_catalog_population.DEFAULTS.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(docs[name]), encoding="utf-8")
    return root


def _stub_gate(monkeypatch):
    captured = {}

    def fake_compile(desk_feed, quota_registry, g4f_catalog, g4f_universe):
        captured["quota_registry"] = quota_registry
        return {"model_candidates": [], "pool_counts": {}}

    monkeypatch.setattr(gate.provider_catalog_population, "compile_population", fake_compile)
    monkeypatch.setattr(
        "scripts.provider_quota_coverage.build_coverage",
        lambda root: {"service_resources": []},
    )
    monkeypatch.delenv("LLM_API_HUB_PROVIDER_POLICY", raising=False)
    monkeypatch.delenv("LLM_API_HUB_PROVIDER_RUNTIME_GATES", raising=False)
    gate._population_bundle.cache_clear()
    gate._candidate_index.cache_clear()
    return captured


def _registry_digest(root) -> str:
    return hashlib.sha256((root / _registry_relative()).read_bytes()).hexdigest()


def test_snapshot_id_and_hashes_are_stable_for_unchanged_sources(tmp_path, monkeypatch):
    _stub_gate(monkeypatch)
    root = _write_source_root(tmp_path, {"services": []}, marker="f1-stable")
    first = gate.load_snapshot(root)
    second = gate.load_snapshot(root)
    assert first == second
    assert first.snapshot_id == second.snapshot_id
    _, hashes_first = gate.load_population(root)
    _, hashes_second = gate.load_population(root)
    assert hashes_first == hashes_second
    assert hashes_first[_registry_relative()]["sha256"] == _registry_digest(root)


def test_registry_edit_changes_snapshot_id_and_reported_hash(tmp_path, monkeypatch):
    _stub_gate(monkeypatch)
    root = _write_source_root(tmp_path, {"services": []}, marker="f1-edit")
    before = gate.load_snapshot(root)
    (root / _registry_relative()).write_text(
        json.dumps({"services": [{"id": "svc.new"}]}), encoding="utf-8")
    after = gate.load_snapshot(root)
    assert after.snapshot_id != before.snapshot_id
    _, hashes = gate.load_population(root)
    assert hashes[_registry_relative()]["sha256"] == _registry_digest(root)
    assert hashes[_registry_relative()]["sha256"] != (
        before.source_hashes()[_registry_relative()]["sha256"])


def test_cached_population_does_not_survive_a_source_change(tmp_path, monkeypatch):
    captured = _stub_gate(monkeypatch)
    root = _write_source_root(
        tmp_path, {"services": [], "marker": "v1"}, marker="f1-cache")
    gate.load_population(root)
    assert captured["quota_registry"]["marker"] == "v1"
    (root / _registry_relative()).write_text(
        json.dumps({"services": [], "marker": "v2"}), encoding="utf-8")
    gate.load_population(root)
    assert captured["quota_registry"]["marker"] == "v2"


def test_build_report_binds_population_services_and_digest_to_one_snapshot(tmp_path, monkeypatch):
    captured = _stub_gate(monkeypatch)
    services_v1 = [
        {"id": "svc.one", "provider": "Example", "lane": "model", "metric": "requests"},
    ]
    root = _write_source_root(tmp_path, {"services": services_v1}, marker="f1-bind")
    report = gate.build_report(root, route_keys=set(), policy_entries=[])
    assert report["source_hashes"][_registry_relative()]["sha256"] == _registry_digest(root)
    assert report["summary"]["quota_service_records"] == 1
    assert captured["quota_registry"] == {"services": services_v1}

    services_v2 = services_v1 + [
        {"id": "svc.two", "provider": "Example", "lane": "model", "metric": "requests"},
    ]
    (root / _registry_relative()).write_text(
        json.dumps({"services": services_v2}), encoding="utf-8")
    report = gate.build_report(root, route_keys=set(), policy_entries=[])
    assert report["source_hashes"][_registry_relative()]["sha256"] == _registry_digest(root)
    assert report["summary"]["quota_service_records"] == 2
    assert captured["quota_registry"] == {"services": services_v2}
