import hashlib
import importlib.util
import json
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("instance_key", ROOT / "scripts/doe/instance_key.py")
ik = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ik)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, sort_keys=True) + "\n")
    return path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stamp(role, context, prompt_variant=None):
    p = ik.sha256_text(f"prompt:{role}:{prompt_variant or context}")
    t = ik.tools_sha256(["ledger_read", "task_write"])
    return {
        "provider": "test-provider", "model": "test-model@1",
        "system_prompt": {"ref": f"prompt:test:{role}", "sha256": p},
        "tools": {"ref": "tools:test:ledger", "sha256": t},
        "role": role, "moniker": "test-agent", "context": context,
        "instance_key": ik.instance_key(provider="test-provider", model="test-model@1",
            system_prompt_sha256=p, tools_sha256_=t, role=role,
            moniker="test-agent", context=context),
    }


@pytest.fixture
def fixture_repo(tmp_path):
    now = datetime(2026, 11, 30, 22, 0, tzinfo=timezone.utc)
    task_path = tmp_path / "tasks/task-a.md"
    task_path.parent.mkdir(parents=True, exist_ok=True)
    task_path.write_text("Frozen test task content\n")
    rubric_path = write_json(tmp_path / "rubrics/code-v1.json", {"rubric": "deterministic-v1"})
    incumbent_policy_path = write_json(tmp_path / "policies/incumbent.json", {"policy": "incumbent"})
    gvs5h_policy_path = write_json(tmp_path / "policies/gvs5h.json", {"policy": "gvs5h-ledger-v1"})
    inference_path = write_json(tmp_path / "configs/manager-inference.json", {"temperature": 0, "top_p": 1})
    arms_path = write_json(tmp_path / "ops/dispatch/build-arms.json", {
        "schema": "build-arms/v1", "arms": [{"arm_id": "arm-a", "selectable": True,
            "endpoint": {"route_id": "test::model", "provider": "test-provider", "url": "https://example.invalid/invoke"},
            "model_version": "test-model@1", "status": "candidate"}]})
    census_path = write_json(tmp_path / "ops/que/feeds/arm-census.json", {
        "schema": "arm-census/v1", "generated_at": (now-timedelta(hours=1)).isoformat(),
        "run_id": "run-1", "arms": [{"arm_id": "arm-a", "verdict": "eligible"}]})
    registry_path = write_json(tmp_path / "ops/quota/registry.json", {"schema": "quota.registry.v2", "services": []})
    specialty_path = tmp_path / "ops/compute/diagnostic/LEDGER.md"
    specialty_path.parent.mkdir(parents=True, exist_ok=True)
    specialty_path.write_text("| Build-arm set {arm-a} | **agent-loop build (code)** — census gate | source |\n")
    snapshot_path = write_json(tmp_path / "ops/que/feeds/ledger-snapshot.json", {
        "schema": "ledger-snapshot/v1", "generated_at": (now-timedelta(minutes=10)).isoformat(),
        "coverage": {"complete": True, "stamped_at": (now-timedelta(minutes=10)).isoformat()},
        "arms": {"arm-a": {now.date().isoformat(): {"draws": 1}}},
        "budgets": {"arm-a": {"reset_window": "daily", "reset_tz": "UTC"}}})
    sources = {
        "arms": "ops/dispatch/build-arms.json", "arms_sha256": digest(arms_path),
        "census": "ops/que/feeds/arm-census.json", "census_sha256": digest(census_path),
        "registry": "ops/quota/registry.json", "registry_sha256": digest(registry_path),
        "snapshot": "ops/que/feeds/ledger-snapshot.json", "snapshot_sha256": digest(snapshot_path),
    }
    feed_path = write_json(tmp_path / "ops/que/feeds/pool-cadence.json", {
        "schema": "pool-cadence/v1", "generated_at": (now-timedelta(minutes=5)).isoformat(),
        "census": {"generated_at": (now-timedelta(hours=1)).isoformat(), "fresh": True,
                   "max_age_hours": 48, "availability_env": "actions"},
        "ledger_read": {"status": "available", "contract": "ledger-snapshot/v1"},
        "arms": [{"arm_id": "arm-a", "status": "eligible", "defer_reasons": []}],
        "pool": {"eligible": ["arm-a"], "deferred": [], "eligible_count": 1},
        "sources": sources})
    design_path = write_json(tmp_path / "experiments/doe/gvs5h-manager-version-arena/DESIGN.json", {
        "campaign_id": "gvs5h-manager-version-arena",
        "design": {"factor": {"levels": ["incumbent-native", "gvs5h-ledger-v1"]},
                    "accumulation": {"minimum_completed_matched_pairs": 1}},
        "evidence": {"required_metrics": ["deterministic_score", "worker_turns"],
                     "primary_outcomes": [], "secondary_outcomes": []}})
    cohort = {
        "schema": "gvs5h-manager-cohort/v1", "cohort_state": "frozen", "cohort_id": "cohort-1",
        "baseline_sha": "a"*40, "candidate_sha": "b"*40,
        "randomization_seed": 17, "repetitions": 1,
        "rubric": {"ref": "rubrics/code-v1.json", "sha256": digest(rubric_path)},
        "environment_fingerprint": "e"*64, "tool_inventory_sha256": "f"*64,
        "manager_policy_artifacts": {"incumbent-native": {"ref": "policies/incumbent.json", "sha256": digest(incumbent_policy_path)},
                                    "gvs5h-ledger-v1": {"ref": "policies/gvs5h.json", "sha256": digest(gvs5h_policy_path)}},
        "resource_ceiling": {"wall_clock_seconds": 600, "total_tokens": 50000, "tool_calls": 50,
                             "cost": {"amount": 1.0, "currency": "USD"}},
        "tasks": [{"task_id": "task-a", "capability_class": "code", "task_family": "code-generation",
                   "difficulty_stratum": "medium", "task_ref": "tasks/task-a.md", "task_sha256": digest(task_path),
                   "required_specialties": ["agent-loop build (code)"]}],
        "manager_inference_settings": {"provider": "test-provider", "model": "test-model@1",
            "ref": "configs/manager-inference.json", "sha256": digest(inference_path)},
        "manager_instances": {"incumbent-native": stamp("manager", "manager-shared", "incumbent"),
                              "gvs5h-ledger-v1": stamp("manager", "manager-shared", "gvs5h")},
        "worker_instances": {"arm-a": stamp("worker", "arm-a")},
    }
    cohort_path = write_json(tmp_path / "experiments/doe/gvs5h-manager-version-arena/COHORT.json", cohort)
    cohort_schema = cohort_path.with_name("COHORT.schema.json")
    shutil.copy2(ROOT / "experiments/doe/gvs5h-manager-version-arena/COHORT.schema.json", cohort_schema)
    schema_path = tmp_path / "docs/ops/corpus/EXPERIMENT.schema.json"
    schema_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / "docs/ops/corpus/EXPERIMENT.schema.json", schema_path)
    return {"root": tmp_path, "now": now, "task_path": task_path, "rubric_path": rubric_path,
            "incumbent_policy_path": incumbent_policy_path, "gvs5h_policy_path": gvs5h_policy_path,
            "inference_path": inference_path, "arms": arms_path, "census": census_path,
            "registry": registry_path, "specialty": specialty_path, "snapshot": snapshot_path,
            "feed": feed_path, "design": design_path, "cohort": cohort_path}


