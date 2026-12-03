#!/usr/bin/env python3
"""Offline, fail-closed validation for QUE #5587.

This module reads only explicit local JSON/CSV/Markdown inputs. It has no
network, provider, secret-store, subprocess, inference, probe, or dispatch
path. Universe eligibility is deliberately independent from dispatch
qualification: every row in the supplied exact universe remains eligible,
including REFERENCE_ONLY rows, while incomplete evidence remains HOLD.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable

TARGET_ISSUE = 5587
EXPECTED_UNIVERSE_SIZE = 172
DEFAULT_MAX_AGE_SECONDS = 900
FUTURE_SKEW_SECONDS = 30
UNIVERSE_SCHEMA = "que5587.universe/v1"
CENSUS_SCHEMA = "que5587.census/v1"
ACCOUNT_EVIDENCE_SCHEMA = "que5587.account-evidence/v1"
REQUIRED_QUOTA_CATEGORIES = {
    "request_caps": "requests",
    "token_caps": "tokens",
    "member_community_pools": None,
    "dollar_credit_refill_cycle": "USD",
}
SAFE_LABEL = re.compile(r"^[A-Za-z0-9._:/+@-]{1,120}$")


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _json_digest(value: Any) -> str:
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def file_digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _hash_text(value: Any) -> str | None:
    if not isinstance(value, str) or not value:
        return None
    return hashlib.sha256(value.encode("utf-8", errors="replace")).hexdigest()


def _safe_label(value: Any) -> str:
    if not isinstance(value, str) or not value:
        return "unknown"
    if SAFE_LABEL.fullmatch(value):
        return value
    return "sha256:" + hashlib.sha256(value.encode("utf-8", errors="replace")).hexdigest()[:16]


def _parse_timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        result = datetime.fromisoformat(text)
    except ValueError:
        return None
    if result.tzinfo is None or result.utcoffset() is None:
        return None
    return result.astimezone(timezone.utc)


def _freshness(record: dict[str, Any], now: datetime, max_age_seconds: int) -> tuple[bool, str | None]:
    observed = _parse_timestamp(record.get("observed_at"))
    if observed is None:
        return False, "observation_time_unknown"
    age = (now - observed).total_seconds()
    if age < -FUTURE_SKEW_SECONDS:
        return False, "observation_time_future"
    if age > max_age_seconds:
        return False, "evidence_stale"
    valid_until_value = record.get("valid_until")
    if valid_until_value is not None:
        valid_until = _parse_timestamp(valid_until_value)
        if valid_until is None:
            return False, "valid_until_unknown"
        if valid_until <= now:
            return False, "evidence_expired"
    return True, None


def _document_freshness(document: dict[str, Any], now: datetime, max_age_seconds: int) -> tuple[bool, str | None]:
    generated = _parse_timestamp(document.get("generated_at"))
    if generated is None:
        return False, "snapshot_time_unknown"
    age = (now - generated).total_seconds()
    if age < -FUTURE_SKEW_SECONDS:
        return False, "snapshot_time_future"
    if age > max_age_seconds:
        return False, "snapshot_stale"
    return True, None


def _document_freshness_state(document: dict[str, Any], now: datetime,
                              max_age_seconds: int) -> tuple[str, str | None]:
    fresh, reason = _document_freshness(document, now, max_age_seconds)
    if fresh:
        return "fresh", None
    if reason == "snapshot_time_unknown":
        return "unknown", reason
    if reason == "snapshot_time_future":
        return "future", reason
    return "stale", reason


def _has_binding(record: Any, target: dict[str, Any]) -> bool:
    if not isinstance(record, dict):
        return False
    for key in ("provider", "model", "account_id"):
        expected = target.get(key)
        observed = record.get(key)
        if not isinstance(expected, str) or not expected:
            return False
        if not isinstance(observed, str) or observed != expected:
            return False
    return True


def _has_source(record: Any) -> bool:
    return isinstance(record, dict) and isinstance(record.get("source_ref"), str) and bool(record["source_ref"].strip())


def _numeric(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    result = float(value)
    if not math.isfinite(result) or result < 0:
        return None
    return result


def _evidence_base(record: Any, target: dict[str, Any], now: datetime, max_age_seconds: int) -> tuple[bool, str | None]:
    if not isinstance(record, dict):
        return False, "evidence_missing"
    if not _has_binding(record, target):
        return False, "binding_mismatch_or_unbound"
    if not _has_source(record):
        return False, "source_unbound"
    return _freshness(record, now, max_age_seconds)


def _check_not_applicable(record: dict[str, Any], target: dict[str, Any], now: datetime,
                          max_age_seconds: int) -> tuple[str, str | None]:
    ok, reason = _evidence_base(record, target, now, max_age_seconds)
    if not ok:
        return "quota_unknown", reason
    return "not_applicable", None


def _check_usd_nested(record: Any, target: dict[str, Any], now: datetime,
                      max_age_seconds: int, kind: str) -> tuple[bool, str | None, bool]:
    """Check an explicit refill or cycle fact; third return means exhausted."""
    if not isinstance(record, dict):
        return False, "evidence_missing", False
    state = record.get("status")
    ok, reason = _evidence_base(record, target, now, max_age_seconds)
    if not ok:
        return False, reason, False
    if state == "not_applicable":
        return True, None, False
    if state != "known":
        return False, "status_unknown", False
    if kind == "refill":
        amount = _numeric(record.get("amount_usd"))
        cadence = record.get("cadence")
        if amount is None or not isinstance(cadence, str) or not cadence.strip():
            return False, "refill_policy_incomplete", False
        return True, None, False
    amount = _numeric(record.get("allotment_usd"))
    start = _parse_timestamp(record.get("starts_at"))
    end = _parse_timestamp(record.get("ends_at"))
    if amount is None or start is None or end is None or end <= start:
        return False, "cycle_allotment_incomplete", False
    if start > now or end <= now:
        return False, "cycle_not_current", False
    return True, None, amount <= 0


def _check_quota_category(name: str, record: Any, target: dict[str, Any], now: datetime,
                          max_age_seconds: int) -> tuple[str, str | None]:
    if not isinstance(record, dict):
        return "quota_unknown", "evidence_missing"
    state = record.get("status")
    if state == "not_applicable":
        return _check_not_applicable(record, target, now, max_age_seconds)
    if state != "known":
        return "quota_unknown", "status_unknown"

    ok, reason = _evidence_base(record, target, now, max_age_seconds)
    if not ok:
        return "quota_unknown", reason

    expected_unit = REQUIRED_QUOTA_CATEGORIES[name]
    remaining = _numeric(record.get("remaining"))
    if remaining is None:
        return "quota_unknown", "remaining_unknown"
    unit = record.get("unit")
    if expected_unit is not None and unit != expected_unit:
        return "quota_unknown", "unit_mismatch"

    if name == "member_community_pools":
        if not isinstance(record.get("pool_id"), str) or not record["pool_id"].strip():
            return "quota_unknown", "pool_unbound"
        if record.get("scope") not in ("member", "community"):
            return "quota_unknown", "pool_scope_unknown"
        if not isinstance(unit, str) or unit not in ("requests", "tokens", "credits", "USD"):
            return "quota_unknown", "pool_unit_unknown"

    if name == "dollar_credit_refill_cycle":
        if unit != "USD":
            return "quota_unknown", "unit_mismatch"
        refill_ok, refill_reason, refill_exhausted = _check_usd_nested(
            record.get("refill"), target, now, max_age_seconds, "refill"
        )
        if not refill_ok:
            return "quota_unknown", "refill_" + str(refill_reason)
        cycle_ok, cycle_reason, cycle_exhausted = _check_usd_nested(
            record.get("cycle_allotment"), target, now, max_age_seconds, "cycle"
        )
        if not cycle_ok:
            return "quota_unknown", "cycle_" + str(cycle_reason)
        if remaining <= 0 or refill_exhausted or cycle_exhausted:
            return "quota_exhausted", "usd_capacity_exhausted"
        return "qualified", None

    if remaining <= 0:
        return "quota_exhausted", "capacity_exhausted"
    return "qualified", None


def _check_entitlement(record: Any, target: dict[str, Any], now: datetime,
                       max_age_seconds: int) -> tuple[str, str | None]:
    if not isinstance(record, dict):
        return "entitlement_unknown", "evidence_missing"
    ok, reason = _evidence_base(record, target, now, max_age_seconds)
    if not ok:
        return "entitlement_unknown", reason
    if record.get("status") != "verified":
        return "entitlement_unknown", "status_unknown"
    price = record.get("price_usd")
    if isinstance(price, bool) or not isinstance(price, (int, float)) or not math.isfinite(float(price)):
        return "entitlement_unknown", "price_unknown"
    if record.get("currency") != "USD":
        return "entitlement_unknown", "currency_unknown"
    if float(price) != 0.0:
        return "not_zero_cost", "cost_exceeds_zero_ceiling"
    return "verified_zero_cost", None


def _target_id_key(row: Any) -> str | None:
    if not isinstance(row, dict):
        return None
    value = row.get("id")
    return value if isinstance(value, str) and value else None


def _index_rows(rows: Any, *, id_field: str = "id") -> tuple[dict[str, list[dict[str, Any]]], int]:
    index: dict[str, list[dict[str, Any]]] = {}
    invalid = 0
    if not isinstance(rows, list):
        return index, 1
    for row in rows:
        key = row.get(id_field) if isinstance(row, dict) else None
        if not isinstance(key, str) or not key:
            invalid += 1
            continue
        index.setdefault(key, []).append(row)
    return index, invalid


def _source_hashes(sources: dict[str, Any] | None) -> dict[str, str]:
    result: dict[str, str] = {}
    for key, value in (sources or {}).items():
        if isinstance(value, str) and value:
            result[_safe_label(key)] = value if re.fullmatch(r"[0-9a-f]{64}", value) else (_hash_text(value) or "")
    return result


def validate(universe: dict[str, Any], census: dict[str, Any] | None,
             evidence: dict[str, Any] | None, *, now: datetime | None = None,
             max_age_seconds: int = DEFAULT_MAX_AGE_SECONDS,
             source_hashes: dict[str, Any] | None = None) -> dict[str, Any]:
    """Pure local validation; returns sanitized, deterministic results."""
    now = (now or utc_now()).astimezone(timezone.utc)
    max_age_seconds = max(1, int(max_age_seconds))
    global_reasons: list[str] = []
    if universe.get("schema") != UNIVERSE_SCHEMA:
        global_reasons.append("universe_schema_unsupported")
    if universe.get("target_issue") != TARGET_ISSUE:
        global_reasons.append("target_issue_mismatch")
    if universe.get("expected_entries") != EXPECTED_UNIVERSE_SIZE:
        global_reasons.append("declared_universe_size_mismatch")
    entries = universe.get("entries")
    if not isinstance(entries, list):
        entries = []
        global_reasons.append("universe_entries_missing")
    if len(entries) != EXPECTED_UNIVERSE_SIZE:
        global_reasons.append("universe_count_mismatch")
    if not isinstance(universe.get("source_revision"), str) or not universe["source_revision"].strip():
        global_reasons.append("universe_revision_unbound")

    target_ids = [_target_id_key(row) for row in entries]
    target_id_counts = Counter(value for value in target_ids if value is not None)
    duplicate_ids = {value for value, count in target_id_counts.items() if count > 1}
    unique_bindings: set[tuple[str, str, str]] = set()
    duplicate_bindings: set[str] = set()
    incomplete_bindings = 0
    for row in entries:
        if not isinstance(row, dict):
            incomplete_bindings += 1
            continue
        binding = tuple(row.get(k) if isinstance(row.get(k), str) else "" for k in ("provider", "model", "account_id"))
        if not all(binding):
            incomplete_bindings += 1
        if all(binding) and binding in unique_bindings:
            duplicate_bindings.add(_json_digest(binding))
        unique_bindings.add(binding)
    if duplicate_ids:
        global_reasons.append("universe_duplicate_target_id")
    if duplicate_bindings:
        global_reasons.append("universe_duplicate_binding")
    if incomplete_bindings:
        global_reasons.append("universe_binding_incomplete")

    census_doc = census if isinstance(census, dict) else {}
    evidence_doc = evidence if isinstance(evidence, dict) else {}
    if not census_doc:
        global_reasons.append("census_missing")
    elif census_doc.get("schema") != CENSUS_SCHEMA:
        global_reasons.append("census_schema_unsupported")
    if census_doc:
        fresh, freshness_reason = _document_freshness(census_doc, now, max_age_seconds)
        if not fresh:
            global_reasons.append("census_" + str(freshness_reason))
    if census_doc and census_doc.get("target_issue") != TARGET_ISSUE:
        global_reasons.append("census_target_mismatch")
    if census_doc and census_doc.get("source_revision") != universe.get("source_revision"):
        global_reasons.append("census_universe_revision_mismatch")
    if not evidence_doc:
        global_reasons.append("account_evidence_missing")
    elif evidence_doc.get("schema") != ACCOUNT_EVIDENCE_SCHEMA:
        global_reasons.append("account_evidence_schema_unsupported")
    if evidence_doc:
        fresh, freshness_reason = _document_freshness(evidence_doc, now, max_age_seconds)
        if not fresh:
            global_reasons.append("account_evidence_" + str(freshness_reason))
    if evidence_doc and evidence_doc.get("target_issue") != TARGET_ISSUE:
        global_reasons.append("account_evidence_target_mismatch")
    if evidence_doc and evidence_doc.get("source_revision") != universe.get("source_revision"):
        global_reasons.append("account_evidence_universe_revision_mismatch")

    census_rows = census_doc.get("entries", [])
    evidence_rows = evidence_doc.get("entries", [])
    census_by_id, census_invalid = _index_rows(census_rows)
    evidence_by_id, evidence_invalid = _index_rows(evidence_rows)
    if census_invalid:
        global_reasons.append("census_rows_invalid")
    if any(len(rows) > 1 for rows in census_by_id.values()):
        global_reasons.append("census_duplicate_target_id")
    if evidence_invalid:
        global_reasons.append("evidence_rows_invalid")
    if any(len(rows) > 1 for rows in evidence_by_id.values()):
        global_reasons.append("evidence_duplicate_target_id")
    if isinstance(census_rows, list) and len(census_rows) != len(entries):
        global_reasons.append("census_count_mismatch")

    output_rows: list[dict[str, Any]] = []
    for row in entries:
        target = row if isinstance(row, dict) else {}
        raw_id = _target_id_key(row)
        reasons: list[str] = []
        if global_reasons:
            reasons.extend(global_reasons)
        if raw_id is None:
            reasons.append("target_id_unknown")
        elif raw_id in duplicate_ids:
            reasons.append("duplicate_target_id")
        binding = tuple(target.get(k) if isinstance(target.get(k), str) else "" for k in ("provider", "model", "account_id"))
        if not all(binding):
            reasons.append("target_binding_incomplete")
        if all(binding) and binding in unique_bindings and _json_digest(binding) in duplicate_bindings:
            reasons.append("duplicate_target_binding")

        census_status = "census_unknown"
        crows = census_by_id.get(raw_id, []) if raw_id else []
        if len(crows) != 1:
            reasons.append("census_missing_or_duplicate")
        else:
            c = crows[0]
            bound, bind_reason = _evidence_base(c, target, now, max_age_seconds)
            if not bound:
                reasons.append("census_" + str(bind_reason))
            elif c.get("endpoint_verification") != "verified":
                reasons.append("endpoint_not_runtime_verified")
            elif c.get("status") != "observed":
                reasons.append("census_status_unknown")
            else:
                census_status = "verified"

        erows = evidence_by_id.get(raw_id, []) if raw_id else []
        ent_status = "entitlement_unknown"
        quota_statuses = {name: "quota_unknown" for name in REQUIRED_QUOTA_CATEGORIES}
        quota_reasons: dict[str, str] = {name: "evidence_missing" for name in REQUIRED_QUOTA_CATEGORIES}
        if len(erows) != 1:
            reasons.append("account_evidence_missing_or_duplicate")
        else:
            e = erows[0]
            ent_status, ent_reason = _check_entitlement(e.get("entitlement"), target, now, max_age_seconds)
            if ent_reason:
                reasons.append("entitlement_" + ent_reason)
            categories = e.get("quota_categories") if isinstance(e.get("quota_categories"), dict) else {}
            for name in REQUIRED_QUOTA_CATEGORIES:
                quota_statuses[name], quota_reasons[name] = _check_quota_category(
                    name, categories.get(name), target, now, max_age_seconds
                )
                if quota_statuses[name] in ("quota_unknown", "quota_exhausted"):
                    reasons.append(name + "_" + str(quota_reasons[name]))

        evidence_class = row.get("evidence_class", "unknown") if isinstance(row, dict) else "unknown"
        # REFERENCE_ONLY remains in the eligible universe. It is not a bypass
        # around the separate current runtime-census requirement above.
        dispatch_qualified = (
            not reasons
            and census_status == "verified"
            and ent_status == "verified_zero_cost"
            and all(status in ("qualified", "not_applicable") for status in quota_statuses.values())
        )
        account_id = target.get("account_id")
        provider = target.get("provider")
        model = target.get("model")
        output_rows.append({
            "schema": "que5587.endpoint-receipt/v1",
            "target_issue": TARGET_ISSUE,
            "endpoint_key": _json_digest([provider, model, account_id])[:24],
            "target_id_hash": _hash_text(raw_id),
            "provider": _safe_label(provider),
            "model": _safe_label(model),
            "account_ref_sha256": _hash_text(account_id),
            "universe_eligible": True,
            "evidence_class": _safe_label(evidence_class),
            "census_status": census_status,
            "entitlement_status": ent_status,
            "quota_categories": quota_statuses,
            "quota_reason_codes": quota_reasons,
            "dispatch_qualification": "QUALIFIED" if dispatch_qualified else "HOLD",
            "reason_codes": sorted(set(reasons)) or ["evidence_qualified_offline_only"],
            "input_sha256": _source_hashes(source_hashes),
            "offline_only": True,
            "live_execution_observed": False,
        })

    expected_ids = {value for value in target_ids if value is not None}
    unmatched_census = sorted(set(census_by_id) - expected_ids)
    unmatched_evidence = sorted(set(evidence_by_id) - expected_ids)
    for item in output_rows:
        if unmatched_census:
            item["reason_codes"] = sorted(set(item["reason_codes"] + ["unmatched_census_rows_present"]))
            item["dispatch_qualification"] = "HOLD"
        if unmatched_evidence:
            item["reason_codes"] = sorted(set(item["reason_codes"] + ["unmatched_evidence_rows_present"]))
            item["dispatch_qualification"] = "HOLD"

    qualified_count = sum(row["dispatch_qualification"] == "QUALIFIED" for row in output_rows)
    hold_count = len(output_rows) - qualified_count
    reason_counts = Counter(code for row in output_rows for code in row["reason_codes"] if code != "evidence_qualified_offline_only")
    return {
        "schema": "que5587.offline-validation/v1",
        "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now),
        "offline_only": True,
        "dispatch_admissible": False,
        "live_inference_attempted": False,
        "provider_calls_attempted": False,
        "probes_attempted": False,
        "quota_mutations_attempted": False,
        "universe": {
            "expected_entries": EXPECTED_UNIVERSE_SIZE,
            "observed_entries": len(output_rows),
            "eligible_entries": len(output_rows),
            "unique_target_ids": len(target_id_counts),
            "duplicate_target_ids": len(duplicate_ids),
            "duplicate_bindings": len(duplicate_bindings),
            "incomplete_bindings": incomplete_bindings,
            "source_revision_present": bool(universe.get("source_revision")),
        },
        "counts": {"dispatch_qualified": qualified_count, "hold": hold_count},
        "global_reason_codes": sorted(set(global_reasons)),
        "failure_ledger": {"reason_counts": dict(sorted(reason_counts.items())),
                           "unmatched_census_rows": len(unmatched_census),
                           "unmatched_evidence_rows": len(unmatched_evidence)},
        "participation": {
            "status": "NOT_ESTABLISHED",
            "numerator": None,
            "denominator": EXPECTED_UNIVERSE_SIZE,
            "target_percent": 100,
            "observed_percent": None,
            "reason": "offline validation is not an execution or activation record",
        },
        "endpoint_receipts": output_rows,
    }


def _candidate(path: Path, repo: Path, *, kind: str, details: dict[str, Any]) -> dict[str, Any]:
    return {"path": path.relative_to(repo).as_posix(), "kind": kind,
            "sha256": file_digest(path), **details}


def discover_local_sources(repo_root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Summarize fixed local candidate inputs without treating them as the target."""
    repo = repo_root.resolve()
    now = (now or utc_now()).astimezone(timezone.utc)
    candidates: list[dict[str, Any]] = []

    path = repo / "data/g4f-working/universe.json"
    if path.is_file():
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            pairs = doc.get("pairs", []) if isinstance(doc, dict) else []
            account_bound = sum(1 for row in pairs if isinstance(row, dict) and all(row.get(k) for k in ("provider", "model", "account_id")))
            candidates.append(_candidate(path, repo, kind="provider-model-pair-catalogue", details={
                "schema": doc.get("schema") if isinstance(doc, dict) else None,
                "entries": len(pairs) if isinstance(pairs, list) else None,
                "account_bound_entries": account_bound,
                "eligible_as_exact_target": False,
                "reason_code": "catalogue_is_not_172_provider_model_account_census",
            }))
        except Exception:
            candidates.append(_candidate(path, repo, kind="provider-model-pair-catalogue", details={"eligible_as_exact_target": False, "reason_code": "input_parse_error"}))

    path = repo / "data/g4f-working/providers.json"
    if path.is_file():
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            rows = doc.get("providers", []) if isinstance(doc, dict) else []
            classes = Counter(row.get("evidence_class", "unknown") for row in rows if isinstance(row, dict))
            candidates.append(_candidate(path, repo, kind="g4f-reference-catalogue", details={
                "schema": doc.get("schema_version") if isinstance(doc, dict) else None,
                "provider_entries": len(rows) if isinstance(rows, list) else None,
                "evidence_classes": dict(sorted(classes.items())),
                "eligible_as_exact_target": False,
                "reason_code": "catalogue_reference_is_eligible_but_not_account_quota_evidence",
            }))
        except Exception:
            candidates.append(_candidate(path, repo, kind="g4f-reference-catalogue", details={"eligible_as_exact_target": False, "reason_code": "input_parse_error"}))

    path = repo / "ops/quota/registry.json"
    if path.is_file():
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            rows = doc.get("services", []) if isinstance(doc, dict) else []
            bound = sum(1 for row in rows if isinstance(row, dict) and all(row.get(k) for k in ("provider", "model", "account_id")))
            candidates.append(_candidate(path, repo, kind="quota-service-registry", details={
                "schema": doc.get("schema"), "service_entries": len(rows) if isinstance(rows, list) else None,
                "provider_model_account_bound_entries": bound, "eligible_as_exact_target": False,
                "reason_code": "registry_count_or_binding_does_not_define_exact_172_target",
            }))
        except Exception:
            candidates.append(_candidate(path, repo, kind="quota-service-registry", details={"eligible_as_exact_target": False, "reason_code": "input_parse_error"}))

    path = repo / "ops/quota/endpoints-db.csv"
    if path.is_file():
        try:
            with path.open(newline="", encoding="utf-8") as stream:
                reader = csv.DictReader(stream)
                rows = list(reader)
                fields = reader.fieldnames or []
            candidates.append(_candidate(path, repo, kind="endpoint-catalogue", details={
                "rows": len(rows), "has_account_id_field": "account_id" in fields,
                "eligible_as_exact_target": False,
                "reason_code": "endpoint_catalogue_is_not_current_account_bound_census",
            }))
        except Exception:
            candidates.append(_candidate(path, repo, kind="endpoint-catalogue", details={"eligible_as_exact_target": False, "reason_code": "input_parse_error"}))

    for rel, kind, list_key in (
        ("ops/dispatch/build-arms.json", "dispatch-arm-registry", "arms"),
        ("ops/que/feeds/arm-census.json", "historical-arm-census", "arms"),
    ):
        path = repo / rel
        if not path.is_file():
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            rows = doc.get(list_key, []) if isinstance(doc, dict) else []
            details: dict[str, Any] = {"schema": doc.get("schema"), "entries": len(rows) if isinstance(rows, list) else None,
                                       "generated_at": doc.get("generated_at"), "eligible_as_exact_target": False,
                                       "reason_code": "arm_scope_does_not_define_172_endpoint_universe"}
            if kind == "historical-arm-census":
                details["freshness"], details["freshness_reason"] = _document_freshness_state(
                    doc, now, max_age_seconds_for_discovery()
                )
            candidates.append(_candidate(path, repo, kind=kind, details=details))
        except Exception:
            candidates.append(_candidate(path, repo, kind=kind, details={"eligible_as_exact_target": False, "reason_code": "input_parse_error"}))

    for rel, kind, list_key in (
        ("ops/quota/swarm-feed.json", "provider-level-quota-feed", "providers"),
        ("ops/quota/usage-series.json", "aggregated-quota-usage-series", "sources"),
    ):
        path = repo / rel
        if not path.is_file():
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            rows = doc.get(list_key, []) if isinstance(doc, dict) else []
            details = {"schema": doc.get("schema"), "generated_at": doc.get("generated_at"),
                       "entries": len(rows) if isinstance(rows, list) else None,
                       "provider_model_account_bound": False, "eligible_as_exact_target": False,
                       "reason_code": "aggregate_feed_does_not_bind_provider_model_account"}
            details["freshness"], details["freshness_reason"] = _document_freshness_state(
                doc, now, max_age_seconds_for_discovery()
            )
            if kind == "provider-level-quota-feed" and isinstance(doc.get("summary"), dict):
                details["summary_counts"] = {key: value for key, value in doc["summary"].items()
                                              if key in ("registry_model_records", "distinct_providers", "families",
                                                         "live_verified_families", "families_populated", "families_gap",
                                                         "records_populated", "records_total") and isinstance(value, (int, float))}
            candidates.append(_candidate(path, repo, kind=kind, details=details))
        except Exception:
            candidates.append(_candidate(path, repo, kind=kind, details={"eligible_as_exact_target": False, "reason_code": "input_parse_error"}))

    map_path = repo / "docs/ops/GITHUB-QUOTA-CAPACITY-MAP.md"
    if map_path.is_file():
        text = map_path.read_text(encoding="utf-8", errors="replace")
        snapshot = re.search(r"\*\*Snapshot:\*\*\s*(\d{4}-\d{2}-\d{2})", text)
        candidates.append(_candidate(map_path, repo, kind="historical-capacity-map", details={
            "snapshot_date": snapshot.group(1) if snapshot else None,
            "mentions_172_service_count": bool(re.search(r"Quota registry services\s*\|\s*172\b", text)),
            "contains_machine_readable_roster": False,
            "eligible_as_exact_target": False,
            "reason_code": "historical_count_without_exact_roster",
        }))

    return {
        "schema": "que5587.source-discovery/v1",
        "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now),
        "expected_universe_entries": EXPECTED_UNIVERSE_SIZE,
        "exact_target_found": False,
        "exact_target_source": None,
        "reason_code": "authoritative_172_provider_model_account_roster_missing",
        "repository_revision": repository_revision(repo),
        "generator_sha256": file_digest(Path(__file__).resolve()),
        "candidates": candidates,
        "fly014": _fly014_status(repo),
    }


