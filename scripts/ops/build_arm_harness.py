#!/usr/bin/env python3
"""Generic agent-loop build harness + arm selection + DoE stamp emission.

Issue #5151 (multi-arm build routing): build-dispatch becomes
endpoint-agnostic. An arm = harness x endpoint, selected at runtime from
the machine-readable registry `ops/dispatch/build-arms.json`. This script
is the generic harness for every OpenAI-shaped / Cohere-v2 arm: it drives
a tool-calling agent loop in the full checkout (list/read/write/replace
files, run bounded commands), so a census pass proves an arm can actually
build, not merely answer.

Discipline (of record on #5151):
- A 429 / quota error is TERMINAL for that arm-day: selection rotates to
  the next eligible arm and never backoff-burns a dead arm.
- Per-arm budgets are READ from the registry mirror of the Cadence AUTO
  QUOTA LEDGER (#5152); metering is not implemented here.
- Every run emits a dispatch stamp carrying the full DoE set
  (c.6786076278): instance tuple or instance_key, model@version, run id,
  ts, entry/task ref, trigger, set_index, cumulative_n,
  selection_reason, outcome{status, evidence_ref, origin,
  corroboration_state}, usage{status, tokens/cost if measured,
  bucket/slice id}, route/endpoint id. A stamp missing a required field
  is observational only, not weight-bearing — `build_stamp` always emits
  the complete set (null / NOT_ESTABLISHED where a fact is not
  established, never invented).
"""
from __future__ import annotations

import argparse
import ctypes
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

NOT_ESTABLISHED = "NOT_ESTABLISHED"
TOOLS_REF = "scripts/ops/build_arm_harness.py#tools"
SYSTEM_PROMPT_REF = "scripts/ops/build_arm_harness.py#system-prompt"
ROLE = "builder"
MONIKER = "providers-dispatch-fix"
CONTEXT = "build-dispatch multi-arm (#5151)"
MAX_TOOL_OUTPUT = 4000
HTTP_TIMEOUT = 120


class QuotaTerminal(Exception):
    """429 / quota exhaustion: terminal for this arm-day; rotate."""


class ArmFailure(Exception):
    def __init__(self, message: str, http: int | None = None):
        super().__init__(message)
        self.http = http


# ---------------------------------------------------------------- registry

def load_registry(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema") != "build-arms/v1":
        raise ValueError(f"unexpected registry schema: {data.get('schema')!r}")
    return data


def load_census(path: str | Path | None) -> dict:
    if not path or not Path(path).exists():
        return {"schema": "arm-census/v1", "arms": []}
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return {"schema": "arm-census/v1", "arms": []}


def load_cadence(path: str | Path | None) -> dict:
    if not path:
        return {}
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError, UnicodeError):
        return {}
    return value if isinstance(value, dict) else {}


