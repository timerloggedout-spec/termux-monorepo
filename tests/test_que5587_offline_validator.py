"""Offline contract tests for the QUE #5587 validator; synthetic fixtures only."""
from __future__ import annotations

import ast
import json
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from scripts.ops import que5587_offline_validator as validator

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "tests/fixtures/que5587/universe-172.synthetic-spec.json"
SPEC = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
ARM_SPEC_PATH = ROOT / "tests/fixtures/que5587/stress-plan-89.synthetic-spec.json"
ARM_SPEC = json.loads(ARM_SPEC_PATH.read_text(encoding="utf-8"))
NOW = datetime(2026, 12, 3, 0, 0, tzinfo=timezone.utc)


def _universe():
    entries = [deepcopy(SPEC["reference_only_entry"])]
    for index in range(1, SPEC["expected_entries"]):
        suffix = f"{index:03d}"
        entries.append({
            "id": f"fixture-target-{suffix}",
            "provider": f"{SPEC['other_entry_prefix']}-{suffix}",
            "model": f"fixture-model-{suffix}",
            "account_id": f"fixture-account-{suffix}",
            "evidence_class": "SYNTHETIC_QUOTA_RECORD",
            "runtime_eligible": True,
        })
    return {
        "schema": validator.UNIVERSE_SCHEMA,
        "target_issue": validator.TARGET_ISSUE,
        "expected_entries": SPEC["expected_entries"],
        "source_revision": SPEC["source_revision"],
        "synthetic": True,
        "generated_at": validator.iso_utc(NOW),
        "entries": entries,
    }


def _bound(target, now=NOW, *, source="fixture://synthetic/source"):
    return {
        "provider": target["provider"],
        "model": target["model"],
        "account_id": target["account_id"],
        "source_ref": source,
        "observed_at": validator.iso_utc(now),
    }


def _quota_record(target, category, now=NOW):
    base = _bound(target, now)
    if category == "request_caps":
        return {**base, "status": "known", "remaining": 25, "unit": "requests"}
    if category == "token_caps":
        return {**base, "status": "known", "remaining": 2500, "unit": "tokens"}
    if category == "member_community_pools":
        return {**base, "status": "known", "remaining": 8, "unit": "credits",
                "pool_id": "fixture-pool", "scope": "member"}
    if category == "dollar_credit_refill_cycle":
        cycle = {
            **_bound(target, now), "status": "known", "allotment_usd": 1.0,
            "starts_at": validator.iso_utc(now - timedelta(hours=1)),
            "ends_at": validator.iso_utc(now + timedelta(hours=1)),
        }
        refill = {**_bound(target, now), "status": "not_applicable"}
        return {**base, "status": "known", "remaining": 1.0, "unit": "USD",
                "refill": refill, "cycle_allotment": cycle}
    raise AssertionError(category)


def _evidence_record(target, now=NOW):
    return {
        "id": target["id"],
        "entitlement": {
            **_bound(target, now), "status": "verified", "price_usd": 0,
            "currency": "USD",
        },
        "quota_categories": {
            name: _quota_record(target, name, now)
            for name in validator.REQUIRED_QUOTA_CATEGORIES
        },
    }


def _census(universe, now=NOW):
    rows = []
    for target in universe["entries"]:
        rows.append({
            **_bound(target, now),
            "id": target["id"], "status": "observed",
            "endpoint_verification": "catalog_only" if target.get("evidence_class") == "REFERENCE_ONLY" else "verified",
        })
    return {
        "schema": validator.CENSUS_SCHEMA,
        "target_issue": validator.TARGET_ISSUE,
        "source_revision": universe["source_revision"],
        "generated_at": validator.iso_utc(now),
        "entries": rows,
    }


def _evidence(targets, now=NOW):
    return {
        "schema": validator.ACCOUNT_EVIDENCE_SCHEMA,
        "target_issue": validator.TARGET_ISSUE,
        "source_revision": SPEC["source_revision"],
        "generated_at": validator.iso_utc(now),
        "entries": [_evidence_record(target, now) for target in targets],
    }


