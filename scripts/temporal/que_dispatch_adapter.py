#!/usr/bin/env python3
"""Translate an already-fired QUE dispatch stamp into a Temporal provider request.

QUE retains claim, eligibility, quota, arm selection, and dispatch authority.
This adapter consumes the resulting dispatch-executor/stamp-v1 receipt only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from scripts.temporal.provider_invocation_activity import provider_protocol

ROOT = Path(__file__).resolve().parents[2]
_SAFE_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:/_-]{0,255}$")
_SAFE_MODEL = re.compile(r"^[A-Za-z0-9@][A-Za-z0-9@._:+/-]{0,511}$")
_SHA = re.compile(r"^[0-9a-f]{40}$")
_CORRELATION_FIELDS = {
    "workflow_id", "run_id", "run_attempt", "doe_campaign_id",
    "experiment_instance_key", "instance_key", "agent_id", "task_id", "source_sha",
}
_REQUIRED_STAMP_FIELDS = {
    "schema", "instance_key", "arm_instance_key", "model", "model_version",
    "dispatch_id", "timestamp", "entry", "task_ref", "trigger", "set_index",
    "cumulative_n", "selection_reason", "outcome", "usage", "route_id",
    "quota_class", "preflight",
}


def _timestamp(value: Any, field: str) -> datetime:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a timezone-aware timestamp")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be a timezone-aware timestamp") from None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must be a timezone-aware timestamp")
    return parsed


def _git_blob_sha(path: Path) -> str:
    """Match git rev-parse HEAD:path (Git blob SHA-1; legacy stamp field says sha256)."""
    content = path.read_bytes()
    header = b"blob " + str(len(content)).encode("ascii") + b"\\0"
    return hashlib.sha1(header + content).hexdigest()


def _verify_executor_provenance(instance: Mapping[str, Any]) -> None:
    expected = {
        "tools_ref": "scripts/ops/dispatch_executor.py",
        "system_prompt_ref": ".github/workflows/dispatch-executor.yml",
        "role": "dispatch-executor",
        "moniker": "fleet-dispatch-executor",
        "context": "admitted-dispatch-executor #5176",
    }
    for field, value in expected.items():
        if instance.get(field) != value:
            raise ValueError(f"dispatch executor provenance {field} mismatch")
    for ref_field, sha_field in (
        ("tools_ref", "tools_sha256"),
        ("system_prompt_ref", "system_prompt_sha256"),
    ):
        ref = instance[ref_field]
        supplied_sha = instance.get(sha_field)
        if not isinstance(supplied_sha, str) or not _SHA.fullmatch(supplied_sha):
            raise ValueError(f"dispatch executor provenance {sha_field} must be a 40-character Git blob SHA")
        if _git_blob_sha(ROOT / ref) != supplied_sha:
            raise ValueError(f"dispatch executor provenance {ref} is stale or mismatched")


def _messages(value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list) or not 1 <= len(value) <= 16:
        raise ValueError("messages must contain between 1 and 16 entries")
    result = []
    total_chars = 0
    for message in value:
        if not isinstance(message, Mapping) or set(message) != {"role", "content"}:
            raise ValueError("each message must contain exactly role and content")
        role, content = message.get("role"), message.get("content")
        if role not in {"system", "user", "assistant"} or not isinstance(content, str):
            raise ValueError("message role or content is invalid")
        if len(content) > 16000:
            raise ValueError("message content exceeds 16,000 characters")
        total_chars += len(content)
        result.append({"role": role, "content": content})
    if total_chars > 32000:
        raise ValueError("messages exceed 32,000 total characters")
    return result


def build_provider_payload(
    stamp: Mapping[str, Any],
    messages: Any,
    arms_registry: Mapping[str, Any],
    *,
    data_class: str,
    correlation: Mapping[str, Any] | None = None,
    max_tokens: int = 300,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build a provider request from an authoritative, already-fired QUE stamp."""
    if not isinstance(stamp, Mapping) or stamp.get("schema") != "dispatch-executor/stamp-v1":
        raise ValueError("dispatch stamp schema must be dispatch-executor/stamp-v1")
    missing = _REQUIRED_STAMP_FIELDS - set(stamp)
    if missing:
        raise ValueError(f"dispatch stamp is missing required fields: {sorted(missing)}")
    if stamp.get("outcome") != "fired":
        raise ValueError("Temporal handoff requires an already-fired QUE dispatch")
    if stamp.get("quota_class") != "free-tier":
        raise ValueError("Temporal provider handoff requires free-tier quota_class")
    usage = stamp.get("usage")
    if not isinstance(usage, Mapping) or usage.get("quota_class") != "free-tier":
        raise ValueError("dispatch usage quota_class must confirm free-tier")
    for field in ("entry", "task_ref", "trigger"):
        if not isinstance(stamp.get(field), str) or not stamp[field]:
            raise ValueError(f"dispatch stamp {field} is required")
    for field in ("set_index", "cumulative_n"):
        value = stamp.get(field)
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise ValueError(f"dispatch stamp {field} must be a positive integer")
    if not isinstance(stamp.get("instance_key"), Mapping):
        raise ValueError("dispatch instance_key provenance object is required")
    _verify_executor_provenance(stamp["instance_key"])
    if data_class != "public":
        raise ValueError("provider invocation requires data_class=public")
    dispatch_id = stamp.get("dispatch_id")
    if not isinstance(dispatch_id, str) or not _SAFE_ID.fullmatch(dispatch_id):
        raise ValueError("dispatch_id must be a bounded identifier")
    dispatch_dt = _timestamp(stamp.get("timestamp"), "dispatch timestamp")
    dispatch_ts = stamp["timestamp"]
    selection_reason = stamp.get("selection_reason")
    if (
        not isinstance(selection_reason, str)
        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:/_ -]{0,127}", selection_reason)
    ):
        raise ValueError("dispatch selection_reason must be a bounded safe label")

    preflight = stamp.get("preflight")
    if not isinstance(preflight, Mapping):
        raise ValueError("QUE preflight receipt is required")
    for field in ("bucket", "source"):
        if not isinstance(preflight.get(field), str) or not preflight[field]:
            raise ValueError(f"preflight.{field} is required")
    preflight_dt = _timestamp(preflight.get("ts"), "preflight timestamp")
    if preflight_dt > dispatch_dt:
        raise ValueError("preflight timestamp must precede dispatch timestamp")
    headroom = preflight.get("headroom")
    if (
        isinstance(headroom, bool) or not isinstance(headroom, (int, float))
        or not math.isfinite(headroom) or headroom < 1
    ):
        raise ValueError("preflight headroom must be finite and at least one")

    arm_instance = stamp.get("arm_instance_key")
    if not isinstance(arm_instance, Mapping):
        raise ValueError("arm_instance_key is required")
    arm_id = arm_instance.get("arm_id")
    if not isinstance(arm_id, str) or not _SAFE_ID.fullmatch(arm_id):
        raise ValueError("arm_instance_key.arm_id must be a bounded identifier")
    arms = arms_registry.get("arms")
    if not isinstance(arms, list):
        raise ValueError("build-arms registry must contain an arms list")
    arm = next((row for row in arms if isinstance(row, Mapping) and row.get("arm_id") == arm_id), None)
    if arm is None:
        raise ValueError("dispatch arm is absent from the current build-arms registry")
    endpoint = arm.get("endpoint")
    if not isinstance(endpoint, Mapping):
        raise ValueError("dispatch arm has no native endpoint")
    provider_id = endpoint.get("provider")
    route_id = endpoint.get("route_id")
    model_id = arm.get("model")
    if not isinstance(provider_id, str) or provider_protocol(provider_id) is None:
        raise ValueError("dispatch arm provider has no registered native endpoint")
    if not isinstance(route_id, str) or route_id != stamp.get("route_id") or route_id != arm_instance.get("route_id"):
        raise ValueError("dispatch route_id conflicts with the canonical arm registry")
    if not isinstance(model_id, str) or not _SAFE_MODEL.fullmatch(model_id):
        raise ValueError("arm model must be an exact bounded provider model identifier")
    if model_id != stamp.get("model") or model_id != arm_instance.get("model"):
        raise ValueError("dispatch model conflicts with the canonical arm registry")
    if arm.get("model_version") != stamp.get("model_version"):
        raise ValueError("dispatch model_version conflicts with the canonical arm registry")
    expected_bucket = f"{arm_id}-free-tier"
    if preflight.get("bucket") != expected_bucket:
        raise ValueError("preflight bucket conflicts with the canonical arm quota bucket")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or not 1 <= max_tokens <= 1024:
        raise ValueError("max_tokens must be between 1 and 1024")

    if correlation is None:
        corr: dict[str, Any] = {}
    elif isinstance(correlation, Mapping):
        corr = dict(correlation)
    else:
        raise ValueError("correlation must be an object")
    if set(corr) - _CORRELATION_FIELDS:
        raise ValueError("correlation contains unsupported or Temporal-owned fields")
    experiment_key = corr.get("experiment_instance_key", dispatch_id)
    if experiment_key != dispatch_id:
        raise ValueError("experiment_instance_key must match the QUE dispatch_id")
    corr["experiment_instance_key"] = dispatch_id
    corr.setdefault("task_id", dispatch_id)
    for field in ("workflow_id", "doe_campaign_id", "instance_key", "agent_id", "task_id"):
        value = corr.get(field)
        if value is not None and (not isinstance(value, str) or not _SAFE_ID.fullmatch(value)):
            raise ValueError(f"correlation.{field} must be a bounded identifier")
    if ("run_id" in corr) != ("run_attempt" in corr):
        raise ValueError("run_id and run_attempt must be supplied together")
    for field in ("run_id", "run_attempt"):
        if field in corr and (
            isinstance(corr[field], bool) or not isinstance(corr[field], int) or corr[field] < 1
        ):
            raise ValueError(f"correlation.{field} must be a positive integer")
    if "source_sha" in corr and (
        not isinstance(corr["source_sha"], str) or not _SHA.fullmatch(corr["source_sha"])
    ):
        raise ValueError("correlation.source_sha must be a 40-character lowercase SHA")

    request = {
        "provider_id": provider_id,
        "model_id": model_id,
        "protocol": provider_protocol(provider_id),
        "data_class": data_class,
        "messages": _messages(messages),
        "max_tokens": max_tokens,
        "selection_reason": selection_reason,
        "dispatch_ts": dispatch_ts,
    }
    return request, corr


