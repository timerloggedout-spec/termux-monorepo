"""Tests for the read-only, quota-aware service-update rotation planner.

Run: python3 -m pytest scripts/ops/test_service_update_rotation.py
"""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sys

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from service_update_rotation import derive_plan

REPO_ROOT = Path(__file__).resolve().parents[2]
POLICY_PATH = REPO_ROOT / "ops/maintenance/service-update-rotation-policy.json"
NOW = datetime(2026, 12, 10, 17, 0, tzinfo=timezone.utc)
ROSTER_SHA256 = "a" * 64
PAYLOAD_SHA256 = "b" * 64
SOURCE_FILE_SHA256S = {
    "arms": ROSTER_SHA256,
    "census": "c" * 64,
    "registry": "d" * 64,
    "snapshot": "e" * 64,
}


def stamp(minutes_ago=1):
    return (NOW - timedelta(minutes=minutes_ago)).isoformat().replace("+00:00", "Z")


def _arm(arm_id, provider, quota_class="free-tier", selectable=True):
    return {
        "arm_id": arm_id,
        "budget": {"class": quota_class},
        "selectable": selectable,
        "model": f"{provider}-model",
        "endpoint": {
            "provider": provider,
            "route_id": f"{provider}::{arm_id}",
        },
    }


def _feed_row(arm, status="eligible", defer_reasons=None):
    return {
        "arm_id": arm["arm_id"],
        "status": status,
        "defer_reasons": [] if defer_reasons is None else defer_reasons,
        "availability_env": "actions",
        "census_verdict": "passed",
        "headroom": 9,
        "reset_window": "daily",
        "reset_tz": "America/Los_Angeles",
        "route_id": arm["endpoint"]["route_id"],
    }


def _route(target_id):
    observed_at = stamp()
    route = {
        "target_id": target_id,
        "status": "verified",
        "transport": "tailscale_ssh",
        "management_port": 8022,
        "authentication_verified": True,
        "transport_encrypted": True,
        "access_policy_verified": True,
        "publicly_exposed": False,
        "proof_ref": "route-proof://verified-private-ssh",
        "observed_at_utc": observed_at,
    }
    route["proof"] = {
        "schema": "service-route-proof/v1",
        "status": "verified",
        "proof_id": f"route-proof-{target_id}-20261210",
        "proof_sha256": "f" * 64,
        "proof_ref": route["proof_ref"],
        "target_id": target_id,
        "transport": route["transport"],
        "management_port": route["management_port"],
        "observed_at_utc": observed_at,
        "facts": {
            "authentication_verified": True,
            "transport_encrypted": True,
            "access_policy_verified": True,
            "publicly_exposed": False,
            "zone_active": True,
            "tunnel_active": True,
        },
    }
    return route


def _continuity():
    return {
        "schema": "temporal-continuity-evidence/v2",
        "status": "verified",
        "generated_at_utc": stamp(),
        "store": {
            "kind": "private_github_repo_contents",
            "visibility": "private",
            "append_only": True,
            "encryption": "age",
            "repo": "owner/private-temporal-archive",
            "path": "temporal/export-2026-12-10.age",
        },
        "payload_sha256": PAYLOAD_SHA256,
        "digest_algorithm": "sha256",
        "source_method": "temporal_host_export",
        "export": {
            "status": "verified",
            "method": "temporal_host_export",
            "repo": "owner/private-temporal-archive",
            "path": "temporal/export-2026-12-10.age",
            "sha256": PAYLOAD_SHA256,
            "proof_id": "temporal-export-proof-20261210",
            "proof_sha256": "c" * 64,
            "proof_ref": "export-proof://temporal-host",
            "observed_at_utc": stamp(minutes_ago=3),
        },
        "readback": {
            "status": "verified",
            "method": "github_api_contents",
            "repo": "owner/private-temporal-archive",
            "path": "temporal/export-2026-12-10.age",
            "source_export_proof_id": "temporal-export-proof-20261210",
            "sha256": PAYLOAD_SHA256,
            "proof_id": "temporal-readback-proof-20261210",
            "proof_sha256": "d" * 64,
            "proof_ref": "readback-proof://github-api",
            "observed_at_utc": stamp(minutes_ago=2),
        },
        "restore_test": {
            "status": "verified",
            "method": "isolated_restore",
            "source_repo": "owner/private-temporal-archive",
            "source_path": "temporal/export-2026-12-10.age",
            "source_export_proof_id": "temporal-export-proof-20261210",
            "sha256": PAYLOAD_SHA256,
            "proof_id": "temporal-restore-proof-20261210",
            "proof_sha256": "e" * 64,
            "proof_ref": "restore-proof://isolated-restore",
            "isolated": True,
            "environment_id": "restore-sandbox-20261210",
            "observed_at_utc": stamp(minutes_ago=1),
        },
    }


