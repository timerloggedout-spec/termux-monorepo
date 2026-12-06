#!/usr/bin/env python3
"""Validate ATES JSONL and run the existing pure throughput reducer."""
from __future__ import annotations

import argparse
import datetime
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from she.metrics.agent_throughput import reduce_events

_ALLOWED = {
    "timestamp", "event", "agent_id", "task_id", "tool", "status",
    "duration_ms", "latency_ms", "active_seconds", "inference_seconds",
    "tokens_in", "tokens_out", "complexity_score", "metrics",
    "gha_run_id", "gha_run_attempt", "source_sha",
}
_EVENTS = {"task_started", "task_completed", "tool_call", "tool_retry", "handoff", "active_window"}
_STATUSES = {"success", "failed", "error", "skipped"}
_METRICS = {"additions", "deletions", "files_changed", "complexity_score"}
_SHA = re.compile(r"^[0-9a-f]{40}$")


def _validate_event(event: Any, line_number: int) -> dict[str, Any]:
    if not isinstance(event, dict):
        raise ValueError(f"line {line_number}: event must be an object")
    extra = set(event) - _ALLOWED
    if extra:
        raise ValueError(f"line {line_number}: unsupported fields: {sorted(extra)}")
    if not isinstance(event.get("timestamp"), str) or event.get("event") not in _EVENTS:
        raise ValueError(f"line {line_number}: timestamp and recognized event are required")
    try:
        stamp = datetime.datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"line {line_number}: invalid timestamp") from None
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError(f"line {line_number}: timestamp requires timezone")
    if "status" in event and event["status"] not in _STATUSES:
        raise ValueError(f"line {line_number}: invalid status")
    for field in ("agent_id", "task_id", "tool"):
        if field in event and (not isinstance(event[field], str) or not event[field]):
            raise ValueError(f"line {line_number}: {field} must be a non-empty string")
    for field in (
        "duration_ms", "latency_ms", "active_seconds", "inference_seconds",
        "tokens_in", "tokens_out", "complexity_score",
    ):
        if field in event:
            value = event[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"line {line_number}: {field} must be finite and non-negative")
    if "metrics" in event:
        metrics = event["metrics"]
        if not isinstance(metrics, dict) or set(metrics) - _METRICS:
            raise ValueError(f"line {line_number}: metrics object exceeds the closed schema")
        for name, value in metrics.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError(f"line {line_number}: metrics.{name} must be finite and non-negative")
    for field in ("gha_run_id", "gha_run_attempt"):
        if field in event and (
            isinstance(event[field], bool) or not isinstance(event[field], int) or event[field] < 1
        ):
            raise ValueError(f"line {line_number}: {field} must be a positive integer")
    if "source_sha" in event and (
        not isinstance(event["source_sha"], str) or not _SHA.fullmatch(event["source_sha"])
    ):
        raise ValueError(f"line {line_number}: source_sha must be a 40-character lowercase SHA")
    return event


def read_events(source: str) -> list[dict[str, Any]]:
    """Read and validate one JSONL stream from a file or stdin."""
    if source == "-":
        lines = sys.stdin
    else:
        lines = Path(source).open(encoding="utf-8")
    events = []
    for line_number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"line {line_number}: invalid JSON: {exc.msg}") from None
        events.append(_validate_event(event, line_number))
    if source != "-":
        lines.close()
    return events


def main(argv: list[str] | None = None) -> int:
    """Validate event JSONL and emit the canonical reducer result."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--events-file", default="-", help="ATES JSONL file or '-' for stdin")
    parser.add_argument("--sequential-baseline-sec", type=float)
    args = parser.parse_args(argv)
    events = read_events(args.events_file)
    result = reduce_events(events, sequential_baseline_sec=args.sequential_baseline_sec)
    print(json.dumps(result.to_dict(), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
