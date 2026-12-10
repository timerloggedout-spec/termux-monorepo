#!/usr/bin/env python3
"""Build an advisory, serialized plan for quota-aware service updates."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

PLAN_SCHEMA = "service-update-rotation-plan/v1"
POLICY_SCHEMA = "service-update-rotation-policy/v1"
POOL_SCHEMA = "pool-cadence/v1"
ARM_SCHEMA = "build-arms/v1"
ROUTE_SCHEMA = "service-route-evidence/v2"
ROUTE_PROOF_SCHEMA = "service-route-proof/v1"
CONTINUITY_SCHEMA = "temporal-continuity-evidence/v2"
SHA256_RE = re.compile(r"^[0-9a-fA-F]{64}$")
TARGET_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_POLICY = REPO_ROOT / "ops/maintenance/service-update-rotation-policy.json"
DEFAULT_POOL = REPO_ROOT / "ops/que/feeds/pool-cadence.json"
DEFAULT_ARM_ROSTER = REPO_ROOT / "ops/dispatch/build-arms.json"


def _unique(values: List[str]) -> List[str]:
    return list(dict.fromkeys(values))


def _parse_utc(value: Any) -> Optional[datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(timezone.utc)


def _freshness_reason(
    value: Any, now: datetime, max_age_seconds: int, future_skew_seconds: int
) -> Optional[str]:
    parsed = _parse_utc(value)
    if parsed is None:
        return "timestamp_missing_or_invalid"
    age = (now - parsed).total_seconds()
    if age < -future_skew_seconds:
        return "timestamp_from_future"
    if age > max_age_seconds:
        return "evidence_stale"
    return None


def _is_int(value: Any) -> bool:
    return type(value) is int


def _sha256_matches(value: Any) -> bool:
    return isinstance(value, str) and SHA256_RE.fullmatch(value) is not None


def _policy_errors(policy: Any) -> List[str]:
    if not isinstance(policy, dict) or policy.get("schema") != POLICY_SCHEMA:
        return ["policy_schema_invalid"]

    errors: List[str] = []
    if policy.get("mode") != "advisory" or policy.get("execution_enabled") is not False:
        errors.append("policy_execution_guard_invalid")
    max_parallel = policy.get("max_parallel_updates")
    if not _is_int(max_parallel) or max_parallel != 1:
        errors.append("policy_serialization_guard_invalid")
    if policy.get("stop_after_failed_health_check") is not True:
        errors.append("policy_health_guard_invalid")
    if policy.get("require_continuity_checkpoint_before_each_step") is not True:
        errors.append("policy_continuity_guard_invalid")
    if policy.get("priority_target_order") != ["environment", "hark"]:
        errors.append("policy_priority_order_invalid")
    if policy.get("temporal_target_id") != "temporal":
        errors.append("policy_temporal_target_invalid")
    if policy.get("allowed_quota_classes") != ["free-tier"]:
        errors.append("policy_cost_class_invalid")
    if policy.get("allowed_management_transports") != [
        "tailscale_ssh",
        "cloudflare_access_ssh",
    ]:
        errors.append("policy_management_transport_invalid")
    if policy.get("required_route_facts") != [
        "authentication_verified",
        "transport_encrypted",
        "access_policy_verified",
    ]:
        errors.append("policy_route_facts_invalid")
    if policy.get("route_must_be_private") is not True:
        errors.append("policy_private_route_guard_invalid")
    if policy.get("require_eligible_feed_roster_agreement") is not True:
        errors.append("policy_eligible_feed_roster_guard_invalid")
    if policy.get("require_source_file_digest_binding") is not True:
        errors.append("policy_source_digest_guard_invalid")

    continuity = policy.get("continuity")
    expected_continuity = {
        "allowed_store_kind": "private_github_repo_contents",
        "allowed_readback_method": "github_api_contents",
        "allowed_restore_method": "isolated_restore",
        "required_encryption": "age",
        "digest_algorithm": "sha256",
        "require_export_identity_binding": True,
        "require_unique_proof_ids": True,
        "require_proof_sha256": True,
        "require_proof_chronology": True,
        "require_isolated_restore_identity": True,
        "required_status": "verified",
        "require_append_only_store": True,
    }
    if continuity != expected_continuity:
        errors.append("policy_continuity_contract_invalid")

    for key in (
        "quota_feed_max_age_seconds",
        "census_evidence_max_age_seconds",
        "minimum_provider_headroom",
        "route_evidence_max_age_seconds",
        "continuity_evidence_max_age_seconds",
    ):
        value = policy.get(key)
        if not _is_int(value) or value < 1:
            errors.append("policy_threshold_invalid:" + key)

    future_skew = policy.get("allowed_future_skew_seconds")
    if not _is_int(future_skew) or future_skew < 0:
        errors.append("policy_threshold_invalid:allowed_future_skew_seconds")
    return errors


def _provider_candidates(
    pool_feed: Any,
    arm_roster: Any,
    roster_sha256: Optional[str],
    source_file_sha256s: Optional[Dict[str, Optional[str]]],
    policy: Dict[str, Any],
    now: datetime,
) -> Tuple[List[Dict[str, Any]], List[str]]:
    reasons: List[str] = []
    if not isinstance(pool_feed, dict) or pool_feed.get("schema") != POOL_SCHEMA:
        return [], ["quota_feed_schema_invalid"]
    if not isinstance(arm_roster, dict) or arm_roster.get("schema") != ARM_SCHEMA:
        return [], ["provider_roster_schema_invalid"]

    skew = policy["allowed_future_skew_seconds"]
    max_age = policy["quota_feed_max_age_seconds"]
    feed_age = _freshness_reason(pool_feed.get("generated_at"), now, max_age, skew)
    if feed_age:
        reasons.append("quota_feed_" + feed_age)

    ledger = pool_feed.get("ledger_read")
    if not isinstance(ledger, dict) or ledger.get("status") != "available":
        reasons.append("quota_ledger_unavailable")
    else:
        snapshot_age = _freshness_reason(
            ledger.get("snapshot_generated_at"), now, max_age, skew
        )
        if snapshot_age:
            reasons.append("quota_snapshot_" + snapshot_age)

    census = pool_feed.get("census")
    if not isinstance(census, dict):
        reasons.append("quota_census_unverified")
    else:
        if census.get("fresh") is not True or census.get("availability_env") != "actions":
            reasons.append("quota_census_unverified")
        census_age = _freshness_reason(
            census.get("generated_at"),
            now,
            policy["census_evidence_max_age_seconds"],
            skew,
        )
        if census_age:
            reasons.append("quota_census_" + census_age)

    sources = pool_feed.get("sources")
    if not isinstance(sources, dict):
        reasons.append("quota_source_digests_missing")
    else:
        for source_name in ("arms", "census", "registry", "snapshot"):
            digest_key = source_name + "_sha256"
            declared_digest = sources.get(digest_key)
            if not _sha256_matches(declared_digest):
                reasons.append("quota_source_digest_invalid:" + digest_key)
            source_path = sources.get(source_name)
            if not isinstance(source_path, str) or not source_path.strip():
                reasons.append("quota_source_path_missing:" + source_name)
            actual_digest = (
                source_file_sha256s.get(source_name)
                if isinstance(source_file_sha256s, dict)
                else None
            )
            if not _sha256_matches(actual_digest):
                reasons.append("quota_source_file_unverified:" + source_name)
            elif _sha256_matches(declared_digest) and declared_digest.lower() != actual_digest.lower():
                reasons.append("quota_source_digest_mismatch:" + source_name)
        expected_roster_digest = sources.get("arms_sha256")
        if not _sha256_matches(roster_sha256):
            reasons.append("provider_roster_digest_unverified")
        elif _sha256_matches(expected_roster_digest) and expected_roster_digest.lower() != roster_sha256.lower():
            reasons.append("provider_roster_digest_mismatch")

    pool = pool_feed.get("pool")
    rotation = pool_feed.get("rotation")
    if not isinstance(pool, dict):
        reasons.append("quota_pool_invalid")
        return [], _unique(reasons)

    eligible_ids = pool.get("eligible")
    order = rotation.get("order") if isinstance(rotation, dict) else None
    if not isinstance(eligible_ids, list) or not all(
        isinstance(item, str) for item in eligible_ids
    ):
        reasons.append("quota_pool_order_invalid")
        eligible_ids = []
    if not isinstance(order, list) or not all(isinstance(item, str) for item in order):
        reasons.append("quota_rotation_order_invalid")
        order = []
    if len(set(eligible_ids)) != len(eligible_ids) or len(set(order)) != len(order):
        reasons.append("quota_pool_duplicate_arm")
    if set(eligible_ids) != set(order):
        reasons.append("quota_rotation_order_mismatch")
    if pool.get("eligible_count") != len(eligible_ids):
        reasons.append("quota_pool_count_mismatch")
    if not eligible_ids:
        reasons.append("quota_pool_empty")

    feed_rows = pool_feed.get("arms")
    roster_arms = arm_roster.get("arms")
    if not isinstance(feed_rows, list) or not isinstance(roster_arms, list):
        reasons.append("quota_arm_rows_invalid")
        return [], _unique(reasons)

    feed_by_id = {row.get("arm_id"): row for row in feed_rows if isinstance(row, dict)}
    roster_by_id = {
        row.get("arm_id"): row for row in roster_arms if isinstance(row, dict)
    }
    if len(feed_by_id) != len([row for row in feed_rows if isinstance(row, dict)]):
        reasons.append("quota_feed_duplicate_arm_record")
    if len(roster_by_id) != len([row for row in roster_arms if isinstance(row, dict)]):
        reasons.append("provider_roster_duplicate_arm")
    for arm_id in order:
        if arm_id not in feed_by_id:
            reasons.append("quota_feed_arm_record_missing:" + arm_id)
        elif feed_by_id[arm_id].get("status") != "eligible":
            reasons.append("quota_eligible_feed_status_mismatch:" + arm_id)
        if arm_id not in roster_by_id:
            reasons.append("provider_roster_arm_record_missing:" + arm_id)

    feed_eligible_ids = set()
    for row in feed_rows:
        if not isinstance(row, dict) or row.get("status") != "eligible":
            continue
        arm_id = row.get("arm_id")
        if not isinstance(arm_id, str) or not arm_id:
            reasons.append("quota_feed_eligible_arm_identity_invalid")
        else:
            feed_eligible_ids.add(arm_id)
    if feed_eligible_ids != set(eligible_ids):
        reasons.append("quota_pool_eligibility_set_mismatch")

    provider_blocked = bool(reasons)
    if provider_blocked:
        return [], _unique(reasons + ["no_verified_free_provider_arm"])

    minimum_headroom = policy["minimum_provider_headroom"]
    for arm_id in order:
        feed_row = feed_by_id[arm_id]
        arm = roster_by_id[arm_id]
        budget = arm.get("budget")
        endpoint = arm.get("endpoint")
        if feed_row.get("status") != "eligible":
            reasons.append("quota_eligible_feed_status_mismatch:" + arm_id)
        if feed_row.get("defer_reasons") != []:
            reasons.append("quota_eligible_feed_deferred:" + arm_id)
        if feed_row.get("availability_env") != "actions":
            reasons.append("quota_eligible_feed_environment_invalid:" + arm_id)
        if feed_row.get("census_verdict") not in ("passed", "eligible"):
            reasons.append("quota_eligible_feed_census_invalid:" + arm_id)
        if not _is_int(feed_row.get("headroom")) or feed_row["headroom"] < minimum_headroom:
            reasons.append("quota_eligible_feed_headroom_invalid:" + arm_id)
        if feed_row.get("reset_window") in (None, "", "unknown"):
            reasons.append("quota_eligible_feed_reset_window_missing:" + arm_id)
        if feed_row.get("reset_tz") in (None, "", "unknown"):
            reasons.append("quota_eligible_feed_reset_timezone_missing:" + arm_id)
        if not isinstance(budget, dict) or budget.get("class") != "free-tier":
            reasons.append("quota_eligible_roster_quota_class_invalid:" + arm_id)
        if arm.get("selectable") is not True:
            reasons.append("quota_eligible_roster_selectability_invalid:" + arm_id)
        if not isinstance(endpoint, dict):
            reasons.append("quota_eligible_roster_endpoint_missing:" + arm_id)
            continue
        arm_route = endpoint.get("route_id")
        if not isinstance(arm_route, str) or not arm_route:
            reasons.append("quota_eligible_roster_route_missing:" + arm_id)
        if feed_row.get("route_id") != arm_route:
            reasons.append("quota_eligible_route_binding_mismatch:" + arm_id)
        if not isinstance(endpoint.get("provider"), str) or not endpoint["provider"].strip():
            reasons.append("quota_eligible_roster_provider_missing:" + arm_id)
        if not isinstance(arm.get("model"), str) or not arm["model"].strip():
            reasons.append("quota_eligible_roster_model_missing:" + arm_id)

    if reasons:
        return [], _unique(reasons + ["no_verified_free_provider_arm"])

    candidates: List[Dict[str, Any]] = []
    for arm_id in order:
        feed_row = feed_by_id[arm_id]
        arm = roster_by_id[arm_id]
        budget = arm["budget"]
        endpoint = arm["endpoint"]
        arm_route = endpoint["route_id"]
        candidates.append(
            {
                "arm_id": arm_id,
                "provider": endpoint.get("provider"),
                "model": arm.get("model"),
                "quota_class": budget.get("class"),
                "headroom": feed_row["headroom"],
                "route_id": arm_route,
            }
        )

    if not candidates:
        reasons.append("no_verified_free_provider_arm")
    return candidates, _unique(reasons)


def _target_order(
    route_evidence: Any, policy: Dict[str, Any], reasons: List[str]
) -> Tuple[List[str], Dict[str, Any]]:
    raw_targets = route_evidence.get("targets") if isinstance(route_evidence, dict) else None
    if raw_targets is None:
        targets: Dict[str, Any] = {}
    elif isinstance(raw_targets, dict):
        targets = raw_targets
    else:
        reasons.append("route_targets_invalid")
        targets = {}

    valid_ids: List[str] = []
    for target_id in targets:
        if not isinstance(target_id, str) or TARGET_ID_RE.fullmatch(target_id) is None:
            reasons.append("route_target_id_invalid")
        else:
            valid_ids.append(target_id)

    priority = policy["priority_target_order"]
    temporal_id = policy["temporal_target_id"]
    other_ids = sorted(
        item for item in valid_ids if item not in priority and item != temporal_id
    )
    return _unique(priority + other_ids + [temporal_id]), targets


def _route_reasons(
    route: Any, target_id: str, policy: Dict[str, Any], now: datetime
) -> List[str]:
    if not isinstance(route, dict):
        return ["route_record_missing"]

    reasons: List[str] = []
    if route.get("target_id") != target_id:
        reasons.append("route_target_mismatch")
    if route.get("status") != "verified":
        reasons.append("route_status_unverified")
    if route.get("transport") not in policy["allowed_management_transports"]:
        reasons.append("route_transport_unapproved")
    port = route.get("management_port")
    if not _is_int(port) or port < 1 or port > 65535:
        reasons.append("management_port_unverified")
    for fact in policy["required_route_facts"]:
        if route.get(fact) is not True:
            reasons.append("route_fact_unverified:" + fact)
    if policy["route_must_be_private"] and route.get("publicly_exposed") is not False:
        reasons.append("route_public_exposure_unverified")
    if route.get("transport") == "cloudflare_access_ssh":
        if route.get("zone_active") is not True or route.get("tunnel_active") is not True:
            reasons.append("cloudflare_access_route_unverified")
    if not isinstance(route.get("proof_ref"), str) or not route["proof_ref"].strip():
        reasons.append("route_proof_ref_missing")

    proof = route.get("proof")
    if not isinstance(proof, dict):
        reasons.append("route_proof_record_missing")
        proof = {}
    if proof.get("schema") != ROUTE_PROOF_SCHEMA:
        reasons.append("route_proof_schema_invalid")
    if proof.get("status") != "verified":
        reasons.append("route_proof_unverified")
    if not isinstance(proof.get("proof_id"), str) or not proof["proof_id"].strip():
        reasons.append("route_proof_identity_missing")
    if not _sha256_matches(proof.get("proof_sha256")):
        reasons.append("route_proof_digest_invalid")
    if not isinstance(proof.get("proof_ref"), str) or not proof["proof_ref"].strip():
        reasons.append("route_proof_ref_missing")
    elif proof.get("proof_ref") != route.get("proof_ref"):
        reasons.append("route_proof_ref_mismatch")
    if proof.get("target_id") != target_id:
        reasons.append("route_proof_target_mismatch")
    if proof.get("transport") != route.get("transport"):
        reasons.append("route_proof_transport_mismatch")
    if not _is_int(proof.get("management_port")) or proof.get("management_port") != port:
        reasons.append("route_proof_port_mismatch")

    proof_facts = proof.get("facts")
    if not isinstance(proof_facts, dict):
        reasons.append("route_proof_facts_missing")
        proof_facts = {}
    bound_facts = list(policy["required_route_facts"]) + ["publicly_exposed"]
    if route.get("transport") == "cloudflare_access_ssh":
        bound_facts.extend(["zone_active", "tunnel_active"])
    for fact in bound_facts:
        if proof_facts.get(fact) is not route.get(fact):
            reasons.append("route_proof_fact_mismatch:" + fact)

    route_observed = _parse_utc(route.get("observed_at_utc"))
    proof_observed = _parse_utc(proof.get("observed_at_utc"))
    if route_observed is None or proof_observed is None:
        reasons.append("route_proof_observation_invalid")
    elif route_observed != proof_observed:
        reasons.append("route_proof_observation_mismatch")

    stale = _freshness_reason(
        route.get("observed_at_utc"),
        now,
        policy["route_evidence_max_age_seconds"],
        policy["allowed_future_skew_seconds"],
    )
    if stale:
        reasons.append("route_" + stale)
    return _unique(reasons)


def _continuity_reasons(
    evidence: Any, policy: Dict[str, Any], now: datetime
) -> List[str]:
    if not isinstance(evidence, dict):
        return ["temporal_continuity_evidence_missing"]
    if evidence.get("schema") != CONTINUITY_SCHEMA:
        return ["temporal_continuity_schema_invalid"]

    reasons: List[str] = []
    rules = policy["continuity"]
    if evidence.get("status") != rules["required_status"]:
        reasons.append("temporal_continuity_unverified")
    fresh = _freshness_reason(
        evidence.get("generated_at_utc"),
        now,
        policy["continuity_evidence_max_age_seconds"],
        policy["allowed_future_skew_seconds"],
    )
    if fresh:
        reasons.append("temporal_continuity_" + fresh)

    store = evidence.get("store")
    if not isinstance(store, dict):
        reasons.append("temporal_store_record_missing")
        store = {}
    if store.get("kind") != rules["allowed_store_kind"]:
        reasons.append("temporal_store_kind_unapproved")
    if store.get("visibility") != "private":
        reasons.append("temporal_store_visibility_unverified")
    if rules["require_append_only_store"] and store.get("append_only") is not True:
        reasons.append("temporal_store_append_only_unverified")
    if store.get("encryption") != rules["required_encryption"]:
        reasons.append("temporal_store_encryption_unverified")
    if not isinstance(store.get("repo"), str) or not store["repo"].strip():
        reasons.append("temporal_store_repo_missing")
    if not isinstance(store.get("path"), str) or not store["path"].strip():
        reasons.append("temporal_store_path_missing")

    digest = evidence.get("payload_sha256")
    if not _sha256_matches(digest):
        reasons.append("temporal_payload_digest_invalid")
    if evidence.get("digest_algorithm") != rules["digest_algorithm"]:
        reasons.append("temporal_digest_algorithm_unapproved")
    source_method = evidence.get("source_method")
    if not isinstance(source_method, str) or not source_method.strip():
        reasons.append("temporal_source_method_missing")

    def proof_record_reasons(record: Dict[str, Any], prefix: str) -> List[str]:
        proof_reasons: List[str] = []
        if record.get("status") != rules["required_status"]:
            proof_reasons.append(prefix + "_unverified")
        if not isinstance(record.get("proof_id"), str) or not record["proof_id"].strip():
            proof_reasons.append(prefix + "_proof_identity_missing")
        if not _sha256_matches(record.get("proof_sha256")):
            proof_reasons.append(prefix + "_proof_digest_invalid")
        if not isinstance(record.get("proof_ref"), str) or not record["proof_ref"].strip():
            proof_reasons.append(prefix + "_proof_ref_missing")
        proof_age = _freshness_reason(
            record.get("observed_at_utc"),
            now,
            policy["continuity_evidence_max_age_seconds"],
            policy["allowed_future_skew_seconds"],
        )
        if proof_age:
            proof_reasons.append(prefix + "_" + proof_age)
        return proof_reasons

    export = evidence.get("export")
    if not isinstance(export, dict):
        reasons.append("temporal_export_record_missing")
        export = {}
    reasons.extend(proof_record_reasons(export, "temporal_export"))
    export_method = export.get("method")
    if not isinstance(export_method, str) or not export_method.strip():
        reasons.append("temporal_export_method_missing")
    elif isinstance(source_method, str) and export_method != source_method:
        reasons.append("temporal_export_method_mismatch")
    if export.get("repo") != store.get("repo"):
        reasons.append("temporal_export_repo_mismatch")
    if export.get("path") != store.get("path"):
        reasons.append("temporal_export_path_mismatch")
    if not _sha256_matches(digest) or str(export.get("sha256", "")).lower() != str(digest).lower():
        reasons.append("temporal_export_digest_mismatch")

    readback = evidence.get("readback")
    if not isinstance(readback, dict):
        reasons.append("temporal_readback_missing")
        readback = {}
    reasons.extend(proof_record_reasons(readback, "temporal_readback"))
    if readback.get("status") != rules["required_status"]:
        reasons.append("temporal_readback_unverified")
    if readback.get("method") != rules["allowed_readback_method"]:
        reasons.append("temporal_readback_method_unapproved")
    if readback.get("method") == source_method:
        reasons.append("temporal_readback_not_independent")
    if not _sha256_matches(digest) or str(readback.get("sha256", "")).lower() != str(digest).lower():
        reasons.append("temporal_readback_digest_mismatch")
    if readback.get("repo") != store.get("repo"):
        reasons.append("temporal_readback_repo_mismatch")
    if readback.get("path") != store.get("path"):
        reasons.append("temporal_readback_path_mismatch")
    if readback.get("source_export_proof_id") != export.get("proof_id"):
        reasons.append("temporal_readback_export_identity_mismatch")

    restore = evidence.get("restore_test")
    if not isinstance(restore, dict):
        reasons.append("temporal_restore_test_missing")
        restore = {}
    reasons.extend(proof_record_reasons(restore, "temporal_restore"))
    if restore.get("status") != rules["required_status"]:
        reasons.append("temporal_restore_test_unverified")
    if restore.get("method") != rules["allowed_restore_method"]:
        reasons.append("temporal_restore_method_unapproved")
    if not _sha256_matches(digest) or str(restore.get("sha256", "")).lower() != str(digest).lower():
        reasons.append("temporal_restore_digest_mismatch")
    if restore.get("source_repo") != store.get("repo"):
        reasons.append("temporal_restore_repo_mismatch")
    if restore.get("source_path") != store.get("path"):
        reasons.append("temporal_restore_path_mismatch")
    if restore.get("source_export_proof_id") != export.get("proof_id"):
        reasons.append("temporal_restore_export_identity_mismatch")
    if rules["require_isolated_restore_identity"]:
        if restore.get("isolated") is not True:
            reasons.append("temporal_restore_isolation_unverified")
        if not isinstance(restore.get("environment_id"), str) or not restore["environment_id"].strip():
            reasons.append("temporal_restore_environment_missing")

    if rules["require_proof_chronology"]:
        export_observed = _parse_utc(export.get("observed_at_utc"))
        readback_observed = _parse_utc(readback.get("observed_at_utc"))
        restore_observed = _parse_utc(restore.get("observed_at_utc"))
        evidence_generated = _parse_utc(evidence.get("generated_at_utc"))
        if any(
            timestamp is None
            for timestamp in (
                export_observed,
                readback_observed,
                restore_observed,
                evidence_generated,
            )
        ):
            reasons.append("temporal_proof_chronology_unverified")
        else:
            if readback_observed <= export_observed:
                reasons.append("temporal_readback_precedes_export")
            if restore_observed <= readback_observed:
                reasons.append("temporal_restore_precedes_readback")
            if evidence_generated < restore_observed:
                reasons.append("temporal_evidence_generation_precedes_restore")

    if rules["require_unique_proof_ids"]:
        proof_ids = [
            record.get("proof_id")
            for record in (export, readback, restore)
            if isinstance(record.get("proof_id"), str) and record["proof_id"].strip()
        ]
        if len(proof_ids) != len(set(proof_ids)):
            reasons.append("temporal_proof_identity_duplicate")
    return _unique(reasons)


def derive_plan(
    policy: Any,
    pool_feed: Any,
    arm_roster: Any,
    route_evidence: Any,
    continuity_evidence: Any,
    now: Optional[datetime] = None,
    roster_sha256: Optional[str] = None,
    source_file_sha256s: Optional[Dict[str, Optional[str]]] = None,
) -> Dict[str, Any]:
    """Return a deterministic advisory plan using local evidence only."""
    current = now or datetime.now(timezone.utc)
    global_reasons: List[str] = []
    if current.tzinfo is None or current.utcoffset() is None:
        current = current.replace(tzinfo=timezone.utc)
        global_reasons.append("plan_clock_timezone_missing")
    current = current.astimezone(timezone.utc)

    policy_errors = _policy_errors(policy)
    global_reasons.extend(policy_errors)
    safe_policy = policy if isinstance(policy, dict) and policy.get("schema") == POLICY_SCHEMA else {}
    if policy_errors or not safe_policy:
        output_time = current.isoformat().replace("+00:00", "Z")
        return {
            "schema": PLAN_SCHEMA,
            "generated_at_utc": output_time,
            "mode": "advisory",
            "decision": "BLOCKED",
            "execution_enabled": False,
            "max_parallel_updates": 1,
            "stop_after_failed_health_check": True,
            "blocked_reason_codes": _unique(global_reasons),
            "provider_candidates": [],
            "provider_order_source": "pool-cadence rotation order filtered by fresh selectable free-tier roster evidence",
            "target_order": [],
            "steps": [],
            "temporal_continuity": "BLOCKED",
            "evidence_validation_scope": "schema_freshness_and_identity_binding_only",
            "roster_sha256": roster_sha256,
        }

    provider_candidates, provider_reasons = _provider_candidates(
        pool_feed, arm_roster, roster_sha256, source_file_sha256s, safe_policy, current
    )
    global_reasons.extend(provider_reasons)

    if not isinstance(route_evidence, dict):
        global_reasons.append("route_evidence_missing_or_invalid")
    elif route_evidence.get("schema") != ROUTE_SCHEMA:
        global_reasons.append("route_evidence_schema_invalid")

    order_reasons: List[str] = []
    target_order, route_records = _target_order(route_evidence, safe_policy, order_reasons)
    global_reasons.extend(order_reasons)
    route_errors: Dict[str, List[str]] = {}
    for target_id in target_order:
        route_errors[target_id] = _route_reasons(
            route_records.get(target_id), target_id, safe_policy, current
        )
    route_proof_ids = [
        route["proof"]["proof_id"]
        for route in route_records.values()
        if isinstance(route, dict)
        and isinstance(route.get("proof"), dict)
        and isinstance(route["proof"].get("proof_id"), str)
        and route["proof"]["proof_id"].strip()
    ]
    if len(route_proof_ids) != len(set(route_proof_ids)):
        global_reasons.append("route_proof_identity_duplicate")

    continuity_errors = _continuity_reasons(continuity_evidence, safe_policy, current)
    global_reasons.extend(continuity_errors)

    blocked = bool(global_reasons or any(route_errors.values()))
    steps: List[Dict[str, Any]] = []
    for index, target_id in enumerate(target_order, start=1):
        step_reasons = list(route_errors[target_id])
        if global_reasons:
            step_reasons = _unique(step_reasons + ["fleet_preflight_blocked"])
        steps.append(
            {
                "sequence": index,
                "target": target_id,
                "priority": "priority" if target_id in safe_policy["priority_target_order"] else (
                    "temporal" if target_id == safe_policy["temporal_target_id"] else "standard"
                ),
                "status": "BLOCKED" if blocked else "READY_FOR_REVIEW",
                "blocked_reason_codes": step_reasons,
                "requires_continuity_revalidation": True,
                "requires_post_update_health_check": True,
                "must_complete_and_revalidate_before_next_step": True,
            }
        )

    output_time = current.isoformat().replace("+00:00", "Z")
    return {
        "schema": PLAN_SCHEMA,
        "generated_at_utc": output_time,
        "mode": "advisory",
        "decision": "BLOCKED" if blocked else "READY_FOR_REVIEW",
        "execution_enabled": False,
        "max_parallel_updates": 1,
        "stop_after_failed_health_check": True,
        "progression_rule": "complete one update, pass health check, and revalidate continuity before the next step",
        "provider_candidates": provider_candidates,
        "provider_order_source": "pool-cadence rotation order filtered by fresh selectable free-tier roster evidence",
        "target_order": target_order,
        "steps": steps,
        "temporal_continuity": "BLOCKED" if continuity_errors else "EVIDENCE_BOUND",
        "evidence_validation_scope": "schema_freshness_and_identity_binding_only",
        "blocked_reason_codes": _unique(
            global_reasons
            + ["target_route_blocked:" + target_id + ":" + reason
               for target_id, errors in route_errors.items() for reason in errors]
        ),
        "roster_sha256": roster_sha256,
    }


def _read_json(path: Optional[str]) -> Any:
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None


def _file_sha256(path: str) -> Optional[str]:
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(65536), b""):
                digest.update(chunk)
        return digest.hexdigest()
    except OSError:
        return None


def _source_file_sha256s(pool_feed: Any) -> Dict[str, Optional[str]]:
    sources = pool_feed.get("sources") if isinstance(pool_feed, dict) else None
    if not isinstance(sources, dict):
        return {}

    repo_root = REPO_ROOT.resolve()
    digests: Dict[str, Optional[str]] = {}
    for source_name in ("arms", "census", "registry", "snapshot"):
        raw_path = sources.get(source_name)
        if not isinstance(raw_path, str) or not raw_path.strip():
            digests[source_name] = None
            continue
        try:
            candidate = Path(raw_path)
            if not candidate.is_absolute():
                candidate = repo_root / candidate
            resolved = candidate.resolve()
            resolved.relative_to(repo_root)
        except (OSError, RuntimeError, ValueError):
            digests[source_name] = None
            continue
        digests[source_name] = _file_sha256(str(resolved))
    return digests


def _parse_now(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return datetime.now(timezone.utc)
    return _parse_utc(value)


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build a read-only, advisory service-update rotation plan"
    )
    parser.add_argument("--policy", default=str(DEFAULT_POLICY))
    parser.add_argument("--pool-feed", default=str(DEFAULT_POOL))
    parser.add_argument("--arm-roster", default=str(DEFAULT_ARM_ROSTER))
    parser.add_argument("--route-evidence")
    parser.add_argument("--continuity-evidence")
    parser.add_argument("--now", help="UTC timestamp for deterministic planning")
    args = parser.parse_args(argv)

    now = _parse_now(args.now)
    if now is None:
        print(
            json.dumps(
                {
                    "schema": PLAN_SCHEMA,
                    "decision": "BLOCKED",
                    "mode": "advisory",
                    "execution_enabled": False,
                    "blocked_reason_codes": ["plan_clock_invalid"],
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    roster = _read_json(args.arm_roster)
    pool_feed = _read_json(args.pool_feed)
    plan = derive_plan(
        policy=_read_json(args.policy),
        pool_feed=pool_feed,
        arm_roster=roster,
        route_evidence=_read_json(args.route_evidence),
        continuity_evidence=_read_json(args.continuity_evidence),
        now=now,
        roster_sha256=_file_sha256(args.arm_roster),
        source_file_sha256s=_source_file_sha256s(pool_feed),
    )
    print(json.dumps(plan, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
