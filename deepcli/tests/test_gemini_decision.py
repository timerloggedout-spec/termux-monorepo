"""Gemini typed-decision adapter contract tests; all provider I/O is stubbed."""
import asyncio
import json

import pytest

from deepcli.llm.adapters.gemini import (
    Adapter, MAX_DECISION_INPUT_CHARS, MAX_DECISION_OUTPUT_TOKENS,
    _decision_schema,
)
from deepcli.observatory.decide import decide_check, rubric_questions
from deepcli.observatory.dispatch import assert_decision_free_only


def _transport(url, headers, payload):
    assert "generateContent" in url
    assert headers["x-goog-api-key"] == "test-key"
    config = payload["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    assert config["maxOutputTokens"] == MAX_DECISION_OUTPUT_TOKENS
    assert "responseJsonSchema" in config
    request = json.loads(payload["contents"][0]["parts"][0]["text"])
    assert request["state"] == "candidate text"
    assert request["questions"]["quality"]["type"] == "score"
    return {
        "modelVersion": "gemini-test",
        "candidates": [{
            "content": {"parts": [{
                "text": json.dumps({"answers": {
                    "quality": {"type": "score", "score": 0.8},
                    "supported": {"type": "noul", "noul": 0.9},
                }})
            }]}
        }],
        "usageMetadata": {"promptTokenCount": 40, "candidatesTokenCount": 9},
    }


def test_gemini_decide_posts_schema_and_parses_typed_answers():
    adapter = Adapter(transport=_transport, api_key="test-key")
    decision = asyncio.run(adapter.decide(
        "candidate text", rubric_questions({"quality": "0..1 quality"})))
    assert decision.model == "gemini-test"
    assert decision.answers == {
        "quality": {"type": "score", "score": 0.8},
        "supported": {"type": "noul", "noul": 0.9},
    }
    assert decision.tokens_in == 40
    assert decision.tokens_out == 9


def test_gemini_schema_supports_choice_score_and_noul():
    schema = _decision_schema({
        "route": {"type": "choice", "criteria": ["allow", "defer"]},
        "quality": {"type": "score"},
        "supported": {"type": "noul"},
    })
    props = schema["properties"]["answers"]["properties"]
    assert props["route"]["properties"]["choice"]["enum"] == ["allow", "defer"]
    assert props["quality"]["properties"]["score"]["type"] == "number"
    assert props["supported"]["properties"]["noul"]["type"] == "number"


def test_gemini_decide_rejects_out_of_range_scores():
    from deepcli.llm.adapters.gemini import _validate_answers

    with pytest.raises(ValueError, match="within 0..1"):
        _validate_answers(
            {"quality": {"type": "score", "score": 1.2}},
            {"quality": {"type": "score"}},
        )


def test_decide_check_marks_gemini_scores_uncalibrated(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    result = asyncio.run(decide_check(
        "candidate text", {"quality": "0..1 quality"},
        transport=_transport, provider="gemini"))
    assert result["ok"] is True
    assert result["role"] == "gemini-decision"
    assert result["provider"] == "gemini"
    assert result["calibration"] == "uncalibrated-model-estimate"
    assert result["scores"] == {"quality": 0.8}
    assert result["supported"] == 0.9


def test_gemini_decide_rejects_extra_answer_fields():
    from deepcli.llm.adapters.gemini import _validate_answers

    with pytest.raises(ValueError, match="invalid shape"):
        _validate_answers(
            {"quality": {"type": "score", "score": 0.8, "extra": "ignored"}},
            {"quality": {"type": "score"}},
        )


def test_gemini_decide_rejects_oversized_input_before_transport():
    def forbidden_transport(*args, **kwargs):
        raise AssertionError("oversized input reached provider transport")

    adapter = Adapter(transport=forbidden_transport, api_key="test-key")
    with pytest.raises(ValueError, match="exceeds"):
        asyncio.run(adapter.decide(
            "x" * (MAX_DECISION_INPUT_CHARS + 1),
            {"quality": {"type": "score"}},
        ))


def test_decision_parse_failure_preserves_provider_usage_and_latency(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")

    def malformed_transport(url, headers, payload):
        return {
            "candidates": [{"content": {"parts": [{"text": "{invalid json"}]}}],
            "usageMetadata": {"promptTokenCount": 73, "candidatesTokenCount": 11},
        }

    result = asyncio.run(decide_check(
        "candidate text", {"quality": "0..1 quality"},
        transport=malformed_transport, provider="gemini"))
    assert result["ok"] is False
    assert result["tokens_in"] == 73
    assert result["tokens_out"] == 11
    assert isinstance(result["latency_ms"], int)


def test_decision_free_only_rejects_unapproved_provider_and_custom_endpoint():
    with pytest.raises(SystemExit, match="outside the approved free-tier"):
        assert_decision_free_only("systemone", "", "", False)
    with pytest.raises(SystemExit, match="custom decision endpoints"):
        assert_decision_free_only("gemini", "", "https://custom.example", False)


def test_decision_free_only_accepts_allowlisted_gemini_models():
    assert_decision_free_only("gemini", "gemini-2.5-flash", "", False)
    assert_decision_free_only("gemini", "gemini-2.0-flash", "", False)


def test_decide_check_records_provider_failure_without_retry(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    calls = []

    def unavailable_transport(*args, **kwargs):
        calls.append(1)
        raise RuntimeError("HTTP 404 generateContent unavailable")

    result = asyncio.run(decide_check(
        "candidate text", {"quality": "0..1 quality"},
        transport=unavailable_transport, provider="gemini"))
    assert result["ok"] is False
    assert "HTTP 404" in result["error"]
    assert result["tokens_in"] is None
    assert result["tokens_out"] is None
    assert len(calls) == 1
