"""Temporal Activity adapter for provider-observation/v1 evidence."""
from __future__ import annotations

from collections.abc import Mapping
from datetime import timedelta
from typing import Any

def normalize_activity_observation(
    record: Mapping[str, Any],
    correlation: Mapping[str, Any] | None,
    *,
    workflow_id: str,
) -> dict[str, Any]:
    """Attach the authoritative Temporal workflow ID before normalization."""
    if not isinstance(workflow_id, str) or not workflow_id:
        raise ValueError("Temporal ActivityInfo.workflow_id is required")
    if correlation is None:
        merged: dict[str, Any] = {}
    elif isinstance(correlation, Mapping):
        merged = dict(correlation)
    else:
        raise ValueError("correlation must be an object")
    supplied_id = merged.get("temporal_workflow_id")
    if supplied_id is not None and supplied_id != workflow_id:
        raise ValueError("temporal_workflow_id conflicts with ActivityInfo")
    merged["temporal_workflow_id"] = workflow_id
    return normalize_observation(record, correlation=merged)


try:
    from temporalio import activity, workflow
except ImportError:  # Optional SDK; the pure adapter remains importable.
    activity = None
    workflow = None
    from scripts.temporal.provider_observation import normalize_observation
    ProviderObservationWorkflow = None
    normalize_provider_observation_activity = None
else:
    with workflow.unsafe.imports_passed_through():
        from scripts.temporal.provider_observation import normalize_observation

    @activity.defn(name="normalize_provider_observation_activity")
    def normalize_provider_observation_activity(
        record: dict[str, Any],
        correlation: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        info = activity.info()
        return normalize_activity_observation(
            record,
            correlation,
            workflow_id=info.workflow_id,
        )

    @workflow.defn
    class ProviderObservationWorkflow:
        """Run the provider evidence normalizer as a durable Temporal Activity."""

        @workflow.run
        async def run(
            self,
            record: dict[str, Any],
            correlation: dict[str, Any] | None = None,
        ) -> dict[str, Any]:
            return await workflow.execute_activity(
                normalize_provider_observation_activity,
                args=[record, correlation or {}],
                start_to_close_timeout=timedelta(seconds=30),
            )
