#!/usr/bin/env python3
"""Fail-closed runtime gate and offline readiness projection for the full provider pool.

This module never calls a provider, reads credential values, or performs inference.
Runtime authorization requires an exact source-scoped pool candidate, exact-model
admission, fresh per-model H0 quota evidence, confirmed zero-cost evidence, and a
fresh release-gate receipt. Reference-only candidates remain visible; their
classification does not exclude them from later exact review.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import sys
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts import provider_catalog_population, provider_quota_coverage  # noqa: E402

GATE_SCHEMA = "provider-runtime-gates/v1"
COST_EVIDENCE_TTL_SECONDS = 86_400
GATE_RECEIPT_TTL_SECONDS = 3_600
_RECEIPT_UNSET = object()
# A JSON receipt cannot authenticate its workflow, commit, reviewer, or owner.
# No pinned trust anchor or exact-head verifier is wired into this runtime yet.
# Keep production admission blocked until an independent verifier is implemented.
def _receipt_provenance_verified(_receipt: Any) -> bool:
    """Fail closed: no configured verifier currently establishes provenance."""
    return False


REQUIRED_GATES = {
    "T12": "complete",
    "T15": "complete",
    "T16": "complete",
    "PR5759_exact_head_checks": "passed",
    "PR5759_independent_review": "approved",
    "FLY017_second_party_ack": "approved",
    "FLY017_reader_cadence": "verified",
    "owner_approval": "approved",
}


class RuntimeGateDenied(ValueError):
    """A safe, reason-only denial from the provider runtime gate."""


def _utc(value: Any) -> dt.datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(dt.timezone.utc)


def _now(value: dt.datetime | None) -> dt.datetime:
    current = value or dt.datetime.now(dt.timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("now_must_be_timezone_aware")
    return current.astimezone(dt.timezone.utc)


def _read_sources(root: Path) -> tuple[dict[str, dict], dict[str, dict[str, Any]]]:
    docs: dict[str, dict] = {}
    hashes: dict[str, dict[str, Any]] = {}
    for name, relative in provider_catalog_population.DEFAULTS.items():
        path = root / relative
        raw = path.read_bytes()
        doc = json.loads(raw.decode("utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("invalid_population_source")
        docs[name] = doc
        hashes[relative] = {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    return docs, hashes


@lru_cache(maxsize=4)
def _population_bundle(root_path: str) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    root = Path(root_path)
    docs, hashes = _read_sources(root)
    population = provider_catalog_population.compile_population(
        docs["desk_feed"], docs["quota_registry"], docs["g4f_catalog"], docs["g4f_universe"]
    )
    return population, hashes


def load_population(root: Path = ROOT) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Compile the canonical pool locally and cache it for the process lifetime."""
    return _population_bundle(str(root.resolve()))


@lru_cache(maxsize=4)
def _candidate_index(root_path: str) -> dict[str, dict[str, Any]]:
    population, _ = _population_bundle(root_path)
    return {
        row["candidate_id"]: row
        for row in population.get("model_candidates", [])
        if isinstance(row, dict) and isinstance(row.get("candidate_id"), str)
    }


def find_candidate(candidate_id: Any, provider: str, model: str, *, root: Path = ROOT) -> dict[str, Any] | None:
    """Find an exact source-scoped candidate; never fuzzy-merge provider names."""
    if (not isinstance(candidate_id, str) or not candidate_id
            or not isinstance(provider, str) or not provider
            or not isinstance(model, str) or not model):
        return None
    row = _candidate_index(str(root.resolve())).get(candidate_id)
    if not isinstance(row, dict):
        return None
    source_provider = row.get("source_provider_id")
    if (row.get("model_id") != model or not isinstance(source_provider, str)
            or source_provider.casefold() != provider.casefold()):
        return None
    if row.get("provider_id") is None or not row.get("sources") or not row.get("evidence_classes"):
        return None
    return row