def max_age_seconds_for_discovery() -> int:
    return DEFAULT_MAX_AGE_SECONDS


def _fly014_status(repo: Path) -> dict[str, Any]:
    path = repo / "docs/ops/flywheel-comms/REGISTRY.json"
    result = {"id": "FLY-014", "obligation": "mandatory", "lifecycle": "proposed",
              "round_trip_established": False, "source_present": path.is_file()}
    if not path.is_file():
        result["reason_code"] = "registry_missing"
        return result
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
        channel = next((row for row in doc.get("channels", []) if isinstance(row, dict) and row.get("id") == "FLY-014"), None)
        if channel is None:
            result["reason_code"] = "channel_record_missing"
            return result
        result["obligation"] = channel.get("class", "unknown")
        result["lifecycle"] = channel.get("status", "unknown")
        result["round_trip_established"] = False
        result["reason_code"] = "no_round_trip_receipt_in_local_registry"
        result["source_sha256"] = file_digest(path)
        return result
    except Exception:
        result["reason_code"] = "registry_parse_error"
        return result


def repository_revision(repo_root: Path) -> str | None:
    """Read the current Git revision without invoking Git or a subprocess."""
    dot_git = repo_root.resolve() / ".git"
    if dot_git.is_dir():
        git_dir = dot_git
    elif dot_git.is_file():
        line = dot_git.read_text(encoding="utf-8", errors="replace").strip()
        if not line.startswith("gitdir:"):
            return None
        git_dir = (dot_git.parent / line.split(":", 1)[1].strip()).resolve()
    else:
        return None
    head_path = git_dir / "HEAD"
    if not head_path.is_file():
        return None
    head = head_path.read_text(encoding="utf-8", errors="replace").strip()
    if re.fullmatch(r"[0-9a-fA-F]{40,64}", head):
        return head.lower()
    if not head.startswith("ref: "):
        return None
    ref = head[5:].strip()
    locations = [git_dir]
    common_file = git_dir / "commondir"
    if common_file.is_file():
        common = (git_dir / common_file.read_text(encoding="utf-8", errors="replace").strip()).resolve()
        locations.append(common)
    for base in locations:
        ref_path = base / ref
        if ref_path.is_file():
            value = ref_path.read_text(encoding="utf-8", errors="replace").strip()
            if re.fullmatch(r"[0-9a-fA-F]{40,64}", value):
                return value.lower()
    for base in locations:
        packed = base / "packed-refs"
        if packed.is_file():
            for row in packed.read_text(encoding="utf-8", errors="replace").splitlines():
                parts = row.split()
                if len(parts) == 2 and parts[1] == ref and re.fullmatch(r"[0-9a-fA-F]{40,64}", parts[0]):
                    return parts[0].lower()
    return None


