#!/usr/bin/env python3
"""Dispatch stamp fan-out — the Swarm routing layer's emission point.

Owner routing update (2026-11-01): every routed+assigned dispatch emits
its full stamp {task class, arm/provider, model, run id, outcome,
quota/cost class} to EACH scoring plane's intake (HindSight/Provenance
substrate), not just the desk-feed. One canonical stamp in, four plane
intakes out:

  1. 3L0        ops/3l0/intake.jsonl                       (3l0-intake/v1, append-only)
  2. DoE        ops/challenge/desk-feed.json               (traversals[].provider_usage[] carrier)
  3. DoE/MVT/ATES experiments/doe/routed-dispatch/records/ (EXPERIMENT schema 1.0 record per dispatch)
  4. MoneyBall  ops/moneyball/routed-dispatch/<record>.json (moneyball-plane/v2 score record per
                                                            dispatch, schema docs/schemas/moneyball-score.schema.json;
                                                            deterministic rubric below, weights fixed at the
                                                            swarm-routing/v2 intake; winprob/method work
                                                            stays parked — population only)

Honesty discipline (binding, per the planes' intake specs): a field the
dispatch does not establish is emitted as null / NOT_ESTABLISHED, never
invented. Usage value is null unless measured/estimated. Emission is
idempotent per dispatch_id.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import math
import re
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
from scripts.telemetry_ingest.session_history import scrub

NE = "NOT_ESTABLISHED"
CAMPAIGN = "routed-dispatch"
COHORT = "routed-dispatch-2026-11"
MANAGER_POLICY = "swarm-routing/v2 (owner routing update 2026-11-01)"


def _instance_key(root: Path, instance: dict) -> str | None:
    """instance_key per scripts/doe/instance_key.py, when the tuple is complete."""
    try:
        sys.path.insert(0, str(root))
        from scripts.doe.instance_key import instance_key as _ik  # type: ignore
        return _ik(
            provider=instance["provider"],
            model=instance["model"],
            system_prompt_sha256=instance["system_prompt"]["sha256"],
            tools_sha256_=instance["tools"]["sha256"],
            role=instance["role"],
            moniker=instance["moniker"],
            context=instance["context"],
        )
    except Exception:
        return None


def _status_map(status: str) -> str:
    return {"completed": "passed", "failed": "failed"}.get(status, "observed")


def _record_filename(dispatch_id: str) -> str:
    """Map IDs injectively to one bounded filename component."""
    if not isinstance(dispatch_id, str) or not dispatch_id:
        raise ValueError("invalid_dispatch_id")
    try:
        encoded = dispatch_id.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError("invalid_dispatch_id")
    if len(encoded) > 180:
        raise ValueError("dispatch_id_too_long")
    if re.fullmatch(r"[A-Za-z0-9_-]+", dispatch_id):
        return dispatch_id
    # '~' cannot appear in the plain-ID alphabet; URL-safe base64 is reversible.
    return "~" + base64.urlsafe_b64encode(encoded).decode("ascii").rstrip("=")


def _safe_provider_observation(stamp: dict) -> dict | None:
    """Allowlist per-attempt telemetry; quota balances/resets remain private/unknown."""
    raw = stamp.get("provider_observation")
    if raw is None:
        return None
    if not isinstance(raw, dict) or raw.get("schema") != "provider-observation/v1":
        raise ValueError("invalid_provider_observation")
    provider, model = stamp.get("provider"), stamp.get("model")
    if (not isinstance(provider, str) or not provider or not isinstance(model, str) or not model
            or raw.get("provider_id") != provider or raw.get("model_id") != model):
        raise ValueError("provider_observation_identity_mismatch")
    event_id = raw.get("event_id")
    if not isinstance(event_id, str) or not re.fullmatch(r"[0-9a-f]{64}", event_id):
        raise ValueError("provider_observation_event_id_invalid")

    def _timestamp(value):
        if not isinstance(value, str):
            return None
        try:
            parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
        if parsed.tzinfo is None or parsed.utcoffset() is None:
            return None
        return parsed.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")

    started_at, ended_at = _timestamp(raw.get("started_at")), _timestamp(raw.get("ended_at"))
    if not started_at or not ended_at:
        raise ValueError("provider_observation_timestamp_invalid")
    latency = raw.get("latency_ms")
    if type(latency) is not int or latency < 0:
        raise ValueError("provider_observation_latency_invalid")
    outcome = raw.get("outcome")
    if outcome not in {"success", "failure"}:
        raise ValueError("provider_observation_outcome_invalid")
    retry_count = raw.get("retry_count")
    if type(retry_count) is not int or not 0 <= retry_count <= 10:
        raise ValueError("provider_observation_retry_count_invalid")
    http_status = raw.get("http_status")
    if http_status is not None and (type(http_status) is not int or not 100 <= http_status <= 599):
        raise ValueError("provider_observation_http_status_invalid")
    request_id = raw.get("request_id")
    if request_id is not None:
        if not isinstance(request_id, str):
            request_id = None
        else:
            request_id, redactions = scrub(request_id)
            if redactions or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", request_id):
                request_id = None
    error_class = raw.get("error_class")
    if error_class not in {None, "provider_not_admitted", "provider_policy_invalid", "provider_gate_blocked",
                           "provider_unconfigured", "upstream_rate_limited", "upstream_auth_error",
                           "upstream_redirect", "upstream_error", "upstream_unreachable",
                           "upstream_invalid_response", "upstream_model_mismatch",
                           "invalid_research_output", "verification_rejected", "reported_nonzero_cost",
                           "contribution_output_unavailable", "invoke_failed"}:
        error_class = "invoke_failed"
    result = {"schema": "provider-observation/v1", "event_id": event_id,
              "provider_id": provider, "model_id": model, "request_id": request_id,
              "started_at": started_at, "ended_at": ended_at, "latency_ms": latency,
              "http_status": http_status, "outcome": outcome, "error_class": error_class,
              "retry_count": retry_count}
    retry_after = raw.get("retry_after_seconds")
    if type(retry_after) is int and 0 <= retry_after <= 86_400:
        result["retry_after_seconds"] = retry_after
    for key in ("input_tokens", "output_tokens", "total_tokens", "quota_tokens"):
        value = raw.get(key)
        if type(value) is int and value >= 0:
            result[key] = value
    cost = raw.get("usage_cost")
    if isinstance(cost, (int, float)) and not isinstance(cost, bool) and math.isfinite(cost) and cost >= 0:
        result["usage_cost"] = cost
        currency = raw.get("cost_currency")
        if isinstance(currency, str) and re.fullmatch(r"[A-Z]{3}", currency):
            result["cost_currency"] = currency
        result["cost_source"] = raw.get("cost_source") if raw.get("cost_source") in {
            "provider_reported", "independently_priced"
        } else "unknown"
    metrics = raw.get("provider_metrics")
    if isinstance(metrics, dict):
        safe_metrics = {}
        for name, metric in metrics.items():
            if (not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_.:-]{0,63}", name)
                    or re.search(r"secret|credential|authorization|api[_-]?key|prompt|completion|body|header|cookie", name, re.I)):
                continue
            value = metric.get("value") if isinstance(metric, dict) else metric
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                continue
            safe_metrics[name] = {"value": value, "provenance": "provider_reported"}
        if safe_metrics:
            result["provider_metrics"] = safe_metrics
    quota = raw.get("quota") if isinstance(raw.get("quota"), dict) else {}
    quota_status = quota.get("status") if quota.get("status") in {"observed", "documented", "unknown", "stale", "error"} else "unknown"
    # Per-account balances, scopes, units, reset values, and private references
    # never enter shared MoneyBall/DoE/3L0 records or canonical public stamps.
    result["quota"] = {"status": quota_status, "remaining": None, "unit": None,
                       "reset_at": None, "source": "private_or_not_observed"}
    return result


def _safe_provider_research_evidence(stamp: dict) -> dict | None:
    """Allowlist redacted structured evidence; never persist raw model outputs."""
    raw = stamp.get("provider_research")
    if raw is None:
        return None
    if not isinstance(raw, dict) or raw.get("schema") != "provider-research-contribution/v1":
        raise ValueError("invalid_provider_research_reference")
    allowed_statuses = {"not_started", "needs_review", "cross_provider_supported"}
    verification_status = raw.get("verification_status")
    if verification_status not in allowed_statuses:
        verification_status = "needs_review"
    result = {"schema": "provider-research-contribution/v1"}
    for key in ("task_id", "attempt_id", "stage"):
        value = raw.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
            raise ValueError("invalid_provider_research_reference")
        result[key] = value
    if result["stage"] not in {"author", "verifier"}:
        raise ValueError("invalid_provider_research_reference")
    for key in ("source_bundle_sha256", "contribution_id", "parent_contribution_id"):
        value = raw.get(key)
        if value is not None:
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
                raise ValueError("invalid_provider_research_reference")
            result[key] = value
    for key in ("writer_candidate_id", "verifier_candidate_id"):
        value = raw.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value):
            raise ValueError("invalid_provider_research_reference")
        result[key] = value
    stage_status = raw.get("stage_status")
    if stage_status not in {"completed", "failed"}:
        stage_status = "failed"
    result["stage_status"] = stage_status
    result["verification_status"] = verification_status
    result["reference_only"] = raw.get("reference_only") is True
    claim_ids = raw.get("claim_ids")
    if not isinstance(claim_ids, list) or len(claim_ids) > 12 or any(
            not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value)
            for value in claim_ids):
        raise ValueError("invalid_provider_research_reference")
    result["claim_ids"] = sorted(set(claim_ids))
    claims = raw.get("claims")
    if not isinstance(claims, list) or len(claims) > 12:
        raise ValueError("invalid_provider_research_reference")
    clean_claims = []
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) != {"claim_id", "text", "source_ids", "redactions"}:
            raise ValueError("invalid_provider_research_reference")
        claim_id, text, source_ids = claim.get("claim_id"), claim.get("text"), claim.get("source_ids")
        safe_text, redactions = scrub(text) if isinstance(text, str) else ("", 0)
        if (not isinstance(claim_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", claim_id)
                or not safe_text or len(safe_text) > 500 or not isinstance(source_ids, list)
                or not 1 <= len(source_ids) <= 8
                or any(not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value)
                       for value in source_ids)):
            raise ValueError("invalid_provider_research_reference")
        recorded_redactions = claim.get("redactions")
        if type(recorded_redactions) is not int or recorded_redactions < 0:
            recorded_redactions = 0
        clean_claims.append({"claim_id": claim_id, "text": safe_text,
                             "source_ids": sorted(set(source_ids)),
                             "redactions": recorded_redactions + redactions})
    result["claims"] = clean_claims
    verification = raw.get("verification")
    if verification is None:
        result["verification"] = None
    elif not isinstance(verification, dict) or verification.get("overall") not in {
            "supported", "mixed", "unsupported", "needs_review"}:
        result["verification"] = None
    else:
        rows = verification.get("claims")
        if not isinstance(rows, list) or len(rows) > 12:
            raise ValueError("invalid_provider_research_reference")
        clean_rows = []
        for row in rows:
            if not isinstance(row, dict) or set(row) != {"claim_id", "verdict", "source_ids"}:
                raise ValueError("invalid_provider_research_reference")
            claim_id, verdict, source_ids = row.get("claim_id"), row.get("verdict"), row.get("source_ids")
            if (not isinstance(claim_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", claim_id)
                    or verdict not in {"supported", "contradicted", "insufficient"}
                    or not isinstance(source_ids, list) or not 1 <= len(source_ids) <= 8
                    or any(not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", value)
                           for value in source_ids)):
                raise ValueError("invalid_provider_research_reference")
            clean_rows.append({"claim_id": claim_id, "verdict": verdict,
                               "source_ids": sorted(set(source_ids))})
        result["verification"] = {"overall": verification["overall"],
                                  "claims": clean_rows,
                                  "status": verification_status,
                                  "attestation": "none; provider cross-check is not a cryptographic signature"}
    result["output_attestation"] = "none; cross-provider review is not a cryptographic signature"
    return result


def _safe_provider_research(stamp: dict) -> dict | None:
    """Compact non-content reference for MoneyBall, DoE, 3L0, and the desk feed."""
    evidence = _safe_provider_research_evidence(stamp)
    if evidence is None:
        return None
    return {key: evidence[key] for key in (
        "schema", "task_id", "attempt_id", "source_bundle_sha256", "writer_candidate_id",
        "verifier_candidate_id", "stage", "verification_status", "contribution_id",
        "parent_contribution_id", "reference_only") if key in evidence}


def _safe_research_stamp(stamp: dict, observation: dict, research: dict) -> dict:
    """Rebuild the research stamp from allowlisted fields, ignoring all other input."""
    dispatch_id = stamp.get("dispatch_id")
    provider, model = stamp.get("provider"), stamp.get("model")
    if (not isinstance(dispatch_id, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", dispatch_id)
            or not isinstance(provider, str) or not re.fullmatch(r"[A-Za-z0-9_.:-]{1,128}", provider)
            or not isinstance(model, str) or not re.fullmatch(r"[A-Za-z0-9_./:-]{1,256}", model)):
        raise ValueError("invalid_provider_research_stamp_identity")
    stage = research["stage"]
    route_role = "researcher" if stage == "author" else "independent-verifier"
    cost_class = (stamp.get("quota") or {}).get("cost_class") if isinstance(stamp.get("quota"), dict) else None
    if cost_class not in {"free-tier", "metered", "unknown"}:
        cost_class = "unknown"
    run = stamp.get("run") if isinstance(stamp.get("run"), dict) else {}
    run_id = run.get("run_id")
    if not isinstance(run_id, str) or not re.fullmatch(r"[0-9]{1,32}", run_id):
        run_id = None
    run_attempt = run.get("run_attempt")
    if type(run_attempt) is not int or run_attempt < 1:
        run_attempt = None
    usage = {"status": "measured" if observation.get("total_tokens") is not None else "not_established",
             "value": observation.get("total_tokens"),
             "unit": "tokens" if observation.get("total_tokens") is not None else None,
             "source": "provider_reported" if observation.get("total_tokens") is not None else None,
             "tokens_in": observation.get("input_tokens"),
             "tokens_out": observation.get("output_tokens"),
             "latency_ms": observation.get("latency_ms"),
             "retries": observation.get("retry_count")}
    record_name = _record_filename(dispatch_id)
    result = {
        "dispatch_id": dispatch_id,
        "ts": observation["ended_at"],
        "task_class": "provider-research",
        "provider": provider,
        "model": model,
        "role": route_role,
        "context": f"{research['task_id']}:{stage}",
        "requesting_manager": "provider-research-contribution",
        "request_id": observation.get("request_id") or observation["event_id"],
        "run": {"workflow": "provider-research-contribution", "run_id": run_id,
                "run_attempt": run_attempt, "session_id": research["attempt_id"]},
        "outcome": {"status": "completed" if research["stage_status"] == "completed" else "failed",
                    "summary": "public-source research attempt; structured output only",
                    "artifact": f"experiments/doe/routed-dispatch/stamps/{record_name}.json"},
        "quota": {"pool": "exact-admitted-native-provider", "cost_class": cost_class, "slice": None},
        "usage": usage,
        "provider_observation": observation,
        "provider_research": research,
        "selection": {"arm": provider, "basis": "exact-model policy and one-unit planner",
                      "talent_class": "provider-research", "exploration": True},
    }
    for key in ("baseline_sha", "candidate_sha"):
        value = stamp.get(key)
        if isinstance(value, str) and re.fullmatch(r"[0-9a-f]{40}", value):
            result[key] = value
    return result


def emit(stamp: dict, root: Path, head_sha: str | None = None) -> dict:
    dispatch_id = stamp["dispatch_id"]
    ts = stamp["ts"]
    run = stamp.get("run") or {}
    outcome = stamp.get("outcome") or {}
    quota = stamp.get("quota") or {}
    usage = stamp.get("usage") or {"status": "not_established", "value": None, "unit": None, "source": None}
    if usage.get("status") not in ("measured", "estimated"):
        usage = {**usage, "value": None}
    provider_observation = _safe_provider_observation(stamp)
    provider_research_evidence = _safe_provider_research_evidence(stamp)
    provider_research = _safe_provider_research({"provider_research": provider_research_evidence})
    safe_research_stamp = (_safe_research_stamp(stamp, provider_observation, provider_research_evidence)
                           if provider_research_evidence is not None else None)
    provider = stamp.get("provider")
    model = stamp.get("model")
    instance = stamp.get("instance")
    run_url = None
    if run.get("run_id"):
        run_url = f"https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/{run['run_id']}"

    # Idempotency: a dispatch_id already in the 3L0 intake is fully emitted.
    intake_path = root / "ops/3l0/intake.jsonl"
    if intake_path.exists():
        for line in intake_path.read_text().splitlines():
            if line.strip() and json.loads(line).get("dispatch_id") == dispatch_id:
                return {"dispatch_id": dispatch_id, "emitted": False, "reason": "already emitted"}

    # ---- 1. 3L0 intake (3l0-intake/v1) ----
    if instance:
        inst_out = {
            "system_prompt": {"ref": instance["system_prompt"]["ref"], "sha256": instance["system_prompt"]["sha256"]},
            "tools": {"ref": instance["tools"]["ref"], "sha256": instance["tools"]["sha256"]},
            "instance_key": _instance_key(root, instance) or NE,
        }
    else:
        inst_out = {"system_prompt": {"ref": NE, "sha256": NE}, "tools": {"ref": NE, "sha256": NE}, "instance_key": NE}
    rec_3l0 = {
        "schema": "3l0-intake/v1",
        "dispatch_id": dispatch_id,
        "ts": ts,
        "provider": provider or NE,
        "model": model or NE,
        "endpoint": stamp.get("endpoint") or (f"{provider}::{model}" if provider and model else NE),
        "moniker": stamp.get("moniker") or NE,
        "role": stamp.get("role") or NE,
        "context": stamp.get("context") or stamp.get("task_class") or NE,
        "instance": inst_out,
        "run": {"session_id": run.get("session_id"), "workflow": run.get("workflow"), "run_id": run.get("run_id")},
        "outcome": {
            "status": outcome.get("status") or NE,
            "gate_call": outcome.get("gate_call"),
            "confirmed": outcome.get("confirmed"),
            "artifact": outcome.get("artifact"),
        },
        "usage": {"tokens_in": usage.get("tokens_in"), "tokens_out": usage.get("tokens_out"),
                  "latency_ms": usage.get("latency_ms"), "retries": usage.get("retries")},
        "quota": {"pool": quota.get("pool"), "slice": quota.get("slice"), "cost_class": quota.get("cost_class")},
        "origin": stamp.get("origin", "live"),
        "request": {"manager": stamp.get("requesting_manager") or NE,
                    "id": stamp.get("request_id") or NE},
        "selection": stamp.get("selection") or {
            "scout": stamp.get("scout") or NE,
            "manager": stamp.get("requesting_manager") or NE,
            "request": stamp.get("request_id") or NE,
            "arm": provider or NE,
            "basis": stamp.get("basis") or NE,
            "talent_class": stamp.get("talent_class") or NE,
            "exploration": bool(stamp.get("exploration", False)),
        },
        # Team stratum (PR #3764): stamp-supplied team unit carried verbatim;
        # team n/posterior are NEVER derived here from member records.
        "team": stamp.get("team"),
    }
    if provider_observation is not None:
        rec_3l0["provider_observation"] = provider_observation
    if provider_research is not None:
        rec_3l0["provider_research"] = provider_research
    intake_path.parent.mkdir(parents=True, exist_ok=True)
    with intake_path.open("a") as fh:
        fh.write(json.dumps(rec_3l0, sort_keys=True) + "\n")

    # ---- 2. MoneyBall scoring-feed record (moneyball-plane/v2) ----
    # Rubric (declared, deterministic; weights fixed at intake per the
    # plane's weight law — fixed_at names this routing update):
    #   relevance              task-class table (declared below)
    #   evidence_maturity      outcome evidence: completed+artifact+run -> 9 evidenced;
    #                          completed -> 6 limited; failed -> 3 limited; else 2 unverified
    #   survivability          arm state: live -> 8, degraded -> 4, down -> 1, unknown -> 5 unverified
    #   adoption_cost_inverse  cost class: free-tier 10, free-credit 8, metered 4, funded-out 1, card-gated 0
    #   composability          task-class table (declared below)
    # Quantities stay null = unidentified (schema-visible), never invented.
    MB_WEIGHTS = {"relevance": 0.30, "evidence_maturity": 0.25, "survivability": 0.20,
                  "adoption_cost_inverse": 0.15, "composability": 0.10}
    relevance_tbl = {"entry-build": 9, "certifications-unit": 7, "review": 7,
                     "inference-probe": 6, "docs": 5}
    composability_tbl = {"certifications-unit": 9, "entry-build": 8, "inference-probe": 7, "review": 6}
    cost_tbl = {"free-tier": 10, "free-credit": 8, "metered": 4, "funded-out": 1, "card-gated": 0}
    arm_state = stamp.get("arm_state") or "unknown"
    surv_tbl = {"live": (8, "evidenced"), "degraded": (4, "limited"), "down": (1, "limited"),
                "unknown": (5, "unverified")}
    status = outcome.get("status")
    if status == "completed" and outcome.get("artifact") and run.get("run_id"):
        em = (9, "evidenced")
    elif status == "completed":
        em = (6, "limited")
    elif status == "failed":
        em = (3, "limited")
    else:
        em = (2, "unverified")
    ev_refs = [r for r in (run_url, outcome.get("artifact")) if r]
    tc = stamp.get("task_class") or ""
    axes = [
        {"axis": "relevance", "value": relevance_tbl.get(tc, 5), "evidence_refs": ev_refs or [NE],
         "evidence_strength": "limited"},
        {"axis": "evidence_maturity", "value": em[0], "evidence_refs": ev_refs or [NE],
         "evidence_strength": em[1]},
        {"axis": "survivability", "value": surv_tbl.get(arm_state, surv_tbl["unknown"])[0],
         "evidence_refs": ev_refs or [NE], "evidence_strength": surv_tbl.get(arm_state, surv_tbl["unknown"])[1]},
        {"axis": "adoption_cost_inverse", "value": cost_tbl.get(quota.get("cost_class"), 5),
         "evidence_refs": ev_refs or [NE],
         "evidence_strength": "evidenced" if quota.get("cost_class") in cost_tbl else "unverified"},
        {"axis": "composability", "value": composability_tbl.get(tc, 5), "evidence_refs": ev_refs or [NE],
         "evidence_strength": "limited"},
    ]
    composite = round(sum(MB_WEIGHTS[a["axis"]] * a["value"] for a in axes), 4)
    rec_mb = {
        "schema": "moneyball-plane/v2",
        "record_id": f"mb-{dispatch_id}",
        "pass_id": "swarm-routing/v2",
        "opportunity": {"entity_id": f"{provider or NE}::{model or NE}", "action": "route-dispatch",
                        "context": f"{tc}: {stamp.get('context') or ''}".strip(),
                        "decision_time": ts},
        "baseline_id": "desk-feed-only-routing/v1",
        "weights": {"axes": MB_WEIGHTS, "fixed_at": "swarm-routing/v2 intake 2026-11-01 (owner routing update)"},
        "axes": axes,
        "composite": composite,
        "quantities": {"capability": None, "forecast": None, "incremental_effect": None,
                       "value": None, "surplus": None, "portfolio_marginal_contribution": None},
        "ballot": {"relation": "beside_never_merged", "aggregate": None},
        "point_in_time": {"event_time": ts, "published_at": ts, "ingested_at": ts},
        "rubric": "scripts/dispatch/stamp_fanout.py (declared tables; quantities null = unidentified)",
    }
    if provider_observation is not None:
        rec_mb["provider_observation"] = provider_observation
    if provider_research is not None:
        rec_mb["provider_research"] = provider_research
    mb_dir = root / "ops/moneyball/routed-dispatch"
    mb_dir.mkdir(parents=True, exist_ok=True)
    safe_mb = _record_filename(dispatch_id)
    (mb_dir / f"{safe_mb}.json").write_text(json.dumps(rec_mb, indent=2, sort_keys=True) + "\n")

    # ---- 3. EXPERIMENT record (DoE scored records + MVT/ATES intake) ----
    baseline = stamp.get("baseline_sha") or head_sha
    candidate = stamp.get("candidate_sha") or head_sha
    if not (baseline and candidate):
        raise SystemExit("baseline/candidate SHA unavailable: pass --head-sha or include SHAs in the stamp")
    exp_instance = None
    if instance:
        exp_instance = {
            "provider": instance["provider"],
            "model": instance["model"],
            "system_prompt": {"ref": instance["system_prompt"]["ref"], "sha256": instance["system_prompt"]["sha256"]},
            "tools": {"ref": instance["tools"]["ref"], "sha256": instance["tools"]["sha256"]},
            "role": instance["role"],
            "moniker": instance["moniker"],
            "context": instance["context"],
            "instance_key": _instance_key(root, instance),
        }
    rec_exp = {
        "schema_version": "1.0",
        "experiment_id": CAMPAIGN,
        "observed_at": ts,
        "baseline_sha": baseline,
        "candidate_sha": candidate,
        "suite": stamp.get("suite") or "routed-dispatch/v1",
        "cohort": COHORT,
        "treatment": {
            "manager_policy_id": MANAGER_POLICY,
            "provider": provider,
            "model": model,
            "arm": provider,
            "instance": exp_instance,
        },
        "status": _status_map(outcome.get("status", "")),
        "outcome": outcome.get("summary"),
        "provenance": "github",
        "confidence": "high",
        "evidence_refs": [run_url] if run_url else [],
        "session_id": run.get("session_id"),
        "requesting_manager": stamp.get("requesting_manager"),
        "request_id": stamp.get("request_id"),
        "selection": stamp.get("selection"),
        "team": stamp.get("team"),
        "talent_class": stamp.get("talent_class"),
        "exploration": bool(stamp.get("exploration", False)),
        "window": None,
        "usage": {"status": usage.get("status", "not_established"), "value": usage.get("value"),
                  "unit": usage.get("unit"), "source": usage.get("source")},
        "metrics": {
            "task_class": stamp.get("task_class"),
            "quota_cost_class": quota.get("cost_class"),
            "dispatch_status": outcome.get("status"),
            "set_index": stamp.get("set_index"),
            "cumulative_n": stamp.get("cumulative_n"),
            "selection_reason": stamp.get("selection_reason"),
            "ates_outcome": None,
        },
    }
    if provider_observation is not None:
        rec_exp["provider_observation"] = provider_observation
    if provider_research is not None:
        rec_exp["provider_research"] = provider_research
    rec_exp["origin"] = stamp.get("origin", "live")
    rec_dir = root / f"experiments/doe/{CAMPAIGN}/records"
    rec_dir.mkdir(parents=True, exist_ok=True)
    safe = _record_filename(dispatch_id)
    (rec_dir / f"{safe}.json").write_text(json.dumps(rec_exp, indent=2, sort_keys=True) + "\n")
    # Backfill doctrine: the canonical stamp itself is retained beside the
    # record, so any future scoring/emitter version can re-derive every
    # plane's records from the full history (stable stamps, nothing dropped).
    stamp_dir = root / f"experiments/doe/{CAMPAIGN}/stamps"
    stamp_dir.mkdir(parents=True, exist_ok=True)
    if safe_research_stamp is not None:
        persisted_stamp = safe_research_stamp
    else:
        persisted_stamp = dict(stamp)
        if provider_observation is not None:
            persisted_stamp["provider_observation"] = provider_observation
    (stamp_dir / f"{safe}.json").write_text(json.dumps(persisted_stamp, indent=2, sort_keys=True) + "\n")

    # ---- 4. DoE live carrier: desk-feed traversal provider_usage ----
    feed_path = root / "ops/challenge/desk-feed.json"
    feed = json.loads(feed_path.read_text())
    trav = next((t for t in feed.get("traversals", []) if t.get("entry") == CAMPAIGN), None)
    if trav is None:
        trav = {"entry": CAMPAIGN, "project": "Routed dispatch stamp carrier (DoE intake, docs/ops/DOE-SCORING-INTAKE.md)",
                "status": "live", "provider_usage": []}
        feed.setdefault("traversals", []).append(trav)
    usage_row = {
        "provider": provider or NE,
        "via": run.get("workflow") or NE,
        "session_id": run.get("session_id"),
        "state": "landed" if outcome.get("status") == "completed" else (outcome.get("status") or NE),
        "usage": {"value": usage.get("value"), "unit": usage.get("unit"), "source": usage.get("source"),
                  "window": None, "match": None,
                  "note": f"dispatch {dispatch_id}: routed stamp fan-out (swarm-routing/v2); consumption per usage.status.",
                  "status": usage.get("status", "not_established")},
        "model": model or NE,
        "phrases": NE,
    }
    if provider_observation is not None:
        usage_row["provider_observation"] = provider_observation
    if provider_research is not None:
        usage_row["provider_research"] = provider_research
    trav.setdefault("provider_usage", []).append(usage_row)
    feed_path.write_text(json.dumps(feed, indent=2) + "\n")

    return {"dispatch_id": dispatch_id, "emitted": True,
            "targets": ["ops/3l0/intake.jsonl", "ops/moneyball/routed-dispatch/<record>.json",
                        f"experiments/doe/{CAMPAIGN}/records/{safe}.json", "ops/challenge/desk-feed.json"]}


def emit_outcome_fill(stamp: dict, root: Path) -> dict:
    """Second phase (DoE intake spec): the outcome fill at PR/merge close.

    Updates the dispatch's EXPERIMENT record metrics + desk-feed carrier
    state. Never appends duplicate 3L0/MoneyBall records — those intakes
    are append-only per completed dispatch.
    """
    dispatch_id = stamp["dispatch_id"]
    fill = stamp.get("outcome_fill") or {}
    safe = _record_filename(dispatch_id)
    rec_path = root / f"experiments/doe/{CAMPAIGN}/records/{safe}.json"
    if not rec_path.exists():
        raise SystemExit(f"outcome fill for unemitted dispatch {dispatch_id}: no record at {rec_path}")
    rec = json.loads(rec_path.read_text())
    metrics = rec.setdefault("metrics", {})
    for key in ("first_pass_success", "rework_cycles", "dispatch_to_pr_wall_time",
                "stalled_action_required", "pr"):
        if key in fill:
            metrics[key] = fill[key]
    if fill.get("pr"):
        rec.setdefault("evidence_refs", []).append(f"https://github.com/timerloggedout-spec/termux-monorepo/pull/{fill['pr']}")
    rec_path.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    return {"dispatch_id": dispatch_id, "emitted": True, "phase": "outcome_fill",
            "targets": [f"experiments/doe/{CAMPAIGN}/records/{safe}.json"]}


def emit_score_fill(stamp: dict, root: Path) -> dict:
    """Third phase (MVT/ATES intake): ATES scoring keys at merge close.

    Deterministic keys derive from the dispatch's required-gate record;
    the judge keys come from an evaluator dispatch (instance != builder)
    over committed evidence only. Keys land in the record's metrics with
    the evaluator's provenance; nothing here is synthesized — a missing
    input raises instead of defaulting.
    """
    dispatch_id = stamp["dispatch_id"]
    score = stamp["score"]
    safe = _record_filename(dispatch_id)
    rec_path = root / f"experiments/doe/{CAMPAIGN}/records/{safe}.json"
    if not rec_path.exists():
        raise SystemExit(f"score fill for unemitted dispatch {dispatch_id}")
    rec = json.loads(rec_path.read_text())
    det = float(score["deterministic_score"])
    judge = float(score["judge_score"])
    weight = float(score.get("judge_weight", 0.3))
    if weight > 0.3:
        raise SystemExit("judge_weight exceeds the 0.3 cap (MVT/ATES intake)")
    penalty = float(score.get("wrong_commit_penalty", 0.0))
    metrics = rec.setdefault("metrics", {})
    metrics.update({
        "ates_outcome": score["ates_outcome"],
        "deterministic_score": det,
        "judge_score": judge,
        "judge_weight": weight,
        "net_score": round((1 - weight) * det + weight * judge - penalty, 4),
        "wrong_commit_penalty": penalty,
        "trace_id": score["trace_id"],
        "task_fingerprint": score["task_fingerprint"],
        "environment_fingerprint": score["environment_fingerprint"],
        "repetition": score.get("repetition", 1),
        "judge_provider": score["judge_provider"],
        "judge_model": score["judge_model"],
        "judge_dispatch_id": score["judge_dispatch_id"],
    })
    rec_path.write_text(json.dumps(rec, indent=2, sort_keys=True) + "\n")
    return {"dispatch_id": dispatch_id, "emitted": True, "phase": "score_fill",
            "targets": [f"experiments/doe/{CAMPAIGN}/records/{safe}.json"]}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stamp", required=True, help="Path to the canonical stamp JSON, or - for stdin")
    ap.add_argument("--root", default=".", help="Repo root (default: cwd)")
    ap.add_argument("--head-sha", default=None, help="Fallback baseline/candidate SHA (e.g. github.sha)")
    ap.add_argument("--phase", choices=["dispatch", "outcome", "score"], default="dispatch",
                    help="dispatch = full fan-out at completion; outcome = DoE outcome fill at PR close; score = MVT/ATES scoring keys at merge")
    args = ap.parse_args()
    raw = sys.stdin.read() if args.stamp == "-" else Path(args.stamp).read_text()
    parsed = json.loads(raw)
    if args.phase == "outcome":
        result = emit_outcome_fill(parsed, Path(args.root))
    elif args.phase == "score":
        result = emit_score_fill(parsed, Path(args.root))
    else:
        result = emit(parsed, Path(args.root), head_sha=args.head_sha)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