def _quota_reason(entry: Mapping[str, Any], provider: str, model: str, now: dt.datetime) -> str | None:
    evidence = entry.get("quota_evidence")
    if not isinstance(evidence, dict):
        return "h0_evidence_missing"
    try:
        result = provider_quota_coverage.evaluate(
            provider, model, [evidence], now=now, max_age_seconds=300, safety=0.9, cooldown_seconds=0
        )
    except Exception:
        return "h0_evidence_invalid"
    if result.get("admit") == "allow":
        return None
    reason = result.get("reason")
    if reason == "stale_evidence":
        return "h0_evidence_stale"
    if reason in {"unknown_evidence", "duplicate_or_missing_evidence"}:
        return "h0_evidence_missing"
    if reason == "safety_budget_exhausted":
        return "h0_safety_budget_exhausted"
    return "h0_evidence_invalid"


def _cost_reason(entry: Mapping[str, Any], provider: str, model: str, now: dt.datetime) -> str | None:
    evidence = entry.get("cost_evidence")
    if not isinstance(evidence, dict):
        return "zero_cost_evidence_missing"
    if evidence.get("provider") != provider or evidence.get("model") != model:
        return "zero_cost_identity_mismatch"
    if evidence.get("evidence_status") != "confirmed":
        return "zero_cost_unconfirmed"
    if evidence.get("price_classification") != "free_zero_price" or evidence.get("currency") != "USD":
        return "zero_cost_unconfirmed"
    maximum = evidence.get("max_cost_usd")
    if isinstance(maximum, bool) or not isinstance(maximum, (int, float)) or not math.isfinite(maximum) or maximum != 0:
        return "zero_cost_unconfirmed"
    source = evidence.get("source_url")
    if not isinstance(source, str) or not source.startswith("https://"):
        return "zero_cost_source_missing"
    observed = _utc(evidence.get("observed_at"))
    if observed is None or observed > now:
        return "zero_cost_timestamp_invalid"
    if (now - observed).total_seconds() > COST_EVIDENCE_TTL_SECONDS:
        return "zero_cost_evidence_stale"
    return None


def _gate_reason(receipt: Any, now: dt.datetime) -> str | None:
    if not isinstance(receipt, dict) or receipt.get("schema") != GATE_SCHEMA:
        return "runtime_release_gates_missing"
    generated = _utc(receipt.get("generated_at"))
    expires = _utc(receipt.get("expires_at"))
    if generated is None or expires is None or generated > now or expires <= now:
        return "runtime_release_gates_invalid_or_expired"
    if (now - generated).total_seconds() > GATE_RECEIPT_TTL_SECONDS:
        return "runtime_release_gates_stale"
    if expires > generated + dt.timedelta(hours=24):
        return "runtime_release_gates_invalid_or_expired"
    statuses = receipt.get("gate_status")
    refs = receipt.get("evidence_refs")
    if not isinstance(statuses, dict) or not isinstance(refs, dict):
        return "runtime_release_gates_incomplete"
    for gate, expected in REQUIRED_GATES.items():
        if statuses.get(gate) != expected:
            return "runtime_release_gates_incomplete"
        if not isinstance(refs.get(gate), str) or not refs[gate].strip():
            return "runtime_release_gates_incomplete"
    if not _receipt_provenance_verified(receipt):
        return "runtime_release_gates_untrusted"
    return None


