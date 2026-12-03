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


def task_body_info(path: Path) -> tuple[str, int]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    body_bytes = (payload.get("body") or "").encode("utf-8")
    return sha256_bytes(body_bytes), len(body_bytes)


def build_stamp(args: argparse.Namespace) -> dict:
    sys.path.insert(0, str(ROOT))
    from scripts.ops.build_arm_harness import instance_key_for, system_prompt_text, tool_definitions

    arm = load_arm(Path(args.registry), args.arm_id)
    endpoint = arm.get("endpoint") or {}
    provider = endpoint.get("provider") or NOT_ESTABLISHED
    model = arm.get("model") or NOT_ESTABLISHED
    model_version = arm.get("model_version") or model
    task_ref = f"{args.repository}#{args.issue}"
    task_url = f"https://github.com/{args.repository}/issues/{args.issue}"
    task_sha, task_body_bytes = task_body_info(Path(args.task_body_file))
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
        instance_key = instance_key_for(arm, prompt_sha, tools_sha)
        prompt_refs = [
            {"ref": "scripts/ops/build_arm_harness.py#system_prompt_text", "sha256": prompt_sha},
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
        prompt_marker = "          prompt: |\\n"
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
            {"ref": f"{args.repository}#{args.issue}:issue-body", "sha256": task_sha},
        ]
        tool_refs = [
            {"ref": action_ref, "sha256": action_sha},
            {"ref": ".github/workflows/build-dispatch.yml#Run-Gemini-CLI-builder.configuration", "sha256": prompt_config_sha},
        ]
        instance_key = instance_key_for(arm, prompt_sha, action_sha)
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
            "role": "builder",
            "moniker": "providers-dispatch-fix",
            "context": "build-dispatch multi-arm (#5151)",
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
            "task_body_sha256": task_sha,
            "task_body_bytes": task_body_bytes,
            "reference_bytes_total": sum(ref["bytes"] for ref in refs),
            "available_bytes_total": task_body_bytes + sum(ref["bytes"] for ref in refs),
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
    required = (
        "dispatch_id", "schema", "dispatch_timestamp", "provider_model", "doe_arm",
        "actions_run_ids", "routing", "context_available", "prompt_refs", "tool_refs",
        "preflight_stamp",
    )
    missing = [key for key in required if key not in stamp or stamp[key] in (None, "", [], {})]
    if missing:
        raise ValueError("Dispatch stamp missing required fields: " + ", ".join(missing))
    if stamp["schema"] != SCHEMA:
        raise ValueError(f"Dispatch stamp schema must be {SCHEMA}")
    for field in ("provider", "model", "version"):
        value = stamp["provider_model"].get(field)
        if not value or value == NOT_ESTABLISHED:
            raise ValueError(f"provider_model.{field} is required at dispatch")
    if not stamp["doe_arm"].get("tournament_id") or not stamp["doe_arm"].get("arm_id"):
        raise ValueError("DoE tournament and arm identity are required at dispatch")
    if not stamp["routing"].get("route") or not stamp["routing"].get("route_class"):
        raise ValueError("Routing decision is required at dispatch")
    if not stamp["routing"].get("endpoint_id") or stamp["routing"].get("endpoint_id") == NOT_ESTABLISHED:
        raise ValueError("Resolved routing endpoint is required at dispatch")
    context = stamp["context_available"]
    if not context.get("task_ref") or not context.get("source_sha") or not context.get("task_body_sha256"):
        raise ValueError("Task and source context fingerprints are required at dispatch")
    if not isinstance(context.get("task_body_bytes"), int) or not isinstance(context.get("available_bytes_total"), int):
        raise ValueError("Available context byte counts are required at dispatch")
    if context["task_body_bytes"] <= 0 or context.get("reference_bytes_total", 0) <= 0:
        raise ValueError("Task body and repository context must have positive byte sizes")
    if not context.get("refs") or not all(row.get("ref") and len(row.get("sha256", "")) == 64 and isinstance(row.get("bytes"), int) for row in context["refs"]):
        raise ValueError("Available context references require SHA-256 and byte-size fingerprints")
    reference_bytes = sum(row["bytes"] for row in context["refs"])
    if reference_bytes != context["reference_bytes_total"] or context["available_bytes_total"] != context["task_body_bytes"] + reference_bytes:
        raise ValueError("Available context byte totals must reconcile to the referenced files")
    if not stamp["actions_run_ids"][0].get("run_id") or not stamp["actions_run_ids"][0].get("run_attempt"):
        raise ValueError("Actions run id and attempt are required at dispatch")
    action_run = stamp["actions_run_ids"][0]
    if not stamp.get("instance_key") or stamp["instance_key"] == NOT_ESTABLISHED:
        raise ValueError("Resolved provider/model instance key is required at dispatch")
    if stamp.get("provider") != stamp["provider_model"]["provider"] or stamp.get("model") != stamp["provider_model"]["model"]:
        raise ValueError("Top-level and provider_model identities must agree")
    if stamp.get("arm_id") != stamp["doe_arm"]["arm_id"] or stamp.get("arm") != stamp["doe_arm"]["arm_id"]:
        raise ValueError("Top-level and DoE arm identities must agree")
    if stamp.get("endpoint") != stamp["routing"]["endpoint_id"] or stamp.get("route_endpoint_id") != stamp["routing"]["endpoint_id"]:
        raise ValueError("Top-level and routing endpoint identities must agree")
    if stamp.get("run_id") != action_run["run_id"] or stamp.get("run", {}).get("run_id") != action_run["run_id"]:
        raise ValueError("Actions run identity must agree across the stamp")
    if stamp.get("run", {}).get("run_attempt") != action_run["run_attempt"]:
        raise ValueError("Actions run attempt must agree across the stamp")
    if not any(row["sha256"] == context["task_body_sha256"] and row["ref"].endswith(":issue-body") for row in stamp["prompt_refs"]):
        raise ValueError("Prompt references must include the dispatch-time issue-body fingerprint")
    if stamp.get("instance", {}).get("system_prompt") != {key: stamp["prompt_refs"][0][key] for key in ("ref", "sha256")}:
        raise ValueError("Instance system prompt must match the first prompt reference")
    if stamp.get("instance", {}).get("tools") != {key: stamp["tool_refs"][0][key] for key in ("ref", "sha256")}:
        raise ValueError("Instance tools must match the first tool reference")
    if not stamp["prompt_refs"] or not all(row.get("ref") and len(row.get("sha256", "")) == 64 for row in stamp["prompt_refs"]):
        raise ValueError("Prompt references require a ref and SHA-256 fingerprint")
    if not stamp["tool_refs"] or not all(row.get("ref") and len(row.get("sha256", "")) == 64 for row in stamp["tool_refs"]):
        raise ValueError("Tool references require a ref and SHA-256 fingerprint")
    resources = stamp["preflight_stamp"].get("resources") or {}
    if not stamp["preflight_stamp"].get("captured_at") or not resources.get("headroom_state"):
        raise ValueError("Pre-flight resource snapshot is required")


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
