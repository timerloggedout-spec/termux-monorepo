"""Admission-gated provider invocation Activity for Temporal workflows.

Execution is explicit opt-in. Preflight is the default and performs policy
authorization only. Provider calls use the hub's exact-model admission gate.
"""
from __future__ import annotations

import asyncio
import math
import re
from collections.abc import Mapping
from datetime import datetime, timezone
from typing import Any

from llm_api_hub.server import research_providers
from scripts.temporal.provider_observation import normalize_observation

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/_-]{0,255}$")
_SAFE_MODEL = re.compile(r"^[A-Za-z0-9@][A-Za-z0-9@._:+/-]{0,511}$")
_METRIC_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]{0,127}$")
_BLOCKED_CODES = {"provider_not_admitted", "provider_policy_invalid", "provider_unconfigured"}


def provider_execution_catalog() -> tuple[str, ...]:
    """Return exact native chat endpoint keys registered by the hub."""
    return tuple(sorted(research_providers.ENDPOINTS))


def provider_protocol(provider_id: str) -> str | None:
    """Return the protocol implemented by the registered native endpoint."""
    if provider_id not in research_providers.ENDPOINTS:
        return None
    return "cohere-v2" if provider_id == "cohere" else "openai-compatible"


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _safe_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _validate_request(request: Mapping[str, Any]) -> tuple[str, str, str, dict[str, Any]]:
    if not isinstance(request, Mapping):
        raise ValueError("provider request must be an object")
    allowed = {
        "provider_id", "model_id", "protocol", "data_class", "messages",
        "max_tokens", "temperature", "top_p", "stop", "selection_reason",
        "dispatch_ts", "ts",
    }
    if set(request) - allowed:
        raise ValueError("provider request contains unsupported fields")
    provider_id, model_id = request.get("provider_id"), request.get("model_id")
    if not isinstance(provider_id, str) or not _SAFE_ID.fullmatch(provider_id):
        raise ValueError("provider_id must be a bounded identifier")
    if not isinstance(model_id, str) or not _SAFE_MODEL.fullmatch(model_id):
        raise ValueError("model_id must be a bounded exact model identifier")
    protocol = provider_protocol(provider_id) or request.get("protocol")
    if not isinstance(protocol, str) or not _SAFE_ID.fullmatch(protocol):
        raise ValueError("protocol must be a bounded identifier")
    supplied_protocol = request.get("protocol")
    expected_protocol = provider_protocol(provider_id)
    if expected_protocol is not None and supplied_protocol is not None and supplied_protocol != expected_protocol:
        raise ValueError("protocol conflicts with registered provider adapter")

    if request.get("data_class") != "public":
        raise ValueError("provider execution requires data_class=public")
    messages = request.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= 16:
        raise ValueError("messages must contain between 1 and 16 entries")
    clean_messages = []
    total_chars = 0
    for message in messages:
        if not isinstance(message, Mapping) or set(message) != {"role", "content"}:
            raise ValueError("each message must contain role and text content")
        role, content = message.get("role"), message.get("content")
        if role not in {"system", "user", "assistant"} or not isinstance(content, str) or len(content) > 16000:
            raise ValueError("message role or content is outside the text-only contract")
        total_chars += len(content)
        clean_messages.append({"role": role, "content": content})
    if total_chars > 32000:
        raise ValueError("message text exceeds the bounded request size")

    max_tokens = request.get("max_tokens", 300)
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 1 <= max_tokens <= 1024:
        raise ValueError("max_tokens must be between 1 and 1024")
    temperature = request.get("temperature", 0.0)
    if not _safe_number(temperature) or temperature > 2:
        raise ValueError("temperature must be finite and between 0 and 2")
    top_p = request.get("top_p", 1.0)
    if not _safe_number(top_p) or top_p > 1:
        raise ValueError("top_p must be finite and between 0 and 1")
    payload: dict[str, Any] = {
        "model": model_id,
        "messages": clean_messages,
        "stream": False,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "top_p": top_p,
    }
    if "stop" in request:
        stop = request["stop"]
        if isinstance(stop, str) and len(stop) <= 128:
            payload["stop"] = stop
        elif isinstance(stop, list) and 1 <= len(stop) <= 4 and all(isinstance(item, str) and len(item) <= 128 for item in stop):
            payload["stop"] = stop
        else:
            raise ValueError("stop must be a bounded string or list of strings")
    return provider_id, model_id, protocol, payload


