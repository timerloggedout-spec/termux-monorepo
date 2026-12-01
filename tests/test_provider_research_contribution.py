from __future__ import annotations

import hashlib
import json
import threading
from datetime import datetime, timezone

import pytest

from scripts.ops import provider_research_contribution as prc
from llm_api_hub.server import research_providers


SHA = "a" * 64
HEAD = "b" * 40


def _task() -> dict:
    return {
        "schema": prc.TASK_SCHEMA,
        "task_id": "public-research-1",
        "question": "What does the public source say?",
        "acceptance_checks": ["Claims cite supplied source IDs."],
        "data_class": "public",
        "sources": [{"source_id": "src-1", "path": "docs/source.md",
                     "url": "https://example.org/source", "sha256": SHA,
                     "text": "A public source states a bounded fact."}],
        "source_bundle_sha256": "c" * 64,
        "parent_contribution_id": None,
    }


def _response(model: str, content: str, usage: dict | None = None) -> dict:
    result = {"id": "req-123", "model": model,
              "choices": [{"message": {"role": "assistant", "content": content}}]}
    if usage is not None:
        result["usage"] = usage
    return result


def _install_pair_plan(monkeypatch, tmp_path, providers=("cerebras", "groq", "mistral")):
    now = datetime.now(timezone.utc)
    entries = []
    candidates = {}
    for provider in providers:
        model = f"{provider}-test-model"
        candidate_id = f"candidate-{provider}"
        entry = {"provider": provider, "model": model, "pool_candidate_id": candidate_id}
        entries.append(entry)
        candidates[candidate_id] = {"candidate_id": candidate_id, "reference_only": provider == "cerebras"}
    monkeypatch.setattr(prc, "_load_policy_entries", lambda: entries)
    monkeypatch.setattr(prc.runtime_gate, "_load_gate_receipt", lambda: {"test": True})
    monkeypatch.setattr(prc.runtime_gate, "build_report", lambda *a, **kw: {"summary": {"test": True}})
    monkeypatch.setattr(prc.runtime_gate, "find_candidate",
                        lambda candidate_id, provider, model, root: candidates.get(candidate_id))
    monkeypatch.setattr(research_providers, "_validate_entry", lambda *a, **kw: None)
    monkeypatch.setattr(prc, "_credential_configured", lambda _provider: True)
    return now, entries, candidates


def test_load_task_hash_binds_public_source_and_rejects_nonpublic_url(tmp_path):
    task_dir = tmp_path / "docs/ops/provider-research/tasks"
    task_dir.mkdir(parents=True)
    source_dir = tmp_path / "docs"
    source_dir.mkdir(exist_ok=True)
    payload = b"Reviewed public source text.\n"
    source = source_dir / "source.md"
    source.write_bytes(payload)
    doc = {"schema": prc.TASK_SCHEMA, "task_id": "task-one",
           "question": "A bounded question?", "acceptance_checks": ["Use source IDs."],
           "data_class": "public", "sources": [{"source_id": "src-1", "path": "docs/source.md",
           "url": "https://example.org/source", "sha256": hashlib.sha256(payload).hexdigest()}]}
    manifest = task_dir / "task-one.json"
    manifest.write_text(json.dumps(doc))
    loaded = prc.load_task(manifest, tmp_path)
    assert loaded["sources"][0]["sha256"] == hashlib.sha256(payload).hexdigest()
    assert loaded["source_bundle_sha256"] == hashlib.sha256(prc._canonical([
        {"source_id": "src-1", "path": "docs/source.md", "url": "https://example.org/source",
         "sha256": hashlib.sha256(payload).hexdigest()}])).hexdigest()

    for url in ("http://example.org/source", "https://user:pass@example.org/source",
                "https://example.org/source?token=hidden", "https://example.org/source#part",
                "https://127.0.0.1/private", "https://host.local/source", "https://example.org:444/source"):
        doc["sources"][0]["url"] = url
        manifest.write_text(json.dumps(doc))
        with pytest.raises(prc.ContributionError, match="source_reference_invalid"):
            prc.load_task(manifest, tmp_path)