def blocked_bundle(discovery: dict[str, Any], *, now: datetime | None = None) -> dict[str, Any]:
    now = (now or utc_now()).astimezone(timezone.utc)
    reason = discovery.get("reason_code", "authoritative_universe_missing")
    run_receipt = {
        "schema": "que5587.run-receipt/v1", "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now), "outcome": "HOLD", "reason_codes": [reason],
        "endpoint_receipts_emitted": 0, "exact_target_found": False,
        "repository_revision": discovery.get("repository_revision"),
        "offline_only": True, "live_execution_observed": False,
    }
    return {
        "source_discovery": discovery,
        "census": {
            "schema": "que5587.offline-census/v1", "target_issue": TARGET_ISSUE,
            "generated_at": iso_utc(now), "offline_only": True,
            "repository_revision": discovery.get("repository_revision"),
            "expected_entries": EXPECTED_UNIVERSE_SIZE, "observed_entries": None,
            "eligible_entries": None, "dispatch_qualified_entries": 0,
            "hold_entries": None, "status": "NOT_ESTABLISHED",
            "reason_codes": [reason], "no_membership_synthesized": True,
        },
        "run_receipt": run_receipt,
        "failure_ledger": {
            "schema": "que5587.failure-ledger/v1", "target_issue": TARGET_ISSUE,
            "generated_at": iso_utc(now), "offline_only": True,
            "repository_revision": discovery.get("repository_revision"),
            "status": "BLOCKED_ON_SOURCE_DISCOVERY",
            "failure_classes": [{"class": reason, "count": 1, "scope": "run", "status": "HOLD"}],
            "endpoint_failure_counts": None,
            "historical_diagnosis_is_current_claim": False,
        },
        "doe_stamp": {
            "schema": "que5587.doe-stamp/v1", "target_issue": TARGET_ISSUE,
            "generated_at": iso_utc(now), "offline_only": True,
            "execution_performed": False, "inference_performed": False,
            "score": None, "score_status": "NOT_ESTABLISHED",
            "participation_numerator": None, "participation_denominator": EXPECTED_UNIVERSE_SIZE,
            "target_participation_percent": 100, "observed_participation_percent": None,
            "input_sha256": {row["path"]: row["sha256"] for row in discovery.get("candidates", []) if row.get("sha256")},
            "repository_revision": discovery.get("repository_revision"),
            "generator_sha256": discovery.get("generator_sha256"),
            "generator": "scripts/ops/que5587_offline_validator.py",
            "generator_version": "1",
            "fly014": discovery.get("fly014"),
            "reason_codes": [reason, "no_live_or_offline_trial_receipts"],
        },
        "receipts": [run_receipt],
    }


