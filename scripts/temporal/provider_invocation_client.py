#!/usr/bin/env python3
"""Start one admission-gated provider workflow and its bounded worker."""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
from pathlib import Path
from uuid import uuid4

from temporalio.client import Client

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from scripts.temporal.provider_invocation_workflow import ProviderInvocationWorkflow

TASK_QUEUE = "provider-invocation"
_SAFE_WORKFLOW_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/_-]{0,255}$")


def _read_object(path: str, label: str) -> dict:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{label} must be a JSON object")
    return value


async def _run(args: argparse.Namespace) -> int:
    request = _read_object(args.request_file, "provider request")
    correlation = _read_object(args.correlation_file, "correlation") if args.correlation_file else {}
    workflow_id = args.workflow_id or f"provider-invocation/{uuid4().hex}"
    if not _SAFE_WORKFLOW_ID.fullmatch(workflow_id):
        raise ValueError("workflow_id must be a bounded identifier")

    client = await Client.connect(args.address, namespace=args.namespace)
    handle = await client.start_workflow(
        ProviderInvocationWorkflow.run,
        args=[request, correlation, args.execute],
        id=workflow_id,
        task_queue=args.task_queue,
    )
    worker_path = Path(__file__).resolve().with_name("provider_invocation_worker.py")
    process = await asyncio.create_subprocess_exec(
        sys.executable,
        str(worker_path),
        "--address", args.address,
        "--namespace", args.namespace,
        "--task-queue", args.task_queue,
        "--exit-on-complete", workflow_id,
        stdout=asyncio.subprocess.DEVNULL,
    )
    try:
        result = await asyncio.wait_for(handle.result(), timeout=args.timeout_seconds)
    except asyncio.TimeoutError:
        if process.returncode is None:
            process.terminate()
        await process.wait()
        print(json.dumps({
            "workflow_id": workflow_id,
            "state": "pending_or_unknown",
            "detail": "Temporal Activity timeout and workflow history carry reconciliation evidence",
        }, sort_keys=True), file=sys.stderr)
        return 2
    try:
        await asyncio.wait_for(process.wait(), timeout=15)
    except asyncio.TimeoutError:
        process.terminate()
        await process.wait()
    if args.emit_observation_jsonl:
        print(json.dumps(result["observation"], sort_keys=True))
    elif args.emit_ates_event_jsonl:
        if result.get("ates_event") is not None:
            print(json.dumps(result["ates_event"], sort_keys=True))
    else:
        print(json.dumps({
            "workflow_id": workflow_id,
            "task_queue": args.task_queue,
            "execute": args.execute,
            "result": result,
        }, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--address", default=os.environ.get("TEMPORAL_ADDRESS", "localhost:7233"))
    parser.add_argument("--namespace", default=os.environ.get("TEMPORAL_NAMESPACE", "default"))
    parser.add_argument("--task-queue", default=TASK_QUEUE)
    parser.add_argument("--request-file", required=True)
    parser.add_argument("--correlation-file")
    parser.add_argument("--workflow-id")
    parser.add_argument("--timeout-seconds", type=int, default=180)
    output_group = parser.add_mutually_exclusive_group()
    output_group.add_argument("--emit-observation-jsonl", action="store_true")
    output_group.add_argument("--emit-ates-event-jsonl", action="store_true")
    parser.add_argument(
        "--execute",
        action="store_true",
        default=False,
        help="perform provider inference after exact-model admission; default is policy preflight",
    )
    args = parser.parse_args(argv)
    if not 120 <= args.timeout_seconds <= 600:
        parser.error("--timeout-seconds must be between 120 and 600")
    return asyncio.run(_run(args))


if __name__ == "__main__":
    raise SystemExit(main())