def test_source_url_validation_rejects_control_and_malformed_host():
    assert prc._public_source_url("https://docs.example.org/public/path")
    assert not prc._public_source_url("https://example..org/path")
    assert not prc._public_source_url("https://example.org/white space")
    assert not prc._public_source_url("https://example.org\\@evil.org/path")


def test_author_claims_are_structured_and_secret_shaped_text_is_redacted():
    raw = json.dumps({"claims": [{"claim_id": "claim-1",
                                    "text": "The source says API_KEY=abcdefghijklmnop.",
                                    "source_ids": ["src-1"]}]})
    claims = prc._parse_author(raw, {"src-1"})
    assert claims[0]["redactions"] == 1
    assert "abcdefghijklmnop" not in claims[0]["text"]
    assert claims[0]["source_ids"] == ["src-1"]
    with pytest.raises(prc.ContributionError, match="invalid_research_output"):
        prc._parse_author('{"claims":[],"extra":"no"}', {"src-1"})


def test_verifier_requires_complete_claim_id_coverage_and_cross_provider_support():
    claims = [{"claim_id": "claim-1", "text": "Supported statement.",
               "source_ids": ["src-1"], "redactions": 0}]
    result = prc._parse_verifier(json.dumps({"overall": "supported", "claims": [
        {"claim_id": "claim-1", "verdict": "supported", "source_ids": ["src-1"]}]}),
        claims, {"src-1"})
    assert result["status"] == "cross_provider_supported"
    assert result["attestation"].startswith("none;")
    with pytest.raises(prc.ContributionError, match="invalid_research_output"):
        prc._parse_verifier('{"overall":"supported","claims":[]}', claims, {"src-1"})


def test_usage_and_quota_unknowns_are_not_inferred():
    observed = prc._usage_from_response({"usage": {"prompt_tokens": 4, "completion_tokens": 3,
                                                    "total_tokens": 7, "cost": 0.0, "currency": "USD"}})
    assert observed["input_tokens"] == 4 and observed["output_tokens"] == 3
    assert observed["usage_cost"] == 0.0 and observed["cost_source"] == "provider_reported"
    assert observed["cost_currency"] == "USD"
    assert prc._observed_cost_class(observed) == "free-tier"
    unknown = prc._usage_from_response({"usage": {"prompt_tokens": True, "cost": "0"}})
    assert unknown["input_tokens"] is None and unknown["usage_cost"] is None
    assert unknown["cost_source"] == "unknown"
    assert prc._observed_cost_class(unknown) == "unknown"


def test_provider_call_records_failure_once_without_retry_or_private_quota(monkeypatch):
    calls = []

    def fail(*args, **kwargs):
        calls.append((args, kwargs))
        raise research_providers.ProviderAdmissionError(429, "rate limited", "upstream_rate_limited", "12")

    monkeypatch.setattr(research_providers, "complete", fail)
    _, event = prc._call("groq", "model-x", [], task_id="task-x", attempt_id="attempt-x", stage="author")
    assert len(calls) == 1
    assert event["outcome"] == "failure" and event["error_class"] == "upstream_rate_limited"
    assert event["retry_count"] == 0 and event["retry_after_seconds"] == 12
    assert event["quota"] == {"status": "unknown", "remaining": None, "unit": None,
                              "reset_at": None, "source": "not_observed_on_chat_completion_response"}


def test_planner_selects_one_exact_eligible_distinct_provider_pair_and_retains_reference_only(monkeypatch, tmp_path):
    now, _, _ = _install_pair_plan(monkeypatch, tmp_path)
    plan = prc.plan_next_unit(_task(), root=tmp_path, now=now)
    assert plan["status"] == "ready"
    assert plan["writer"]["provider"] == "cerebras"
    assert plan["verifier"]["provider"] == "groq"
    assert plan["writer"]["reference_only"] is True
    assert plan["max_provider_calls"] == 2 and plan["automatic_retries"] == 0