def make_inputs():
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8"))
    arms = [
        _arm("free-a", "provider-a"),
        _arm("funded-b", "provider-b", quota_class="credit-funded"),
        _arm("free-c", "provider-c"),
        _arm("free-deselected", "provider-d", selectable=False),
    ]
    order = ["free-a", "free-c"]
    pool_feed = {
        "schema": "pool-cadence/v1",
        "generated_at": stamp(),
        "ledger_read": {
            "status": "available",
            "snapshot_generated_at": stamp(),
        },
        "census": {
            "fresh": True,
            "availability_env": "actions",
            "generated_at": stamp(),
        },
        "sources": {
            "arms": "ops/dispatch/build-arms.json",
            "arms_sha256": ROSTER_SHA256,
            "census": "ops/que/feeds/arm-census.json",
            "census_sha256": "c" * 64,
            "registry": "ops/quota/registry.json",
            "registry_sha256": "d" * 64,
            "snapshot": "ops/quota/snapshots/test-ledger.json",
            "snapshot_sha256": "e" * 64,
        },
        "pool": {"eligible": order, "eligible_count": len(order)},
        "rotation": {"order": order},
        "arms": [
            _feed_row(arm)
            if arm["arm_id"] in order
            else _feed_row(
                arm,
                status="deferred",
                defer_reasons=[
                    "arm_deselected"
                    if arm["selectable"] is not True
                    else "quota_class_outside_free_tier"
                ],
            )
            for arm in arms
        ],
    }
    arm_roster = {"schema": "build-arms/v1", "arms": arms}
    route_evidence = {
        "schema": "service-route-evidence/v2",
        "targets": {
            "temporal": _route("temporal"),
            "zeta-service": _route("zeta-service"),
            "environment": _route("environment"),
            "hark": _route("hark"),
            "alpha-service": _route("alpha-service"),
        },
    }
    return policy, pool_feed, arm_roster, route_evidence, _continuity()


def derive(inputs, source_file_sha256s=None):
    policy, pool, roster, routes, continuity = inputs
    return derive_plan(
        policy,
        pool,
        roster,
        routes,
        continuity,
        now=NOW,
        roster_sha256=ROSTER_SHA256,
        source_file_sha256s=(
            SOURCE_FILE_SHA256S if source_file_sha256s is None else source_file_sha256s
        ),
    )


def test_dynamic_free_tier_roster_filters_funding_selectability_and_route_match():
    inputs = make_inputs()
    policy, pool, roster, routes, continuity = inputs

    # The roster is intentionally dynamic: adding another eligible free arm
    # adds one candidate without changing any baked-in provider-count constant.
    added = _arm("free-e", "provider-e")
    roster["arms"].append(added)
    pool["arms"].append(_feed_row(added))
    pool["pool"]["eligible"].append("free-e")
    pool["pool"]["eligible_count"] += 1

    plan = derive((policy, pool, roster, routes, continuity))

    assert [item["arm_id"] for item in plan["provider_candidates"]] == [
        "free-a",
        "free-c",
        "free-e",
    ]
    assert all(item["quota_class"] == "free-tier" for item in plan["provider_candidates"])
    assert "funded-b" not in [item["arm_id"] for item in plan["provider_candidates"]]
    assert "free-deselected" not in [item["arm_id"] for item in plan["provider_candidates"]]
    assert plan["decision"] == "READY_FOR_REVIEW"