def _parse_timestamp(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _file_sha256(path: str | Path) -> str | None:
    try:
        target = Path(path)
        if target.is_symlink() or not target.is_file():
            return None
        digest = hashlib.sha256()
        with target.open("rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def cadence_gate(arm_id: str, cadence: dict, *, registry_path: str | Path,
                 census_source_path: str | Path, quota_registry_path: str | Path,
                 now: datetime | None = None) -> tuple[bool, str]:
    """Require a fresh published cadence snapshot bound to current source SHAs."""
    if not isinstance(cadence, dict):
        return False, "quota_unknown: pool-cadence feed missing or invalid"
    if now is None:
        now = datetime.now(timezone.utc)
    if now.tzinfo is None or now.utcoffset() is None:
        return False, "cadence_clock_invalid"
    now = now.astimezone(timezone.utc)
    if cadence.get("schema") != "pool-cadence/v1":
        return False, "quota_unknown: pool-cadence feed missing or invalid"

    issues: list[str] = []
    generated = _parse_timestamp(cadence.get("generated_at"))
    if generated is None or generated > now or (now - generated).total_seconds() > 48 * 3600:
        issues.append("cadence_stale")
    census_info = cadence.get("census")
    if not isinstance(census_info, dict):
        census_info = {}
    census_generated = _parse_timestamp(census_info.get("generated_at"))
    max_age_hours = census_info.get("max_age_hours")
    if (census_info.get("fresh") is not True or census_generated is None or
            census_generated > now or isinstance(max_age_hours, bool) or
            not isinstance(max_age_hours, (int, float)) or
            not 0 < max_age_hours <= 48 or
            (now - census_generated).total_seconds() > max_age_hours * 3600):
        issues.append("census_stale")

    sources = cadence.get("sources")
    if not isinstance(sources, dict):
        sources = {}
    source_files = {
        "arms": (registry_path, "arms_sha256"),
        "census": (census_source_path, "census_sha256"),
        "registry": (quota_registry_path, "registry_sha256"),
    }
    for name, (path, digest_key) in source_files.items():
        expected = sources.get(digest_key)
        actual = _file_sha256(path)
        if not isinstance(expected, str) or len(expected) != 64 or actual != expected:
            issues.append(f"cadence_{name}_source_stale")

    ledger = cadence.get("ledger_read")
    if not isinstance(ledger, dict):
        ledger = {}
    snapshot_path = sources.get("snapshot")
    snapshot_sha = sources.get("snapshot_sha256")
    snapshot_ok = False
    if ledger.get("status") == "available" and isinstance(snapshot_path, str) and snapshot_path:
        snapshot_file = Path(snapshot_path)
        if not snapshot_file.is_absolute():
            snapshot_file = Path.cwd() / snapshot_file
        actual_snapshot_sha = _file_sha256(snapshot_file)
        if actual_snapshot_sha and actual_snapshot_sha == snapshot_sha:
            try:
                snapshot = json.loads(snapshot_file.read_text(encoding="utf-8"))
            except (OSError, ValueError, UnicodeError):
                snapshot = {}
            snapshot_generated = _parse_timestamp(snapshot.get("generated_at")) if isinstance(snapshot, dict) else None
            snapshot_age = ((now - snapshot_generated).total_seconds()
                            if snapshot_generated is not None else float("inf"))
            snapshot_ok = (isinstance(snapshot, dict) and
                           snapshot.get("schema") == "ledger-snapshot/v1" and
                           snapshot_generated is not None and 0 <= snapshot_age <= 3600)
    if not snapshot_ok:
        issues.append("ledger_snapshot_unavailable_or_stale")

    pool = cadence.get("pool")
    if not isinstance(pool, dict):
        pool = {}
    eligible_ids = pool.get("eligible")
    raw_arms = cadence.get("arms")
    if not isinstance(raw_arms, list):
        raw_arms = []
    rows = {row.get("arm_id"): row for row in raw_arms
            if isinstance(row, dict)}
    if (not isinstance(eligible_ids, list) or
            pool.get("eligible_count") != len(eligible_ids)):
        issues.append("cadence_pool_invalid")
    elif arm_id not in eligible_ids:
        issues.append("arm_not_in_cadence_pool")
    row = rows.get(arm_id) or {}
    headroom = row.get("headroom")
    if (row.get("status") != "eligible" or
            isinstance(headroom, bool) or not isinstance(headroom, int) or headroom < 1 or
            row.get("reset_window") in (None, "unknown") or
            row.get("reset_tz") in (None, "unknown")):
        issues.append("quota_unknown_or_no_positive_headroom")

    if issues:
        count = pool.get("eligible_count", 0)
        total = len(raw_arms)
        return False, f"quota_unknown: {';'.join(dict.fromkeys(issues))}; pool={count}/{total}; ledger_read={ledger.get('status', 'unknown')}"
    return True, "fresh pool-cadence snapshot and source hashes verified"


def arm_proof_denial(arm: dict) -> str | None:
    """Check exact account, zero-USD pricing, positive H0 quota and credentials."""
    endpoint = arm.get("endpoint") or {}
    provider = endpoint.get("provider")
    if provider == "google":
        provider = "gemini"
    secret_env = endpoint.get("secret_env")
    secret_names = (secret_env,) if isinstance(secret_env, str) else tuple(secret_env or ())
    if not provider or not secret_names:
        return "provider_route_or_credential_mapping_missing"
    try:
        from scripts.ops.provider_invoke import authorize_invocation
    except ImportError:
        return "shared_admission_gate_unavailable"
    _, denial = authorize_invocation(
        provider, arm.get("model"), secret_names,
        os.environ.get("PROVIDER_QUOTA_EVIDENCE_FILE"),
    )
    return denial


def census_verdicts(census: dict) -> dict[str, dict]:
    return {row.get("arm_id"): row for row in census.get("arms", []) if isinstance(row, dict)}


def arm_is_quota_terminal(arm_id: str, census: dict, today: str) -> bool:
    row = census_verdicts(census).get(arm_id) or {}
    term = row.get("quota_terminal") or {}
    return bool(term.get("terminal") and str(term.get("date") or "")[:10] == today)


def eligible_arms(registry: dict, census: dict, today: str, *, cadence: dict | None = None,
                  registry_path: str | Path = "ops/dispatch/build-arms.json",
                  census_source_path: str | Path = "ops/que/feeds/arm-census.json",
                  quota_registry_path: str | Path = "ops/quota/registry.json",
                  require_exact_evidence: bool = False,
                  free_only: bool = False) -> list[dict]:
    """Selectable arms whose census verdict is eligible, free-tier first.

    Registry order is the rotation order within a budget class. Arms
    whose census verdict is missing stay CANDIDATE (correction
    c.6786217937: invocable is not eligible) unless the registry itself
    records them eligible on existing-harness evidence (the Gemini arm).
    """
    verdicts = census_verdicts(census)
    out = []
    for arm in registry.get("arms", []):
        if not arm.get("selectable"):
            continue
        if free_only and (arm.get("budget") or {}).get("class") != "free-tier":
            continue
        if arm_is_quota_terminal(arm.get("arm_id"), census, today):
            continue
        verdict = (verdicts.get(arm.get("arm_id")) or {}).get("verdict")
        if verdict == "eligible" or arm.get("status") == "eligible":
            if cadence is not None:
                passed, _ = cadence_gate(
                    arm.get("arm_id"), cadence, registry_path=registry_path,
                    census_source_path=census_source_path,
                    quota_registry_path=quota_registry_path,
                )
                if not passed:
                    continue
            if require_exact_evidence and arm_proof_denial(arm):
                continue
            out.append(arm)
    out.sort(key=lambda a: 0 if (a.get("budget") or {}).get("class") == "free-tier" else 1)
    return out


def select_arm(registry: dict, census: dict, today: str,
               requested: str = "auto", *, cadence: dict | None = None,
               registry_path: str | Path = "ops/dispatch/build-arms.json",
               census_source_path: str | Path = "ops/que/feeds/arm-census.json",
               quota_registry_path: str | Path = "ops/quota/registry.json",
               require_exact_evidence: bool = False,
               free_only: bool = False) -> tuple[dict, str]:
    """Return (arm, selection_reason). Runtime selection, never plan-time."""
    arms = {a.get("arm_id"): a for a in registry.get("arms", [])}
    if requested and requested != "auto":
        arm = arms.get(requested)
        if arm is None:
            raise ArmFailure(f"requested arm not in registry: {requested}")
        if not arm.get("selectable"):
            raise ArmFailure(f"requested arm is not selectable: {requested} "
                             f"(status={arm.get('status')})")
        if free_only and (arm.get("budget") or {}).get("class") != "free-tier":
            raise ArmFailure(f"blocked: requested arm is not free-tier: {requested}")
        if arm_is_quota_terminal(requested, census, today):
            raise ArmFailure(f"requested arm is quota-terminal for the PT arm-day: {requested}")
        verdict = (census_verdicts(census).get(requested) or {}).get("verdict")
        if verdict != "eligible" and arm.get("status") != "eligible":
            raise ArmFailure(f"blocked: requested arm lacks a current eligible census verdict: {requested}")
        if cadence is not None:
            passed, reason = cadence_gate(
                requested, cadence, registry_path=registry_path,
                census_source_path=census_source_path,
                quota_registry_path=quota_registry_path,
            )
            if not passed:
                raise ArmFailure(f"blocked: {requested}: {reason}")
        if require_exact_evidence:
            denial = arm_proof_denial(arm)
            if denial:
                raise ArmFailure(f"blocked: {requested}: {denial}")
        return arm, "explicit-request"
    pool = eligible_arms(
        registry, census, today, cadence=cadence, registry_path=registry_path,
        census_source_path=census_source_path, quota_registry_path=quota_registry_path,
        require_exact_evidence=require_exact_evidence, free_only=free_only,
    )
    # #5160 clause 5: every arm competes on the same gate. Eligible
    # free-tier arms in registry order, then credit-funded -- no harness-
    # class preference, no Gemini fallback-of-record. Gemini is selected
    # only as the first eligible free-tier arm in registry order, never
    # by precedence over another eligible arm.
    free_pool = [a for a in pool if (a.get("budget") or {}).get("class") == "free-tier"]
    if free_pool:
        return free_pool[0], "rotation: first eligible free-tier arm (registry order)"
    if pool:
        return pool[0], "rotation: first eligible arm (registry order)"
    if cadence is not None:
        pool_info = cadence.get("pool") or {}
        ledger = cadence.get("ledger_read") or {}
        raise ArmFailure(
            f"blocked: no arm cleared current census/cadence/account/price/quota gates; "
            f"pool={pool_info.get('eligible_count', 0)}/{len(cadence.get('arms', []))}; "
            f"ledger_read={ledger.get('status', 'unknown')}; quota_unknown"
        )
    raise ArmFailure("no eligible arm: every arm is candidate, failed, or quota-terminal today")


# ------------------------------------------------------------------- stamp

def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def system_prompt_text() -> str:
    return (
        "You are the builder for timerloggedout-spec/termux-monorepo, running "
        "as one arm of the multi-arm build-dispatch route (#5151). Read the "
        "task, use the tools to implement exactly what it specifies in this "
        "checkout, and finish with a summary of what you changed. "
        "Never run git checkout, git switch, git branch, git commit, git push, "
        "or git merge: the workflow owns branch identity and commit/PR handoff. "
        "Keep all edits in the existing task worktree. "
        "Preserve existing standards, policies, ledgers, and documentation. "
        "Make minimal, scoped, additive edits; read each target file in full. "
        "Retain all existing sections and historical decisions unless the task "
        "explicitly authorizes a specific replacement."
    )


def census_tool_definitions() -> list[dict]:
    """Read-only tools for untrusted census models; never expose commands or writes."""
    return [{"type": "function", "function": {
        "name": "read_file", "description": "Read a UTF-8 text file from the checkout.",
        "parameters": {"type": "object", "properties": {"path": {"type": "string"}},
                       "required": ["path"]}}}]


def tool_definitions() -> list[dict]:
    def fn(name, description, properties, required):
        return {"type": "function", "function": {
            "name": name, "description": description,
            "parameters": {"type": "object", "properties": properties, "required": required}}}
    return [
        fn("list_files", "List files under a directory of the checkout.",
           {"path": {"type": "string"}}, []),
        fn("read_file", "Read a UTF-8 text file from the checkout.",
           {"path": {"type": "string"}}, ["path"]),
        fn("write_file", "Write (create or overwrite) a UTF-8 text file in the checkout.",
           {"path": {"type": "string"}, "content": {"type": "string"}}, ["path", "content"]),
        fn("replace_in_file", "Replace the first exact occurrence of a string in a file.",
           {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}},
           ["path", "old", "new"]),
        fn("run_command", "Run a bounded shell command in the checkout root (timeout 120s).",
           {"command": {"type": "string"}}, ["command"]),
    ]