def test_planner_skips_attempted_pair_and_stops_when_all_pairs_attempted(monkeypatch, tmp_path):
    now, _, _ = _install_pair_plan(monkeypatch, tmp_path)
    task = _task()
    directory = tmp_path / "experiments/doe/routed-dispatch/stamps"
    directory.mkdir(parents=True)

    def save_pair(writer, verifier, name):
        (directory / f"{name}.json").write_text(json.dumps({"provider_research": {
            "task_id": task["task_id"], "source_bundle_sha256": task["source_bundle_sha256"],
            "writer_candidate_id": f"candidate-{writer}",
            "verifier_candidate_id": f"candidate-{verifier}"}}))

    first = prc.plan_next_unit(task, root=tmp_path, now=now)
    assert (first["writer"]["provider"], first["verifier"]["provider"]) == ("cerebras", "groq")
    save_pair("cerebras", "groq", "one")
    second = prc.plan_next_unit(task, root=tmp_path, now=now)
    assert (second["writer"]["provider"], second["verifier"]["provider"]) == ("groq", "mistral")
    save_pair("groq", "mistral", "two")
    save_pair("mistral", "cerebras", "three")
    final = prc.plan_next_unit(task, root=tmp_path, now=now)
    assert final["status"] == "blocked"
    assert final["reason"] == "all_eligible_pairs_already_attempted"
    assert final["provider_calls_enabled"] is False


def test_blocked_preflight_never_invokes_a_provider(monkeypatch, tmp_path):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: HEAD)
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: {
        "status": "blocked", "reason": "no_independent_eligible_pair", "provider_calls_enabled": False})
    monkeypatch.setattr(research_providers, "complete", lambda *a, **kw: pytest.fail("provider called"))
    result = prc.run_contribution(_task(), root=tmp_path, head_sha=HEAD, execute=True)
    assert result["status"] == "blocked" and result["provider_calls"] == 0


def test_missing_provider_credentials_block_preflight_without_reading_or_calling(monkeypatch, tmp_path):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: HEAD)
    credential_check = prc._credential_configured
    now, _, _ = _install_pair_plan(monkeypatch, tmp_path, providers=("groq", "mistral"))
    monkeypatch.setattr(prc, "_credential_configured", credential_check)
    for provider in ("groq", "mistral"):
        for variable in research_providers.ENDPOINTS[provider][1]:
            monkeypatch.delenv(variable, raising=False)
        assert prc._credential_configured(provider) is False
    monkeypatch.setattr(research_providers, "complete", lambda *a, **kw: pytest.fail("provider called"))
    result = prc.run_contribution(_task(), root=tmp_path, head_sha=HEAD, execute=True, now=now)
    assert result["status"] == "blocked" and result["provider_calls"] == 0


def test_dry_run_needs_no_head_sha_but_execution_does(monkeypatch, tmp_path):
    plan = {"status": "ready", "writer": {"provider": "groq", "model": "model-a"},
            "verifier": {"provider": "mistral", "model": "model-b"}}
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: dict(plan))
    dry = prc.run_contribution(_task(), root=tmp_path, execute=False)
    assert dry["status"] == "planned" and dry["provider_calls"] == 0
    calls = []
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: calls.append(1) or dict(plan))
    blocked = prc.run_contribution(_task(), root=tmp_path, execute=True)
    assert blocked["reason"] == "exact_head_sha_required" and blocked["provider_calls"] == 0
    assert calls == []


def test_execution_rejects_sha_that_does_not_match_checkout(monkeypatch, tmp_path):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: "c" * 40)
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: pytest.fail("planner called"))
    monkeypatch.setattr(research_providers, "complete", lambda *a, **kw: pytest.fail("provider called"))
    result = prc.run_contribution(_task(), root=tmp_path, head_sha=HEAD, execute=True)
    assert result["reason"] == "head_sha_does_not_match_checkout" and result["provider_calls"] == 0