def test_stale_quota_feed_fails_closed():
    inputs = make_inputs()
    inputs[1]["generated_at"] = (
        NOW - timedelta(seconds=3601)
    ).isoformat().replace("+00:00", "Z")

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert "quota_feed_evidence_stale" in plan["blocked_reason_codes"]
    assert "no_verified_free_provider_arm" in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


def test_stale_census_timestamp_blocks_even_when_feed_and_fresh_flag_are_current():
    inputs = make_inputs()
    inputs[1]["census"]["generated_at"] = (
        NOW - timedelta(seconds=172801)
    ).isoformat().replace("+00:00", "Z")

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert "quota_census_evidence_stale" in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


def test_unavailable_quota_ledger_and_empty_pool_fail_closed():
    inputs = make_inputs()
    inputs[1]["ledger_read"] = {"status": "unavailable"}
    inputs[1]["pool"] = {"eligible": [], "eligible_count": 0}
    inputs[1]["rotation"] = {"order": []}

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert "quota_ledger_unavailable" in plan["blocked_reason_codes"]
    assert "quota_pool_empty" in plan["blocked_reason_codes"]
    assert "quota_source_digest_invalid:snapshot_sha256" not in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


def test_roster_digest_mismatch_blocks_candidate_selection():
    policy, pool, roster, routes, continuity = make_inputs()
    pool["sources"]["arms_sha256"] = "f" * 64

    plan = derive_plan(
        policy,
        pool,
        roster,
        routes,
        continuity,
        now=NOW,
        roster_sha256=ROSTER_SHA256,
        source_file_sha256s=SOURCE_FILE_SHA256S,
    )

    assert plan["decision"] == "BLOCKED"
    assert "provider_roster_digest_mismatch" in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


@pytest.mark.parametrize(
    ("source_name", "expected_reason"),
    [
        ("arms", "quota_source_digest_mismatch:arms"),
        ("census", "quota_source_digest_mismatch:census"),
        ("registry", "quota_source_digest_mismatch:registry"),
        ("snapshot", "quota_source_digest_mismatch:snapshot"),
    ],
)
def test_declared_quota_source_digest_must_match_repository_file(
    source_name, expected_reason
):
    inputs = make_inputs()
    measured = dict(SOURCE_FILE_SHA256S)
    measured[source_name] = "f" * 64

    plan = derive(inputs, measured)

    assert plan["decision"] == "BLOCKED"
    assert expected_reason in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


def test_unavailable_source_file_digest_blocks_candidate_selection():
    measured = dict(SOURCE_FILE_SHA256S)
    measured["census"] = None

    plan = derive(make_inputs(), measured)

    assert plan["decision"] == "BLOCKED"
    assert "quota_source_file_unverified:census" in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


