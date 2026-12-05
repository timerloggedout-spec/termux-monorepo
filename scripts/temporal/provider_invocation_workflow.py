"""Temporal workflow for admission-gated provider execution."""
from __future__ import annotations

import re
from datetime import timedelta
from typing import Any

try:
    from temporalio import workflow
    from temporalio.common import RetryPolicy
    from temporalio.exceptions import ActivityError
except ImportError:
    workflow = None
    ProviderInvocationWorkflow = None
else:
    with workflow.unsafe.imports_passed_through():
        from scripts.temporal.provider_invocation_activity import invoke_admitted_provider_activity
        from scripts.temporal.provider_observation import normalize_observation

    _SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/_-]{0,255}$")
    _SAFE_MODEL = re.compile(r"^[A-Za-z0-9@][A-Za-z0-9@._:+/-]{0,511}$")

    @workflow.defn
    class ProviderInvocationWorkflow:
        """Durable provider invocation with explicit admission and one attempt."""

        @workflow.run
        async def run(
            self,
            request: dict[str, Any],
            correlation: dict[str, Any] | None = None,
            execute: bool = False,
        ) -> dict[str, Any]:
            try:
                return await workflow.execute_activity(
                    invoke_admitted_provider_activity,
                    args=[request, correlation or {}, execute],
                    start_to_close_timeout=timedelta(seconds=120),
                    retry_policy=RetryPolicy(maximum_attempts=1),
                )
            except ActivityError:
                safe_request = request if isinstance(request, dict) else {}
                safe_input_correlation = correlation if isinstance(correlation, dict) else {}
                now = workflow.now().isoformat().replace("+00:00", "Z")
                provider_id = safe_request.get("provider_id")
                if not isinstance(provider_id, str) or not _SAFE_ID.fullmatch(provider_id):
                    provider_id = "unknown-provider"
                requested_model = safe_request.get("model_id")
                if not isinstance(requested_model, str) or not _SAFE_MODEL.fullmatch(requested_model):
                    requested_model = None
                protocol = safe_request.get("protocol")
                if not isinstance(protocol, str) or not _SAFE_ID.fullmatch(protocol):
                    protocol = "native-mcp"
                data_class = safe_request.get("data_class")
                if not isinstance(data_class, str) or not _SAFE_ID.fullmatch(data_class):
                    data_class = "unknown"
                event = {
                    "provider_id": provider_id,
                    "model_id": None,
                    "model_id_reason": "activity-outcome-unknown",
                    "protocol": protocol,
                    "started_at": now,
                    "ended_at": now,
                    "outcome": "unknown",
                    "error_class": "activity_outcome_unknown",
                    "data_class": data_class,
                }
                if requested_model is not None:
                    event["requested_model_id"] = requested_model
                for field in ("selection_reason",):
                    value = safe_request.get(field)
                    if isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/_ -]{0,127}", value):
                        event[field] = value
                dispatch_ts = safe_request.get("dispatch_ts")
                if dispatch_ts is None:
                    dispatch_ts = safe_request.get("ts")
                if isinstance(dispatch_ts, str) and re.fullmatch(
                    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})",
                    dispatch_ts,
                ):
                    event["dispatch_ts"] = dispatch_ts
                safe_correlation = {"temporal_workflow_id": workflow.info().workflow_id}
                for field in ("workflow_id", "doe_campaign_id", "experiment_instance_key", "instance_key", "agent_id", "task_id"):
                    value = safe_input_correlation.get(field)
                    if isinstance(value, str) and _SAFE_ID.fullmatch(value):
                        safe_correlation[field] = value
                source_sha = safe_input_correlation.get("source_sha")
                if isinstance(source_sha, str) and re.fullmatch(r"[0-9a-f]{40}", source_sha):
                    safe_correlation["source_sha"] = source_sha
                run_id = safe_input_correlation.get("run_id")
                run_attempt = safe_input_correlation.get("run_attempt")
                if (
                    isinstance(run_id, int) and not isinstance(run_id, bool) and run_id > 0
                    and isinstance(run_attempt, int) and not isinstance(run_attempt, bool) and run_attempt > 0
                ):
                    safe_correlation["run_id"] = run_id
                    safe_correlation["run_attempt"] = run_attempt
                return {
                    "preflight_status": "unknown",
                    "response_text": None,
                    "observation": normalize_observation(event, correlation=safe_correlation),
                }