def test_execute_is_two_sequential_distinct_provider_calls_and_stamps_only_structured_evidence(monkeypatch, tmp_path):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: HEAD)
    task = _task()
    plan = {"status": "ready", "task_id": task["task_id"], "source_bundle_sha256": task["source_bundle_sha256"],
            "writer": {"provider": "groq", "model": "model-a", "candidate_id": "candidate-a",
                       "reference_only": False},
            "verifier": {"provider": "mistral", "model": "model-b", "candidate_id": "candidate-b",
                         "reference_only": True}}
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: plan)
    sequence = []

    def complete(provider, model, payload, timeout):
        sequence.append((provider, model, payload))
        if provider == "groq":
            content = json.dumps({"claims": [{"claim_id": "claim-1", "text": "Supported public fact.",
                                                "source_ids": ["src-1"]}]})
            return _response(model, content, {"prompt_tokens": 8, "completion_tokens": 5, "total_tokens": 13})
        content = json.dumps({"overall": "supported", "claims": [
            {"claim_id": "claim-1", "verdict": "supported", "source_ids": ["src-1"]}]})
        return _response(model, content, {"prompt_tokens": 10, "completion_tokens": 2, "total_tokens": 12})

    monkeypatch.setattr(research_providers, "complete", complete)
    stamps = []
    monkeypatch.setattr(prc, "_write_stamp", lambda **kwargs: stamps.append(kwargs))
    result = prc.run_contribution(task, root=tmp_path, head_sha=HEAD, execute=True)
    assert result["status"] == "completed" and result["provider_calls"] == 2
    assert [item[0] for item in sequence] == ["groq", "mistral"]
    assert all(item[2]["temperature"] == 0 and item[2]["stream"] is False for item in sequence)
    assert len(stamps) == 2
    assert all(stamp["verification_status"] == "cross_provider_supported" for stamp in stamps)
    assert all(stamp["event"]["retry_count"] == 0 for stamp in stamps)
    assert all(stamp["event"]["quota"]["remaining"] is None for stamp in stamps)
    assert stamps[1]["claims"][0]["text"] == "Supported public fact."
    assert stamps[0]["stage"] == "author" and stamps[1]["stage"] == "verifier"


def test_concurrent_same_task_execution_is_serialized(monkeypatch, tmp_path):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: HEAD)
    task = _task()
    plan = {"status": "ready", "task_id": task["task_id"], "source_bundle_sha256": task["source_bundle_sha256"],
            "writer": {"provider": "groq", "model": "model-a", "candidate_id": "candidate-a"},
            "verifier": {"provider": "mistral", "model": "model-b", "candidate_id": "candidate-b"}}
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: dict(plan))
    started, resume = threading.Event(), threading.Event()
    calls = []

    def complete(provider, model, *args, **kwargs):
        calls.append(provider)
        if provider == "groq":
            started.set()
            assert resume.wait(timeout=5)
            return _response(model, json.dumps({"claims": [{"claim_id": "claim-1", "text": "Fact.",
                                                               "source_ids": ["src-1"]}]}))
        return _response(model, json.dumps({"overall": "supported", "claims": [
            {"claim_id": "claim-1", "verdict": "supported", "source_ids": ["src-1"]}]}))

    monkeypatch.setattr(research_providers, "complete", complete)
    monkeypatch.setattr(prc.stamp_fanout, "emit", lambda *a, **kw: {"emitted": True})
    first_result = []
    worker = threading.Thread(target=lambda: first_result.append(
        prc.run_contribution(task, root=tmp_path, head_sha=HEAD, execute=True)))
    worker.start()
    assert started.wait(timeout=5)
    second = prc.run_contribution(task, root=tmp_path, head_sha=HEAD, execute=True)
    assert second["status"] == "blocked" and second["reason"] == "contribution_pair_in_progress"
    assert second["provider_calls"] == 0
    resume.set()
    worker.join(timeout=5)
    assert not worker.is_alive()
    assert first_result[0]["status"] == "completed" and first_result[0]["provider_calls"] == 2
    assert calls == ["groq", "mistral"]


