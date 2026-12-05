#!/usr/bin/env python3
"""Emit attributable offline validation metadata; never infer task completion."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]


def receipt(root: Path, artifacts: list[Path], evidence_kind: str = "fake-fixture",
            validation_status: str = "UNKNOWN") -> dict:
    def git(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True).strip()

    def git_raw(*args: str) -> str:
        return subprocess.check_output(["git", "-C", str(root), *args], text=True)

    candidate_sha = git("rev-parse", "HEAD")
    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("clean candidate worktree required for SHA attribution")

    patterns = (
        "integrations/swarms/", "src/advanced_research", "src/swarms_", "src/telemetry.py",
        "llm_api_hub/", "scripts/model_selection_market/", "scripts/ci/research_paper_receipt.py",
        "tests/test_advanced_research", "tests/test_research_", "tests/test_paper_accounting",
        ".github/workflows/research-paper-validation.yml", ".github/workflows/swarms-validation.yml",
        ".github/workflows/continuous-evaluation.yml", "docs/ops/generated/help-wanted-status.json",
        "scripts/telemetry/research_evidence.py", "scripts/provider_quota_managers.py",
        "ops/quota/provider-managers.json", "tests/hub_quota_fixture.py", "tests/test_swarms",
        "tests/test_llm_api_hub_server.py", "tests/test_msm_paper_wallet.py",
        "scripts/ci/repo_gate.py", "scripts/ci/termux_smoke.py",
        "termux-multi-agent/src/__init__.py", "termux-multi-agent/src/telemetry.py",
        "tests/conftest.py",
    )
    tracked = [name for name in git_raw("ls-files", "-z").split("\0") if name]
    sources = {}
    for name in tracked:
        path = root / name
        if name.startswith(patterns) and path.is_file() and not path.is_symlink():
            sources[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    evidence = {}
    artifact_bytes = {}
    for path in artifacts:
        if not path.is_file() or path.is_symlink():
            raise ValueError("evidence artifact must be an existing regular file")
        if path.name in evidence:
            raise ValueError("evidence artifacts must have unique basenames")
        raw = path.read_bytes()
        artifact_bytes[path.name] = raw
        evidence[path.name] = hashlib.sha256(raw).hexdigest()
    if (git("rev-parse", "HEAD") != candidate_sha
            or git("status", "--porcelain", "--untracked-files=all")):
        raise ValueError("candidate worktree changed during receipt generation")
    result = {
        "schema": "research-paper-validation/v1",
        "candidate_sha": candidate_sha,
        "workflow_ref": os.environ.get("GITHUB_WORKFLOW_REF"),
        "workflow_sha": os.environ.get("GITHUB_WORKFLOW_SHA"),
        "actions_run_id": os.environ.get("GITHUB_RUN_ID"),
        "actions_run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
        "execution_environment": "Linux; not native Android evidence",
        "inference": "deterministic fake only",
        "validation_status": validation_status,
        "task_outcome": "UNKNOWN",
        "merged_or_deployed": False,
        "dirty_tracked_files": False,
        "dirty_worktree": False,
        "source_sha256": dict(sorted(sources.items())),
        "artifact_sha256": dict(sorted(evidence.items())),
    }
    result["evidence_kind"] = evidence_kind
    if evidence_kind in {"live-preflight", "live-pilot"}:
        evaluation = next((path for path in artifacts if path.name == "evaluation.json"), None)
        data = {}
        if evaluation:
            try:
                decoded = json.loads(artifact_bytes[evaluation.name].decode("utf-8"))
                if isinstance(decoded, dict):
                    data = decoded
            except (UnicodeError, json.JSONDecodeError):
                pass
        count = data.get("inference_requests_dispatched")
        if data.get("reservation_metrics_status") == "UNAVAILABLE" or type(count) is not int or count < 0:
            count = None
        experiment_status = data.get("status")
        result["experiment_status"] = experiment_status if isinstance(experiment_status, str) and experiment_status else "UNKNOWN"
        block_reason = data.get("reason")
        result["experiment_block_reason"] = block_reason if isinstance(block_reason, str) and block_reason else "UNKNOWN"
        result["inference"] = ("recorded send intents through the shared hub; see evaluation.json"
                               if count is not None and count > 0 else "none established; preflight or blocked")
        result["inference_requests_dispatched"] = count
        result["execution_environment"] = "Linux development experiment; not a deployment or native Android run"
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--evidence-kind", choices=["fake-fixture", "live-preflight", "live-pilot"], default="fake-fixture")
    parser.add_argument("--validation-status", choices=["success", "failure", "cancelled", "UNKNOWN"], default="UNKNOWN")
    args = parser.parse_args()
    resolved_output = args.output.resolve()
    if resolved_output == ROOT or ROOT in resolved_output.parents:
        parser.error("--output must stay outside the attributed worktree")
    for artifact in args.artifact:
        if args.output.resolve() == artifact.resolve() or (
                args.output.exists() and artifact.exists() and os.path.samefile(args.output, artifact)):
            parser.error("--output must not alias an evidence artifact")
    result = receipt(ROOT, args.artifact, args.evidence_kind, args.validation_status)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
