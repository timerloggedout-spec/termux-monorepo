"""Harness adapter + census marker tests (QUE #5261).

The marker failure of record (#5151 correction c.6823683769):
sealion/cohere/baseten = tool_call_seen TRUE, roundtrip_ok FALSE,
marker_not_reported. Rule: observability before protocol change
(#5151 c.6823803091) — the census row now carries the final reply
excerpt + marker_state; the Cohere v2 adapter fix (document id) is
the prime-suspect protocol correction.

Run: python3 -m pytest tests/test_build_arm_harness.py
"""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "scripts" / "ops"))
import build_arm_census as census  # noqa: E402
import build_arm_harness as harness  # noqa: E402

ROOT = Path(__file__).parent.parent
CALL = {"id": "call-1", "name": "read_file",
        "arguments": {"path": "ops/dispatch/build-arms.json"}}


def _arm(protocol):
    return {"arm_id": "fixture-arm", "model": "fixture-model",
            "endpoint": {"provider": "fixture", "protocol": protocol}}


def test_cohere_v2_tool_result_document_carries_id():
    messages = []
    reply = {"content": None, "tool_calls": [CALL]}
    harness.append_assistant_and_results(
        messages, _arm("cohere-v2"), reply, [(CALL, "build-arms/v1")])
    tool_msg = messages[-1]
    assert tool_msg["role"] == "tool"
    block = tool_msg["content"][0]
    assert block["type"] == "document"
    # The fix: Cohere v2 drops document blocks without an id.
    assert block["document"]["id"] == "doc-call-1"
    assert block["document"]["data"] == "build-arms/v1"


def test_openai_tool_result_shape_unchanged():
    messages = []
    reply = {"content": None, "tool_calls": [CALL]}
    harness.append_assistant_and_results(
        messages, _arm("openai"), reply, [(CALL, "build-arms/v1")])
    assert messages[-1] == {"role": "tool", "tool_call_id": "call-1",
                            "content": "build-arms/v1"}


def _census_with_final(monkeypatch, final_text):
    arm = {"arm_id": "fixture-arm", "model": "fixture-model",
           "budget": {"class": "free-tier"}, "status": "candidate",
           "endpoint": {"provider": "fixture", "protocol": "openai",
                        "secret_env": "FIXTURE_ARM_KEY"}}
    monkeypatch.setenv("FIXTURE_ARM_KEY", "fixture")
    replies = iter([
        {"content": "OK", "tool_calls": [], "usage": {}},          # invoke
        {"content": None, "tool_calls": [CALL], "usage": {}},      # loop
        {"content": final_text, "tool_calls": [], "usage": {}},    # final
    ])
    monkeypatch.setattr(harness, "chat_once",
                        lambda a, m, t, max_tokens=2048: next(replies))
    return census.census_http_arm(arm, ROOT)


def test_census_marker_exact_reports_and_is_eligible(monkeypatch):
    row = _census_with_final(monkeypatch, "build-arms/v1")
    loop = row["checks"]["agent_loop"]
    assert row["verdict"] == "eligible"
    assert loop["roundtrip_ok"] is True
    assert loop["marker_state"] == "exact"
    assert loop["final_reply_excerpt"] == "build-arms/v1"


def test_census_marker_contained_is_observable_not_eligible(monkeypatch):
    row = _census_with_final(
        monkeypatch, "The schema value is `build-arms/v1`.")
    loop = row["checks"]["agent_loop"]
    assert row["verdict"] == "failed"
    assert loop["marker_state"] == "contained"
    assert "build-arms/v1" in loop["final_reply_excerpt"]


def test_census_marker_empty_and_absent_are_distinguishable(monkeypatch):
    empty = _census_with_final(monkeypatch, "")
    assert empty["checks"]["agent_loop"]["marker_state"] == "empty"
    absent = _census_with_final(monkeypatch, "I could not read the file.")
    loop = absent["checks"]["agent_loop"]
    assert loop["marker_state"] == "absent"
    assert loop["final_reply_excerpt"] == "I could not read the file."


def test_malformed_cadence_shapes_fail_closed_without_raising():
    shapes = [
        None,
        [],
        {"schema": "pool-cadence/v1", "census": ["bad"], "sources": ["bad"],
         "ledger_read": ["bad"], "pool": ["bad"], "arms": None},
    ]
    for shape in shapes:
        allowed, reason = harness.cadence_gate(
            "baseten-gpt-oss", shape,
            registry_path=ROOT / "ops" / "dispatch" / "build-arms.json",
            census_source_path=ROOT / "ops" / "que" / "feeds" / "arm-census.json",
            quota_registry_path=ROOT / "ops" / "quota" / "registry.json",
        )
        assert allowed is False
        assert reason.startswith("quota_unknown:")