def _load_gate_receipt(path_value: str | None = None) -> dict[str, Any] | None:
    path_value = path_value or os.environ.get("LLM_API_HUB_PROVIDER_RUNTIME_GATES")
    if not path_value:
        return None
    try:
        value = json.loads(Path(path_value).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return value if isinstance(value, dict) else None


def get_runtime_blockers(
    entry: Mapping[str, Any], provider: str, model: str, now: dt.datetime | None = None,
    *, gate_receipt: Any = _RECEIPT_UNSET, root: Path = ROOT,
) -> list[str]:
    """Return reason codes only; never return quota amounts, prices, or secrets."""
    current = _now(now)
    blockers: list[str] = []
    candidate = find_candidate(entry.get("pool_candidate_id"), provider, model, root=root)
    if candidate is None:
        blockers.append("pool_candidate_missing_or_mismatched")
    else:
        if entry.get("pool_provider_id") != candidate.get("provider_id"):
            blockers.append("pool_provider_reference_mismatch")
        if entry.get("pool_source_provider_id") != candidate.get("source_provider_id"):
            blockers.append("pool_source_reference_mismatch")
    quota_reason = _quota_reason(entry, provider, model, current)
    if quota_reason:
        blockers.append(quota_reason)
    cost_reason = _cost_reason(entry, provider, model, current)
    if cost_reason:
        blockers.append(cost_reason)
    receipt = _load_gate_receipt() if gate_receipt is _RECEIPT_UNSET else gate_receipt
    gate_reason = _gate_reason(receipt, current)
    if gate_reason:
        blockers.append(gate_reason)
    return blockers


def validate_runtime_entry(
    entry: Mapping[str, Any], provider: str, model: str, now: dt.datetime | None = None,
    *, gate_receipt: Any = _RECEIPT_UNSET, root: Path = ROOT,
) -> None:
    blockers = get_runtime_blockers(entry, provider, model, now, gate_receipt=gate_receipt, root=root)
    if blockers:
        raise RuntimeGateDenied("runtime_gate_blocked")


def _policy_entries(policy_path: str | None = None) -> list[dict[str, Any]]:
    path_value = policy_path or os.environ.get("LLM_API_HUB_PROVIDER_POLICY")
    if not path_value:
        return []
    try:
        value = json.loads(Path(path_value).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(value, dict) or not isinstance(value.get("entries"), list):
        return []
    return [entry for entry in value["entries"] if isinstance(entry, dict)]


def build_report(
    root: Path = ROOT, *, route_keys: set[str] | None = None,
    policy_entries: list[dict[str, Any]] | None = None, gate_receipt: Any = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Build a complete offline readiness matrix for all service/model rows."""
    current = _now(now)
    population, source_hashes = load_population(root)
    source_hashes = dict(source_hashes)
    registry_path = root / "ops/quota/registry.json"
    registry_raw = registry_path.read_bytes()
    registry = json.loads(registry_raw.decode("utf-8"))
    services = registry.get("services", []) if isinstance(registry, dict) else []
    if not isinstance(services, list) or any(not isinstance(row, dict) for row in services):
        raise ValueError("invalid_quota_registry_services")
    source_hashes["ops/quota/registry.json"] = {
        "sha256": hashlib.sha256(registry_raw).hexdigest(), "bytes": len(registry_raw)
    }

    if route_keys is None:
        from llm_api_hub.server import research_providers
        route_keys = set(research_providers.ENDPOINTS)
    route_by_folded: dict[str, str] = {}
    for route in route_keys:
        if isinstance(route, str):
            folded = route.casefold()
            if folded in route_by_folded and route_by_folded[folded] != route:
                raise ValueError("ambiguous_runtime_route_names")
            route_by_folded[folded] = route

    if policy_entries is None:
        policy_entries = _policy_entries()
    exact_policy: dict[tuple[str, str, str], dict[str, Any]] = {}
    policy_identity_counts: Counter[tuple[str, str]] = Counter()
    for item in policy_entries:
        provider, model, candidate_id = item.get("provider"), item.get("model"), item.get("pool_candidate_id")
        if isinstance(provider, str) and isinstance(model, str):
            policy_identity_counts[(provider, model)] += 1
        if isinstance(provider, str) and isinstance(model, str) and isinstance(candidate_id, str):
            exact_policy[(provider, model, candidate_id)] = item

    receipt = gate_receipt if gate_receipt is not None else _load_gate_receipt()
    model_rows: list[dict[str, Any]] = []
    counts = {"runtime_route_registered": 0, "exact_policy_present": 0, "runtime_gate_clear": 0}
    for candidate in population.get("model_candidates", []):
        provider_name = candidate.get("source_provider_id", "")
        route = route_by_folded.get(provider_name.casefold()) if isinstance(provider_name, str) else None
        model = candidate.get("model_id")
        candidate_id = candidate.get("candidate_id")
        row: dict[str, Any] = {
            "candidate_id": candidate_id,
            "provider_id": candidate.get("provider_id"),
            "source_provider_id": provider_name,
            "model_id": model,
            "sources": candidate.get("sources", []),
            "evidence_classes": candidate.get("evidence_classes", []),
            "reference_only": "REFERENCE_ONLY" in candidate.get("evidence_classes", []),
            "runtime_provider": route,
            "runtime_route_registered": route is not None,
            "exact_policy_present": False,
            "runtime_gate_clear": False,
            "credential_state": "not_read",
            "inference_attempted": False,
            "blockers": [],
        }
        if route is None:
            row["blockers"].append("runtime_route_missing")
        elif not isinstance(model, str) or not isinstance(candidate_id, str):
            row["blockers"].append("candidate_identity_invalid")
        else:
            counts["runtime_route_registered"] += 1
            entry = exact_policy.get((route, model, candidate_id))
            if entry is None:
                row["blockers"].append("exact_policy_missing")
            else:
                row["exact_policy_present"] = True
                counts["exact_policy_present"] += 1
                if policy_identity_counts[(route, model)] > 1:
                    row["blockers"].append("duplicate_policy_identity")
                else:
                    blockers = get_runtime_blockers(
                        entry, route, model, current, gate_receipt=receipt, root=root
                    )
                    row["blockers"].extend(blockers)
                if not row["blockers"]:
                    try:
                        from llm_api_hub.server import research_providers
                        research_providers._validate_entry(entry, route, model, current, gate_receipt=receipt, root=root)
                    except Exception:
                        row["blockers"].append("provider_policy_invalid")
                    else:
                        row["runtime_gate_clear"] = True
                        counts["runtime_gate_clear"] += 1
        model_rows.append(row)

    from scripts.provider_quota_coverage import build_coverage
    coverage = build_coverage(root)
    service_coverage = {row.get("service_id"): row for row in coverage.get("service_resources", [])
                        if isinstance(row, dict)}
    service_rows = []
    for service in services:
        provider = service.get("provider")
        lane = service.get("lane")
        route = route_by_folded.get(provider.casefold()) if isinstance(provider, str) else None
        service_meta = service_coverage.get(service.get("id"), {})
        service_rows.append({
            "service_id": service.get("id"),
            "provider": provider,
            "lane": lane,
            "metric": service.get("metric"),
            "runtime_provider": route,
            "inference_route_required": lane == "model",
            "runtime_route_registered": route is not None if lane == "model" else None,
            "quota_observation_method": service_meta.get("observation_method", "manual_or_unknown"),
            "quota_manager_owner": service_meta.get("quota_manager_owner", "Manager"),
            "freshness_owner": service_meta.get("freshness_owner", "ChronoMancer"),
        })

    population_counts = population.get("pool_counts", {})
    return {
        "schema": "provider-pool-runtime-gate/v1",
        "generated_at": current.isoformat().replace("+00:00", "Z"),
        "source_hashes": source_hashes,
        "summary": {
            "quota_service_records": len(services),
            "unique_service_ids": len({row.get("id") for row in services}),
            "distinct_service_provider_keys": len({str(row.get("provider", "")).casefold() for row in services}),
            "model_lane_service_records": sum(row.get("lane") == "model" for row in services),
            "source_scoped_provider_candidates": population_counts.get("source_scoped_provider_candidates", 0),
            "model_candidates": len(model_rows),
            "reference_only_model_candidates": sum(row["reference_only"] for row in model_rows),
            "g4f_universe_candidates": population_counts.get("g4f_universe_candidates", 0),
            "route_registered_model_candidates": counts["runtime_route_registered"],
            "exact_policy_model_candidates": counts["exact_policy_present"],
            "runtime_gate_clear_model_candidates": counts["runtime_gate_clear"],
            "network_requests": 0,
            "credential_values_read": 0,
            "inference_calls": 0,
        },
        "service_records": service_rows,
        "model_candidates": model_rows,
        "policy": {
            "candidate_presence_never_grants_admission": True,
            "reference_only_candidates_retained": True,
            "provider_matching": "source-scoped exact casefold only; no fuzzy aliases",
            "runtime_gate_clear_is_not_a_provider_call": True,
            "quota_evidence_ttl_seconds": 300,
            "zero_cost_evidence_ttl_seconds": COST_EVIDENCE_TTL_SECONDS,
            "required_release_gates": REQUIRED_GATES,
            "release_receipt_provenance": "untrusted; no pinned trust anchor or exact-head verifier is configured",
            "quota_evidence_authenticity": "not authenticated or atomically reserved by the H0 evaluator",
            "provider_calls_enabled": False,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="write the complete JSON matrix to this path")
    parser.add_argument("--summary-only", action="store_true", help="print summary JSON instead of the full matrix")
    args = parser.parse_args(argv)
    report = build_report()
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    output = {key: report[key] for key in ("schema", "generated_at", "source_hashes", "summary", "policy")}
    text = json.dumps(output if args.summary_only or args.output else report, indent=2, sort_keys=True) + "\n"
    print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