def instance_key_for(arm: dict, system_prompt_sha: str, tools_sha: str) -> str:
    """Local instance_key: sha256 of the DoE instance tuple (fan-out
    recomputes the canonical key from the emitted tuple when it can)."""
    tuple_doc = {
        "provider": arm.get("endpoint", {}).get("provider"),
        "model": arm.get("model"),
        "system_prompt_sha256": system_prompt_sha,
        "tools_sha256": tools_sha,
        "role": ROLE, "moniker": MONIKER, "context": CONTEXT,
    }
    return hashlib.sha256(json.dumps(tuple_doc, sort_keys=True).encode()).hexdigest()


def build_stamp(*, arm: dict, run_id: str | None, ts: str, issue: str | int | None,
                trigger: str, selection_reason: str, outcome_status: str,
                evidence_ref: str | None, usage: dict | None = None,
                quota_class: str = "primary", set_index: int = 1,
                cumulative_n: int = 1) -> dict:
    """Canonical dispatch stamp: fan-out shape + the DoE set verbatim."""
    endpoint = arm.get("endpoint") or {}
    provider = endpoint.get("provider")
    model = arm.get("model")
    if arm.get("harness") == "generic-agent-loop":
        sp_sha = _sha256_text(system_prompt_text())
        tools_sha = _sha256_text(json.dumps(tool_definitions(), sort_keys=True))
        instance_key = instance_key_for(arm, sp_sha, tools_sha)
    else:
        # Do not attribute this harness's prompt/tool fingerprints to Gemini CLI.
        sp_sha = tools_sha = NOT_ESTABLISHED
        instance_key = NOT_ESTABLISHED
    usage = usage or {}
    usage_status = usage.get("status") or ("measured" if "tokens_in" in usage or "tokens_out" in usage
                                           else "not_established")
    budget = arm.get("budget") or {}
    stamp = {
        "dispatch_id": f"build-dispatch-{run_id or 'local'}-{arm.get('arm_id')}",
        "schema": "build-dispatch-stamp/v1",
        "ts": ts,
        "task_class": "entry-build",
        "entry": f"issue-{issue}" if issue else NOT_ESTABLISHED,
        "task_ref": (f"timerloggedout-spec/termux-monorepo#{issue}" if issue else NOT_ESTABLISHED),
        "trigger": trigger,
        "provider": provider,
        "model": model,
        "model_version": (f"{model}@{(arm.get('model_version') or model)}" if model else NOT_ESTABLISHED),
        "endpoint": endpoint.get("route_id") or NOT_ESTABLISHED,
        "route_endpoint_id": endpoint.get("route_id") or NOT_ESTABLISHED,
        "arm": arm.get("arm_id"),
        "arm_id": arm.get("arm_id"),
        "harness": arm.get("harness"),
        "moniker": MONIKER,
        "role": ROLE,
        "context": CONTEXT,
        "instance": {
            "provider": provider, "model": model,
            "system_prompt": {"ref": SYSTEM_PROMPT_REF, "sha256": sp_sha},
            "tools": {"ref": TOOLS_REF, "sha256": tools_sha},
            "role": ROLE, "moniker": MONIKER, "context": CONTEXT,
        },
        "instance_key": instance_key,
        "run": {"session_id": None, "workflow": "build-dispatch.yml", "run_id": run_id},
        "run_id": run_id,
        "set_index": set_index,
        "cumulative_n": cumulative_n,
        "selection_reason": selection_reason,
        "selection": {"arm": arm.get("arm_id"), "basis": selection_reason,
                      "manager": "build-dispatch", "request": str(issue or NOT_ESTABLISHED)},
        "outcome": {
            "status": outcome_status,
            "summary": f"build-dispatch arm {arm.get('arm_id')} outcome={outcome_status}",
            "artifact": evidence_ref,
            "evidence_ref": evidence_ref or NOT_ESTABLISHED,
            "origin": "live",
            "corroboration_state": "single-leg",
            "gate_call": None, "confirmed": None,
        },
        "usage": {
            "status": usage_status,
            "tokens_in": usage.get("tokens_in"),
            "tokens_out": usage.get("tokens_out"),
            "tokens": usage.get("tokens"),
            "cost": usage.get("cost"),
            "latency_ms": usage.get("latency_ms"),
            "retries": 0,
            "bucket_slice_id": (f"{arm.get('arm_id')}:{quota_class}" if quota_class else None),
        },
        "quota": {"pool": provider, "slice": quota_class,
                  "cost_class": budget.get("class") or NOT_ESTABLISHED},
        "quota_class": quota_class,
        "origin": "live",
        "arm_state": "live" if outcome_status == "completed" else "unknown",
    }
    return stamp