def test_checked_in_stale_pool_projection_is_not_selectable():
    cadence = harness.load_cadence(ROOT / "ops" / "que" / "feeds" / "pool-cadence.json")
    allowed, reason = harness.cadence_gate(
        "baseten-gpt-oss", cadence,
        registry_path=ROOT / "ops" / "dispatch" / "build-arms.json",
        census_source_path=ROOT / "ops" / "que" / "feeds" / "arm-census.json",
        quota_registry_path=ROOT / "ops" / "quota" / "registry.json",
    )
    assert allowed is False
    assert "quota_unknown" in reason
    assert "ledger_snapshot_unavailable_or_stale" in reason


def test_endpoint_gate_denial_prevents_provider_post(monkeypatch):
    arm = {"arm_id": "fixture-arm", "model": "fixture-model",
           "budget": {"class": "free-tier"},
           "endpoint": {"provider": "fixture", "protocol": "openai",
                        "secret_env": "FIXTURE_ARM_KEY",
                        "url": "https://fixture.example/chat/completions"}}
    monkeypatch.setenv("FIXTURE_ARM_KEY", "synthetic-credential")
    monkeypatch.setattr(harness, "arm_proof_denial", lambda _arm: None)

    class DeniedGuard:
        def authorize(self, _arm):
            return "work_item_unverified"

    def forbidden_urlopen(*_args, **_kwargs):
        raise AssertionError("denied gate reached provider transport")

    monkeypatch.setattr(harness.urllib.request, "urlopen", forbidden_urlopen)
    with pytest.raises(harness.ArmFailure, match="#5587 endpoint gate HOLD"):
        harness.http_chat(arm, {"model": "fixture-model"}, request_guard=DeniedGuard())


def test_openrouter_payload_forbids_fallback_and_sets_every_price_ceiling_to_zero(monkeypatch):
    arm = {"arm_id": "openrouter-fixture", "model": "fixture/model:free",
           "budget": {"class": "free-tier"},
           "endpoint": {"provider": "openrouter", "protocol": "openai",
                        "secret_env": "OPENROUTER_API_KEY",
                        "url": "https://openrouter.ai/api/v1/chat/completions"}}
    monkeypatch.setenv("OPENROUTER_API_KEY", "synthetic-credential")
    monkeypatch.setattr(harness, "arm_proof_denial", lambda _arm: None)

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"choices":[]}'

    requests = []
    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        return FakeResponse()

    monkeypatch.setattr(harness.urllib.request, "urlopen", fake_urlopen)
    status, _ = harness.http_chat(
        arm, {"model": arm["model"], "messages": [{"role": "user", "content": "synthetic"}]}
    )

    assert status == 200
    assert len(requests) == 1
    request, _ = requests[0]
    payload = json.loads(request.data.decode("utf-8"))
    assert request.get_method() == "POST"
    assert payload["provider"]["allow_fallbacks"] is False
    assert payload["provider"]["require_parameters"] is True
    assert payload["provider"]["max_price"] == {
        "prompt": 0, "completion": 0, "request": 0, "image": 0
    }


def test_agent_loop_passes_guard_to_each_provider_post(monkeypatch):
    arm = {"arm_id": "fixture-arm", "model": "fixture-model",
           "budget": {"class": "free-tier"},
           "endpoint": {"provider": "fixture", "protocol": "openai",
                        "secret_env": "FIXTURE_ARM_KEY",
                        "url": "https://fixture.example/chat/completions"}}
    monkeypatch.setenv("FIXTURE_ARM_KEY", "synthetic-credential")
    monkeypatch.setattr(harness, "arm_proof_denial", lambda _arm: None)
    replies = iter([
        {"choices": [{"message": {"content": None, "tool_calls": [
            {"id": "call-1", "function": {"name": "list_files",
                                             "arguments": '{"path":"."}'}}
        ]}}]},
        {"choices": [{"message": {"content": "done", "tool_calls": []}}], "usage": {}},
    ])

    class FakeResponse:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(next(replies)).encode("utf-8")

    transport_calls = []

    def fake_urlopen(request, timeout):
        transport_calls.append((request, timeout))
        return FakeResponse()

    monkeypatch.setattr(harness.urllib.request, "urlopen", fake_urlopen)

    class AllowedGuard:
        def __init__(self):
            self.authorized = []

        def authorize(self, candidate):
            self.authorized.append(candidate["arm_id"])
            return None

    guard = AllowedGuard()
    result = harness.run_agent_loop(arm, "synthetic task", ROOT, 2, request_guard=guard)

    assert result["status"] == "completed"
    assert len(transport_calls) == 2
    assert guard.authorized == ["fixture-arm", "fixture-arm"]


def test_5587_public_usage_projection_withholds_provider_consumption():
    usage = {"status": "measured", "tokens_in": 123, "tokens_out": 45,
             "cost": 0, "latency_ms": 250, "retries": 0}

    assert harness.public_usage_projection("5587", usage) == {"status": "not_established"}
    assert harness.public_usage_projection(5176, usage) is usage
