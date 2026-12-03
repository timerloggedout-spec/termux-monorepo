#!/usr/bin/env python3
"""Validate QUE execution-route completion receipts.

COMPLETE requires provider execution dispatched through GitHub Actions, provider
and model identity, workflow run IDs, and an arm-bound pre-flight headroom
stamp captured before dispatch. Seat execution and incomplete route evidence
classify as DEVIATION. Standard-library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

SCHEMA = "execution-route-completion/v1"
PREFLIGHT_SCHEMA = "execution-route-preflight/v1"


class ExecutionRouteError(ValueError):
    """Raised when a receipt cannot be accepted as COMPLETE."""

    def __init__(self, classification: str, reason_codes: list[str]):
        self.classification = classification
        self.reason_codes = reason_codes
        super().__init__(f"{classification}: " + ", ".join(reason_codes))


def _timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field}-missing")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field}-invalid") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field}-timezone-required")
    return parsed


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def assess_completion(record: Any) -> dict[str, Any]:
    """Return classification, validity, and stable reason codes."""
    if not isinstance(record, dict):
        return {"classification": "INVALID", "valid": False, "reason_codes": ["record-must-be-object"]}
    if record.get("schema") != SCHEMA:
        return {"classification": "INVALID", "valid": False, "reason_codes": ["schema-mismatch"]}

    status = record.get("completion_status")
    if status == "FAILED":
        return {"classification": "FAILED", "valid": False, "reason_codes": ["execution-failed"]}
    if status == "DEVIATION":
        deviation = record.get("deviation")
        reasons = deviation.get("reason_codes", []) if isinstance(deviation, dict) else []
        return {"classification": "DEVIATION", "valid": False, "reason_codes": reasons or ["declared-deviation"]}
    if status != "COMPLETE":
        return {"classification": "INVALID", "valid": False, "reason_codes": ["completion-status-invalid"]}

    reasons: list[str] = []
    if not _nonempty(record.get("completion_id")) or not _nonempty(record.get("task_ref")):
        reasons.append("missing-completion-identity")
    route_class = record.get("route_class")
    if route_class == "seat-executed":
        reasons.append("seat-executed")
    elif route_class != "provider-actions":
        reasons.append("invalid-route-class")

    execution = record.get("execution")
    if not isinstance(execution, dict):
        execution = {}
    provider, model, arm_id = execution.get("provider"), execution.get("model"), execution.get("arm_id")
    if not _nonempty(provider):
        reasons.append("missing-provider")
    if not _nonempty(model):
        reasons.append("missing-model")
    if not _nonempty(arm_id):
        reasons.append("missing-arm-id")

    actions = execution.get("actions")
    run_ids = actions.get("workflow_run_ids") if isinstance(actions, dict) else None
    if (not isinstance(run_ids, list) or not run_ids
            or any(type(run_id) is not int or run_id <= 0 for run_id in run_ids)
            or len(set(run_ids)) != len(run_ids)):
        reasons.append("missing-actions-run-ids")

    preflight = record.get("preflight_stamp")
    if not isinstance(preflight, dict):
        reasons.append("missing-preflight-stamp")
    else:
        if preflight.get("schema") != PREFLIGHT_SCHEMA:
            reasons.append("missing-preflight-stamp")
        if preflight.get("arm_id") != arm_id:
            reasons.append("preflight-arm-mismatch")
        if preflight.get("provider") != provider:
            reasons.append("preflight-provider-mismatch")
        if preflight.get("model") != model:
            reasons.append("preflight-model-mismatch")
        if not _nonempty(preflight.get("quota_class")):
            reasons.append("preflight-quota-class-missing")
        preflight_run_id = preflight.get("workflow_run_id")
        if (type(preflight_run_id) is not int or preflight_run_id <= 0
                or not isinstance(run_ids, list) or preflight_run_id not in run_ids):
            reasons.append("preflight-run-mismatch")

        headroom = preflight.get("headroom")
        if not isinstance(headroom, dict):
            reasons.append("headroom-unknown")
        else:
            available, required = headroom.get("available"), headroom.get("required")
            numeric = (
                isinstance(available, (int, float)) and not isinstance(available, bool)
                and isinstance(required, (int, float)) and not isinstance(required, bool)
                and math.isfinite(available) and math.isfinite(required)
            )
            if headroom.get("status") == "insufficient" or (numeric and available < required):
                reasons.append("headroom-insufficient")
            elif headroom.get("status") != "sufficient" or not numeric:
                reasons.append("headroom-unknown")
            elif available < 0 or required <= 0 or not _nonempty(headroom.get("unit")):
                reasons.append("headroom-unknown")

        try:
            captured_at = _timestamp(preflight.get("captured_at"), "preflight-captured-at")
            dispatched_at = _timestamp(record.get("dispatched_at"), "dispatch-timestamp")
            if captured_at > dispatched_at:
                reasons.append("preflight-after-dispatch")
            completed_at = _timestamp(record.get("completed_at"), "completed-at")
            if completed_at < dispatched_at:
                reasons.append("completion-before-dispatch")
        except ValueError:
            reasons.append("preflight-after-dispatch")
    else:
        try:
            dispatched_at = _timestamp(record.get("dispatched_at"), "dispatch-timestamp")
            completed_at = _timestamp(record.get("completed_at"), "completed-at")
            if completed_at < dispatched_at:
                reasons.append("completion-before-dispatch")
        except ValueError:
            reasons.append("invalid-completion-timestamp")

    if reasons:
        return {"classification": "DEVIATION", "valid": False,
                "reason_codes": list(dict.fromkeys(reasons))}
    return {"classification": "COMPLETE", "valid": True, "reason_codes": []}


def validate_completion(record: Any) -> dict[str, Any]:
    """Return a valid COMPLETE receipt; raise otherwise."""
    result = assess_completion(record)
    if not result["valid"]:
        raise ExecutionRouteError(result["classification"], result["reason_codes"])
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, help="completion receipt JSON path")
    args = parser.parse_args(argv)
    try:
        record = json.loads(args.receipt.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"classification": "INVALID", "reason_codes": ["input-unreadable"],
                          "detail": str(exc)}), file=sys.stderr)
        return 2
    result = assess_completion(record)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