def build(fx):
    from scripts.doe.pool_tournament_adapter import build_plan
    return build_plan(fx["root"], fx["design"], fx["feed"], fx["snapshot"], fx["cohort"], fx["now"])


def test_plan_is_deterministic_and_emits_scout_requests_without_dispatch(fixture_repo):
    a = build(fixture_repo)
    b = build(fixture_repo)
    assert a == b
    assert a["schema"] == "gvs5h-manager-plan/v1"
    assert a["dispatch_state"] == "held_for_scout_and_mesh"
    assert a["provider_dispatch"] is False
    assert a["dispatch_calls"] == 0
    request = a["requests"][0]
    assert request["manager_versions_order"] in [
        ["incumbent-native", "gvs5h-ledger-v1"],
        ["gvs5h-ledger-v1", "incumbent-native"]]
    assert request["eligible_arms_by_specialty"]["agent-loop build (code)"] == ["arm-a"]


def test_plan_rejects_stale_pool_feed(fixture_repo):
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["generated_at"] = (fixture_repo["now"] - timedelta(hours=49)).isoformat()
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="feed_stale"):
        build(fixture_repo)


def test_plan_rejects_zero_eligible_arms(fixture_repo):
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["pool"] = {"eligible": [], "deferred": ["arm-a"], "eligible_count": 0}
    feed["arms"][0]["status"] = "deferred"
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="pool_empty"):
        build(fixture_repo)


