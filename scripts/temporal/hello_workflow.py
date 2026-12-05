#!/usr/bin/env python3
"""Minimal Temporal Workflow + Activity smoke for termux-monorepo.

Self-host first: point at localhost:7233 (CLI start-dev or mcp-docker/temporal).
LangSmith plugin is optional — only activates when temporalio[langsmith] is
installed AND LANGSMITH_TRACING is truthy.

Not a dual-gate dependency. Capability-gated.
"""

from __future__ import annotations

import asyncio
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

_REPO_ROOT = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default).strip() or default


async def _run() -> int:
    try:
        from temporalio import activity, workflow
        from temporalio.client import Client
        from temporalio.worker import Worker
    except ImportError:
        print(
            "temporalio not installed. "
            "pip install 'temporalio'  # or: pip install 'temporalio[langsmith]'",
            file=sys.stderr,
        )
        return 2

    from scripts.temporal.provider_observation_activity import (
        ProviderObservationWorkflow,
        normalize_provider_observation_activity,
    )
    from scripts.temporal.provider_invocation_activity import invoke_admitted_provider_activity
    from scripts.temporal.provider_invocation_workflow import ProviderInvocationWorkflow
    if (
        ProviderObservationWorkflow is None
        or normalize_provider_observation_activity is None
        or invoke_admitted_provider_activity is None
        or ProviderInvocationWorkflow is None
    ):
        print("provider observation Activity requires temporalio", file=sys.stderr)
        return 2

    @activity.defn
    async def greet(name: str) -> str:
        return f"hello, {name}"

    @workflow.defn
    class HelloWorkflow:
        @workflow.run
        async def run(self, name: str) -> str:
            return await workflow.execute_activity(
                greet,
                name,
                schedule_to_close_timeout=timedelta(seconds=30),
            )

    address = _env("TEMPORAL_ADDRESS", "localhost:7233")
    namespace = _env("TEMPORAL_NAMESPACE", "default")
    task_queue = _env("TEMPORAL_TASK_QUEUE", "termux-agent")
    subject = _env("TEMPORAL_HELLO_NAME", "termux-monorepo")

    plugins = []
    tracing = _env("LANGSMITH_TRACING", "").lower() in {"1", "true", "yes"}
    if tracing:
        try:
            from temporalio.contrib.langsmith import LangSmithPlugin

            project = _env("LANGSMITH_PROJECT", "termux-monorepo-agents")
            plugins.append(LangSmithPlugin(project_name=project))
            print(f"LangSmithPlugin enabled project={project}")
        except ImportError:
            print(
                "LANGSMITH_TRACING set but temporalio[langsmith] not installed; "
                "continuing without plugin",
                file=sys.stderr,
            )

    client = await Client.connect(address, namespace=namespace, plugins=plugins)

    async with Worker(
        client,
        task_queue=task_queue,
        workflows=[HelloWorkflow, ProviderObservationWorkflow, ProviderInvocationWorkflow],
        activities=[greet, normalize_provider_observation_activity, invoke_admitted_provider_activity],
    ):
        result = await client.execute_workflow(
            HelloWorkflow.run,
            subject,
            id=f"hello-{subject}",
            task_queue=task_queue,
        )
        print(result)
        observation_workflow_id = f"provider-observation-smoke-{uuid4().hex[:12]}"
        fixture = {
            "provider_id": "fixture-provider",
            "model_id": None,
            "model_id_reason": "fixture-no-provider-invocation",
            "protocol": "native-mcp",
            "started_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "outcome": "unknown",
            "data_class": "test-fixture",
        }
        event = await client.execute_workflow(
            ProviderObservationWorkflow.run,
            args=[fixture, {}],
            id=observation_workflow_id,
            task_queue=task_queue,
        )
        assert event["temporal_workflow_id"] == observation_workflow_id
        assert event["outcome"] == "unknown"
        print(json.dumps({
            "provider_observation_activity": "PASS",
            "temporal_workflow_id": event["temporal_workflow_id"],
            "event_id": event["event_id"],
            "fixture": True,
        }, sort_keys=True))

        preflight_workflow_id = f"provider-preflight-smoke-{uuid4().hex[:12]}"
        preflight_request = {
            "provider_id": "groq",
            "model_id": "fixture/model",
            "protocol": "openai-compatible",
            "data_class": "public",
            "messages": [{"role": "user", "content": "Public Temporal admission preflight fixture."}],
            "max_tokens": 16,
        }
        preflight = await client.execute_workflow(
            ProviderInvocationWorkflow.run,
            args=[preflight_request, {}, False],
            id=preflight_workflow_id,
            task_queue=task_queue,
        )
        assert preflight["response_text"] is None
        assert preflight["observation"]["outcome"] == "skipped"
        assert preflight["observation"]["temporal_workflow_id"] == preflight_workflow_id
        assert preflight["preflight_status"] in {"admitted", "blocked"}
        print(json.dumps({
            "provider_invocation_preflight": "PASS",
            "preflight_status": preflight["preflight_status"],
            "temporal_workflow_id": preflight_workflow_id,
            "event_id": preflight["observation"]["event_id"],
            "inference_executed": False,
        }, sort_keys=True))
    return 0


def main() -> None:
    raise SystemExit(asyncio.run(_run()))


if __name__ == "__main__":
    main()