def _validate(universe=None, census=None, evidence=None, now=NOW):
    universe = universe or _universe()
    census = census or _census(universe, now)
    evidence = evidence or _evidence([], now)
    return validator.validate(universe, census, evidence, now=now)


def _synthetic_89_arm_plan(universe):
    targets = universe["entries"][1:1 + ARM_SPEC["expected_arms"]]
    arms = []
    for index, target in enumerate(targets, start=1):
        assert target["id"] == ARM_SPEC["target_id_pattern"].format(index=index)
        arms.append({
            "arm_id": ARM_SPEC["arm_id_pattern"].format(index=index),
            "target_id": target["id"],
        })
    return {
        "schema": ARM_SPEC["schema"],
        "synthetic": True,
        "test_only": True,
        "is_provider_roster": False,
        "is_live_run": False,
        "provider_calls_performed": False,
        "expected_arms": ARM_SPEC["expected_arms"],
        "arms": arms,
    }


def _stress_plan_receipts(plan, result):
    receipts_by_target_hash = {}
    for receipt in result["endpoint_receipts"]:
        receipts_by_target_hash.setdefault(receipt["target_id_hash"], []).append(receipt)
    matched = {}
    missing = []
    duplicates = []
    for arm in plan["arms"]:
        receipts = receipts_by_target_hash.get(validator._hash_text(arm["target_id"]), [])
        if len(receipts) == 1:
            matched[arm["arm_id"]] = receipts[0]
        elif not receipts:
            missing.append(arm["arm_id"])
        else:
            duplicates.append(arm["arm_id"])
    return matched, missing, duplicates


def test_all_172_universe_rows_remain_eligible_including_g4f_reference_only():
    universe = _universe()
    result = _validate(universe=universe)
    assert len(universe["entries"]) == 172
    assert result["universe"]["eligible_entries"] == 172
    assert len(result["endpoint_receipts"]) == 172
    reference = result["endpoint_receipts"][0]
    assert reference["provider"] == "g4f"
    assert reference["evidence_class"] == "REFERENCE_ONLY"
    assert reference["universe_eligible"] is True
    assert reference["dispatch_qualification"] == "HOLD"
    assert "endpoint_not_runtime_verified" in reference["reason_codes"]
    assert result["counts"] == {"dispatch_qualified": 0, "hold": 172}


def test_exact_current_synthetic_evidence_qualifies_only_the_bound_target_offline():
    universe = _universe()
    target = universe["entries"][1]
    result = _validate(universe=universe, census=_census(universe), evidence=_evidence([target]))
    receipt = result["endpoint_receipts"][1]
    assert receipt["dispatch_qualification"] == "QUALIFIED"
    assert receipt["entitlement_status"] == "verified_zero_cost"
    assert all(value in ("qualified", "not_applicable") for value in receipt["quota_categories"].values())
    assert result["counts"] == {"dispatch_qualified": 1, "hold": 171}
    assert result["dispatch_admissible"] is False
    assert result["live_inference_attempted"] is False
    assert result["provider_calls_attempted"] is False


def test_synthetic_89_arm_plan_preserves_every_arm_and_one_receipt_per_arm():
    universe = _universe()
    targets = universe["entries"][1:1 + ARM_SPEC["expected_arms"]]
    plan = _synthetic_89_arm_plan(universe)
    result = validator.validate(
        universe, _census(universe), _evidence(targets), now=NOW
    )
    arm_receipts, missing, duplicates = _stress_plan_receipts(plan, result)

    assert ARM_SPEC["test_only"] is True
    assert ARM_SPEC["synthetic"] is True
    assert ARM_SPEC["is_provider_roster"] is False
    assert ARM_SPEC["is_live_run"] is False
    assert plan["is_provider_roster"] is False and plan["is_live_run"] is False
    assert len(plan["arms"]) == 89
    assert all(set(arm) == {"arm_id", "target_id"} for arm in plan["arms"])
    assert len(result["endpoint_receipts"]) == 172
    assert len(arm_receipts) == 89 and missing == [] and duplicates == []
    assert set(arm_receipts) == {arm["arm_id"] for arm in plan["arms"]}
    assert all(row["dispatch_qualification"] == "QUALIFIED" for row in arm_receipts.values())
    assert result["counts"] == {"dispatch_qualified": 89, "hold": 83}
    assert result["universe"]["eligible_entries"] == 172
    assert result["dispatch_admissible"] is False
    assert result["provider_calls_attempted"] is False
    assert all(row["offline_only"] and row["live_execution_observed"] is False
               for row in result["endpoint_receipts"])