def test_plan_rejects_snapshot_digest_mismatch(fixture_repo):
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["sources"]["snapshot_sha256"] = "0"*64
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="snapshot_digest_mismatch"):
        build(fixture_repo)


def test_plan_rejects_unrecorded_specialty(fixture_repo):
    fixture_repo["specialty"].write_text("| Build-arm set {other-arm} | **agent-loop build (code)** |\n")
    with pytest.raises(ValueError, match="specialty_unestablished"):
        build(fixture_repo)


def test_plan_rejects_invalid_instance_key(fixture_repo):
    cohort = json.loads(fixture_repo["cohort"].read_text())
    cohort["manager_instances"]["gvs5h-ledger-v1"]["instance_key"] = "0"*64
    write_json(fixture_repo["cohort"], cohort)
    with pytest.raises(ValueError, match="instance_key_mismatch"):
        build(fixture_repo)


def roster_digest(roster):
    return hashlib.sha256(json.dumps(sorted(roster, key=lambda row: row["arm_id"]),
        sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def test_records_emit_schema_valid_manager_and_worker_invocations(fixture_repo):
    import jsonschema
    from scripts.doe.pool_tournament_adapter import build_plan, records_from_results
    plan = build_plan(fixture_repo["root"], fixture_repo["design"], fixture_repo["feed"],
        fixture_repo["snapshot"], fixture_repo["cohort"], fixture_repo["now"])
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    shared = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "status": "passed", "outcome": "accepted", "provenance": "manual", "confidence": "high",
        "evidence_refs": ["https://example.invalid/artifacts/task-a"]}
    rows = [
        dict(shared, manager_version="incumbent-native", invocation_id="inc-manager-1",
             invocation_role="manager", observed_order_index=plan["requests"][0]["manager_versions_order"].index("incumbent-native"),
             metrics={"deterministic_score": 1.0}),
        dict(shared, manager_version="gvs5h-ledger-v1", invocation_id="gvs-manager-1",
             invocation_role="manager", observed_order_index=plan["requests"][0]["manager_versions_order"].index("gvs5h-ledger-v1"),
             metrics={"deterministic_score": 1.0}),
        dict(shared, manager_version="gvs5h-ledger-v1", invocation_id="gvs-worker-1",
             invocation_role="worker", arm_id="arm-a", worker_index=0,
             observed_order_index=plan["requests"][0]["manager_versions_order"].index("gvs5h-ledger-v1"),
             metrics={"worker_turns": 1}),
    ]
    records, summary = records_from_results(fixture_repo["root"], fixture_repo["design"],
        plan, cohort, rows)
    schema = json.loads((fixture_repo["root"] / "docs/ops/corpus/EXPERIMENT.schema.json").read_text())
    for record in records:
        jsonschema.validate(record, schema)
    assert len(records) == 3
    assert summary["matched_pairs"] == [shared["pair_id"]]
    assert summary["winner"] is None
    assert records[0]["evidence_refs"] == ["https://example.invalid/artifacts/task-a"]
    assert records[0]["metrics"]["team_composition"] == "homogeneous_specialty"
    assert summary["sample_ratio_mismatch"]["verdict"] == "PASS"
    assert summary["minimum_met"] is True
    assert summary["order_audit"][shared["pair_id"]]["order_matches_plan"] is True


def test_records_reject_worker_outside_scout_roster(fixture_repo):
    from scripts.doe.pool_tournament_adapter import build_plan, records_from_results
    plan = build_plan(fixture_repo["root"], fixture_repo["design"], fixture_repo["feed"],
        fixture_repo["snapshot"], fixture_repo["cohort"], fixture_repo["now"])
    cohort = json.loads(fixture_repo["cohort"].read_text())
    roster = [{"arm_id": "arm-a", "instance_key": cohort["worker_instances"]["arm-a"]["instance_key"],
               "specialty": "agent-loop build (code)"}]
    row = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "manager_version": "gvs5h-ledger-v1", "invocation_id": "worker-1",
        "invocation_role": "worker", "arm_id": "other-arm", "worker_index": 0, "observed_order_index": 1,
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "status": "passed", "outcome": "accepted", "provenance": "manual", "confidence": "high", "metrics": {}}
    with pytest.raises(ValueError, match="worker_not_in_roster"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [row])