def test_malformed_author_output_stops_after_one_call_and_records_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: HEAD)
    task = _task()
    plan = {"status": "ready", "task_id": task["task_id"], "source_bundle_sha256": task["source_bundle_sha256"],
            "writer": {"provider": "groq", "model": "model-a", "candidate_id": "candidate-a"},
            "verifier": {"provider": "mistral", "model": "model-b", "candidate_id": "candidate-b"}}
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: plan)
    calls = []
    monkeypatch.setattr(research_providers, "complete", lambda provider, model, *a, **kw:
                        calls.append(provider) or _response(model, "not json"))
    stamps = []
    monkeypatch.setattr(prc, "_write_stamp", lambda **kwargs: stamps.append(kwargs))
    result = prc.run_contribution(task, root=tmp_path, head_sha=HEAD, execute=True)
    assert result["status"] == "failed" and result["reason"] == "invalid_research_output"
    assert result["provider_calls"] == 1 and calls == ["groq"]
    assert len(stamps) == 1 and stamps[0]["stage_status"] == "failed"


def test_reported_nonzero_author_cost_stops_before_verifier(monkeypatch, tmp_path):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: HEAD)
    task = _task()
    plan = {"status": "ready", "task_id": task["task_id"], "source_bundle_sha256": task["source_bundle_sha256"],
            "writer": {"provider": "groq", "model": "model-a", "candidate_id": "candidate-a"},
            "verifier": {"provider": "mistral", "model": "model-b", "candidate_id": "candidate-b"}}
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: plan)
    calls = []

    def complete(provider, model, *args, **kwargs):
        calls.append(provider)
        return _response(model, '{"claims":[]}', {"cost": 0.01, "currency": "USD"})

    monkeypatch.setattr(research_providers, "complete", complete)
    stamps = []
    monkeypatch.setattr(prc.stamp_fanout, "emit", lambda stamp, root, head_sha: stamps.append(stamp))
    result = prc.run_contribution(task, root=tmp_path, head_sha=HEAD, execute=True)
    assert result["status"] == "failed" and result["reason"] == "reported_nonzero_cost"
    assert calls == ["groq"] and result["provider_calls"] == 1
    assert stamps[0]["provider_observation"]["error_class"] == "reported_nonzero_cost"
    assert stamps[0]["quota"]["cost_class"] == "metered"


@pytest.mark.parametrize("failing_stage,expected_calls", [("author", 1), ("verifier", 2)])
def test_stamp_emission_failure_preserves_provider_call_count(monkeypatch, tmp_path, failing_stage, expected_calls):
    monkeypatch.setattr(prc, "_checkout_head_sha", lambda _root: HEAD)
    task = _task()
    plan = {"status": "ready", "task_id": task["task_id"], "source_bundle_sha256": task["source_bundle_sha256"],
            "writer": {"provider": "groq", "model": "model-a", "candidate_id": "candidate-a"},
            "verifier": {"provider": "mistral", "model": "model-b", "candidate_id": "candidate-b"}}
    monkeypatch.setattr(prc, "plan_next_unit", lambda *a, **kw: dict(plan))

    def complete(provider, model, *args, **kwargs):
        if provider == "groq":
            if failing_stage == "author":
                return _response(model, "not json")
            return _response(model, json.dumps({"claims": [{"claim_id": "claim-1", "text": "Fact.",
                                                               "source_ids": ["src-1"]}]}))
        return _response(model, json.dumps({"overall": "supported", "claims": [
            {"claim_id": "claim-1", "verdict": "supported", "source_ids": ["src-1"]}]}))

    monkeypatch.setattr(research_providers, "complete", complete)
    emitted = []

    def fail_selected_stage(**kwargs):
        emitted.append(kwargs["stage"])
        if kwargs["stage"] == failing_stage:
            raise OSError("untrusted storage detail must not be returned")

    monkeypatch.setattr(prc, "_write_stamp", fail_selected_stage)
    result = prc.run_contribution(task, root=tmp_path, head_sha=HEAD, execute=True)
    assert result["status"] == "failed" and result["reason"] == "evidence_write_failed"
    assert result["provider_calls"] == expected_calls
    assert emitted == (["author"] if failing_stage == "author" else ["author", "verifier"])
