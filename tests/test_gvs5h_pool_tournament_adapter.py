import hashlib
import importlib.util
import json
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


def stamp(role, context):
    p = ik.sha256_text(f"prompt:{role}")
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
    arms_path = write_json(tmp_path / "ops/dispatch/build-arms.json", {
        "schema": "build-arms/v1", "arms": [{"arm_id": "arm-a", "selectable": True,
            "endpoint": {"route_id": "test::model"}, "status": "candidate"}]})
    census_path = write_json(tmp_path / "ops/que/feeds/arm-census.json", {
        "schema": "arm-census/v1", "generated_at": (now-timedelta(hours=1)).isoformat(),
        "run_id": "run-1", "arms": [{"arm_id": "arm-a", "verdict": "eligible"}]})
    registry_path = write_json(tmp_path / "ops/quota/registry.json", {"schema": "quota.registry.v2", "services": []})
    specialty_path = tmp_path / "ops/compute/diagnostic/LEDGER.md"
    specialty_path.parent.mkdir(parents=True, exist_ok=True)
    specialty_path.write_text("| Build-arm set {arm-a} | **agent-loop build (code)** — census gate | source |\n")
    snapshot_path = write_json(tmp_path / "ops/que/feeds/ledger-snapshot.json", {
        "schema": "ledger-snapshot/v1", "generated_at": (now-timedelta(minutes=10)).isoformat(),
        "coverage": {"complete": True}, "arms": {"arm-a": {now.date().isoformat(): {"draws": 1}}},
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
        "design": {"arms": [{"id": "incumbent-native"}, {"id": "gvs5h-ledger-v1"}]}})
    cohort = {
        "schema": "gvs5h-manager-cohort/v1", "cohort_state": "frozen", "cohort_id": "cohort-1",
        "baseline_sha": "a"*40, "candidate_sha": "b"*40,
        "randomization_seed": 17, "repetitions": 1,
        "tasks": [{"task_id": "task-a", "capability_class": "code",
                   "task_ref": "tasks/task-a.md", "task_sha256": "c"*64,
                   "required_specialties": ["agent-loop build (code)"]}],
        "manager_instances": {"incumbent-native": stamp("manager", "incumbent"),
                              "gvs5h-ledger-v1": stamp("manager", "gvs5h")},
        "worker_instances": {"arm-a": stamp("worker", "arm-a")},
    }
    cohort_path = write_json(tmp_path / "experiments/doe/gvs5h-manager-version-arena/COHORT.json", cohort)
    return {"root": tmp_path, "now": now, "arms": arms_path, "census": census_path,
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