def test_plan_checks_the_census_source_timestamp(fixture_repo):
    census = json.loads(fixture_repo["census"].read_text())
    census["generated_at"] = (fixture_repo["now"] - timedelta(hours=49)).isoformat()
    write_json(fixture_repo["census"], census)
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["sources"]["census_sha256"] = digest(fixture_repo["census"])
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="census_source_stale"):
        build(fixture_repo)


def test_records_reject_reserved_metric_overrides(fixture_repo):
    from scripts.doe.pool_tournament_adapter import build_plan, records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    row = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "manager_version": "incumbent-native", "invocation_id": "manager-1",
        "invocation_role": "manager", "observed_order_index": 1, "team_key": "team-1", "roster": roster,
        "roster_digest": roster_digest(roster), "scout_id": "scout-1",
        "observed_at": fixture_repo["now"].isoformat(), "status": "passed",
        "outcome": "accepted", "provenance": "manual", "confidence": "high",
        "metrics": {"manager_instance_key": "forged"}}
    with pytest.raises(ValueError, match="metric_key_reserved"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [row])


def test_records_reject_unsafe_invocation_ids(fixture_repo):
    from scripts.doe.pool_tournament_adapter import build_plan, records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    row = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "manager_version": "incumbent-native", "invocation_id": "../escape",
        "invocation_role": "manager", "observed_order_index": 1, "team_key": "team-1", "roster": roster,
        "roster_digest": roster_digest(roster), "scout_id": "scout-1",
        "observed_at": fixture_repo["now"].isoformat(), "status": "passed",
        "outcome": "accepted", "provenance": "manual", "confidence": "high", "metrics": {}}
    with pytest.raises(ValueError, match="invocation_id_invalid"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [row])


def test_records_reject_unsafe_pair_ids_before_filename_creation(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    plan["requests"][0]["pair_id"] = "../escape"
    cohort = json.loads(fixture_repo["cohort"].read_text())
    with pytest.raises(ValueError, match="plan_pair_ids_invalid"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [])


def test_records_reject_experiment_ids_over_filename_component_limit(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    pair_id = "p" * 220
    plan["requests"][0]["pair_id"] = pair_id
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    row = {"pair_id": pair_id, "task_id": "task-a", "manager_version": "incumbent-native",
        "invocation_id": "manager-1", "invocation_role": "manager",
        "observed_order_index": plan["requests"][0]["manager_versions_order"].index("incumbent-native"),
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "status": "passed", "outcome": "accepted", "provenance": "manual", "confidence": "high", "metrics": {}}
    with pytest.raises(ValueError, match="experiment_id_filename_too_long"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [row])


def test_plan_requires_fresh_snapshot_coverage_stamp(fixture_repo):
    snapshot = json.loads(fixture_repo["snapshot"].read_text())
    snapshot["coverage"].pop("stamped_at")
    write_json(fixture_repo["snapshot"], snapshot)
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["sources"]["snapshot_sha256"] = digest(fixture_repo["snapshot"])
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="timestamp_missing:snapshot_coverage"):
        build(fixture_repo)


def test_plan_excludes_eligible_arms_without_recorded_specialty(fixture_repo):
    arms = json.loads(fixture_repo["arms"].read_text())
    arms["arms"].append({"arm_id": "arm-b", "selectable": True,
        "endpoint": {"route_id": "test::b", "provider": "other-provider", "url": "https://example.invalid/b"},
        "model_version": "other-model@1", "status": "candidate"})
    write_json(fixture_repo["arms"], arms)
    census = json.loads(fixture_repo["census"].read_text())
    census["arms"].append({"arm_id": "arm-b", "verdict": "eligible"})
    write_json(fixture_repo["census"], census)
    snapshot = json.loads(fixture_repo["snapshot"].read_text())
    snapshot["arms"]["arm-b"] = {fixture_repo["now"].date().isoformat(): {"draws": 0}}
    snapshot["budgets"]["arm-b"] = {"reset_window": "daily", "reset_tz": "UTC"}
    write_json(fixture_repo["snapshot"], snapshot)
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["arms"].append({"arm_id": "arm-b", "status": "eligible", "defer_reasons": []})
    feed["pool"]["eligible"].append("arm-b")
    feed["pool"]["eligible_count"] = 2
    feed["sources"]["arms_sha256"] = digest(fixture_repo["arms"])
    feed["sources"]["census_sha256"] = digest(fixture_repo["census"])
    feed["sources"]["snapshot_sha256"] = digest(fixture_repo["snapshot"])
    write_json(fixture_repo["feed"], feed)
    plan = build(fixture_repo)
    assert plan["excluded_arms"] == [{"arm_id": "arm-b", "reason": "specialty_unestablished"}]
    assert set(plan["worker_instance_keys"]) == {"arm-a"}


def test_records_reject_cohort_changed_after_plan(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    cohort["manager_instances"]["incumbent-native"]["context"] = "changed-after-freeze"
    with pytest.raises(ValueError, match="plan_cohort_digest_mismatch"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [])


def test_plan_rejects_pair_count_below_registered_minimum(fixture_repo):
    design = json.loads(fixture_repo["design"].read_text())
    design["design"]["accumulation"]["minimum_completed_matched_pairs"] = 2
    write_json(fixture_repo["design"], design)
    with pytest.raises(ValueError, match="planned_pairs_below_minimum"):
        build(fixture_repo)


def test_records_report_sample_ratio_mismatch_for_incomplete_pair(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    row = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "manager_version": "incumbent-native", "invocation_id": "manager-1",
        "invocation_role": "manager", "observed_order_index": 0,
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "status": "passed", "outcome": "accepted", "provenance": "manual", "confidence": "high", "metrics": {}}
    _, summary = records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [row])
    assert summary["sample_ratio_mismatch"]["verdict"] == "FAIL"
    assert summary["matched_pair_count"] == 0
    assert summary["minimum_met"] is False


def test_plan_rejects_future_pool_feed(fixture_repo):
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["generated_at"] = (fixture_repo["now"] + timedelta(minutes=5)).isoformat()
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="timestamp_from_future:feed"):
        build(fixture_repo)