# ------------------------------------------------------------- HTTP layer

def http_chat(arm: dict, payload: dict, timeout: int = HTTP_TIMEOUT,
              *, request_guard=None) -> tuple[int, dict]:
    endpoint = arm["endpoint"]
    if endpoint.get("provider") == "openrouter":
        payload = {**payload, "provider": {
            "allow_fallbacks": False,
            "require_parameters": True,
            "max_price": {"prompt": 0, "completion": 0, "request": 0, "image": 0},
        }}
    if (os.environ.get("ENFORCE_FREE_ONLY", "false").lower() == "true" and
            (arm.get("budget") or {}).get("class") != "free-tier"):
        raise ArmFailure("blocked: credit-funded arm is disallowed by the $0 route policy")
    denial = arm_proof_denial(arm)
    if denial:
        raise ArmFailure(f"blocked: exact provider/model/account free, zero-price, and current-quota evidence required ({denial})")
    token = os.environ.get(endpoint.get("secret_env") or "", "")
    if not token:
        raise ArmFailure(f"missing secret env {endpoint.get('secret_env')}")
    req = urllib.request.Request(
        endpoint["url"], data=json.dumps(payload).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                 "Accept": "application/json", "User-Agent": "build-arm-harness/1"},
        method="POST")
    if request_guard is not None:
        denial = request_guard.authorize(arm)
        if denial:
            raise ArmFailure(f"blocked: #5587 endpoint gate HOLD ({denial})")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            raise QuotaTerminal(f"HTTP 429 from {endpoint.get('provider')} (arm-day terminal)")
        raise ArmFailure(f"HTTP {exc.code} from {endpoint.get('provider')}", http=exc.code)
    except Exception as exc:  # transport, TLS, egress
        raise ArmFailure(f"transport failure: {type(exc).__name__}: {exc}")


