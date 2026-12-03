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
from typing import Any, Mapping, NamedTuple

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


REGISTRY_RELATIVE = provider_catalog_population.DEFAULTS["quota_registry"]


class SourceSnapshot(NamedTuple):
    """One immutable load of every gate source file, held as raw bytes.

    Population rows, quota-registry service rows, and report source hashes all
    derive from a single snapshot, so a report can never mix population rows
    from one read with a registry digest from another. The snapshot is keyed
    by content: any source mutation yields a different snapshot_id, so caches
    keyed on the snapshot can never serve a population compiled from stale
    bytes.
    """

    entries: tuple[tuple[str, str, bytes], ...]  # (source name, relative path, raw bytes)

    @property
    def snapshot_id(self) -> str:
        digest = hashlib.sha256()
        for _name, relative, raw in self.entries:
            digest.update(relative.encode("utf-8"))
            digest.update(b"\0")
            digest.update(hashlib.sha256(raw).hexdigest().encode("ascii"))
            digest.update(b"\n")
        return digest.hexdigest()

    def doc(self, name: str) -> dict:
        for entry_name, _relative, raw in self.entries:
            if entry_name == name:
                doc = json.loads(raw.decode("utf-8"))
                if not isinstance(doc, dict):
                    raise ValueError("invalid_population_source")
                return doc
        raise KeyError(name)

    def raw(self, relative: str) -> bytes:
        for _name, entry_relative, raw in self.entries:
            if entry_relative == relative:
                return raw
        raise KeyError(relative)

    def parsed(self, relative: str) -> Any:
        return json.loads(self.raw(relative).decode("utf-8"))

    def source_hashes(self) -> dict[str, dict[str, Any]]:
        return {
            relative: {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
            for _name, relative, raw in self.entries
        }


def load_snapshot(root: Path = ROOT) -> SourceSnapshot:
    """Read every gate source file exactly once into an immutable snapshot."""
    entries: list[tuple[str, str, bytes]] = []
    for name, relative in provider_catalog_population.DEFAULTS.items():
        raw = (root / relative).read_bytes()
        doc = json.loads(raw.decode("utf-8"))
        if not isinstance(doc, dict):
            raise ValueError("invalid_population_source")
        entries.append((name, relative, raw))
    return SourceSnapshot(entries=tuple(entries))


@lru_cache(maxsize=4)
def _population_bundle(snapshot: SourceSnapshot) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    population = provider_catalog_population.compile_population(
        snapshot.doc("desk_feed"), snapshot.doc("quota_registry"),
        snapshot.doc("g4f_catalog"), snapshot.doc("g4f_universe"),
    )
    return population, snapshot.source_hashes()


def load_population(root: Path = ROOT) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    """Compile the canonical pool from one snapshot; the cache is content-keyed."""
    return _population_bundle(load_snapshot(root))


@lru_cache(maxsize=4)
def _candidate_index(snapshot: SourceSnapshot) -> dict[str, dict[str, Any]]:
    population, _ = _population_bundle(snapshot)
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
    row = _candidate_index(load_snapshot(root)).get(candidate_id)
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


def _historical_provider_evidence(root: Path) -> dict[str, Any]:
    """Expose desk-feed outcomes as historical evidence, never as current quota."""
    source = provider_catalog_population.DEFAULTS["desk_feed"]
    raw = (root / source).read_bytes()
    document = json.loads(raw.decode("utf-8"))
    catalog = document.get("dispatch", {}).get("provider_catalog", {})
    availability = catalog.get("inference_availability", {})
    rows = availability.get("records", []) if isinstance(availability, dict) else []
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("invalid_historical_provider_evidence")
    records = [{
        "service_id": row.get("id"),
        "provider": row.get("provider"),
        "historical_classification": row.get("class"),
        "historical_invoke_verdict": row.get("invoke_verdict"),
        "current_quota_asserted": False,
        "current_model_admission_inferred": False,
    } for row in rows]
    return {
        "source": source,
        "source_sha256": hashlib.sha256(raw).hexdigest(),
        "scope": "historical provider/service outcomes; not current account quota or per-model admission",
        "current_quota_asserted": False,
        "current_model_admission_inferred": False,
        "records": records,
        "gate_note": catalog.get("gate_note"),
        "invoke_batch_note": catalog.get("invoke_batch_note"),
    }


def build_report(
    root: Path = ROOT, *, route_keys: set[str] | None = None,
    policy_entries: list[dict[str, Any]] | None = None, gate_receipt: Any = None,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Build a complete offline readiness matrix for all service/model rows."""
    current = _now(now)
    snapshot = load_snapshot(root)
    population, source_hashes = _population_bundle(snapshot)
    registry = snapshot.parsed(REGISTRY_RELATIVE)
    services = registry.get("services", []) if isinstance(registry, dict) else []
    if not isinstance(services, list) or any(not isinstance(row, dict) for row in services):
        raise ValueError("invalid_quota_registry_services")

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
            "reference_only_designations": candidate.get("reference_only_designations", []),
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

    provider_coverage: dict[str, dict[str, Any]] = {}
    for folded_route, route in route_by_folded.items():
        provider_coverage[folded_route] = {
            "source_provider_id": route,
            "runtime_route_registered": True,
            "model_candidates": 0,
            "reference_only_model_candidates": 0,
            "reference_only_designation_counts": {},
            "exact_policy_model_candidates": 0,
            "runtime_gate_clear_model_candidates": 0,
        }
    for model_row in model_rows:
        provider_name = model_row.get("source_provider_id")
        if not isinstance(provider_name, str):
            continue
        folded = provider_name.casefold()
        coverage = provider_coverage.setdefault(folded, {
            "source_provider_id": provider_name,
            "runtime_route_registered": folded in route_by_folded,
            "model_candidates": 0,
            "reference_only_model_candidates": 0,
            "reference_only_designation_counts": {},
            "exact_policy_model_candidates": 0,
            "runtime_gate_clear_model_candidates": 0,
        })
        coverage["model_candidates"] += 1
        coverage["reference_only_model_candidates"] += int(model_row["reference_only"])
        for item in model_row["reference_only_designations"]:
            designation = item.get("designation") if isinstance(item, dict) else None
            if isinstance(designation, str):
                counts_by_designation = coverage["reference_only_designation_counts"]
                counts_by_designation[designation] = counts_by_designation.get(designation, 0) + 1
        coverage["exact_policy_model_candidates"] += int(model_row["exact_policy_present"])
        coverage["runtime_gate_clear_model_candidates"] += int(model_row["runtime_gate_clear"])

    from scripts.provider_quota_coverage import build_coverage
    coverage = build_coverage(root)
    service_coverage = {row.get("service_id"): row for row in coverage.get("service_resources", [])
                        if isinstance(row, dict)}
    historical = _historical_provider_evidence(root)
    historical_by_service = {row.get("service_id"): row for row in historical["records"]
                             if isinstance(row.get("service_id"), str)}
    service_rows = []
    for service in services:
        provider = service.get("provider")
        lane = service.get("lane")
        route = route_by_folded.get(provider.casefold()) if isinstance(provider, str) else None
        service_meta = service_coverage.get(service.get("id"), {})
        exact_coverage = provider_coverage.get(provider.casefold(), {}) if lane == "model" and isinstance(provider, str) else {}
        candidate_count = exact_coverage.get("model_candidates", 0)
        exact_policy_count = exact_coverage.get("exact_policy_model_candidates", 0)
        gate_clear_count = exact_coverage.get("runtime_gate_clear_model_candidates", 0)
        if lane != "model":
            admission_status = "not_applicable"
        elif route is None:
            admission_status = "route_missing"
        elif candidate_count == 0:
            admission_status = "no_exact_pool_candidates"
        elif exact_policy_count == 0:
            admission_status = "no_exact_policy"
        elif gate_clear_count == 0:
            admission_status = "blocked_by_runtime_gates"
        else:
            admission_status = "gate_clear_not_executed"
        historical_row = historical_by_service.get(service.get("id"), {})
        service_rows.append({
            "service_id": service.get("id"),
            "provider": provider,
            "lane": lane,
            "metric": service.get("metric"),
            "runtime_provider": route,
            "inference_route_required": lane == "model",
            "runtime_route_registered": route is not None if lane == "model" else None,
            "current_model_admission_status": admission_status,
            "pool_candidate_count": candidate_count,
            "reference_only_pool_candidate_count": exact_coverage.get("reference_only_model_candidates", 0),
            "exact_policy_candidate_count": exact_policy_count,
            "runtime_gate_clear_candidate_count": gate_clear_count,
            "quota_observation_method": service_meta.get("observation_method", "manual_or_unknown"),
            "quota_manager_owner": service_meta.get("quota_manager_owner", "Manager"),
            "freshness_owner": service_meta.get("freshness_owner", "ChronoMancer"),
            "historical_evidence_scope": "provider/service-level only; not current quota or per-model admission",
            "historical_classification": historical_row.get("historical_classification"),
            "historical_invoke_verdict": historical_row.get("historical_invoke_verdict"),
        })

    population_counts = population.get("pool_counts", {})
    service_route_counts = {
        "model_lane_services": sum(row.get("lane") == "model" for row in service_rows),
        "model_lane_services_with_route": sum(row.get("inference_route_required") and row.get("runtime_route_registered") is True for row in service_rows),
        "model_lane_services_missing_route": sum(row.get("inference_route_required") and row.get("runtime_route_registered") is False for row in service_rows),
        "service_records_with_pool_candidates": sum(row.get("pool_candidate_count", 0) > 0 for row in service_rows),
        "service_records_with_exact_policy": sum(row.get("exact_policy_candidate_count", 0) > 0 for row in service_rows),
    }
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
            "reference_only_designated_model_candidates": sum(bool(row["reference_only_designations"]) for row in model_rows),
            "g4f_universe_candidates": population_counts.get("g4f_universe_candidates", 0),
            "route_registered_model_candidates": counts["runtime_route_registered"],
            "exact_policy_model_candidates": counts["exact_policy_present"],
            "runtime_gate_clear_model_candidates": counts["runtime_gate_clear"],
            **service_route_counts,
            "historical_provider_evidence_records": len(historical["records"]),
            "network_requests": 0,
            "credential_values_read": 0,
            "inference_calls": 0,
        },
        "service_records": service_rows,
        "provider_coverage": [provider_coverage[key] for key in sorted(provider_coverage)],
        "model_candidates": model_rows,
        "historical_inference_evidence": historical,
        "policy": {
            "candidate_presence_never_grants_admission": True,
            "reference_only_candidates_retained": True,
            "reference_only_designations_are_provenance_not_admission": True,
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