def main(argv: list[str] | None = None) -> int:
    """Convert a QUE stamp and task messages into Temporal client JSON inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stamp-file", required=True)
    parser.add_argument("--messages-file", required=True)
    parser.add_argument("--arms-file", default=str(ROOT / "ops/dispatch/build-arms.json"))
    parser.add_argument("--correlation-file")
    parser.add_argument("--data-class", choices=["public"], required=True)
    parser.add_argument("--max-tokens", type=int, default=300)
    parser.add_argument("--request-out", required=True)
    parser.add_argument("--correlation-out", required=True)
    args = parser.parse_args(argv)
    stamp = json.loads(Path(args.stamp_file).read_text(encoding="utf-8"))
    messages = json.loads(Path(args.messages_file).read_text(encoding="utf-8"))
    arms = json.loads(Path(args.arms_file).read_text(encoding="utf-8"))
    correlation = json.loads(Path(args.correlation_file).read_text(encoding="utf-8")) if args.correlation_file else {}
    request, corr = build_provider_payload(
        stamp, messages, arms, data_class=args.data_class,
        correlation=correlation, max_tokens=args.max_tokens,
    )
    for path, value in ((args.request_out, request), (args.correlation_out, corr)):
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "dispatch_id": stamp["dispatch_id"],
        "arm_id": stamp["arm_instance_key"]["arm_id"],
        "provider_id": request["provider_id"],
        "model_id": request["model_id"],
        "data_class": args.data_class,
        "handoff": "prepared",
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