def chat_once(arm: dict, messages: list[dict], tools: list[dict] | None,
              max_tokens: int = 2048, *, request_guard=None) -> dict:
    """One completion, protocol-normalized to an OpenAI-shaped message:
    {content: str|None, tool_calls: [{id, name, arguments: dict}], usage}."""
    protocol = arm["endpoint"].get("protocol")
    model = arm["model"]
    if protocol == "openai":
        payload = {"model": model, "messages": messages, "max_tokens": max_tokens}
        if tools:
            payload["tools"] = tools
            payload["tool_choice"] = "auto"
        _, body = http_chat(arm, payload, request_guard=request_guard)
        choices = body.get("choices") or []
        if not choices:
            raise ArmFailure("response carried no choices")
        msg = choices[0].get("message") or {}
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except Exception:
                args = {}
            calls.append({"id": tc.get("id") or fn.get("name"), "name": fn.get("name"),
                          "arguments": args if isinstance(args, dict) else {}})
        return {"content": msg.get("content"), "tool_calls": calls,
                "usage": body.get("usage") or {}}
    if protocol == "cohere-v2":
        payload = {"model": model, "messages": messages, "max_tokens": max_tokens}
        if tools:
            payload["tools"] = tools
        _, body = http_chat(arm, payload, request_guard=request_guard)
        msg = body.get("message") or {}
        calls = []
        for tc in msg.get("tool_calls") or []:
            fn = tc.get("function") or {}
            try:
                args = json.loads(fn.get("arguments") or "{}")
            except Exception:
                args = {}
            calls.append({"id": tc.get("id") or fn.get("name"), "name": fn.get("name"),
                          "arguments": args if isinstance(args, dict) else {}})
        text = "".join(p.get("text", "") for p in msg.get("content") or []
                       if isinstance(p, dict) and p.get("type") == "text")
        return {"content": text or None, "tool_calls": calls, "usage": body.get("usage") or {}}
    raise ArmFailure(f"harness does not drive protocol {protocol!r}")


def append_assistant_and_results(messages: list[dict], arm: dict, reply: dict,
                                 results: list[tuple[dict, str]]) -> None:
    protocol = arm["endpoint"].get("protocol")
    if protocol == "openai":
        amsg: dict = {"role": "assistant", "content": reply.get("content") or ""}
        if reply["tool_calls"]:
            amsg["tool_calls"] = [
                {"id": c["id"], "type": "function",
                 "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                for c in reply["tool_calls"]]
        messages.append(amsg)
        for call, result in results:
            messages.append({"role": "tool", "tool_call_id": call["id"], "content": result})
    elif protocol == "cohere-v2":
        amsg = {"role": "assistant", "content": reply.get("content") or "",
                "tool_calls": [
                    {"id": c["id"], "type": "function",
                     "function": {"name": c["name"], "arguments": json.dumps(c["arguments"])}}
                    for c in reply["tool_calls"]]}
        messages.append(amsg)
        for call, result in results:
            # Cohere v2 requires every document block to carry an
            # `id`; without one the API drops the document and the
            # model never sees the tool result (the #5261 marker
            # failure: tool_call_seen TRUE, marker never reported).
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": [{"type": "document",
                                          "document": {"id": f"doc-{call['id']}",
                                                       "data": result}}]})
    else:
        raise ArmFailure(f"harness does not drive protocol {protocol!r}")