@pytest.mark.parametrize("fault,expected_reason,quota_status", [
    ("missing_account_record", "account_evidence_missing_or_duplicate", None),
    ("stale_entitlement", "entitlement_evidence_stale", None),
    ("unbound_account", "entitlement_binding_mismatch_or_unbound", None),
    ("missing_quota", "request_caps_evidence_missing", "quota_unknown"),
    ("stale_quota", "request_caps_evidence_stale", "quota_unknown"),
    ("unbound_quota", "request_caps_binding_mismatch_or_unbound", "quota_unknown"),
])
def test_synthetic_89_arm_plan_keeps_receipts_and_holds_bad_account_or_quota_evidence(
        fault, expected_reason, quota_status):
    universe = _universe()
    targets = universe["entries"][1:1 + ARM_SPEC["expected_arms"]]
    plan = _synthetic_89_arm_plan(universe)
    evidence = _evidence(targets)
    affected_target = targets[0]
    affected = evidence["entries"][0]
    if fault == "missing_account_record":
        evidence["entries"].remove(affected)
    elif fault == "stale_entitlement":
        affected["entitlement"]["observed_at"] = validator.iso_utc(NOW - timedelta(hours=1))
    elif fault == "unbound_account":
        affected["entitlement"]["account_id"] = "different-synthetic-account"
    elif fault == "missing_quota":
        del affected["quota_categories"]["request_caps"]
    elif fault == "stale_quota":
        affected["quota_categories"]["request_caps"]["observed_at"] = validator.iso_utc(
            NOW - timedelta(hours=1)
        )
    elif fault == "unbound_quota":
        affected["quota_categories"]["request_caps"]["account_id"] = "different-synthetic-account"
    else:
        raise AssertionError(fault)

    result = validator.validate(universe, _census(universe), evidence, now=NOW)
    arm_receipts, missing, duplicates = _stress_plan_receipts(plan, result)
    affected_arm = plan["arms"][0]["arm_id"]
    receipt = arm_receipts[affected_arm]

    assert len(result["endpoint_receipts"]) == 172
    assert len(arm_receipts) == 89 and missing == [] and duplicates == []
    assert receipt["dispatch_qualification"] == "HOLD"
    assert expected_reason in receipt["reason_codes"]
    assert sum(row["dispatch_qualification"] == "QUALIFIED" for row in arm_receipts.values()) == 88
    assert result["counts"] == {"dispatch_qualified": 88, "hold": 84}
    assert result["dispatch_admissible"] is False
    assert result["provider_calls_attempted"] is False
    if quota_status is not None:
        assert receipt["quota_categories"]["request_caps"] == quota_status
    assert affected_target["account_id"] == "fixture-account-001"


@pytest.mark.parametrize("category", sorted(validator.REQUIRED_QUOTA_CATEGORIES))
def test_missing_quota_dimension_is_explicit_quota_unknown(category):
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    del evidence["entries"][0]["quota_categories"][category]
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    receipt = result["endpoint_receipts"][1]
    assert receipt["quota_categories"][category] == "quota_unknown"
    assert receipt["dispatch_qualification"] == "HOLD"


@pytest.mark.parametrize("category", sorted(validator.REQUIRED_QUOTA_CATEGORIES))
def test_stale_quota_dimension_is_explicit_quota_unknown(category):
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    quota = evidence["entries"][0]["quota_categories"][category]
    quota["observed_at"] = validator.iso_utc(NOW - timedelta(hours=1))
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    receipt = result["endpoint_receipts"][1]
    assert receipt["quota_categories"][category] == "quota_unknown"
    assert receipt["dispatch_qualification"] == "HOLD"