def test_plan_requires_timezone_aware_clock(fixture_repo):
    from scripts.doe.pool_tournament_adapter import build_plan
    with pytest.raises(ValueError, match="now_timezone_missing"):
        build_plan(fixture_repo["root"], fixture_repo["design"], fixture_repo["feed"],
            fixture_repo["snapshot"], fixture_repo["cohort"], fixture_repo["now"].replace(tzinfo=None))


def test_plan_rejects_incomplete_snapshot_coverage(fixture_repo):
    snapshot = json.loads(fixture_repo["snapshot"].read_text())
    snapshot["coverage"]["complete"] = False
    write_json(fixture_repo["snapshot"], snapshot)
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["sources"]["snapshot_sha256"] = digest(fixture_repo["snapshot"])
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="snapshot_coverage_incomplete"):
        build(fixture_repo)


def test_plan_rejects_duplicate_eligible_arm_ids(fixture_repo):
    feed = json.loads(fixture_repo["feed"].read_text())
    feed["pool"]["eligible"] = ["arm-a", "arm-a"]
    feed["pool"]["eligible_count"] = 2
    write_json(fixture_repo["feed"], feed)
    with pytest.raises(ValueError, match="pool_eligible_invalid"):
        build(fixture_repo)


def test_records_preserve_blocked_manager_and_failed_worker_statuses(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    shared = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "outcome": "partial", "provenance": "manual", "confidence": "medium"}
    rows = [
        dict(shared, manager_version="incumbent-native", invocation_id="manager-blocked",
             invocation_role="manager", observed_order_index=0, status="blocked", metrics={}),
        dict(shared, manager_version="incumbent-native", invocation_id="worker-failed",
             invocation_role="worker", observed_order_index=0, arm_id="arm-a", worker_index=0,
             status="failed", metrics={}),
    ]
    records, summary = records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, rows)
    assert [record["status"] for record in records] == ["blocked", "failed"]
    assert summary["results_state"] == "NOT_ESTABLISHED"


