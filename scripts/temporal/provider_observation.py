#!/usr/bin/env python3
"""Normalize provider invocation metadata into provider-observation/v1."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections.abc import Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA = "provider-observation/v1"
_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/_-]{0,255}$")
_MODEL_ID = re.compile(r"^[A-Za-z0-9@][A-Za-z0-9@._:+/-]{0,511}$")
_METRIC_NAME = re.compile(r"^[A-Za-z][A-Za-z0-9_.:-]{0,127}$")
_METRIC_DENY = re.compile(
    r"(?:secret|credential|authorization|api[_-]?key|prompt|completion|"
    r"request[_-]?body|response[_-]?body|header|cookie)", re.IGNORECASE
)
_METRIC_UNIT = re.compile(r"^[A-Za-z0-9 _./%-]{1,48}$")
_OUTCOMES = {"success", "failed", "error", "skipped", "unknown"}
_CORRELATION_FIELDS = {
    "workflow_id", "run_id", "run_attempt", "temporal_workflow_id",
    "doe_campaign_id", "experiment_instance_key", "instance_key", "agent_id", "task_id", "source_sha",
}
_NUMERIC_FIELDS = {
    "input_tokens", "output_tokens", "total_tokens", "quota_tokens",
    "usage_cost", "latency_ms", "time_to_first_token_ms", "tokens_per_second",
}
_COPY_FIELDS = {
    "model_id", "model_id_reason", "requested_model_id", "request_id", "quota_observation_ref",
    "http_status", "outcome", "error_class", "retry_after", "data_class",
    "attribution_confidence", "selection_reason",
}


class ObservationError(ValueError):
    """Raised when source metadata cannot form a valid observation."""


def _identifier(value: Any, field: str, *, required: bool = False) -> str | None:
    if value is None and not required:
        return None
    if not isinstance(value, str) or not _IDENTIFIER.fullmatch(value):
        raise ObservationError(f"{field} must be a bounded identifier")
    return value


def _timestamp(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ObservationError(f"{field} must be a timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            raise ValueError("timezone required")
    except ValueError:
        raise ObservationError(f"{field} must be timezone-aware") from None
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _number(value: Any, field: str, *, nonnegative: bool = True) -> int | float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ObservationError(f"{field} must be numeric")
    if not math.isfinite(value) or (nonnegative and value < 0):
        raise ObservationError(f"{field} must be finite and non-negative")
    return value


def _positive_int(value: Any, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ObservationError(f"{field} must be a positive integer")
    return value


def _provider_metrics(value: Any) -> dict[str, dict[str, Any]]:
    if value is None:
        return {}
    if not isinstance(value, Mapping):
        raise ObservationError("provider_metrics must be an object")
    result: dict[str, dict[str, Any]] = {}
    for name, raw_metric in value.items():
        if not isinstance(name, str) or not _METRIC_NAME.fullmatch(name):
            raise ObservationError("provider metric name must be a bounded identifier")
        if _METRIC_DENY.search(name):
            continue
        source_metric = raw_metric if isinstance(raw_metric, Mapping) else {"value": raw_metric}
        allowed = {"value", "unit", "source", "observed_at", "source_timestamp", "timestamp", "provenance"}
        if "value" not in source_metric:
            raise ObservationError(f"provider metric {name} requires a numeric value")
        if set(source_metric) - allowed:
            raise ObservationError(f"provider metric {name} contains unsupported metadata")
        metric: dict[str, Any] = {
            "value": _number(source_metric["value"], f"provider_metrics.{name}.value", nonnegative=False)
        }
        if source_metric.get("unit") is not None:
            unit = source_metric["unit"]
            if not isinstance(unit, str) or not _METRIC_UNIT.fullmatch(unit):
                raise ObservationError(f"provider_metrics.{name}.unit must be a bounded unit label")
            metric["unit"] = unit
        for field in ("source", "provenance"):
            if source_metric.get(field) is not None:
                metric[field] = _identifier(source_metric[field], f"provider_metrics.{name}.{field}", required=True)
        observed_at = (
            source_metric.get("observed_at")
            or source_metric.get("source_timestamp")
            or source_metric.get("timestamp")
        )
        if observed_at is not None:
            metric["observed_at"] = _timestamp(observed_at, f"provider_metrics.{name}.observed_at")
        result[name] = metric
    return result


def normalize_observation(
    record: Mapping[str, Any],
    *,
    correlation: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Project an invocation record onto the allowlisted evidence contract.

    Correlation values come from the workflow/Temporal/DoE caller. Conflicting
    source and caller identifiers raise an error for explicit reconciliation.
    Unknown source keys are excluded from the resulting event.
    """
    if not isinstance(record, Mapping):
        raise ObservationError("observation record must be an object")
    correlation = correlation or {}
    if not isinstance(correlation, Mapping):
        raise ObservationError("correlation must be an object")
    unknown_correlation = set(correlation) - _CORRELATION_FIELDS
    if unknown_correlation:
        raise ObservationError("correlation contains unsupported fields")

    provider_value = record.get("provider_id")
    if provider_value is None:
        provider_value = record.get("provider")
    if record.get("provider_id") is not None and record.get("provider") is not None and record["provider_id"] != record["provider"]:
        raise ObservationError("provider conflicts with provider_id")
    provider_id = _identifier(provider_value, "provider_id", required=True)
    protocol = _identifier(record.get("protocol"), "protocol", required=True)
    started_at = _timestamp(record.get("started_at"), "started_at")
    dispatch_value = record.get("dispatch_ts")
    if dispatch_value is None:
        dispatch_value = record.get("ts")
    if record.get("dispatch_ts") is not None and record.get("ts") is not None and record["dispatch_ts"] != record["ts"]:
        raise ObservationError("ts conflicts with dispatch_ts")
    outcome = record.get("outcome")
    if outcome not in _OUTCOMES:
        raise ObservationError("outcome must use the provider-observation outcome vocabulary")

    event: dict[str, Any] = {
        "schema": SCHEMA,
        "provider_id": provider_id,
        "protocol": protocol,
        "started_at": started_at,
        "outcome": outcome,
    }
    if dispatch_value is not None:
        event["dispatch_ts"] = _timestamp(dispatch_value, "dispatch_ts")
    if record.get("ended_at") is not None:
        event["ended_at"] = _timestamp(record["ended_at"], "ended_at")
        start = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
        end = datetime.fromisoformat(event["ended_at"].replace("Z", "+00:00"))
        if end < start:
            raise ObservationError("ended_at must be at or after started_at")

    for field in _COPY_FIELDS:
        if field not in record:
            continue
        if record[field] is None:
            if field == "model_id":
                event["model_id"] = None
            continue
        value = record[field]
        if field == "selection_reason":
            if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/_ -]{0,127}", value):
                raise ObservationError("selection_reason must be a bounded safe label")
            event[field] = value
        elif field in {"model_id", "requested_model_id"}:
            if not isinstance(value, str) or not _MODEL_ID.fullmatch(value):
                raise ObservationError(f"{field} must be a bounded model identifier")
            event[field] = value
        elif field in {"model_id_reason", "request_id", "quota_observation_ref", "error_class", "data_class", "agent_id", "task_id"}:
            event[field] = _identifier(value, field, required=True)
        elif field == "http_status":
            if isinstance(value, bool) or not isinstance(value, int) or not 100 <= value <= 599:
                raise ObservationError("http_status must be an HTTP status integer")
            event[field] = value
        elif field == "retry_after":
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                event[field] = _number(value, field)
            elif isinstance(value, str) and len(value) <= 128 and re.fullmatch(r"[A-Za-z0-9,: +._-]+", value):
                event[field] = value
            else:
                raise ObservationError("retry_after must be bounded numeric or HTTP-date metadata")
        elif field == "attribution_confidence":
            confidence = _number(value, field)
            if confidence > 1:
                raise ObservationError("attribution_confidence must be between 0 and 1")
            event[field] = confidence
        else:
            event[field] = value

    metrics = _provider_metrics(record.get("provider_metrics"))
    if metrics:
        event["provider_metrics"] = metrics

    for field in _NUMERIC_FIELDS:
        value = record.get(field)
        if value is None and field in metrics:
            value = metrics[field]["value"]
        if value is not None:
            event[field] = _number(value, field)

    if "latency_ms" not in event and "ended_at" in event:
        start = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
        end = datetime.fromisoformat(event["ended_at"].replace("Z", "+00:00"))
        event["latency_ms"] = round((end - start).total_seconds() * 1000, 3)

    if ("run_id" in correlation) != ("run_attempt" in correlation):
        raise ObservationError("run_id and run_attempt must be supplied together")

    for field in sorted(_CORRELATION_FIELDS):
        source_value = record.get(field)
        caller_value = correlation.get(field)
        if source_value is not None and caller_value is not None and source_value != caller_value:
            raise ObservationError(f"{field} conflicts with authoritative correlation")
        value = caller_value if caller_value is not None else source_value
        if value is None:
            continue
        if field in {"run_id", "run_attempt"}:
            event[field] = _positive_int(value, field)
        elif field == "source_sha":
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
                raise ObservationError("source_sha must be a 40-character lowercase commit SHA")
            event[field] = value
        else:
            event[field] = _identifier(value, field, required=True)

    if event.get("model_id") is None and "model_id" in record:
        reason = event.get("model_id_reason")
        if reason is None:
            raise ObservationError("model_id_reason is required when model_id is null")
    elif "model_id_reason" in event:
        raise ObservationError("model_id_reason is reserved for an unknown model_id")
    identity_fields = (
        "provider_id", "model_id", "requested_model_id", "protocol", "started_at", "request_id",
        "workflow_id", "run_id", "run_attempt", "temporal_workflow_id",
        "doe_campaign_id", "experiment_instance_key", "instance_key",
        "dispatch_ts", "selection_reason", "agent_id", "task_id", "source_sha",
    )
    identity = {key: event[key] for key in identity_fields if key in event}
    canonical = json.dumps(identity, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    event["event_id"] = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return event


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", help="provider invocation metadata JSONL")
    parser.add_argument("--output", default="provider-observations.jsonl")
    for field in sorted(_CORRELATION_FIELDS):
        parser.add_argument(f"--{field.replace('_', '-')}")
    args = parser.parse_args(argv)
    correlation = {
        field: getattr(args, field)
        for field in _CORRELATION_FIELDS
        if getattr(args, field) is not None
    }
    if ("run_id" in correlation) != ("run_attempt" in correlation):
        parser.error("--run-id and --run-attempt must be supplied together")
    if "run_id" in correlation:
        try:
            correlation["run_id"] = int(correlation["run_id"])
            correlation["run_attempt"] = int(correlation["run_attempt"])
        except ValueError:
            parser.error("--run-id and --run-attempt must be integers")

    converted: list[dict[str, Any]] = []
    source = Path(args.input)
    for line_number, line in enumerate(source.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            raw = json.loads(line)
            if not isinstance(raw, dict):
                raise ObservationError("record must be a JSON object")
            converted.append(normalize_observation(raw, correlation=correlation))
        except (json.JSONDecodeError, ObservationError) as exc:
            print(f"{source}:{line_number}: {exc}", file=sys.stderr)
            return 2
    target = Path(args.output)
    target.write_text(
        "".join(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\n" for event in converted),
        encoding="utf-8",
    )
    print(json.dumps({"converted": len(converted), "schema": SCHEMA}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
