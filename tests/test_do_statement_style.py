"""Offline regression tests for action-first commit-subject validation."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
CHECKER = ROOT / "scripts" / "ci" / "check_do_statement_style.py"
VALID_VERBS = ("stabilize", "harden", "revise", "omit", "fail", "unify")


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args], cwd=repo, check=True, capture_output=True, text=True,
    )
    return result.stdout.strip()


def _run_gate(subject: str) -> subprocess.CompletedProcess[str]:
    with TemporaryDirectory(prefix="do-style-") as directory:
        repo = Path(directory)
        subprocess.run(["git", "init", "--quiet"], cwd=repo, check=True)
        _git(repo, "config", "user.name", "Offline test")
        _git(repo, "config", "user.email", "offline-test@example.invalid")
        _git(repo, "commit", "--allow-empty", "--quiet", "-m", "create baseline")
        before = _git(repo, "rev-parse", "HEAD")
        _git(repo, "commit", "--allow-empty", "--quiet", "-m", subject)
        after = _git(repo, "rev-parse", "HEAD")

        event_path = repo / "event.json"
        event_path.write_text(
            json.dumps({"before": before, "after": after}), encoding="utf-8",
        )
        env = os.environ.copy()
        env.update({
            "GITHUB_EVENT_NAME": "push",
            "GITHUB_EVENT_PATH": str(event_path),
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        return subprocess.run(
            [sys.executable, "-B", str(CHECKER)], cwd=repo, env=env,
            check=False, capture_output=True, text=True,
        )


def test_checker_accepts_valid_action_verbs_from_pr_history() -> None:
    for verb in VALID_VERBS:
        result = _run_gate(f"fix(test): {verb} task admission")
        assert result.returncode == 0, f"{verb}: {result.stdout}{result.stderr}"


def test_checker_still_rejects_a_noun_description() -> None:
    result = _run_gate("fix(test): stabilization of task admission")
    assert result.returncode == 1
    assert "requires an imperative action verb" in result.stdout