@pytest.mark.parametrize("category", sorted(validator.REQUIRED_QUOTA_CATEGORIES))
def test_mismatched_account_binding_is_explicit_quota_unknown(category):
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    evidence["entries"][0]["quota_categories"][category]["account_id"] = "different-account"
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    receipt = result["endpoint_receipts"][1]
    assert receipt["quota_categories"][category] == "quota_unknown"
    assert receipt["dispatch_qualification"] == "HOLD"


def test_request_token_and_pool_dimensions_stay_separate():
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    categories = evidence["entries"][0]["quota_categories"]
    categories["request_caps"]["unit"] = "tokens"
    categories["token_caps"]["unit"] = "requests"
    categories["member_community_pools"].pop("pool_id")
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    receipt = result["endpoint_receipts"][1]
    assert receipt["quota_categories"]["request_caps"] == "quota_unknown"
    assert receipt["quota_categories"]["token_caps"] == "quota_unknown"
    assert receipt["quota_categories"]["member_community_pools"] == "quota_unknown"


@pytest.mark.parametrize("subdimension", ["refill", "cycle_allotment"])
def test_usd_refill_and_cycle_subdimensions_are_required(subdimension):
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    evidence["entries"][0]["quota_categories"]["dollar_credit_refill_cycle"].pop(subdimension)
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    receipt = result["endpoint_receipts"][1]
    assert receipt["quota_categories"]["dollar_credit_refill_cycle"] == "quota_unknown"
    assert receipt["dispatch_qualification"] == "HOLD"


def test_usd_cycle_evidence_must_be_fresh_and_account_bound():
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    cycle = evidence["entries"][0]["quota_categories"]["dollar_credit_refill_cycle"]["cycle_allotment"]
    cycle["account_id"] = "different-account"
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    assert result["endpoint_receipts"][1]["quota_categories"]["dollar_credit_refill_cycle"] == "quota_unknown"

    evidence = _evidence([target])
    cycle = evidence["entries"][0]["quota_categories"]["dollar_credit_refill_cycle"]["cycle_allotment"]
    cycle["observed_at"] = validator.iso_utc(NOW - timedelta(hours=1))
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    assert result["endpoint_receipts"][1]["quota_categories"]["dollar_credit_refill_cycle"] == "quota_unknown"


def test_exhausted_quota_and_positive_cost_both_hold():
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    evidence["entries"][0]["quota_categories"]["request_caps"]["remaining"] = 0
    evidence["entries"][0]["entitlement"]["price_usd"] = 0.01
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    receipt = result["endpoint_receipts"][1]
    assert receipt["quota_categories"]["request_caps"] == "quota_exhausted"
    assert receipt["entitlement_status"] == "not_zero_cost"
    assert receipt["dispatch_qualification"] == "HOLD"


def test_unbound_or_malformed_account_evidence_never_qualifies():
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    evidence["entries"][0]["entitlement"].pop("account_id")
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    receipt = result["endpoint_receipts"][1]
    assert receipt["entitlement_status"] == "entitlement_unknown"
    assert receipt["dispatch_qualification"] == "HOLD"


def test_stale_or_missing_snapshot_timestamps_fail_closed():
    universe = _universe()
    target = universe["entries"][1]
    census = _census(universe)
    census["generated_at"] = validator.iso_utc(NOW - timedelta(hours=1))
    evidence = _evidence([target])
    result = _validate(universe=universe, census=census, evidence=evidence)
    assert "census_snapshot_stale" in result["global_reason_codes"]
    assert all(row["dispatch_qualification"] == "HOLD" for row in result["endpoint_receipts"])
    evidence["generated_at"] = None
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    assert "account_evidence_snapshot_time_unknown" in result["global_reason_codes"]