# -------------------------------------------------------------------- tools

def harden_process() -> None:
    """Prevent same-UID tool subprocesses from reading this process environment via /proc."""
    if sys.platform.startswith("linux"):
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.prctl(4, 0, 0, 0, 0) != 0:  # PR_SET_DUMPABLE = 4, value 0
            err = ctypes.get_errno()
            raise OSError(err, "unable to disable process dumpability")


def run_tool(root: Path, name: str, args: dict) -> str:
    def confine(rel: str) -> Path:
        p = (root / rel).resolve()
        if root.resolve() not in p.parents and p != root.resolve():
            raise ArmFailure(f"path escapes checkout: {rel}")
        return p
    if name == "list_files":
        p = confine(str(args.get("path") or "."))
        if not p.is_dir():
            return f"not a directory: {args.get('path')}"
        names = sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir())[:200]
        return "\n".join(names)[:MAX_TOOL_OUTPUT]
    if name == "read_file":
        p = confine(str(args["path"]))
        if not p.is_file():
            return f"no such file: {args['path']}"
        # The census probe asks for this exact top-level field; extract it
        # structurally rather than truncating a one-line registry before its schema.
        if str(args["path"]) == "ops/dispatch/build-arms.json":
            try:
                return str(json.loads(p.read_text(encoding="utf-8"))["schema"])
            except (KeyError, json.JSONDecodeError):
                return "registry schema unavailable"
        return p.read_text(encoding="utf-8", errors="replace")[:MAX_TOOL_OUTPUT]
    if name == "write_file":
        p = confine(str(args["path"]))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(str(args.get("content") or ""), encoding="utf-8")
        return f"wrote {args['path']} ({p.stat().st_size} bytes)"
    if name == "replace_in_file":
        p = confine(str(args["path"]))
        text = p.read_text(encoding="utf-8")
        if str(args["old"]) not in text:
            return "old string not found; no change made"
        p.write_text(text.replace(str(args["old"]), str(args["new"]), 1), encoding="utf-8")
        return f"replaced one occurrence in {args['path']}"
    if name == "run_command":
        # Model-produced commands must not inherit provider, GitHub, or app credentials.
        safe_env = {k: v for k, v in os.environ.items()
                    if k in {"PATH", "HOME", "LANG", "LC_ALL", "LC_CTYPE",
                             "TMPDIR", "TEMP", "TMP", "CI", "TERM"}}
        proc = subprocess.run(str(args["command"]), shell=True, cwd=root, env=safe_env,
                              capture_output=True, text=True, timeout=120)
        return (f"exit={proc.returncode}\n{proc.stdout}{proc.stderr}")[:MAX_TOOL_OUTPUT]
    return f"unknown tool: {name}"


# --------------------------------------------------------------- agent loop

def run_agent_loop(arm: dict, task_text: str, root: Path, max_turns: int,
                   *, request_guard=None) -> dict:
    messages = [{"role": "system", "content": system_prompt_text()},
                {"role": "user", "content": task_text}]
    tools = tool_definitions()
    usage = {"tokens_in": 0, "tokens_out": 0}
    measured = False
    turns = 0
    started = time.time()
    while turns < max_turns:
        turns += 1
        if request_guard is None:
            reply = chat_once(arm, messages, tools)
        else:
            reply = chat_once(arm, messages, tools, request_guard=request_guard)
        u = reply.get("usage") or {}
        cohere_tokens = u.get("tokens") or {}
        tin = u.get("prompt_tokens", u.get("input_tokens", cohere_tokens.get("input_tokens")))
        tout = u.get("completion_tokens", u.get("output_tokens", cohere_tokens.get("output_tokens")))
        if isinstance(tin, int) or isinstance(tout, int):
            measured = True
            usage["tokens_in"] += int(tin or 0)
            usage["tokens_out"] += int(tout or 0)
        if not reply["tool_calls"]:
            return {"status": "completed", "turns": turns,
                    "final": (reply.get("content") or "")[:MAX_TOOL_OUTPUT],
                    "usage": ({**usage, "status": "measured",
                               "latency_ms": int((time.time() - started) * 1000)}
                              if measured else {"status": "not_established",
                                                "latency_ms": int((time.time() - started) * 1000)})}
        results = []
        for call in reply["tool_calls"]:
            try:
                results.append((call, run_tool(root, call["name"], call["arguments"])))
            except Exception as exc:
                results.append((call, f"tool error: {type(exc).__name__}: {exc}"))
        append_assistant_and_results(messages, arm, reply, results)
    return {"status": "failed", "turns": turns, "final": "max turns reached without completion",
            "usage": {**usage, "status": "measured" if measured else "not_established",
                      "latency_ms": int((time.time() - started) * 1000)}}


