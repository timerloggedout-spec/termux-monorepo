"""Gemini typed-decision adapter contract tests; all provider I/O is stubbed."""
import asyncio
import json

import pytest

from deepcli.llm.adapters.gemini import Adapter, _decision_schema
from deepcli.observatory.decide import decide_check, rubric_questions


def _transport(url, headers, payload):
    assert "generateContent" in url
    assert headers["x-goog-api-key"] == "test-key"
    config = payload["generationConfig"]
    assert config["responseMimeType"] == "application/json"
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
