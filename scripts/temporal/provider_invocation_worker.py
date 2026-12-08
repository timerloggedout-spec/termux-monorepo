#!/usr/bin/env python3
"""Bounded Temporal worker for admission-gated provider invocation workflows."""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

from temporalio.client import Client
from temporalio.worker import Worker

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from scripts.temporal.provider_invocation_activity import invoke_admitted_provider_activity
from scripts.temporal.provider_invocation_workflow import ProviderInvocationWorkflow

TASK_QUEUE = "provider-invocation"


async def _run(address: str, namespace: str, task_queue: str, workflow_id: str) -> None:
    client = await Client.connect(address, namespace=namespace)
    worker = Worker(
        client,
        task_queue=task_queue,
        workflows=[ProviderInvocationWorkflow],
        activities=[invoke_admitted_provider_activity],
    )
    handle = client.get_workflow_handle(workflow_id)
    print(f"provider invocation worker polling {task_queue} @ {address}", flush=True)
    async with worker:
        await handle.result()
    print(f"workflow {workflow_id} complete — worker exiting", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--address", default=os.environ.get("TEMPORAL_ADDRESS", "localhost:7233"))
    parser.add_argument("--namespace", default=os.environ.get("TEMPORAL_NAMESPACE", "default"))
    parser.add_argument("--task-queue", default=TASK_QUEUE)
    parser.add_argument("--exit-on-complete", required=True, metavar="WORKFLOW_ID")
    args = parser.parse_args(argv)
    asyncio.run(_run(args.address, args.namespace, args.task_queue, args.exit_on_complete))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