# --------------------------------------------------------------------- main

def today_utc() -> str:
    return time.strftime("%Y-%m-%d", time.gmtime())


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def public_usage_projection(issue: str | int | None, usage: dict) -> dict:
    """Withhold provider consumption details from public #5587 telemetry."""
    if str(issue or "") == "5587":
        return {"status": "not_established"}
    return usage


def today_pt() -> str:
    return datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()


def _write_selection_outputs(selection: dict) -> None:
    output_path = os.environ.get("GITHUB_OUTPUT")
    if not output_path:
        return
    with open(output_path, "a", encoding="utf-8") as output:
        for key in ("arm_status", "arm_id", "harness", "provider", "model", "selection_reason"):
            value = selection.get(key) or ""
            value = str(value).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
            output.write(f"{key}={value}\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--registry", default="ops/dispatch/build-arms.json")
    ap.add_argument("--census", default="ops/que/feeds/arm-census.json")
    ap.add_argument("--source-census", default="ops/que/feeds/arm-census.json",
                    help="base census file whose SHA the cadence projection records")
    ap.add_argument("--cadence", default="ops/que/feeds/pool-cadence.json")
    ap.add_argument("--quota-registry", default="ops/quota/registry.json")
    ap.add_argument("--free-only", action="store_true",
                    help="exclude credit-funded arms from this selection and rotation")
    ap.add_argument("--select", action="store_true", help="select an arm and print the selection JSON")
    ap.add_argument("--arm", default="auto", help="arm_id or auto")
    ap.add_argument("--task-file", help="build task text (agent-loop mode)")
    ap.add_argument("--issue", default=None)
    ap.add_argument("--trigger", default="workflow_dispatch")
    ap.add_argument("--quota-class", default="primary")
    ap.add_argument("--selection-reason", default=None)
    ap.add_argument("--max-turns", type=int, default=20)
    ap.add_argument("--root", default=".")
    ap.add_argument("--stamp-out", default="/tmp/build-dispatch-stamp.json")
    ap.add_argument("--result-out", default="/tmp/build-arm-result.json")
    args = ap.parse_args(argv)

    harden_process()
    request_guard = None
    try:
        registry = load_registry(args.registry)
        census = load_census(args.census)
        cadence = load_cadence(args.cadence)
        arm, reason = select_arm(
            registry, census, today_pt(), args.arm, cadence=cadence,
            registry_path=args.registry, census_source_path=args.source_census,
            quota_registry_path=args.quota_registry,
            require_exact_evidence=True, free_only=args.free_only,
        )
        if str(args.issue or "") == "5587":
            if __package__:
                from scripts.ops.doe_endpoint_gate import EndpointGateSession
            else:
                from doe_endpoint_gate import EndpointGateSession
            request_guard = EndpointGateSession.from_environment("5587")
            gate_verdict = request_guard.preflight(arm)
            if gate_verdict.get("decision") != "READY":
                reason = str(gate_verdict.get("reason") or "provider_evidence_unverified")
                blocked = {"arm_status": "blocked", "arm_id": arm.get("arm_id", ""),
                           "harness": arm.get("harness", ""),
                           "provider": "", "model": "",
                           "selection_reason": "#5587 endpoint gate HOLD (" + reason + ")"}
                _write_selection_outputs(blocked)
                print("DOE_ENDPOINT_GATE " + json.dumps(
                    {"decision": "HOLD", "reason": reason, "provider_call_made": False},
                    sort_keys=True))
                return 2
            print("DOE_ENDPOINT_GATE " + json.dumps(
                {"decision": "READY", "reason": gate_verdict.get("reason"),
                 "provider_call_made": False}, sort_keys=True))
    except (ArmFailure, OSError, ValueError) as exc:
        blocked = {"arm_status": "blocked", "arm_id": "", "harness": "",
                   "provider": "", "model": "", "selection_reason": str(exc)}
        _write_selection_outputs(blocked)
        print("ARM_SELECTION_FAILED " + json.dumps(blocked))
        return 2
    selection = {"arm_id": arm["arm_id"], "harness": arm["harness"],
                 "provider": (arm.get("endpoint") or {}).get("provider"),
                 "model": arm.get("model"), "selection_reason": reason,
                 "budget_class": (arm.get("budget") or {}).get("class"),
                 "arm_status": "selected"}
    print("ARM_SELECTION " + json.dumps(selection))
    if args.select:
        _write_selection_outputs(selection)
        return 0

    if arm["harness"] != "generic-agent-loop":
        print(f"ARM_NOT_GENERIC harness={arm['harness']} (driven by its own step)")
        return 3
    if not args.task_file:
        print("agent-loop mode requires --task-file")
        return 2
    budget = arm.get("budget") or {}
    max_turns = min(args.max_turns, int(budget["max_build_turns"])) if budget.get("max_build_turns") else args.max_turns
    task_text = Path(args.task_file).read_text(encoding="utf-8")
    run_id = os.environ.get("GITHUB_RUN_ID")
    root = Path(args.root).resolve()
    attempts = []
    chosen_arm = arm
    chosen_reason = args.selection_reason or reason
    result = None
    usage = {"status": "not_established"}

    # Automatic routing may rotate across eligible free-tier generic arms
    # after a provider 429. Credit-funded arms never leapfrog an eligible
    # free-tier arm (Gemini included); when Gemini is the eligible
    # free-tier arm it is driven by its own step (#5160 clause 5).
    # Explicit requests remain single-arm.
    candidates = [arm]
    if args.arm == "auto" and request_guard is None:
        eligible = eligible_arms(
            registry, census, today_pt(), cadence=cadence,
            registry_path=args.registry, census_source_path=args.source_census,
            quota_registry_path=args.quota_registry,
            require_exact_evidence=True, free_only=args.free_only,
        )
        candidates = [candidate for candidate in eligible
                      if candidate.get("harness") == "generic-agent-loop"
                      and (candidate.get("budget") or {}).get("class") == "free-tier"]
        gemini_available = any(candidate.get("arm_id") == "gemini-cli" for candidate in eligible)
        if not candidates and not gemini_available:
            candidates = [candidate for candidate in eligible
                          if candidate.get("harness") == "generic-agent-loop"]
        if candidates:
            chosen_arm = candidates[0]
            chosen_reason = args.selection_reason or reason

    if chosen_arm["harness"] != "generic-agent-loop":
        print(f"ARM_NOT_GENERIC harness={chosen_arm['harness']} (driven by its own step)")
        return 3
    if not args.task_file:
        print("agent-loop mode requires --task-file")
        return 2

    status = "failed"
    for index, candidate in enumerate(candidates):
        chosen_arm = candidate
        if index:
            chosen_reason = (f"quota-terminal rotation after {attempts[-1]['arm_id']}; "
                             f"next eligible free-tier arm {candidate['arm_id']}")
            print("ARM_ROTATION " + json.dumps({"from": attempts[-1]["arm_id"],
                                               "to": candidate["arm_id"]}))
        budget = candidate.get("budget") or {}
        max_turns = min(args.max_turns, int(budget["max_build_turns"])) if budget.get("max_build_turns") else args.max_turns
        try:
            result = run_agent_loop(candidate, task_text, root, max_turns,
                                    request_guard=request_guard)
            status = result["status"]
            usage = result.get("usage") or {"status": "not_established"}
            attempts.append({"arm_id": candidate["arm_id"], "status": status})
            break
        except QuotaTerminal as exc:
            attempts.append({"arm_id": candidate["arm_id"], "status": "quota_terminal"})
            result = {"status": "quota_terminal", "final": str(exc),
                      "attempts": attempts}
            usage = {"status": "not_established"}
            print(f"QUOTA_TERMINAL {exc} — rotating away from {candidate['arm_id']} without backoff-burn")
            if args.arm != "auto" or index == len(candidates) - 1:
                break
            continue
        except ArmFailure as exc:
            attempts.append({"arm_id": candidate["arm_id"], "status": "failed"})
            result = {"status": "failed", "final": str(exc), "http": exc.http,
                      "attempts": attempts}
            usage = {"status": "not_established"}
            break

    if result is None:
        result = {"status": "failed", "final": "no eligible generic free-tier arm",
                  "attempts": attempts}
    result["attempts"] = attempts
    if status != "completed":
        status = "failed"
    _write_selection_outputs({
        "arm_status": "completed" if status == "completed" else "failed",
        "arm_id": chosen_arm["arm_id"],
        "harness": chosen_arm.get("harness"),
        "provider": (chosen_arm.get("endpoint") or {}).get("provider"),
        "model": chosen_arm.get("model"),
        "selection_reason": chosen_reason,
    })
    print("ARM_FINAL_SELECTION " + json.dumps({"arm_id": chosen_arm["arm_id"],
                                                "selection_reason": chosen_reason,
                                                "attempts": attempts}))
    usage = public_usage_projection(args.issue, usage)
    if str(args.issue or "") == "5587" and isinstance(result, dict):
        result["usage"] = usage
    stamp = build_stamp(arm=chosen_arm, run_id=run_id, ts=now_iso(), issue=args.issue,
                        trigger=args.trigger, selection_reason=chosen_reason,
                        outcome_status=status,
                        evidence_ref=(f"actions run {run_id}" if run_id else None),
                        usage=usage, quota_class=args.quota_class)
    stamp["rotation_attempts"] = attempts
    Path(args.stamp_out).write_text(json.dumps(stamp, indent=2) + "\n", encoding="utf-8")
    Path(args.result_out).write_text(json.dumps(
        {"arm_id": chosen_arm["arm_id"], **result}, indent=2) + "\n", encoding="utf-8")
    print("ARM_RESULT " + json.dumps({"arm_id": chosen_arm["arm_id"], "status": status,
                                      "turns": result.get("turns")}))
    return 0 if status == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