@pytest.mark.parametrize(
    ("surface", "expected_reason"),
    [
        ("feed", "quota_feed_arm_record_missing:free-a"),
        ("roster", "provider_roster_arm_record_missing:free-a"),
    ],
)
def test_missing_eligible_arm_record_blocks_the_whole_pool(surface, expected_reason):
    inputs = make_inputs()
    if surface == "feed":
        inputs[1]["arms"] = [row for row in inputs[1]["arms"] if row["arm_id"] != "free-a"]
    else:
        inputs[2]["arms"] = [arm for arm in inputs[2]["arms"] if arm["arm_id"] != "free-a"]

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert expected_reason in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        ("headroom", "quota_eligible_feed_headroom_invalid:free-a"),
        ("status", "quota_eligible_feed_status_mismatch:free-a"),
        ("quota_class", "quota_eligible_roster_quota_class_invalid:free-a"),
        ("route", "quota_eligible_route_binding_mismatch:free-a"),
    ],
)
def test_contradictory_eligible_arm_blocks_even_when_another_arm_is_valid(
    mutation, expected_reason
):
    inputs = make_inputs()
    feed_row = next(row for row in inputs[1]["arms"] if row["arm_id"] == "free-a")
    roster_arm = next(arm for arm in inputs[2]["arms"] if arm["arm_id"] == "free-a")
    if mutation == "headroom":
        feed_row["headroom"] = 0
    elif mutation == "status":
        feed_row["status"] = "deferred"
    elif mutation == "quota_class":
        roster_arm["budget"]["class"] = "credit-funded"
    elif mutation == "route":
        feed_row["route_id"] = "different::route"

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert expected_reason in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


def test_feed_eligible_arm_must_appear_in_the_pool_and_rotation_order():
    inputs = make_inputs()
    feed_row = next(row for row in inputs[1]["arms"] if row["arm_id"] == "funded-b")
    feed_row.update({"status": "eligible", "defer_reasons": []})

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert "quota_pool_eligibility_set_mismatch" in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []


def test_quick_tunnel_is_rejected_as_public_unapproved_management_route():
    inputs = make_inputs()
    route = inputs[3]["targets"]["environment"]
    route.update(
        {
            "transport": "cloudflare_quick_tunnel",
            "publicly_exposed": True,
            "proof_ref": "route-proof://temporary-public-hostname",
        }
    )

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert any(
        reason.startswith("target_route_blocked:environment:")
        and "route_transport_unapproved" in reason
        for reason in plan["blocked_reason_codes"]
    )
    assert any(
        "route_public_exposure_unverified" in reason
        for reason in plan["blocked_reason_codes"]
    )


def test_cloudflare_access_route_needs_active_zone_and_tunnel_evidence():
    inputs = make_inputs()
    route = inputs[3]["targets"]["hark"]
    route.update(
        {
            "transport": "cloudflare_access_ssh",
            "zone_active": False,
            "tunnel_active": False,
        }
    )

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert any(
        reason.startswith("target_route_blocked:hark:")
        and "cloudflare_access_route_unverified" in reason
        for reason in plan["blocked_reason_codes"]
    )


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        ("record_target", "route_target_mismatch"),
        ("proof_target", "route_proof_target_mismatch"),
        ("proof_transport", "route_proof_transport_mismatch"),
        ("proof_port", "route_proof_port_mismatch"),
        ("proof_fact", "route_proof_fact_mismatch:authentication_verified"),
        ("proof_digest", "route_proof_digest_invalid"),
        ("proof_ref", "route_proof_ref_mismatch"),
        ("proof_timestamp", "route_proof_observation_mismatch"),
    ],
)
def test_route_proof_binds_target_transport_facts_digest_and_timestamp(
    mutation, expected_reason
):
    inputs = make_inputs()
    route = inputs[3]["targets"]["environment"]
    if mutation == "record_target":
        route["target_id"] = "hark"
    elif mutation == "proof_target":
        route["proof"]["target_id"] = "hark"
    elif mutation == "proof_transport":
        route["proof"]["transport"] = "cloudflare_access_ssh"
    elif mutation == "proof_port":
        route["management_port"] = 1
        route["proof"]["management_port"] = True
    elif mutation == "proof_fact":
        route["proof"]["facts"]["authentication_verified"] = False
    elif mutation == "proof_digest":
        route["proof"]["proof_sha256"] = "invalid"
    elif mutation == "proof_ref":
        route["proof"]["proof_ref"] = "route-proof://different-evidence"
    elif mutation == "proof_timestamp":
        route["proof"]["observed_at_utc"] = stamp(minutes_ago=2)

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert any(expected_reason in reason for reason in plan["blocked_reason_codes"])