def test_census_and_quota_evidence_must_bind_to_the_same_universe_revision():
    universe = _universe()
    target = universe["entries"][1]
    evidence = _evidence([target])
    evidence["source_revision"] = "different-br-r-revision"
    result = _validate(universe=universe, census=_census(universe), evidence=evidence)
    assert "account_evidence_universe_revision_mismatch" in result["global_reason_codes"]
    assert all(row["dispatch_qualification"] == "HOLD" for row in result["endpoint_receipts"])


def test_duplicate_universe_ids_are_not_deduplicated_or_hidden():
    universe = _universe()
    universe["entries"][2]["id"] = universe["entries"][1]["id"]
    result = _validate(universe=universe)
    assert result["universe"]["observed_entries"] == 172
    assert result["universe"]["duplicate_target_ids"] == 1
    assert result["universe"]["eligible_entries"] == 172
    assert all(row["dispatch_qualification"] == "HOLD" for row in result["endpoint_receipts"])


def test_receipts_hash_account_and_source_references_instead_of_leaking_them(tmp_path):
    universe = _universe()
    target = universe["entries"][1]
    target["account_id"] = "account-secret-not-for-output"
    census = _census(universe)
    evidence = _evidence([target])
    evidence["entries"][0]["entitlement"]["source_ref"] = "https://example.invalid/path?token=fixture-secret"
    result = _validate(universe=universe, census=census, evidence=evidence)
    rendered = json.dumps(result["endpoint_receipts"], sort_keys=True)
    assert "account-secret-not-for-output" not in rendered
    assert "fixture-secret" not in rendered
    assert "source_ref" not in rendered
    assert result["endpoint_receipts"][1]["account_ref_sha256"]

    paths = {}
    for name, value in (("universe", universe), ("census", census), ("account_evidence", evidence)):
        path = tmp_path / f"{name}.json"
        path.write_text(json.dumps(value), encoding="utf-8")
        paths[name] = path
    bundle = validator.validated_bundle(result, paths, tmp_path, now=NOW)
    out_dir = tmp_path / "out"
    validator.write_bundle(bundle, out_dir)
    assert {"census.json", "failure-ledger.json", "doe-stamp.json", "source-discovery.json",
            "validation-summary.json", "receipts.jsonl"} <= {p.name for p in out_dir.iterdir()}
    artifact_text = "\n".join(p.read_text(encoding="utf-8") for p in out_dir.iterdir())
    assert "account-secret-not-for-output" not in artifact_text
    assert "fixture-secret" not in artifact_text
    doe = json.loads((out_dir / "doe-stamp.json").read_text(encoding="utf-8"))
    assert doe["score_status"] == "NOT_ESTABLISHED"
    assert doe["execution_performed"] is False
    assert doe["participation_denominator"] == 172


