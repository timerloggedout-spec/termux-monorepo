#!/usr/bin/env python3
"""Write dispatch-time provenance for the workflow receipt poster."""
from __future__ import annotations
import argparse, json, os
from pathlib import Path
FIELDS = ("inference_provider", "model", "doe_pool_tournament_arm", "context_available", "routing", "prompt_tool_refs")
def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    stamps = {key: os.environ.get("RECEIPT_" + key.upper(), "").strip() for key in FIELDS}
    missing = [key for key, value in stamps.items() if not value]
    if missing:
        raise SystemExit("missing dispatch-time provenance fields: " + ", ".join(missing))
    payload = {"schema": "workflow-provenance/v1", "workflow": os.environ.get("GITHUB_WORKFLOW", ""),
               "run_id": os.environ.get("GITHUB_RUN_ID", ""), "run_attempt": os.environ.get("GITHUB_RUN_ATTEMPT", ""),
               "stamps": stamps}
    if not all((payload["workflow"], payload["run_id"], payload["run_attempt"])):
        raise SystemExit("GitHub workflow identity is incomplete")
    Path(args.output).write_text(json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")
if __name__ == "__main__":
    main()
