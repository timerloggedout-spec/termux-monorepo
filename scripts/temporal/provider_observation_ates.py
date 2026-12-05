"""Project provider invocation observations into the existing ATES event schema."""
from __future__ import annotations

import math
import re
from collections.abc import Mapping
from typing import Any


def to_ates_tool_event(observation: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return one closed ATES tool_call event for an observed provider invocation.

    Preflight, skipped, and unknown outcomes remain in provider-observation/v1.
    The adapter emits only completed provider-call outcomes and leaves task
    complexity and sequential baselines to their owning evidence sources.
    """
    if not isinstance(observation, Mapping):
        raise ValueError("provider observation must be an object")
    outcome = observation.get("outcome")
    if outcome not in {"success", "failed", "error"}:
        return None
    provider_id = observation.get("provider_id")
    timestamp = observation.get("ended_at") or observation.get("started_at")
    if not isinstance(provider_id, str) or not provider_id:
        raise ValueError("provider_id is required for ATES projection")
    if not isinstance(timestamp, str) or not timestamp:
        raise ValueError("provider observation timestamp is required for ATES projection")

    event: dict[str, Any] = {
        "timestamp": timestamp,
        "event": "tool_call",
        "tool": f"provider:{provider_id}",
        "status": outcome,
    }
    task_id = (
        observation.get("task_id")
        or observation.get("experiment_instance_key")
        or observation.get("instance_key")
    )
    if isinstance(observation.get("agent_id"), str):
        event["agent_id"] = observation["agent_id"]
    if isinstance(task_id, str):
        event["task_id"] = task_id
    if (
        isinstance(observation.get("latency_ms"), (int, float))
        and not isinstance(observation.get("latency_ms"), bool)
        and math.isfinite(observation["latency_ms"])
    ):
        if observation["latency_ms"] >= 0:
            event["duration_ms"] = observation["latency_ms"]
    for source, target in (("input_tokens", "tokens_in"), ("output_tokens", "tokens_out")):
        value = observation.get(source)
        if isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0:
            event[target] = value
    metrics = observation.get("provider_metrics")
    inference = metrics.get("inference_seconds") if isinstance(metrics, Mapping) else None
    inference_value = inference.get("value") if isinstance(inference, Mapping) else None
    if isinstance(inference_value, (int, float)) and not isinstance(inference_value, bool) and math.isfinite(inference_value) and inference_value >= 0:
        event["inference_seconds"] = inference_value
    run_id, run_attempt = observation.get("run_id"), observation.get("run_attempt")
    if (
        isinstance(run_id, int) and not isinstance(run_id, bool) and run_id > 0
        and isinstance(run_attempt, int) and not isinstance(run_attempt, bool) and run_attempt > 0
    ):
        event["gha_run_id"] = run_id
        event["gha_run_attempt"] = run_attempt
    source_sha = observation.get("source_sha")
    if isinstance(source_sha, str) and re.fullmatch(r"[0-9a-f]{40}", source_sha):
        event["source_sha"] = source_sha
    return event