def test_discovery_does_not_promote_a_historical_172_count_to_an_exact_roster(tmp_path):
    capacity = tmp_path / "docs/ops/GITHUB-QUOTA-CAPACITY-MAP.md"
    capacity.parent.mkdir(parents=True)
    capacity.write_text("**Snapshot:** 2026-11-22\n| Quota registry services | 172 |\n", encoding="utf-8")
    registry = tmp_path / "ops/quota/registry.json"
    registry.parent.mkdir(parents=True)
    registry.write_text(json.dumps({"schema": "quota.registry.v2", "services": [{"id": str(i)} for i in range(173)]}), encoding="utf-8")
    (registry.parent / "swarm-feed.json").write_text(json.dumps({
        "generated_at": validator.iso_utc(NOW - timedelta(seconds=901)), "providers": []
    }), encoding="utf-8")
    (registry.parent / "usage-series.json").write_text(json.dumps({
        "generated_at": validator.iso_utc(NOW - timedelta(minutes=1)), "sources": []
    }), encoding="utf-8")
    arm_census = tmp_path / "ops/que/feeds/arm-census.json"
    arm_census.parent.mkdir(parents=True, exist_ok=True)
    arm_census.write_text(json.dumps({
        "generated_at": validator.iso_utc(NOW + timedelta(minutes=1)), "arms": []
    }), encoding="utf-8")
    g4f_universe = tmp_path / "data/g4f-working/universe.json"
    g4f_universe.parent.mkdir(parents=True)
    g4f_universe.write_text(json.dumps({"schema": "g4f-endpoint-universe/v1", "pairs": [{"provider": "g4f", "model": "m"}]}), encoding="utf-8")
    flywheel = tmp_path / "docs/ops/flywheel-comms/REGISTRY.json"
    flywheel.parent.mkdir(parents=True)
    flywheel.write_text(json.dumps({"channels": [{"id": "FLY-014", "class": "mandatory", "status": "proposed"}]}), encoding="utf-8")

    discovery = validator.discover_local_sources(tmp_path, now=NOW)
    assert discovery["exact_target_found"] is False
    assert discovery["reason_code"] == "authoritative_172_provider_model_account_roster_missing"
    capacity_candidate = next(row for row in discovery["candidates"] if row["kind"] == "historical-capacity-map")
    assert capacity_candidate["mentions_172_service_count"] is True
    assert capacity_candidate["contains_machine_readable_roster"] is False
    candidates = {row["kind"]: row for row in discovery["candidates"]}
    assert candidates["historical-arm-census"]["freshness"] == "future"
    assert candidates["provider-level-quota-feed"]["freshness"] == "stale"
    assert candidates["aggregated-quota-usage-series"]["freshness"] == "fresh"
    assert discovery["fly014"]["obligation"] == "mandatory"
    assert discovery["fly014"]["lifecycle"] == "proposed"

    bundle = validator.blocked_bundle(discovery, now=NOW)
    assert bundle["census"]["status"] == "NOT_ESTABLISHED"
    assert bundle["census"]["eligible_entries"] is None
    assert bundle["census"]["no_membership_synthesized"] is True
    assert bundle["doe_stamp"]["score"] is None
    assert bundle["doe_stamp"]["participation_denominator"] == 172
    assert bundle["failure_ledger"]["historical_diagnosis_is_current_claim"] is False
    assert len(bundle["receipts"]) == 1
    assert bundle["receipts"][0]["endpoint_receipts_emitted"] == 0


def test_missing_explicit_inputs_emit_a_sanitized_hold_bundle(tmp_path, capsys):
    out_dir = tmp_path / "offline-output"
    missing = [tmp_path / "private" / name for name in ("universe.json", "census.json", "evidence.json")]
    exit_code = validator.main([
        "--repo-root", str(tmp_path), "--universe", str(missing[0]),
        "--census", str(missing[1]), "--account-evidence", str(missing[2]),
        "--out-dir", str(out_dir), "--now", validator.iso_utc(NOW),
    ])
    assert exit_code == 0
    assert json.loads(capsys.readouterr().out)["outcome"] == "HOLD"
    discovery = json.loads((out_dir / "source-discovery.json").read_text(encoding="utf-8"))
    census = json.loads((out_dir / "census.json").read_text(encoding="utf-8"))
    assert discovery["reason_code"] == "explicit_input_missing_or_malformed"
    assert census["no_membership_synthesized"] is True
    receipt = json.loads((out_dir / "receipts.jsonl").read_text(encoding="utf-8"))
    assert receipt["outcome"] == "HOLD"
    assert str(tmp_path) not in json.dumps(receipt)


def test_validator_has_no_network_or_process_execution_imports():
    tree = ast.parse((ROOT / "scripts/ops/que5587_offline_validator.py").read_text(encoding="utf-8"))
    blocked = {"requests", "httpx", "urllib", "socket", "subprocess", "http.client", "aiohttp"}
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module)
    assert not any(name in blocked or any(name.startswith(prefix + ".") for prefix in blocked) for name in imported)


def test_repository_revision_is_read_without_git_process_execution(tmp_path):
    git_dir = tmp_path / ".git"
    (git_dir / "refs/heads").mkdir(parents=True)
    (git_dir / "HEAD").write_text("ref: refs/heads/test-branch\n", encoding="utf-8")
    expected = "a" * 40
    (git_dir / "refs/heads/test-branch").write_text(expected + "\n", encoding="utf-8")
    assert validator.repository_revision(tmp_path) == expected
