import json
import subprocess

import pytest

from scripts.certifications import run_unit


def test_runner_requires_exact_model_before_starting_steps(tmp_path, monkeypatch):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"cert": "test", "unit": "unit", "steps": []}), encoding="utf-8")
    calls = []
    monkeypatch.setattr(run_unit.subprocess, "run", lambda *a, **k: calls.append((a, k)))
    with pytest.raises(SystemExit) as exc:
        run_unit.main(["--manifest", str(manifest), "--out", str(tmp_path / "out")])
    assert exc.value.code == 2
    assert calls == []


def test_runner_passes_exact_model_and_does_not_retry_failed_step(tmp_path, monkeypatch, capsys):
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({
        "cert": "test", "unit": "unit",
        "steps": [{"id": "lesson-1", "title": "Lesson one"}],
    }), encoding="utf-8")
    monkeypatch.setattr(run_unit, "INVOKE", tmp_path / "provider_invoke.py")
    calls = []

    def run(command, **kwargs):
        calls.append((command, kwargs))
        return subprocess.CompletedProcess(
            command, 0,
            stdout='INVOKE_VERDICT {"provider":"cohere","model":"command-test","ok":false,"http":404}\n',
            stderr="",
        )

    monkeypatch.setattr(run_unit.subprocess, "run", run)
    rc = run_unit.main([
        "--manifest", str(manifest), "--provider", "cohere", "--model", "command-test",
        "--out", str(tmp_path / "out"),
    ])
    assert rc == 1
    assert len(calls) == 1
    assert calls[0][0][calls[0][0].index("--model") + 1] == "command-test"
    stamp = json.loads((tmp_path / "out" / "unit-manifest.json").read_text(encoding="utf-8"))
    assert stamp["model"] == "command-test"
    assert '"failures": 1' in capsys.readouterr().out