def _event_base(
    request: Mapping[str, Any],
    *,
    provider_id: str,
    model_id: str | None,
    model_id_reason: str | None,
    protocol: str,
    started_at: str,
    ended_at: str,
    outcome: str,
    error_class: str | None = None,
    retry_after: str | None = None,
    response: Mapping[str, Any] | None = None,
    correlation: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    event: dict[str, Any] = {
        "provider_id": provider_id,
        "model_id": model_id,
        "requested_model_id": request.get("model_id"),
        "protocol": protocol,
        "started_at": started_at,
        "ended_at": ended_at,
        "outcome": outcome,
        "data_class": request.get("data_class", "public"),
    }
    if model_id_reason:
        event["model_id_reason"] = model_id_reason
    if error_class:
        event["error_class"] = error_class
    if retry_after is not None:
        event["retry_after"] = retry_after
    for field in ("selection_reason", "dispatch_ts", "ts"):
        if request.get(field) is not None:
            event[field] = request[field]
    if response is not None:
        request_id = response.get("id")
        if isinstance(request_id, str) and _SAFE_ID.fullmatch(request_id):
            event["request_id"] = request_id
        usage = response.get("usage")
        if isinstance(usage, Mapping):
            for target, source_names in (
                ("input_tokens", ("prompt_tokens", "input_tokens")),
                ("output_tokens", ("completion_tokens", "output_tokens")),
                ("total_tokens", ("total_tokens",)),
                ("usage_cost", ("usage_cost", "cost")),
                ("quota_tokens", ("quota_tokens",)),
            ):
                for source_name in source_names:
                    value = usage.get(source_name)
                    if _safe_number(value):
                        event[target] = value
                        break
            metrics: dict[str, Any] = {}
            for name, value in usage.items():
                if (
                    name in {"prompt_tokens", "completion_tokens", "input_tokens", "output_tokens",
                             "total_tokens", "usage_cost", "cost", "quota_tokens"}
                    or not isinstance(name, str)
                    or not _METRIC_NAME.fullmatch(name)
                    or not _safe_number(value)
                ):
                    continue
                metric: dict[str, Any] = {
                    "value": value,
                    "source": "provider-response",
                    "observed_at": ended_at,
                    "provenance": "provider_reported",
                }
                if name.endswith("_tokens"):
                    metric["unit"] = "tokens"
                metrics[name] = metric
            if metrics:
                event["provider_metrics"] = metrics
    return event


def invoke_admitted_provider(
    request: Mapping[str, Any],
    correlation: Mapping[str, Any] | None = None,
    *,
    workflow_id: str,
    execute: bool = False,
) -> dict[str, Any]:
    """Run a policy-only preflight by default; invoke only on explicit execute=True."""
    provider_id, requested_model, protocol, payload = _validate_request(request)
    started_at = _timestamp()
    corr = dict(correlation or {})
    supplied_workflow_id = corr.get("temporal_workflow_id")
    if supplied_workflow_id is not None and supplied_workflow_id != workflow_id:
        raise ValueError("temporal_workflow_id conflicts with ActivityInfo")
    corr["temporal_workflow_id"] = workflow_id

    if provider_id not in research_providers.ENDPOINTS:
        ended_at = _timestamp()
        event = _event_base(
            request, provider_id=provider_id, model_id=None,
            model_id_reason="provider-route-unregistered", protocol=protocol,
            started_at=started_at, ended_at=ended_at, outcome="skipped",
            error_class="provider_not_registered", correlation=corr,
        )
        return {"preflight_status": "blocked", "response_text": None,
                "observation": normalize_observation(event, correlation=corr)}

    if not isinstance(execute, bool):
        raise ValueError("execute must be an explicit boolean")

    if not execute:
        try:
            research_providers.authorize(provider_id, requested_model)
            status, error_class = "admitted", None
        except research_providers.ProviderAdmissionError as exc:
            status, error_class = "blocked", exc.code
        ended_at = _timestamp()
        event = _event_base(
            request, provider_id=provider_id, model_id=None,
            model_id_reason="preflight-only" if status == "admitted" else "admission-blocked",
            protocol=protocol, started_at=started_at, ended_at=ended_at,
            outcome="skipped", error_class=error_class, correlation=corr,
        )
        return {"preflight_status": status, "response_text": None,
                "observation": normalize_observation(event, correlation=corr)}

    try:
        response = research_providers.complete(provider_id, requested_model, payload, timeout=90.0)
        ended_at = _timestamp()
        choices = response.get("choices") if isinstance(response, Mapping) else None
        first = choices[0] if isinstance(choices, list) and choices else None
        message = first.get("message") if isinstance(first, Mapping) else None
        response_text = message.get("content") if isinstance(message, Mapping) else None
        if not isinstance(response_text, str):
            event = _event_base(
                request, provider_id=provider_id, model_id=None,
                model_id_reason="provider-response-model-unavailable", protocol=protocol,
                started_at=started_at, ended_at=ended_at, outcome="error",
                error_class="invalid_response_shape", response=response if isinstance(response, Mapping) else None,
                correlation=corr,
            )
            return {"preflight_status": "failed", "response_text": None,
                    "observation": normalize_observation(event, correlation=corr)}
        actual_model = response.get("model")
        model_id = actual_model if isinstance(actual_model, str) and _SAFE_MODEL.fullmatch(actual_model) else None
        event = _event_base(
            request, provider_id=provider_id, model_id=model_id,
            model_id_reason=None if model_id else "provider-response-model-unavailable",
            protocol=protocol, started_at=started_at, ended_at=ended_at,
            outcome="success", response=response, correlation=corr,
        )
        return {"preflight_status": "completed", "response_text": response_text,
                "observation": normalize_observation(event, correlation=corr)}
    except research_providers.ProviderAdmissionError as exc:
        ended_at = _timestamp()
        blocked = exc.code in _BLOCKED_CODES
        event = _event_base(
            request, provider_id=provider_id, model_id=None,
            model_id_reason="admission-blocked" if blocked else "provider-call-failed",
            protocol=protocol, started_at=started_at, ended_at=ended_at,
            outcome="skipped" if blocked else "failed",
            error_class=exc.code, retry_after=exc.retry_after, correlation=corr,
        )
        return {"preflight_status": "blocked" if blocked else "failed",
                "response_text": None, "observation": normalize_observation(event, correlation=corr)}
    except Exception:
        ended_at = _timestamp()
        event = _event_base(
            request, provider_id=provider_id, model_id=None,
            model_id_reason="provider-call-failed", protocol=protocol,
            started_at=started_at, ended_at=ended_at, outcome="error",
            error_class="activity_error", correlation=corr,
        )
        return {"preflight_status": "failed", "response_text": None,
                "observation": normalize_observation(event, correlation=corr)}


try:
    from temporalio import activity, workflow
    from temporalio.common import RetryPolicy
    from temporalio.exceptions import ActivityError
except ImportError:
    activity = None
    workflow = None
    ProviderInvocationWorkflow = None
    invoke_admitted_provider_activity = None
else:
    @activity.defn(name="invoke_admitted_provider_activity")
    async def invoke_admitted_provider_activity(
        request: dict[str, Any],
        correlation: dict[str, Any] | None = None,
        execute: bool = False,
    ) -> dict[str, Any]:
        info = activity.info()
        return await asyncio.to_thread(
            invoke_admitted_provider,
            request,
            correlation,
            workflow_id=info.workflow_id,
            execute=execute,
        )

    @workflow.defn
    class ProviderInvocationWorkflow:
        """Durable provider invocation with admission, bounded request, and one attempt."""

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
                now = workflow.now().isoformat().replace("+00:00", "Z")
                provider_id = request.get("provider_id", "unknown-provider")
                requested_model = request.get("model_id")
                protocol = request.get("protocol") or provider_protocol(provider_id) or "native-mcp"
                event = {
                    "provider_id": provider_id,
                    "model_id": None,
                    "model_id_reason": "activity-outcome-unknown",
                    "requested_model_id": requested_model,
                    "protocol": protocol,
                    "started_at": now,
                    "ended_at": now,
                    "outcome": "unknown",
                    "error_class": "activity_outcome_unknown",
                    "data_class": request.get("data_class", "public"),
                }
                return {
                    "preflight_status": "unknown",
                    "response_text": None,
                    "observation": normalize_observation(
                        event,
                        correlation={
                            **(correlation or {}),
                            "temporal_workflow_id": workflow.info().workflow_id,
                        },
                    ),
                }