def test_route_proof_ids_are_unique_across_targets():
    inputs = make_inputs()
    inputs[3]["targets"]["hark"]["proof"]["proof_id"] = inputs[3]["targets"]["environment"]["proof"]["proof_id"]

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert "route_proof_identity_duplicate" in plan["blocked_reason_codes"]


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        ("private_store", "temporal_store_visibility_unverified"),
        ("encryption", "temporal_store_encryption_unverified"),
        ("readback_digest", "temporal_readback_digest_mismatch"),
        ("readback_method", "temporal_readback_method_unapproved"),
        ("restore_status", "temporal_restore_test_unverified"),
        ("restore_digest", "temporal_restore_digest_mismatch"),
        ("restore_method", "temporal_restore_method_unapproved"),
    ],
)
def test_temporal_export_readback_and_restore_gates(mutation, expected_reason):
    inputs = make_inputs()
    continuity = inputs[4]
    if mutation == "private_store":
        continuity["store"]["visibility"] = "public"
    elif mutation == "encryption":
        continuity["store"]["encryption"] = "none"
    elif mutation == "readback_digest":
        continuity["readback"]["sha256"] = "f" * 64
    elif mutation == "readback_method":
        continuity["readback"]["method"] = "temporal_host_export"
    elif mutation == "restore_status":
        continuity["restore_test"]["status"] = "unverified"
    elif mutation == "restore_digest":
        continuity["restore_test"]["sha256"] = "f" * 64
    elif mutation == "restore_method":
        continuity["restore_test"]["method"] = "github_api_contents"

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert expected_reason in plan["blocked_reason_codes"]
    assert plan["temporal_continuity"] == "BLOCKED"


def test_temporal_readback_must_be_independent_and_restore_isolated():
    inputs = make_inputs()
    continuity = inputs[4]
    continuity["source_method"] = "github_api_contents"
    continuity["restore_test"]["method"] = "github_api_contents"

    plan = derive(inputs)

    assert "temporal_readback_not_independent" in plan["blocked_reason_codes"]
    assert "temporal_restore_method_unapproved" in plan["blocked_reason_codes"]


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        ("export_repo", "temporal_export_repo_mismatch"),
        ("export_path", "temporal_export_path_mismatch"),
        ("readback_repo", "temporal_readback_repo_mismatch"),
        ("readback_path", "temporal_readback_path_mismatch"),
        ("readback_export_id", "temporal_readback_export_identity_mismatch"),
        ("restore_repo", "temporal_restore_repo_mismatch"),
        ("restore_path", "temporal_restore_path_mismatch"),
        ("restore_export_id", "temporal_restore_export_identity_mismatch"),
        ("duplicate_proof_id", "temporal_proof_identity_duplicate"),
        ("restore_isolation", "temporal_restore_isolation_unverified"),
        ("restore_environment", "temporal_restore_environment_missing"),
        ("proof_digest", "temporal_readback_proof_digest_invalid"),
    ],
)
def test_temporal_proofs_bind_repository_path_export_and_restore_identity(
    mutation, expected_reason
):
    inputs = make_inputs()
    continuity = inputs[4]
    if mutation == "export_repo":
        continuity["export"]["repo"] = "owner/other-archive"
    elif mutation == "export_path":
        continuity["export"]["path"] = "other/export.age"
    elif mutation == "readback_repo":
        continuity["readback"]["repo"] = "owner/other-archive"
    elif mutation == "readback_path":
        continuity["readback"]["path"] = "other/export.age"
    elif mutation == "readback_export_id":
        continuity["readback"]["source_export_proof_id"] = "different-export-proof"
    elif mutation == "restore_repo":
        continuity["restore_test"]["source_repo"] = "owner/other-archive"
    elif mutation == "restore_path":
        continuity["restore_test"]["source_path"] = "other/export.age"
    elif mutation == "restore_export_id":
        continuity["restore_test"]["source_export_proof_id"] = "different-export-proof"
    elif mutation == "duplicate_proof_id":
        continuity["readback"]["proof_id"] = continuity["export"]["proof_id"]
    elif mutation == "restore_isolation":
        continuity["restore_test"]["isolated"] = False
    elif mutation == "restore_environment":
        continuity["restore_test"].pop("environment_id")
    elif mutation == "proof_digest":
        continuity["readback"]["proof_sha256"] = "invalid"

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert expected_reason in plan["blocked_reason_codes"]
    assert plan["temporal_continuity"] == "BLOCKED"


