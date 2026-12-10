import json
import sys

from scripts.ops import provider_invoke


def test_invoke_holds_before_provider_resolution_without_exact_proof(monkeypatch, tmp_path, capsys):
    prompt = tmp_path / "prompt.md"
    prompt.write_text("test prompt", encoding="utf-8")
    monkeypatch.setenv("INVOKE_MODEL", "model-a")
    monkeypatch.setenv("INVOKE_ACCOUNT_REF", "acct-1")
    monkeypatch.setattr(sys, "argv", [
        "provider_invoke.py", "--provider", "cohere", "--prompt-file", str(prompt),
        "--quota-proof", str(tmp_path / "missing.json"),
    ])
    monkeypatch.setattr(provider_invoke, "resolve_provider",
                        lambda _provider: (_ for _ in ()).throw(AssertionError("resolved despite hold")))
    monkeypatch.setattr(provider_invoke, "http_json",
                        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("network call despite hold")))

    assert provider_invoke.main() == 0
    line = capsys.readouterr().out.strip()
    assert line.startswith("INVOKE_VERDICT ")
    verdict = json.loads(line.removeprefix("INVOKE_VERDICT "))
    assert verdict["model"] == "model-a"
    assert verdict["diagnosis"] == "held: quota_proof_missing"