def validated_bundle(result: dict[str, Any], paths: dict[str, Path], repo_root: Path,
                     *, now: datetime | None = None) -> dict[str, Any]:
    now = (now or utc_now()).astimezone(timezone.utc)
    repo = repo_root.resolve()
    revision = repository_revision(repo)
    generator_path = repo / "scripts/ops/que5587_offline_validator.py"
    if not generator_path.is_file():
        generator_path = Path(__file__).resolve()
    source_rows: list[dict[str, Any]] = []
    for kind, path in paths.items():
        resolved = path.resolve()
        try:
            label = resolved.relative_to(repo).as_posix()
        except ValueError:
            label = path.name
        source_rows.append({"path": label, "kind": kind, "sha256": file_digest(path),
                            "eligible_as_exact_target": kind == "universe"})
    universe = result["universe"]
    universe_reasons = [code for code in result["global_reason_codes"]
                        if code.startswith("universe_") or code in ("target_issue_mismatch", "declared_universe_size_mismatch")]
    exact_target_found = (
        universe["observed_entries"] == EXPECTED_UNIVERSE_SIZE
        and universe["unique_target_ids"] == EXPECTED_UNIVERSE_SIZE
        and universe["duplicate_target_ids"] == 0
        and universe["duplicate_bindings"] == 0
        and universe["incomplete_bindings"] == 0
        and universe["source_revision_present"]
        and not universe_reasons
    )
    discovery = {
        "schema": "que5587.source-discovery/v1", "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now), "expected_universe_entries": EXPECTED_UNIVERSE_SIZE,
        "exact_target_found": exact_target_found,
        "exact_target_source": next((row["path"] for row in source_rows if row["kind"] == "universe"), None),
        "reason_code": None if exact_target_found else "explicit_universe_failed_contract",
        "repository_revision": revision,
        "generator_sha256": file_digest(generator_path),
        "candidates": source_rows,
        "fly014": _fly014_status(repo),
    }
    census_status = "REFRESHED_OFFLINE_ONLY" if exact_target_found and not result["global_reason_codes"] else "BLOCKED_INPUT_CONTRACT"
    census = {
        "schema": "que5587.offline-census/v1", "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now), "offline_only": True,
        "repository_revision": revision,
        "expected_entries": EXPECTED_UNIVERSE_SIZE,
        "observed_entries": universe["observed_entries"],
        "eligible_entries": universe["eligible_entries"],
        "dispatch_qualified_entries": result["counts"]["dispatch_qualified"],
        "hold_entries": result["counts"]["hold"], "status": census_status,
        "global_reason_codes": result["global_reason_codes"],
        "participation": result["participation"],
        "live_execution_observed": False,
    }
    failures = result["failure_ledger"]["reason_counts"]
    failure_ledger = {
        "schema": "que5587.failure-ledger/v1", "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now), "offline_only": True,
        "repository_revision": revision,
        "status": "COMPILED_OFFLINE_ONLY",
        "failure_classes": [{"class": name, "count": count, "scope": "endpoint_receipt", "status": "HOLD"}
                            for name, count in sorted(failures.items())],
        "endpoint_failure_counts": failures,
        "historical_diagnosis_is_current_claim": False,
        "live_execution_observed": False,
    }
    doe_stamp = {
        "schema": "que5587.doe-stamp/v1", "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now), "offline_only": True,
        "repository_revision": revision,
        "generator": "scripts/ops/que5587_offline_validator.py", "generator_version": "1",
        "generator_sha256": discovery["generator_sha256"],
        "input_sha256": {row["path"]: row["sha256"] for row in source_rows},
        "denominator_definition": "all 172 supplied universe rows; no filtering by evidence_class, including REFERENCE_ONLY",
        "universe_eligible_entries": universe["eligible_entries"],
        "dispatch_qualification_count": result["counts"]["dispatch_qualified"],
        "execution_performed": False, "inference_performed": False,
        "score": None, "score_status": "NOT_ESTABLISHED",
        "participation_numerator": None, "participation_denominator": EXPECTED_UNIVERSE_SIZE,
        "target_participation_percent": 100, "observed_participation_percent": None,
        "fly014": discovery["fly014"],
        "reason_codes": ["offline_validation_is_not_a_trial_or_execution_receipt"],
    }
    run_receipt = {
        "schema": "que5587.run-receipt/v1", "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now),
        "outcome": "OFFLINE_QUALIFICATION_ONLY" if result["counts"]["hold"] == 0 else "HOLD",
        "endpoint_receipts_emitted": len(result["endpoint_receipts"]),
        "offline_only": True, "live_execution_observed": False,
        "dispatch_admissible": False,
    }
    summary = {key: value for key, value in result.items() if key != "endpoint_receipts"}
    return {"source_discovery": discovery, "census": census,
            "failure_ledger": failure_ledger, "doe_stamp": doe_stamp,
            "validation_summary": summary,
            "receipts": [run_receipt, *result["endpoint_receipts"]]}


