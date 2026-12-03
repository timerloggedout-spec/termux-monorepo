#!/usr/bin/env python3
"""Emit and merge the immutable build-dispatch provenance stamp."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
NOT_ESTABLISHED = "NOT_ESTABLISHED"
SCHEMA = "build-dispatch-stamp/v2"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_doe_instance_key(provider: str, model: str, system_prompt_sha256: str,
                               tools_sha256: str, role: str, moniker: str, context: str) -> str:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from scripts.doe.instance_key import instance_key

    return instance_key(
        provider=provider,
        model=model,
        system_prompt_sha256=system_prompt_sha256,
        tools_sha256_=tools_sha256,
        role=role,
        moniker=moniker,
        context=context,
    )


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def read_meminfo() -> dict[str, int]:
    values: dict[str, int] = {}
    path = Path("/proc/meminfo")
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, _, value = line.partition(":")
            parts = value.strip().split()
            if parts and parts[0].isdigit():
                values[key] = int(parts[0])
    return values


def preflight_resources() -> dict:
    mem = read_meminfo()
    disk = shutil.disk_usage(Path.cwd())
    try:
        load1 = os.getloadavg()[0]
    except (AttributeError, OSError):
        load1 = None
    total = mem.get("MemTotal")
    available = mem.get("MemAvailable")
    ratio = (available / total) if total else None
    if ratio is None:
        state = "UNMEASURED"
    elif ratio < 0.10:
        state = "CRITICAL"
    elif ratio < 0.20:
        state = "LOW"
    else:
        state = "HEALTHY"
    return {
        "captured_at": utc_now(),
        "host": {
            "hostname": socket.gethostname(),
            "os": platform.system(),
            "release": platform.release(),
            "runner_os": os.environ.get("RUNNER_OS", platform.system()),
            "runner_arch": os.environ.get("RUNNER_ARCH", platform.machine()),
        },
        "resources": {
            "ram_total_kb": total,
            "ram_available_kb": available,
            "disk_total_bytes": disk.total,
            "disk_free_bytes": disk.free,
            "load1": load1,
            "headroom_ratio": round(ratio, 4) if ratio is not None else None,
            "headroom_state": state,
        },
    }


def load_arm(registry_path: Path, arm_id: str) -> dict:
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    if registry.get("schema") != "build-arms/v1":
        raise ValueError("Build arm registry schema mismatch")
    matches = [arm for arm in registry.get("arms", []) if arm.get("arm_id") == arm_id]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one registry arm for {arm_id!r}; found {len(matches)}")
    return matches[0]


def task_content_info(path: Path) -> tuple[str, int, str, int]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    body_bytes = (payload.get("body") or "").encode("utf-8")
    title_bytes = (payload.get("title") or "").encode("utf-8")
    return sha256_bytes(body_bytes), len(body_bytes), sha256_bytes(title_bytes), len(title_bytes)


def build_stamp(args: argparse.Namespace) -> dict:
    sys.path.insert(0, str(ROOT))
    from scripts.ops.build_arm_harness import CONTEXT, MONIKER, ROLE, system_prompt_text, tool_definitions

    arm = load_arm(Path(args.registry), args.arm_id)
    endpoint = arm.get("endpoint") or {}
    provider = endpoint.get("provider") or NOT_ESTABLISHED
    model = arm.get("model") or NOT_ESTABLISHED
    model_version = arm.get("model_version") or model
    task_ref = f"{args.repository}#{args.issue}"
    task_url = f"https://github.com/{args.repository}/issues/{args.issue}"
    task_sha, task_body_bytes, title_sha, title_bytes = task_content_info(Path(args.task_body_file))
    workflow_path = Path(".github/workflows/build-dispatch.yml")
    workflow_sha = sha256_file(workflow_path)
    arm_registry_sha = sha256_file(Path(args.registry))
    harness_path = Path("scripts/ops/build_arm_harness.py")
    harness_sha = sha256_file(harness_path)
    claude_path = Path("CLAUDE.md")
    claude_sha = sha256_file(claude_path)

    instance_key = NOT_ESTABLISHED
    if arm.get("harness") == "generic-agent-loop":
        prompt_sha = sha256_bytes(system_prompt_text().encode("utf-8"))
        tools_sha = sha256_bytes(json.dumps(tool_definitions(), sort_keys=True).encode("utf-8"))
        instance_key = canonical_doe_instance_key(provider, model, prompt_sha, tools_sha, ROLE, MONIKER, CONTEXT)
        prompt_refs = [
            {"ref": "scripts/ops/build_arm_harness.py#system_prompt_text", "sha256": prompt_sha},
            {"ref": f"{args.repository}#{args.issue}:issue-title", "sha256": title_sha},
            {"ref": f"{args.repository}#{args.issue}:issue-body", "sha256": task_sha},
        ]
        tool_refs = [
            {"ref": "scripts/ops/build_arm_harness.py#tool_definitions", "sha256": tools_sha},
        ]
    elif arm.get("harness") == "run-gemini-cli":
        workflow_text = workflow_path.read_text(encoding="utf-8")
        prompt_start = workflow_text.index("- name: Run Gemini CLI builder")
        prompt_end = workflow_text.index("- name: Fetch the build task (generic arm)", prompt_start)
        prompt_step = workflow_text[prompt_start:prompt_end]
        prompt_marker = "          prompt: |\n"
        prompt_body_start = workflow_text.index(prompt_marker, prompt_start) + len(prompt_marker)
        prompt_text = workflow_text[prompt_body_start:prompt_end]
        prompt_sha = sha256_bytes(prompt_text.encode("utf-8"))
        prompt_config_sha = sha256_bytes(prompt_step.encode("utf-8"))
        action_ref = next((line.split("uses:", 1)[1].strip().split(" #", 1)[0]
                           for line in prompt_step.splitlines() if "uses:" in line), None)
        if not action_ref:
            raise ValueError("Gemini builder action reference is missing from build-dispatch.yml")
        action_sha = sha256_bytes(action_ref.encode("utf-8"))
        prompt_refs = [
            {"ref": ".github/workflows/build-dispatch.yml#Run-Gemini-CLI-builder.prompt", "sha256": prompt_sha},
            {"ref": f"{args.repository}#{args.issue}:issue-title", "sha256": title_sha},
            {"ref": f"{args.repository}#{args.issue}:issue-body", "sha256": task_sha},
        ]
        tool_refs = [
            {"ref": action_ref, "sha256": action_sha},
            {"ref": ".github/workflows/build-dispatch.yml#Run-Gemini-CLI-builder.configuration", "sha256": prompt_config_sha},
        ]
        instance_key = canonical_doe_instance_key(provider, model, prompt_sha, action_sha, ROLE, MONIKER, CONTEXT)
    else:
        raise ValueError(f"Unsupported build-dispatch harness: {arm.get('harness')!r}")

    ts = utc_now()
    run_id = str(args.run_id)
    run_attempt = int(args.run_attempt)
    dispatch_id = f"build-dispatch-{run_id}-{args.arm_id}"
    source_sha = args.source_sha or subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    route_id = endpoint.get("route_id") or NOT_ESTABLISHED
    refs = [
        {"ref": "CLAUDE.md", "sha256": claude_sha, "bytes": claude_path.stat().st_size},
        {"ref": args.registry, "sha256": arm_registry_sha, "bytes": Path(args.registry).stat().st_size},
        {"ref": str(harness_path), "sha256": harness_sha, "bytes": harness_path.stat().st_size},
        {"ref": str(workflow_path), "sha256": workflow_sha, "bytes": workflow_path.stat().st_size},
    ]
    return {
        "dispatch_id": dispatch_id,
        "schema": SCHEMA,
        "ts": ts,
        "dispatch_timestamp": ts,
        "task_class": "entry-build",
        "entry": f"issue-{args.issue}",
        "task_ref": task_ref,
        "trigger": args.trigger,
        "provider": provider,
        "model": model,
        "model_version": f"{model}@{model_version}",
        "endpoint": route_id,
        "route_endpoint_id": route_id,
        "arm": args.arm_id,
        "arm_id": args.arm_id,
        "harness": arm.get("harness") or NOT_ESTABLISHED,
        "moniker": "providers-dispatch-fix",
        "role": "builder",
        "context": "build-dispatch multi-arm (#5151)",
        "instance": {
            "provider": provider,
            "model": model,
            "system_prompt": {"ref": prompt_refs[0]["ref"], "sha256": prompt_refs[0]["sha256"]},
            "tools": {"ref": tool_refs[0]["ref"], "sha256": tool_refs[0]["sha256"]},
            "role": ROLE,
            "moniker": MONIKER,
            "context": CONTEXT,
        },
        "instance_key": instance_key,
        "run": {
            "session_id": None,
            "workflow": "build-dispatch.yml",
            "run_id": run_id,
            "run_attempt": run_attempt,
            "url": f"{args.server_url}/{args.repository}/actions/runs/{run_id}",
        },
        "run_id": run_id,
        "set_index": 1,
        "cumulative_n": 1,
        "selection_reason": args.selection_reason or NOT_ESTABLISHED,
        "selection": {
            "arm": args.arm_id,
            "basis": args.selection_reason or NOT_ESTABLISHED,
            "manager": "build-dispatch",
            "request": str(args.issue),
        },
        "outcome": {
            "status": "dispatched",
            "summary": "Dispatch admitted; provider execution pending",
            "artifact": None,
            "evidence_ref": task_ref,
            "origin": "live",
            "corroboration_state": "single-leg",
            "gate_call": None,
            "confirmed": None,
        },
        "usage": {
            "status": "not_established",
            "tokens_in": None,
            "tokens_out": None,
            "tokens": None,
            "cost": None,
            "latency_ms": None,
            "retries": 0,
            "bucket_slice_id": f"{args.arm_id}:{args.quota_class}",
        },
        "quota": {
            "pool": provider,
            "slice": args.quota_class,
            "cost_class": (arm.get("budget") or {}).get("class") or NOT_ESTABLISHED,
        },
        "quota_class": args.quota_class,
        "origin": "live",
        "arm_state": "unknown",
        "provider_model": {
            "provider": provider,
            "model": model,
            "version": model_version,
        },
        "doe_arm": {
            "tournament_id": "build-arm-pool-v1",
            "tournament_issue": 5151,
            "arm_id": args.arm_id,
            "harness": arm.get("harness") or NOT_ESTABLISHED,
            "set_index": 1,
            "cumulative_n": 1,
            "selection_reason": args.selection_reason or NOT_ESTABLISHED,
            "quota_class": args.quota_class,
        },
        "actions_run_ids": [{
            "workflow": "build-dispatch.yml",
            "run_id": run_id,
            "run_attempt": run_attempt,
            "url": f"{args.server_url}/{args.repository}/actions/runs/{run_id}",
        }],
        "routing": {
            "route": "build-dispatch",
            "route_class": "runtime-selected-provider-arm",
            "endpoint_id": route_id,
            "selection_reason": args.selection_reason or NOT_ESTABLISHED,
        },
        "context_available": {
            "repository": args.repository,
            "source_ref": args.source_ref,
            "source_sha": source_sha,
            "task_ref": task_url,
            "task_title_sha256": title_sha,
            "task_title_bytes": title_bytes,
            "task_body_sha256": task_sha,
            "task_body_bytes": task_body_bytes,
            "reference_bytes_total": sum(ref["bytes"] for ref in refs),
            "available_bytes_total": title_bytes + task_body_bytes + sum(ref["bytes"] for ref in refs),
            "refs": refs,
        },
        "prompt_refs": prompt_refs,
        "tool_refs": tool_refs,
        "preflight_stamp": preflight_resources(),
    }


def merge_stamp(stamp_path: Path, preflight_path: Path) -> dict:
    dispatch = json.loads(preflight_path.read_text(encoding="utf-8"))
    stamp = json.loads(stamp_path.read_text(encoding="utf-8")) if stamp_path.exists() else dispatch.copy()
    # Dispatch-time fields own their values; builder completion owns outcome and usage.
    for key in (
        "dispatch_id", "schema", "ts", "dispatch_timestamp", "provider_model", "doe_arm",
        "actions_run_ids", "routing", "context_available", "prompt_refs", "tool_refs",
        "preflight_stamp", "provider", "model", "model_version", "endpoint", "route_endpoint_id",
        "arm", "arm_id", "harness", "task_ref", "trigger", "selection_reason", "selection",
        "run_id", "set_index", "cumulative_n", "quota", "quota_class", "instance",
        "instance_key", "moniker", "role", "context", "task_class", "entry", "origin",
    ):
        stamp[key] = dispatch[key]
    prior_run = stamp.get("run") or {}
    merged_run = dict(prior_run)
    merged_run.update({key: value for key, value in dispatch["run"].items() if value is not None})
    stamp["run"] = merged_run
    stamp["schema"] = SCHEMA
    stamp.setdefault("outcome", dispatch["outcome"])
    stamp.setdefault("usage", dispatch["usage"])
    validate_stamp(stamp)
    stamp_path.write_text(json.dumps(stamp, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return stamp


def validate_stamp(stamp: dict) -> None:
    def require_keys(value: dict, keys: tuple[str, ...], label: str) -> None:
        if not isinstance(value, dict):
            raise ValueError(f"{label} must be an object")
        missing = [key for key in keys if key not in value]
        if missing:
            raise ValueError(f"{label} missing required fields: " + ", ".join(missing))

    required = (
        "dispatch_id", "schema", "ts", "dispatch_timestamp", "task_class", "entry", "task_ref",
        "trigger", "provider", "model", "model_version", "endpoint", "route_endpoint_id", "arm",
        "arm_id", "harness", "moniker", "role", "context", "instance", "instance_key", "run",
        "run_id", "set_index", "cumulative_n", "selection_reason", "selection", "outcome", "usage",
        "quota", "quota_class", "origin", "arm_state", "provider_model", "doe_arm",
        "actions_run_ids", "routing", "context_available", "prompt_refs", "tool_refs", "preflight_stamp",
    )
    missing = [key for key in required if key not in stamp or stamp[key] in (None, "", [], {})]
    if missing:
        raise ValueError("Dispatch stamp missing required fields: " + ", ".join(missing))
    if stamp["schema"] != SCHEMA:
        raise ValueError(f"Dispatch stamp schema must be {SCHEMA}")

    require_keys(stamp["instance"], ("provider", "model", "system_prompt", "tools", "role", "moniker", "context"), "instance")
    require_keys(stamp["run"], ("session_id", "workflow", "run_id", "run_attempt", "url"), "run")
    require_keys(stamp["selection"], ("arm", "basis", "manager", "request"), "selection")
    require_keys(stamp["outcome"], ("status", "summary", "artifact", "evidence_ref", "origin", "corroboration_state", "gate_call", "confirmed"), "outcome")
    require_keys(stamp["usage"], ("status", "tokens_in", "tokens_out", "tokens", "cost", "latency_ms", "retries", "bucket_slice_id"), "usage")
    require_keys(stamp["quota"], ("pool", "slice", "cost_class"), "quota")
    require_keys(stamp["provider_model"], ("provider", "model", "version"), "provider_model")
    require_keys(stamp["doe_arm"], ("tournament_id", "tournament_issue", "arm_id", "harness", "set_index", "cumulative_n", "selection_reason", "quota_class"), "doe_arm")
    require_keys(stamp["routing"], ("route", "route_class", "endpoint_id", "selection_reason"), "routing")
    require_keys(stamp["context_available"], ("repository", "source_ref", "source_sha", "task_ref", "task_title_sha256", "task_title_bytes", "task_body_sha256", "task_body_bytes", "reference_bytes_total", "available_bytes_total", "refs"), "context_available")
    require_keys(stamp["preflight_stamp"], ("captured_at", "host", "resources"), "preflight_stamp")
    require_keys(stamp["preflight_stamp"]["host"], ("hostname", "os", "release", "runner_os", "runner_arch"), "preflight_stamp.host")
    require_keys(stamp["preflight_stamp"]["resources"], ("ram_total_kb", "ram_available_kb", "disk_total_bytes", "disk_free_bytes", "load1", "headroom_ratio", "headroom_state"), "preflight_stamp.resources")

    provider_model = stamp["provider_model"]
    for field in ("provider", "model", "version"):
        if not provider_model.get(field) or provider_model[field] == NOT_ESTABLISHED:
            raise ValueError(f"provider_model.{field} is required at dispatch")
    if stamp["provider"] != provider_model["provider"] or stamp["model"] != provider_model["model"]:
        raise ValueError("Top-level and provider_model identities must agree")
    if stamp["model_version"] != f"{stamp['model']}@{provider_model['version']}":
        raise ValueError("Top-level model version must agree with provider_model.version")
    if stamp["instance"]["provider"] != provider_model["provider"] or stamp["instance"]["model"] != provider_model["model"]:
        raise ValueError("Instance and provider_model identities must agree")
    if stamp["arm_id"] != stamp["doe_arm"]["arm_id"] or stamp["arm"] != stamp["doe_arm"]["arm_id"]:
        raise ValueError("Top-level and DoE arm identities must agree")
    if stamp["harness"] != stamp["doe_arm"]["harness"] or stamp["set_index"] != stamp["doe_arm"]["set_index"] or stamp["cumulative_n"] != stamp["doe_arm"]["cumulative_n"]:
        raise ValueError("Top-level and DoE arm execution metadata must agree")
    if stamp["selection_reason"] == NOT_ESTABLISHED:
        raise ValueError("DoE selection reason must be resolved at dispatch")
    if stamp["selection_reason"] != stamp["doe_arm"]["selection_reason"] or stamp["quota_class"] != stamp["doe_arm"]["quota_class"]:
        raise ValueError("Top-level and DoE arm selection metadata must agree")
    if stamp["selection"]["arm"] != stamp["arm_id"] or stamp["selection"]["basis"] != stamp["selection_reason"]:
        raise ValueError("Selection metadata must agree with the selected arm and reason")
    if stamp["quota"]["slice"] != stamp["quota_class"] or stamp["routing"]["selection_reason"] != stamp["selection_reason"]:
        raise ValueError("Quota and routing metadata must agree with the selected arm")
    if stamp["endpoint"] != stamp["routing"]["endpoint_id"] or stamp["route_endpoint_id"] != stamp["routing"]["endpoint_id"]:
        raise ValueError("Top-level and routing endpoint identities must agree")
    if not stamp["routing"]["route"] or not stamp["routing"]["route_class"] or stamp["routing"]["endpoint_id"] == NOT_ESTABLISHED:
        raise ValueError("Resolved routing decision is required at dispatch")
    if not stamp["instance_key"] or stamp["instance_key"] == NOT_ESTABLISHED:
        raise ValueError("Resolved provider/model instance key is required at dispatch")

    action_runs = stamp["actions_run_ids"]
    if not isinstance(action_runs, list) or not action_runs:
        raise ValueError("At least one Actions run identity is required")
    for action_run in action_runs:
        require_keys(action_run, ("workflow", "run_id", "run_attempt", "url"), "actions_run_ids[]")
    first_run = action_runs[0]
    if stamp["run_id"] != first_run["run_id"] or stamp["run"]["run_id"] != first_run["run_id"]:
        raise ValueError("Actions run identity must agree across the stamp")
    if stamp["run"]["run_attempt"] != first_run["run_attempt"] or first_run["run_attempt"] < 1:
        raise ValueError("Actions run attempt must agree across the stamp")
    if stamp["run"]["workflow"] != first_run["workflow"] or stamp["run"]["url"] != first_run["url"]:
        raise ValueError("Actions workflow reference must agree across the stamp")

    context = stamp["context_available"]
    if not context["repository"] or not context["source_ref"] or not context["task_ref"] or len(context["source_sha"]) != 40 or len(context["task_title_sha256"]) != 64 or len(context["task_body_sha256"]) != 64:
        raise ValueError("Task title/body and source context fingerprints are required at dispatch")
    if context["task_title_bytes"] <= 0 or context["task_body_bytes"] <= 0 or context["reference_bytes_total"] <= 0:
        raise ValueError("Task title/body and repository context must have positive byte sizes")
    if not isinstance(context["refs"], list) or not context["refs"]:
        raise ValueError("Available context references are required")
    for row in context["refs"]:
        require_keys(row, ("ref", "sha256", "bytes"), "context_available.refs[]")
        if len(row["sha256"]) != 64 or row["bytes"] < 0:
            raise ValueError("Available context references require SHA-256 and byte-size fingerprints")
    reference_bytes = sum(row["bytes"] for row in context["refs"])
    if reference_bytes != context["reference_bytes_total"] or context["available_bytes_total"] != context["task_title_bytes"] + context["task_body_bytes"] + reference_bytes:
        raise ValueError("Available context byte totals must reconcile to the referenced files")

    for field in ("prompt_refs", "tool_refs"):
        refs = stamp[field]
        if not isinstance(refs, list) or not refs:
            raise ValueError(f"{field} must contain at least one fingerprint")
        for row in refs:
            require_keys(row, ("ref", "sha256"), f"{field}[]")
            if not row["ref"] or len(row["sha256"]) != 64:
                raise ValueError(f"{field} entries require a reference and SHA-256 fingerprint")
    if not any(row["sha256"] == context["task_title_sha256"] and row["ref"].endswith(":issue-title") for row in stamp["prompt_refs"]):
        raise ValueError("Prompt references must include the dispatch-time issue-title fingerprint")
    if not any(row["sha256"] == context["task_body_sha256"] and row["ref"].endswith(":issue-body") for row in stamp["prompt_refs"]):
        raise ValueError("Prompt references must include the dispatch-time issue-body fingerprint")
    if stamp["instance"]["system_prompt"] != {key: stamp["prompt_refs"][0][key] for key in ("ref", "sha256")}:
        raise ValueError("Instance system prompt must match the first prompt reference")
    if stamp["instance"]["tools"] != {key: stamp["tool_refs"][0][key] for key in ("ref", "sha256")}:
        raise ValueError("Instance tools must match the first tool reference")
    expected_instance_key = canonical_doe_instance_key(
        stamp["instance"]["provider"],
        stamp["instance"]["model"],
        stamp["instance"]["system_prompt"]["sha256"],
        stamp["instance"]["tools"]["sha256"],
        stamp["instance"]["role"],
        stamp["instance"]["moniker"],
        stamp["instance"]["context"],
    )
    if stamp["instance_key"] != expected_instance_key:
        raise ValueError("Instance key must match the canonical DoE instance tuple")
    if not stamp["preflight_stamp"]["captured_at"] or not stamp["preflight_stamp"]["resources"]["headroom_state"]:
        raise ValueError("Pre-flight resource snapshot is required")
    try:
        dispatch_at = datetime.fromisoformat(stamp["dispatch_timestamp"].replace("Z", "+00:00"))
        preflight_at = datetime.fromisoformat(stamp["preflight_stamp"]["captured_at"].replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Dispatch and pre-flight timestamps must be valid ISO-8601 timestamps") from exc
    if dispatch_at.tzinfo is None or preflight_at.tzinfo is None:
        raise ValueError("Dispatch and pre-flight timestamps must include a timezone")
    if preflight_at > dispatch_at:
        raise ValueError("Pre-flight snapshot must be captured at or before dispatch timestamp; post-hoc preflight is invalid")
    resources = stamp["preflight_stamp"]["resources"]
    if resources["headroom_state"] not in {"HEALTHY", "LOW", "CRITICAL", "UNMEASURED"}:
        raise ValueError("Pre-flight headroom state must use the registered classification")
    if resources["ram_total_kb"] is not None and resources["ram_available_kb"] is not None:
        if resources["ram_available_kb"] > resources["ram_total_kb"]:
            raise ValueError("Pre-flight available RAM must fit within total RAM")
    if resources["disk_free_bytes"] > resources["disk_total_bytes"]:
        raise ValueError("Pre-flight free disk must fit within total disk")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    emit = sub.add_parser("emit")
    emit.add_argument("--registry", required=True)
    emit.add_argument("--arm-id", required=True)
    emit.add_argument("--issue", required=True)
    emit.add_argument("--repository", default=os.environ.get("GITHUB_REPOSITORY", ""))
    emit.add_argument("--selection-reason", default=NOT_ESTABLISHED)
    emit.add_argument("--quota-class", default="primary")
    emit.add_argument("--run-id", default=os.environ.get("GITHUB_RUN_ID", ""))
    emit.add_argument("--run-attempt", default=os.environ.get("GITHUB_RUN_ATTEMPT", "1"))
    emit.add_argument("--workflow", default=os.environ.get("GITHUB_WORKFLOW", "build-dispatch"))
    emit.add_argument("--trigger", default=os.environ.get("GITHUB_EVENT_NAME", "workflow_dispatch"))
    emit.add_argument("--source-sha", default=os.environ.get("GITHUB_SHA", ""))
    emit.add_argument("--source-ref", default=os.environ.get("GITHUB_REF", ""))
    emit.add_argument("--server-url", default=os.environ.get("GITHUB_SERVER_URL", "https://github.com"))
    emit.add_argument("--task-body-file", required=True)
    emit.add_argument("--output", required=True)
    merge = sub.add_parser("merge")
    merge.add_argument("--stamp", required=True)
    merge.add_argument("--preflight", required=True)
    args = parser.parse_args(argv)
    if args.command == "emit":
        stamp = build_stamp(args)
        validate_stamp(stamp)
        Path(args.output).write_text(json.dumps(stamp, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"dispatch_id": stamp["dispatch_id"], "schema": stamp["schema"],
                          "provider": stamp["provider"], "model": stamp["model"],
                          "preflight_state": stamp["preflight_stamp"]["resources"]["headroom_state"]}, sort_keys=True))
        return 0
    stamp = merge_stamp(Path(args.stamp), Path(args.preflight))
    print(json.dumps({"dispatch_id": stamp["dispatch_id"], "schema": stamp["schema"], "merged": True}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
