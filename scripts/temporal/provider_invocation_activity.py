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
from scripts.temporal.provider_observation_ates import to_ates_tool_event

_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/_-]{0,255}$")
_SAFE_MODEL = re.compile(r"^[A-Za-z0-9@][A-Za-z0-9@._:+/-]{0,511}$")
_METRIC_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]{0,127}$")
_BLOCKED_CODES = {"provider_not_admitted", "provider_policy_invalid", "provider_unconfigured", "invalid_request"}


def provider_execution_catalog() -> tuple[str, ...]:
    """Return exact native chat endpoint keys registered by the hub."""
    return tuple(sorted(research_providers.ENDPOINTS))


def provider_protocol(provider_id: str) -> str | None:
    """Return the protocol implemented by the registered native endpoint."""
    if provider_id not in research_providers.ENDPOINTS:
        return None
    if provider_id == "cohere":
        return "cohere-v2"
    if provider_id == "typhoon":
        return "typhoon-native"
    return "openai-compatible"


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _validate_timestamp(value: Any, field: str) -> None:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a timezone-aware timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("timezone required")
    except ValueError:
        raise ValueError(f"{field} must be a timezone-aware timestamp") from None


def _validate_correlation(
    correlation: Mapping[str, Any] | None,
    workflow_id: str,
) -> dict[str, Any]:
    if not isinstance(workflow_id, str) or not _SAFE_ID.fullmatch(workflow_id):
        raise ValueError("ActivityInfo.workflow_id must be a bounded identifier")
    if correlation is None:
        result: dict[str, Any] = {}
    elif isinstance(correlation, Mapping):
        result = dict(correlation)
    else:
        raise ValueError("correlation must be an object")
    allowed = {
        "workflow_id", "run_id", "run_attempt", "temporal_workflow_id",
        "doe_campaign_id", "experiment_instance_key", "instance_key",
        "agent_id", "task_id", "source_sha",
    }
    if set(result) - allowed:
        raise ValueError("correlation contains unsupported fields")
    supplied_id = result.get("temporal_workflow_id")
    if supplied_id is not None and supplied_id != workflow_id:
        raise ValueError("temporal_workflow_id conflicts with ActivityInfo")
    result["temporal_workflow_id"] = workflow_id
    for field in ("workflow_id", "temporal_workflow_id", "doe_campaign_id", "experiment_instance_key", "instance_key", "agent_id", "task_id"):
        value = result.get(field)
        if value is not None and (not isinstance(value, str) or not _SAFE_ID.fullmatch(value)):
            raise ValueError(f"{field} must be a bounded identifier")
    source_sha = result.get("source_sha")
    if source_sha is not None and (
        not isinstance(source_sha, str) or not re.fullmatch(r"[0-9a-f]{40}", source_sha)
    ):
        raise ValueError("source_sha must be a 40-character lowercase commit SHA")
    if ("run_id" in result) != ("run_attempt" in result):
        raise ValueError("run_id and run_attempt must be supplied together")
    for field in ("run_id", "run_attempt"):
        if field in result and (
            isinstance(result[field], bool) or not isinstance(result[field], int) or result[field] < 1
        ):
            raise ValueError(f"{field} must be a positive integer")
    return result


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
    selection_reason = request.get("selection_reason")
    if selection_reason is not None and (
        not isinstance(selection_reason, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/_ -]{0,127}", selection_reason)
    ):
        raise ValueError("selection_reason must be a bounded safe label")
    dispatch_ts = request.get("dispatch_ts")
    source_ts = request.get("ts")
    if dispatch_ts is not None and source_ts is not None and dispatch_ts != source_ts:
        raise ValueError("ts conflicts with dispatch_ts")
    if dispatch_ts is None:
        dispatch_ts = source_ts
    if dispatch_ts is not None:
        _validate_timestamp(dispatch_ts, "dispatch_ts")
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


def _workflow_result(
    preflight_status: str,
    response_text: str | None,
    event: Mapping[str, Any],
    correlation: Mapping[str, Any],
) -> dict[str, Any]:
    normalized = normalize_observation(event, correlation=correlation)
    result: dict[str, Any] = {
        "preflight_status": preflight_status,
        "response_text": response_text,
        "observation": normalized,
    }
    ates_event = to_ates_tool_event(normalized)
    if ates_event is not None:
        result["ates_event"] = ates_event
    return result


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
    if not isinstance(execute, bool):
        raise ValueError("execute must be an explicit boolean")
    provider_id, requested_model, protocol, payload = _validate_request(request)
    corr = _validate_correlation(correlation, workflow_id)
    if corr.get("doe_campaign_id") is not None:
        if not request.get("selection_reason") or not (request.get("dispatch_ts") or request.get("ts")):
            raise ValueError("DoE provider invocation requires selection_reason and dispatch_ts")
        if not (corr.get("experiment_instance_key") or corr.get("instance_key") or corr.get("task_id")):
            raise ValueError("DoE provider invocation requires an experiment or task instance key")
    started_at = _timestamp()

    if provider_id not in research_providers.ENDPOINTS:
        ended_at = _timestamp()
        event = _event_base(
            request, provider_id=provider_id, model_id=None,
            model_id_reason="provider-route-unregistered", protocol=protocol,
            started_at=started_at, ended_at=ended_at, outcome="skipped",
            error_class="provider_not_registered",
        )
        return _workflow_result("blocked", None, event, corr)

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
            outcome="skipped", error_class=error_class,
        )
        return _workflow_result(status, None, event, corr)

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
                error_class="invalid_response_shape",
                response=response if isinstance(response, Mapping) else None,
            )
            return _workflow_result("failed", None, event, corr)
        actual_model = response.get("model")
        model_id = actual_model if isinstance(actual_model, str) and _SAFE_MODEL.fullmatch(actual_model) else None
        event = _event_base(
            request, provider_id=provider_id, model_id=model_id,
            model_id_reason=None if model_id else "provider-response-model-unavailable",
            protocol=protocol, started_at=started_at, ended_at=ended_at,
            outcome="success", response=response,
        )
        return _workflow_result("completed", response_text, event, corr)
    except research_providers.ProviderAdmissionError as exc:
        ended_at = _timestamp()
        blocked = exc.code in _BLOCKED_CODES
        event = _event_base(
            request, provider_id=provider_id, model_id=None,
            model_id_reason="admission-blocked" if blocked else "provider-call-failed",
            protocol=protocol, started_at=started_at, ended_at=ended_at,
            outcome="skipped" if blocked else "failed",
            error_class=exc.code, retry_after=exc.retry_after,
        )
        return _workflow_result("blocked" if blocked else "failed", None, event, corr)
    except Exception:
        ended_at = _timestamp()
        event = _event_base(
            request, provider_id=provider_id, model_id=None,
            model_id_reason="provider-call-failed", protocol=protocol,
            started_at=started_at, ended_at=ended_at, outcome="error",
            error_class="activity_error",
        )
        return _workflow_result("failed", None, event, corr)


try:
    from temporalio import activity
except ImportError:
    activity = None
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
