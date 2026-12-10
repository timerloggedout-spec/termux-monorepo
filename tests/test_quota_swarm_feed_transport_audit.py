import json
from pathlib import Path

from scripts import quota_swarm_feed

ROOT = Path(__file__).resolve().parents[1]


def test_feed_transport_audit_is_offline_and_preserves_denominators():
    feed = quota_swarm_feed.build(ROOT)
    audit = feed["quota_transport_audit"]
    assert audit["schema"] == "quota-transport-audit/v1"
    assert audit["execution"] == {
        "network_requests": 0,
        "provider_inference_calls": 0,
        "cash_spend_usd": 0,
        "runtime_admission_changed": False,
    }
    assert audit["fresh_exact_account_bound_remaining_quota_routes"] == 0
    assert audit["capture"]["inference_response_headers_persisted_by_provider_invoke"] is False
    assert audit["capture"]["provider_invoke_http_json_returns_status_and_body_only"] is True
    assert audit["capture"]["catalog_header_reader_families"] == ["groq", "sambanova"]
    assert audit["capture"]["openrouter_per_call_usage_cost_is_not_remaining_quota"] is True
    assert audit["capture"]["openrouter_account_reader_scope_binding"] == "caller-declared-unverified"
    assert len(audit["routes"]) == feed["summary"]["registry_model_records"] == 99
    reconciliation = feed["quota_counter_reconciliation"]
    assert reconciliation["schema"] == "quota.counter-reconciliation/v1"
    assert reconciliation["execution"] == {
        "network_requests": 0,
        "provider_inference_calls": 0,
        "cash_spend_usd": 0,
    }
    assert reconciliation["comparison"]["status"] == "missing"
    assert reconciliation["comparison"]["difference"] is None
    assert reconciliation["public_projection"]["remaining"] is None
    assert reconciliation["historical_provider_observation"]["status"] == "stale"

    routes = {row["provider_family"]: row for row in audit["routes"]}
    for family in ("felo", "groq", "routeway", "sambanova"):
        assert routes[family]["inference_response"]["classification"] == (
            "registry-listed-inference-rate-limit-headers")
        assert routes[family]["inference_response"]["remaining_quota_proof"] is False
        assert routes[family]["inference_response"]["observation_status"] == (
            "registry-description-not-live-observation")
    assert routes["cohere"]["inference_response"]["classification"] == (
        "registry-listed-usage-metadata-not-remaining-quota")
    assert routes["huggingface"]["inference_response"]["classification"] == (
        "registry-listed-hub-header-not-hosted-inference-quota")

    openrouter = routes["openrouter"]["separate_reads"]
    assert any(row["endpoint"] == "/api/v1/key"
               and row["kind"] == "separate-live-account-counter-reader"
               and "account-level" in row["scope_binding"]
               and row["implementation"] ==
               "read-only-transport-present-not-current-proof"
               for row in openrouter)
    openrouter_record = next(row for provider in feed["providers"]
                             if provider["provider"] == "openrouter"
                             for row in provider["records"]
                             if row["id"] == "openrouter.free_models")
    documented = openrouter_record["documented_tier_limit"]
    assert openrouter_record["limit"] is None
    assert [tier["requests_per_day"]
            for tier in documented["published_tiers"]] == [50, 1000]
    assert documented["higher_tier_effective_start_credits"] == 9
    assert "BYOK" in documented["applicability"]
    readers = {row["service_id"]: row
               for row in audit["read_only_services"]}
    assert readers["openrouter.key"]["endpoint"] == (
        "https://openrouter.ai/api/v1/key")
    assert "identity unverified" in readers["openrouter.key"]["scope"]
    requesty = routes["requesty"]["separate_reads"]
    assert requesty and all(row["implementation"] == "documented-or-mapped-only"
                            for row in requesty)

    denominators = feed["summary"]["service_denominators"]
    assert denominators["authoritative_registry"]["service_rows"] == 173
    assert denominators["quota_feed_model_records"] == 99
    assert denominators["endpoint_database"]["rows"] == 9588
    assert denominators["endpoint_database"]["provider_labels"] == 67


def test_audit_route_rows_are_registry_driven_and_do_not_create_provider_roster():
    feed = quota_swarm_feed.build(ROOT)
    audit_families = {row["provider_family"] for row in
                      feed["quota_transport_audit"]["routes"]}
    feed_families = {row["provider"] for row in feed["providers"]}
    assert audit_families == feed_families
    assert len(feed["quota_transport_audit"]["routes"]) == sum(
        row["record_count"] for row in feed["providers"])
