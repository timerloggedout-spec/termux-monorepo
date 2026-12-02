"""Stamp fan-out: one canonical stamp populates every plane's intake."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EMITTER = ROOT / "scripts/dispatch/stamp_fanout.py"
SHA = "a" * 40

STAMP = {
    "dispatch_id": "test-dispatch-0001",
    "ts": "2026-11-01T00:00:00Z",
    "task_class": "certifications-unit",
    "entry": "506",
    "trigger": "workflow_dispatch",
    "provider": "cohere",
    "model": "command-a-03-2025",
    "role": "builder",
    "moniker": "optimizations-assurance",
    "context": "certifications-unit l1-relational-databases-v9/what-is-ci-cd",
    "run": {"workflow": "cert-unit.yml", "run_id": "41364184062", "session_id": None},
    "outcome": {"status": "completed", "summary": "unit ok", "artifact": "issue 506 comment",
                "gate_call": None, "confirmed": None},
    "quota": {"pool": "cohere-free-tier", "cost_class": "free-tier", "slice": None},
    "baseline_sha": SHA,
    "candidate_sha": SHA,
}


def _run(tmp_path, stamp=None):
    (tmp_path / "ops/challenge").mkdir(parents=True, exist_ok=True)
    feed = tmp_path / "ops/challenge/desk-feed.json"
    if not feed.exists():
        feed.write_text(json.dumps({"traversals": []}))
    stamp_file = tmp_path / "stamp.json"
    stamp_file.write_text(json.dumps(STAMP if stamp is None else stamp))
    return subprocess.run(
        [sys.executable, str(EMITTER), "--stamp", str(stamp_file), "--root", str(tmp_path)],
        capture_output=True, text=True, cwd=ROOT)


def test_fanout_populates_all_intakes(tmp_path):
    proc = _run(tmp_path)
    assert proc.returncode == 0, proc.stderr
    # 3L0
    rec = json.loads((tmp_path / "ops/3l0/intake.jsonl").read_text().strip())
    assert rec["schema"] == "3l0-intake/v1"
    assert rec["provider"] == "cohere" and rec["model"] == "command-a-03-2025"
    assert rec["run"]["run_id"] == "41364184062"
    assert rec["quota"]["cost_class"] == "free-tier"
    assert rec["instance"]["instance_key"] == "NOT_ESTABLISHED"  # no tuple in stamp -> honest NE
    # MoneyBall: a valid moneyball-plane/v2 record (quantities unidentified)
    mb = json.loads((tmp_path / "ops/moneyball/routed-dispatch/test-dispatch-0001.json").read_text())
    assert mb["schema"] == "moneyball-plane/v2"
    assert abs(sum(mb["weights"]["axes"].values()) - 1.0) < 1e-9
    comp = sum(mb["weights"]["axes"][a["axis"]] * a["value"] for a in mb["axes"])
    assert abs(comp - mb["composite"]) <= 0.05
    assert all(mb["quantities"][k] is None for k in
               ("capability", "forecast", "incremental_effect", "value", "surplus",
                "portfolio_marginal_contribution"))
    validator = ROOT / "scripts/moneyball/moneyball_v2.py"
    if validator.exists():
        import importlib.util
        spec = importlib.util.spec_from_file_location("mbv2", validator)
        mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        assert mod.validate_v2(mb) == [], mod.validate_v2(mb)
    # EXPERIMENT record (DoE + MVT/ATES)
    exp = json.loads((tmp_path / "experiments/doe/routed-dispatch/records/test-dispatch-0001.json").read_text())
    for key in ("schema_version", "experiment_id", "observed_at", "baseline_sha",
                "candidate_sha", "suite", "treatment", "status", "provenance", "confidence"):
        assert key in exp, key
    assert exp["baseline_sha"] == SHA and exp["status"] == "passed"
    assert exp["usage"]["value"] is None  # never fabricated
    assert exp["treatment"]["provider"] == "cohere"
    # Backfill-consumable: canonical stamp retained + origin carried
    kept = json.loads((tmp_path / "experiments/doe/routed-dispatch/stamps/test-dispatch-0001.json").read_text())
    assert kept["dispatch_id"] == "test-dispatch-0001"
    assert exp["origin"] == "live"
    # DoE desk-feed carrier
    feed = json.loads((tmp_path / "ops/challenge/desk-feed.json").read_text())
    trav = [t for t in feed["traversals"] if t["entry"] == "routed-dispatch"]
    assert trav and trav[0]["provider_usage"][0]["provider"] == "cohere"


def test_fanout_idempotent(tmp_path):
    assert _run(tmp_path).returncode == 0
    proc = _run(tmp_path)
    assert proc.returncode == 0
    assert "already emitted" in proc.stdout
    lines = (tmp_path / "ops/3l0/intake.jsonl").read_text().strip().splitlines()
    assert len(lines) == 1
    feed = json.loads((tmp_path / "ops/challenge/desk-feed.json").read_text())
    trav = next(t for t in feed["traversals"] if t["entry"] == "routed-dispatch")
    assert len(trav["provider_usage"]) == 1
    assert len(list((tmp_path / "experiments/doe/routed-dispatch/stamps").glob("*.json"))) == 1


def test_distinct_dispatch_ids_with_same_legacy_slug_do_not_collide(tmp_path):
    safe_id = dict(STAMP)
    safe_id["dispatch_id"] = "a-b"
    unsafe_id = dict(STAMP)
    unsafe_id["dispatch_id"] = "a/b"
    assert _run(tmp_path, safe_id).returncode == 0
    assert _run(tmp_path, unsafe_id).returncode == 0
    mb_files = list((tmp_path / "ops/moneyball/routed-dispatch").glob("*.json"))
    exp_files = list((tmp_path / "experiments/doe/routed-dispatch/records").glob("*.json"))
    stamp_files = list((tmp_path / "experiments/doe/routed-dispatch/stamps").glob("*.json"))
    assert len(mb_files) == len(exp_files) == len(stamp_files) == 2
    assert {json.loads(path.read_text())["record_id"] for path in mb_files} == {"mb-a-b", "mb-a/b"}
    assert {json.loads(path.read_text())["dispatch_id"] for path in stamp_files} == {"a-b", "a/b"}


def test_explicit_zero_cost_and_unknown_cost_remain_distinct_in_projection(tmp_path):
    results = {}
    for label, cost, cost_class in (("zero", 0.0, "free-tier"), ("unknown", None, "unknown")):
        root = tmp_path / label
        stamp = dict(STAMP)
        stamp["dispatch_id"] = f"cost-{label}"
        stamp["quota"] = {"pool": "exact-admitted-native-provider", "cost_class": cost_class}
        observation = {
            "schema": "provider-observation/v1", "event_id": ("1" if label == "zero" else "2") * 64,
            "provider_id": STAMP["provider"], "model_id": STAMP["model"], "request_id": None,
            "started_at": "2026-11-01T00:00:00Z", "ended_at": "2026-11-01T00:00:01Z",
            "latency_ms": 1000, "http_status": 200, "outcome": "success", "error_class": None,
            "retry_count": 0, "quota": {"status": "unknown", "remaining": None, "reset_at": None},
        }
        if cost is not None:
            observation.update({"usage_cost": cost, "cost_currency": "USD", "cost_source": "provider_reported"})
        stamp["provider_observation"] = observation
        proc = _run(root, stamp)
        assert proc.returncode == 0, proc.stderr
        intake = json.loads((root / "ops/3l0/intake.jsonl").read_text().strip())
        moneyball = json.loads((root / "ops/moneyball/routed-dispatch").joinpath(
            "cost-" + label + ".json").read_text())
        adoption = next(axis for axis in moneyball["axes"] if axis["axis"] == "adoption_cost_inverse")
        results[label] = (intake["provider_observation"], adoption)

    zero_observation, zero_axis = results["zero"]
    unknown_observation, unknown_axis = results["unknown"]
    assert zero_observation["usage_cost"] == 0.0 and zero_observation["cost_source"] == "provider_reported"
    assert "usage_cost" not in unknown_observation
    assert zero_axis["value"] == 10 and zero_axis["evidence_strength"] == "evidenced"
    assert unknown_axis["value"] == 5 and unknown_axis["evidence_strength"] == "unverified"


def test_provider_telemetry_and_research_evidence_are_sanitized_across_existing_surfaces(tmp_path):
    stamp = dict(STAMP)
    stamp["raw_completion"] = "DO_NOT_PERSIST_COMPLETION_SENTINEL"
    stamp["provider_observation"] = {
        "schema": "provider-observation/v1", "event_id": "d" * 64,
        "provider_id": STAMP["provider"], "model_id": STAMP["model"],
        "request_id": "sk-abcdefghijklmnopqrstuv", "started_at": "2026-11-01T00:00:00Z",
        "ended_at": "2026-11-01T00:00:01Z", "latency_ms": 1000,
        "http_status": 200, "outcome": "success", "error_class": None,
        "retry_count": 0, "input_tokens": 7, "output_tokens": 4, "total_tokens": 11,
        "usage_cost": 0.0, "cost_currency": "USD", "cost_source": "provider_reported",
        "quota": {"status": "observed", "remaining": 1234, "unit": "requests",
                  "reset_at": "2026-11-02T00:00:00Z", "source": "private-account-api"},
        "provider_metrics": {"safe.metric": {"value": 2.5}, "Authorization": "Bearer sensitive"},
        "raw_completion": "DO_NOT_PERSIST_COMPLETION_SENTINEL",
    }
    stamp["provider_research"] = {
        "schema": "provider-research-contribution/v1", "task_id": "task-one", "attempt_id": "attempt-1",
        "source_bundle_sha256": "e" * 64, "writer_candidate_id": "candidate-a",
        "verifier_candidate_id": "candidate-b", "stage": "verifier", "stage_status": "completed",
        "verification_status": "cross_provider_supported", "contribution_id": "f" * 64,
        "parent_contribution_id": None, "reference_only": False, "claim_ids": ["claim-1"],
        "claims": [{"claim_id": "claim-1", "text": "A fact with API_KEY=abcdefghijklmnop",
                    "source_ids": ["src-1"], "redactions": 0}],
        "verification": {"overall": "supported", "claims": [
            {"claim_id": "claim-1", "verdict": "supported", "source_ids": ["src-1"]}],
            "status": "cross_provider_supported", "attestation": "untrusted input"},
        "raw_completion": "DO_NOT_PERSIST_COMPLETION_SENTINEL",
    }
    assert _run(tmp_path, stamp).returncode == 0
    three = json.loads((tmp_path / "ops/3l0/intake.jsonl").read_text().strip())
    mb = json.loads((tmp_path / "ops/moneyball/routed-dispatch/test-dispatch-0001.json").read_text())
    exp = json.loads((tmp_path / "experiments/doe/routed-dispatch/records/test-dispatch-0001.json").read_text())
    feed = json.loads((tmp_path / "ops/challenge/desk-feed.json").read_text())
    trav = next(t for t in feed["traversals"] if t["entry"] == "routed-dispatch")
    canonical = json.loads((tmp_path / "experiments/doe/routed-dispatch/stamps/test-dispatch-0001.json").read_text())
    records = [three, mb, exp, trav["provider_usage"][0], canonical]
    for record in records:
        observation = record["provider_observation"]
        assert observation["event_id"] == "d" * 64
        assert observation["request_id"] is None
        assert observation["quota"]["remaining"] is None and observation["quota"]["reset_at"] is None
        assert "Authorization" not in observation.get("provider_metrics", {})
    assert canonical["provider_research"]["claims"][0]["redactions"] == 1
    assert "abcdefghijklmnop" not in canonical["provider_research"]["claims"][0]["text"]
    serialized = json.dumps(records, sort_keys=True)
    assert "DO_NOT_PERSIST_COMPLETION_SENTINEL" not in serialized
    assert "1234" not in serialized
    assert "abcdefghijklmnop" not in serialized
    assert all("provider_research" in record for record in records)

    import pytest
    jsonschema = pytest.importorskip("jsonschema")
    experiment_schema = json.loads((ROOT / "docs/ops/corpus/EXPERIMENT.schema.json").read_text())
    moneyball_schema = json.loads((ROOT / "docs/schemas/moneyball-score.schema.json").read_text())
    jsonschema.Draft202012Validator.check_schema(experiment_schema)
    jsonschema.Draft202012Validator.check_schema(moneyball_schema)
    for schema in (experiment_schema, moneyball_schema):
        assert schema["properties"]["provider_observation"] == {
            "$ref": "#/$defs/provider_observation_v1"}
        assert schema["properties"]["provider_research"] == {
            "$ref": "#/$defs/provider_research_reference_v1"}
    assert experiment_schema["$defs"] == moneyball_schema["$defs"]
    jsonschema.Draft202012Validator(experiment_schema).validate(exp)
    jsonschema.Draft202012Validator(moneyball_schema).validate(mb)


def test_outcome_fill_updates_record_without_duplicates(tmp_path):
    assert _run(tmp_path).returncode == 0
    fill = {"dispatch_id": STAMP["dispatch_id"],
            "outcome_fill": {"first_pass_success": True, "rework_cycles": 0,
                             "dispatch_to_pr_wall_time": 3600,
                             "stalled_action_required": False, "pr": 3369}}
    fill_file = tmp_path / "fill.json"
    fill_file.write_text(json.dumps(fill))
    proc = subprocess.run(
        [sys.executable, str(EMITTER), "--stamp", str(fill_file), "--root", str(tmp_path),
         "--phase", "outcome"], capture_output=True, text=True, cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    exp = json.loads((tmp_path / "experiments/doe/routed-dispatch/records/test-dispatch-0001.json").read_text())
    assert exp["metrics"]["first_pass_success"] is True
    assert exp["metrics"]["pr"] == 3369
    # append-only intakes untouched by the fill
    assert len((tmp_path / "ops/3l0/intake.jsonl").read_text().strip().splitlines()) == 1


def test_score_fill_adds_ates_keys(tmp_path):
    assert _run(tmp_path).returncode == 0
    fill = {"dispatch_id": STAMP["dispatch_id"],
            "score": {"ates_outcome": "PASS", "deterministic_score": 1.0,
                      "judge_score": 0.8, "judge_weight": 0.3,
                      "wrong_commit_penalty": 0.0, "trace_id": "fanout-run-1",
                      "task_fingerprint": "b" * 64, "environment_fingerprint": "c" * 64,
                      "judge_provider": "cohere", "judge_model": "command-a-03-2025",
                      "judge_dispatch_id": "provider-invoke-999"}}
    fill_file = tmp_path / "score.json"
    fill_file.write_text(json.dumps(fill))
    proc = subprocess.run(
        [sys.executable, str(EMITTER), "--stamp", str(fill_file), "--root", str(tmp_path),
         "--phase", "score"], capture_output=True, text=True, cwd=ROOT)
    assert proc.returncode == 0, proc.stderr
    exp = json.loads((tmp_path / "experiments/doe/routed-dispatch/records/test-dispatch-0001.json").read_text())
    m = exp["metrics"]
    assert m["ates_outcome"] == "PASS"
    assert abs(m["net_score"] - (0.7 * 1.0 + 0.3 * 0.8)) < 1e-6
    assert m["judge_provider"] == "cohere"