@pytest.mark.parametrize(
    ("statuses", "completed"),
    [(("blocked", "skipped"), False), (("failed", "failed"), True)],
)
def test_records_count_only_final_manager_results_toward_completed_pairs(fixture_repo, statuses, completed):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    pair_id = plan["requests"][0]["pair_id"]
    shared = {"pair_id": pair_id, "task_id": "task-a", "team_key": "team-1",
        "roster": roster, "roster_digest": roster_digest(roster), "scout_id": "scout-1",
        "observed_at": fixture_repo["now"].isoformat(), "outcome": "partial",
        "provenance": "manual", "confidence": "medium"}
    versions = ("incumbent-native", "gvs5h-ledger-v1")
    rows = [dict(shared, manager_version=version, invocation_id=f"manager-{index}",
        invocation_role="manager", observed_order_index=plan["requests"][0]["manager_versions_order"].index(version),
        status=status, metrics={}) for index, (version, status) in enumerate(zip(versions, statuses))]
    records, summary = records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, rows)
    assert [record["status"] for record in records] == list(statuses)
    assert summary["sample_ratio_mismatch"]["verdict"] == "PASS"
    assert summary["matched_pair_count"] == int(completed)
    assert summary["minimum_met"] is completed


def test_records_reject_duplicate_invocation_ids(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    row = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "manager_version": "incumbent-native", "invocation_id": "duplicate-1",
        "invocation_role": "manager", "observed_order_index": 0,
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "status": "passed", "outcome": "accepted", "provenance": "manual", "confidence": "high", "metrics": {}}
    with pytest.raises(ValueError, match="duplicate_invocation"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [row, row])