@pytest.mark.parametrize(
    ("mutation", "expected_reason"),
    [
        ("readback_before_export", "temporal_readback_precedes_export"),
        ("restore_before_readback", "temporal_restore_precedes_readback"),
        ("generated_before_restore", "temporal_evidence_generation_precedes_restore"),
    ],
)
def test_temporal_proof_timestamps_follow_export_readback_restore_order(
    mutation, expected_reason
):
    inputs = make_inputs()
    continuity = inputs[4]
    if mutation == "readback_before_export":
        continuity["readback"]["observed_at_utc"] = stamp(minutes_ago=4)
    elif mutation == "restore_before_readback":
        continuity["restore_test"]["observed_at_utc"] = stamp(minutes_ago=2)
    elif mutation == "generated_before_restore":
        continuity["generated_at_utc"] = stamp(minutes_ago=2)

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert expected_reason in plan["blocked_reason_codes"]
    assert plan["temporal_continuity"] == "BLOCKED"


def test_target_priority_places_environment_then_hark_and_temporal_last():
    plan = derive(make_inputs())

    assert plan["target_order"] == [
        "environment",
        "hark",
        "alpha-service",
        "zeta-service",
        "temporal",
    ]
    assert [step["sequence"] for step in plan["steps"]] == [1, 2, 3, 4, 5]
    assert [step["priority"] for step in plan["steps"]] == [
        "priority",
        "priority",
        "standard",
        "standard",
        "temporal",
    ]


def test_plan_is_serialized_advisory_only_and_not_an_execution_authorization():
    plan = derive(make_inputs())

    assert plan["decision"] == "READY_FOR_REVIEW"
    assert plan["mode"] == "advisory"
    assert plan["execution_enabled"] is False
    assert plan["max_parallel_updates"] == 1
    assert plan["stop_after_failed_health_check"] is True
    assert plan["temporal_continuity"] == "EVIDENCE_BOUND"
    assert plan["evidence_validation_scope"] == "schema_freshness_and_identity_binding_only"
    assert "revalidate continuity before the next step" in plan["progression_rule"]
    assert all(
        step["must_complete_and_revalidate_before_next_step"] is True
        and step["requires_continuity_revalidation"] is True
        and step["requires_post_update_health_check"] is True
        for step in plan["steps"]
    )
    assert json.loads(json.dumps(plan)) == plan


def test_invalid_policy_fails_closed_before_policy_field_access():
    inputs = make_inputs()
    inputs[0].pop("allowed_future_skew_seconds")

    plan = derive(inputs)

    assert plan["decision"] == "BLOCKED"
    assert "policy_threshold_invalid:allowed_future_skew_seconds" in plan["blocked_reason_codes"]
    assert plan["provider_candidates"] == []
    assert plan["execution_enabled"] is False


def test_policy_cannot_enable_execution_or_fake_integer_parallelism():
    for mutation in ("execution", "parallel"):
        inputs = make_inputs()
        if mutation == "execution":
            inputs[0]["execution_enabled"] = True
            reason = "policy_execution_guard_invalid"
        else:
            inputs[0]["max_parallel_updates"] = True
            reason = "policy_serialization_guard_invalid"

        plan = derive(inputs)

        assert plan["decision"] == "BLOCKED"
        assert reason in plan["blocked_reason_codes"]
        assert plan["steps"] == []
        assert plan["execution_enabled"] is False
