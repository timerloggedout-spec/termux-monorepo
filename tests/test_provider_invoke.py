import json
from pathlib import Path

import pytest

from scripts.ops import provider_invoke
from llm_api_hub.server import research_providers


def _prompt_file(tmp_path: Path) -> Path:
    path = tmp_path / "prompt.md"
    path.write_text("bounded synthetic test prompt", encoding="utf-8")
    return path


def _verdict(capsys):
    line = next(line for line in capsys.readouterr().out.splitlines()
                if line.startswith("INVOKE_VERDICT "))
    return json.loads(line.split(" ", 1)[1])


def test_inference_requires_exact_model_and_never_calls_runtime(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("INVOKE_MODEL", raising=False)
    calls = []
    monkeypatch.setattr(provider_invoke.research_providers, "complete", lambda *a, **k: calls.append((a, k)))
    rc = provider_invoke.main([
        "--provider", "openrouter", "--prompt-file", str(_prompt_file(tmp_path)),
        "--out", str(tmp_path / "out.md"),
    ])
    assert rc == 0
    assert _verdict(capsys)["diagnosis"] == "exact_model_required"
    assert calls == []


def test_openrouter_invoke_uses_one_exact_zero_price_no_fallback_request(monkeypatch, tmp_path, capsys):
    model = "liquid/lfm-3-1.7b:free"
    calls = []

    def complete(provider, got_model, payload, timeout):
        calls.append((provider, got_model, payload, timeout))
        return {"model": got_model, "choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(provider_invoke.research_providers, "complete", complete)
    output = tmp_path / "out.md"
    rc = provider_invoke.main([
        "--provider", "openrouter", "--model", model,
        "--prompt-file", str(_prompt_file(tmp_path)), "--out", str(output),
    ])
    verdict = _verdict(capsys)
    assert rc == 0 and verdict["ok"] is True and verdict["model"] == model
    assert len(calls) == 1
    provider, got_model, payload, timeout = calls[0]
    assert provider == "openrouter" and got_model == model and timeout == 90
    assert payload["model"] == model
    assert payload["provider"]["allow_fallbacks"] is False
    assert payload["provider"]["require_parameters"] is True
    assert payload["provider"]["max_price"] == {
        "prompt": 0, "completion": 0, "request": 0, "image": 0,
    }
    assert output.read_text(encoding="utf-8") == "ok"


def test_provider_failure_does_not_retry_or_substitute_model(monkeypatch, tmp_path, capsys):
    calls = []
    exact = "liquid/lfm-3-1.7b:free"

    def fail(provider, model, payload, timeout):
        calls.append((provider, model, payload["model"], timeout))
        raise research_providers.ProviderAdmissionError(404, "not available", "upstream_error")

    monkeypatch.setattr(provider_invoke.research_providers, "complete", fail)
    rc = provider_invoke.main([
        "--provider", "openrouter", "--model", exact,
        "--prompt-file", str(_prompt_file(tmp_path)), "--out", str(tmp_path / "out.md"),
    ])
    verdict = _verdict(capsys)
    assert rc == 0 and verdict["ok"] is False and verdict["model"] == exact
    assert verdict["diagnosis"] == "upstream_error"
    assert calls == [("openrouter", exact, exact, 90)]