def test_records_reject_orphan_pair_ids(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    with pytest.raises(ValueError, match="result_pair_unknown"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [{"pair_id": "orphan"}])


def test_records_reject_pair_roster_mismatch(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    shared = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "roster": roster, "roster_digest": roster_digest(roster), "scout_id": "scout-1",
        "observed_at": fixture_repo["now"].isoformat(), "status": "passed", "outcome": "accepted",
        "provenance": "manual", "confidence": "high", "metrics": {}}
    rows = [
        dict(shared, manager_version="incumbent-native", invocation_id="manager-1",
             invocation_role="manager", observed_order_index=0, team_key="team-1"),
        dict(shared, manager_version="gvs5h-ledger-v1", invocation_id="manager-2",
             invocation_role="manager", observed_order_index=1, team_key="team-2"),
    ]
    with pytest.raises(ValueError, match="matched_roster_mismatch"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, rows)


def test_records_reject_observed_order_collision(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    shared = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "status": "passed", "outcome": "accepted", "provenance": "manual", "confidence": "high", "metrics": {}}
    rows = [
        dict(shared, manager_version="incumbent-native", invocation_id="manager-1",
             invocation_role="manager", observed_order_index=0),
        dict(shared, manager_version="gvs5h-ledger-v1", invocation_id="manager-2",
             invocation_role="manager", observed_order_index=0),
    ]
    with pytest.raises(ValueError, match="observed_order_collision"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, rows)


def test_cohort_template_validates_as_unfrozen_template():
    import jsonschema
    schema = json.loads((ROOT / "experiments/doe/gvs5h-manager-version-arena/COHORT.schema.json").read_text())
    template = json.loads((ROOT / "experiments/doe/gvs5h-manager-version-arena/COHORT.template.json").read_text())
    jsonschema.Draft202012Validator(schema).validate(template)
    assert template["cohort_state"] == "template"


def test_plan_rejects_manager_model_confounded_pair(fixture_repo):
    cohort = json.loads(fixture_repo["cohort"].read_text())
    stamp_value = cohort["manager_instances"]["gvs5h-ledger-v1"]
    stamp_value["model"] = "other-model@1"
    stamp_value["instance_key"] = ik.instance_key(provider=stamp_value["provider"], model=stamp_value["model"],
        system_prompt_sha256=stamp_value["system_prompt"]["sha256"], tools_sha256_=stamp_value["tools"]["sha256"],
        role=stamp_value["role"], moniker=stamp_value["moniker"], context=stamp_value["context"])
    write_json(fixture_repo["cohort"], cohort)
    with pytest.raises(ValueError, match="manager_provider_model_mismatch"):
        build(fixture_repo)


def test_plan_rejects_manager_tools_confounded_pair(fixture_repo):
    cohort = json.loads(fixture_repo["cohort"].read_text())
    stamp_value = cohort["manager_instances"]["gvs5h-ledger-v1"]
    stamp_value["tools"]["sha256"] = "9"*64
    stamp_value["instance_key"] = ik.instance_key(provider=stamp_value["provider"], model=stamp_value["model"],
        system_prompt_sha256=stamp_value["system_prompt"]["sha256"], tools_sha256_=stamp_value["tools"]["sha256"],
        role=stamp_value["role"], moniker=stamp_value["moniker"], context=stamp_value["context"])
    write_json(fixture_repo["cohort"], cohort)
    with pytest.raises(ValueError, match="manager_non_policy_config_mismatch:tools"):
        build(fixture_repo)


@pytest.mark.parametrize(("artifact_key", "label"), [
    ("task_path", "task:task-a"),
    ("rubric_path", "rubric"),
    ("incumbent_policy_path", "manager_policy:incumbent-native"),
    ("gvs5h_policy_path", "manager_policy:gvs5h-ledger-v1"),
    ("inference_path", "manager_inference_settings"),
])
def test_plan_rejects_frozen_artifact_digest_mismatch(fixture_repo, artifact_key, label):
    path = fixture_repo[artifact_key]
    path.write_text(path.read_text() + "changed\n")
    with pytest.raises(ValueError, match=f"cohort_artifact_digest_mismatch:{label}"):
        build(fixture_repo)


def test_records_reject_tampered_frozen_budget_in_plan(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    plan["requests"][0]["resource_ceiling"]["tool_calls"] = 999
    cohort = json.loads(fixture_repo["cohort"].read_text())
    with pytest.raises(ValueError, match="plan_cohort_fields_mismatch"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [])


def test_records_reject_tampered_specialty_candidates_in_plan(fixture_repo):
    from scripts.doe.pool_tournament_adapter import records_from_results
    plan = build(fixture_repo)
    plan["requests"][0]["eligible_arms_by_specialty"]["agent-loop build (code)"] = []
    cohort = json.loads(fixture_repo["cohort"].read_text())
    with pytest.raises(ValueError, match="plan_specialty_candidates_mismatch"):
        records_from_results(fixture_repo["root"], fixture_repo["design"], plan, cohort, [])


def test_cli_plan_and_record_modes_write_audit_artifacts(fixture_repo):
    from scripts.doe.pool_tournament_adapter import main
    plan_path = fixture_repo["root"] / "artifacts/PLAN.json"
    assert main(["plan", "--repo-root", str(fixture_repo["root"]),
        "--design", str(fixture_repo["design"]), "--feed", str(fixture_repo["feed"]),
        "--snapshot", str(fixture_repo["snapshot"]), "--cohort", str(fixture_repo["cohort"]),
        "--now", fixture_repo["now"].isoformat(), "--out", str(plan_path)]) == 0
    plan = json.loads(plan_path.read_text())
    cohort = json.loads(fixture_repo["cohort"].read_text())
    worker = cohort["worker_instances"]["arm-a"]
    roster = [{"arm_id": "arm-a", "instance_key": worker["instance_key"],
               "specialty": "agent-loop build (code)"}]
    shared = {"pair_id": plan["requests"][0]["pair_id"], "task_id": "task-a",
        "team_key": "team-1", "roster": roster, "roster_digest": roster_digest(roster),
        "scout_id": "scout-1", "observed_at": fixture_repo["now"].isoformat(),
        "status": "passed", "outcome": "accepted", "provenance": "manual", "confidence": "high", "metrics": {}}
    rows = [
        dict(shared, manager_version="incumbent-native", invocation_id="inc-1",
             invocation_role="manager", observed_order_index=plan["requests"][0]["manager_versions_order"].index("incumbent-native")),
        dict(shared, manager_version="gvs5h-ledger-v1", invocation_id="gvs-1",
             invocation_role="manager", observed_order_index=plan["requests"][0]["manager_versions_order"].index("gvs5h-ledger-v1")),
    ]
    results_path = fixture_repo["root"] / "artifacts/results.jsonl"
    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    out_dir = fixture_repo["root"] / "artifacts/records"
    assert main(["record", "--repo-root", str(fixture_repo["root"]),
        "--design", str(fixture_repo["design"]), "--cohort", str(fixture_repo["cohort"]),
        "--plan", str(plan_path), "--results", str(results_path), "--out-dir", str(out_dir)]) == 0
    summary = json.loads((out_dir / "SUMMARY.json").read_text())
    assert summary["matched_pair_count"] == 1
    assert summary["sample_ratio_mismatch"]["verdict"] == "PASS"
    assert len(list(out_dir.glob("*.json"))) == 3