def write_bundle(bundle: dict[str, Any], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    mapping = {
        "source-discovery.json": bundle["source_discovery"],
        "census.json": bundle["census"],
        "failure-ledger.json": bundle["failure_ledger"],
        "doe-stamp.json": bundle["doe_stamp"],
    }
    if "validation_summary" in bundle:
        mapping["validation-summary.json"] = bundle["validation_summary"]
    for name, value in mapping.items():
        (out_dir / name).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (out_dir / "receipts.jsonl").open("w", encoding="utf-8") as stream:
        for receipt in bundle["receipts"]:
            stream.write(json.dumps(receipt, sort_keys=True, separators=(",", ":")) + "\n")


def _load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("input_root_must_be_json_object")
    return value


def _input_error_discovery(paths: dict[str, Path], repo_root: Path, *, now: datetime,
                           reason_code: str) -> dict[str, Any]:
    repo = repo_root.resolve()
    rows = []
    for kind, path in paths.items():
        exists = path.is_file()
        try:
            label = path.resolve().relative_to(repo).as_posix()
        except ValueError:
            label = path.name
        row = {"kind": kind, "path": label, "eligible_as_exact_target": kind == "universe",
               "readable_file_present": exists}
        if exists:
            try:
                row["sha256"] = file_digest(path)
            except OSError:
                row["sha256"] = None
        rows.append(row)
    generator_path = repo / "scripts/ops/que5587_offline_validator.py"
    if not generator_path.is_file():
        generator_path = Path(__file__).resolve()
    return {
        "schema": "que5587.source-discovery/v1", "target_issue": TARGET_ISSUE,
        "generated_at": iso_utc(now), "expected_universe_entries": EXPECTED_UNIVERSE_SIZE,
        "exact_target_found": False, "exact_target_source": None,
        "reason_code": reason_code, "repository_revision": repository_revision(repo),
        "generator_sha256": file_digest(generator_path),
        "candidates": rows, "fly014": _fly014_status(repo),
    }


def validate_files(universe_path: Path, census_path: Path, evidence_path: Path,
                   *, now: datetime | None = None, max_age_seconds: int = DEFAULT_MAX_AGE_SECONDS) -> dict[str, Any]:
    paths = {"universe": universe_path, "census": census_path, "account_evidence": evidence_path}
    sources = {key: file_digest(path) for key, path in paths.items()}
    return validate(_load_object(universe_path), _load_object(census_path), _load_object(evidence_path),
                    now=now, max_age_seconds=max_age_seconds, source_hashes=sources)


def _parse_cli_time(value: str | None) -> datetime:
    if value is None:
        return utc_now()
    result = _parse_timestamp(value)
    if result is None:
        raise argparse.ArgumentTypeError("--now must be an ISO-8601 timestamp with timezone")
    return result


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--out-dir", type=Path, default=Path("ops/compute/diagnostic/generated/que5587-offline"))
    parser.add_argument("--universe", type=Path)
    parser.add_argument("--census", type=Path)
    parser.add_argument("--account-evidence", type=Path)
    parser.add_argument("--now", type=str, help="ISO-8601 timestamp with timezone; defaults to current UTC")
    parser.add_argument("--max-age-seconds", type=int, default=DEFAULT_MAX_AGE_SECONDS)
    args = parser.parse_args(list(argv) if argv is not None else None)
    now = _parse_cli_time(args.now)
    if args.max_age_seconds <= 0:
        parser.error("--max-age-seconds must be positive")
    explicit = (args.universe, args.census, args.account_evidence)
    out_dir = args.out_dir if args.out_dir.is_absolute() else args.repo_root / args.out_dir
    if any(explicit) and not all(explicit):
        parser.error("--universe, --census, and --account-evidence must be supplied together")
    if all(explicit):
        paths = {"universe": args.universe, "census": args.census,
                 "account_evidence": args.account_evidence}
        try:
            result = validate_files(args.universe, args.census, args.account_evidence,
                                    now=now, max_age_seconds=args.max_age_seconds)
        except (OSError, ValueError):
            discovery = _input_error_discovery(paths, args.repo_root, now=now,
                                               reason_code="explicit_input_missing_or_malformed")
            write_bundle(blocked_bundle(discovery, now=now), out_dir)
            print(json.dumps({"outcome": "HOLD", "reason_code": discovery["reason_code"],
                              "dispatch_admissible": False, "output_dir": str(out_dir)}, sort_keys=True))
            return 0
        bundle = validated_bundle(result, paths, args.repo_root, now=now)
        write_bundle(bundle, out_dir)
        print(json.dumps({"outcome": "VALIDATED_OFFLINE", "universe": result["universe"],
                          "counts": result["counts"], "global_reason_codes": result["global_reason_codes"],
                          "dispatch_admissible": False, "output_dir": str(out_dir)}, sort_keys=True))
        return 0

    discovery = discover_local_sources(args.repo_root, now=now)
    bundle = blocked_bundle(discovery, now=now)
    write_bundle(bundle, out_dir)
    print(json.dumps({"outcome": "HOLD", "reason_code": discovery["reason_code"],
                      "expected_universe_entries": EXPECTED_UNIVERSE_SIZE,
                      "candidate_sources": len(discovery["candidates"]),
                      "dispatch_admissible": False, "output_dir": str(out_dir)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
