"""Evidence-stage contract for the public provider quota feed."""
import csv
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "quota_swarm_feed", ROOT / "scripts/quota_swarm_feed.py")
FEED_BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FEED_BUILDER)
build = FEED_BUILDER.build


def _write_json(root, relative, value):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def test_mapping_alone_does_not_qualify_dispatchability(tmp_path):
    _write_json(tmp_path, "ops/quota/registry.json", {
        "services": [{
            "id": "test.model-a",
            "lane": "model",
            "provider": "TestProvider",
            "metric": "requests",
        }],
    })
    _write_json(tmp_path, "ops/quota/static-service-mappings.json", {
        "provider_families": [{
            "provider_family": "test",
            "mapping_id": "adapter:test",
            "status": "static_roster_link_only",
            "live_account_state": "unknown",
        }],
    })
    mapping_path = tmp_path / "ops/quota/endpoints-db.csv"
    mapping_path.parent.mkdir(parents=True, exist_ok=True)
    with mapping_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["provider", "model", "source", "probe_ok",
                        "endpoint_url", "auth", "quota_record", "limit",
                        "window", "limit_diagnostic"],
        )
        writer.writeheader()
        writer.writerow({
            "provider": "TestProvider",
            "model": "model-a",
            "source": "test-fixture",
            "quota_record": "test.model-a",
        })

    feed = build(tmp_path)
    family = next(p for p in feed["providers"] if p["provider"] == "test")
    record = family["records"][0]
    growth = feed["summary"]["catalogue_growth"]

    assert growth["registered"]["endpoint_models"] == 1
    assert growth["mapped"]["endpoint_models"] == 1
    assert growth["mapped"]["model_quota_records"] == 1
    assert record["catalogue_mapping"]["endpoint_model_count"] == 1
    assert family["service_mapping"]["status"] == "static_roster_link_only"
    assert family["historical_api_verified"] is False
    assert family["verification_state"] == "not_verified"
    assert "historical" in feed["spec"]["verification_semantics"]
    assert record["populated"] is False
    assert growth["dispatchable"]["qualified_routes"] == 0
    assert growth["dispatchable"]["evidence_state"] == (
        "not_proven_by_public_projection")
    assert growth["transacting"]["current_success_receipts"] is None
    assert growth["transacting"]["evidence_state"] == "not_measured"
    assert "separate dated ledger measurement" in growth["transacting"][
        "reason"]
    assert growth["historical"]["api_verified_families"] == 0


def test_openrouter_public_counter_flows_without_changing_denominators(tmp_path):
    unit = "requests/day (dynamic tier; endpoint supplies limit)"
    _write_json(tmp_path, "ops/quota/registry.json", {
        "services": [{
            "id": "openrouter.free_models", "lane": "model",
            "provider": "openrouter", "metric": "free-model daily requests",
            "limit": None, "unit": unit, "window": "daily UTC",
            "reset": "UTC midnight", "source": "https://openrouter.ai/docs",
        }],
    })
    _write_json(tmp_path, "docs/ops/generated/quota-status.json", {
        "schema": "quota.readings.v2",
        "generated_at": "2026-12-10T12:00:00Z",
        "readings": [{
            "resource_id": "openrouter.free_models", "status": "unknown",
            "used": 12, "limit": 50, "remaining": 38, "unit": unit,
            "reset": "UTC midnight", "evidence_status": "confirmed",
            "horizon": "H0", "observed_at": "2026-12-10T12:00:00Z",
            "public_counter": {
                "key": "free_model_daily_requests", "unit": "requests",
                "window": "daily UTC", "reset": "UTC midnight",
                "scope": "credential-selected-key",
                "account_identity_status": "unverified",
            },
        }],
    })

    feed = build(tmp_path)
    record = feed["providers"][0]["records"][0]
    assert record["id"] == "openrouter.free_models"
    assert record["readings"]["used"] == 12
    assert record["readings"]["limit"] == 50
    assert record["readings"]["remaining"] == 38
    assert record["readings"]["unit"] == unit
    assert record["readings"]["public_counter"] == {
        "key": "free_model_daily_requests", "unit": "requests",
        "window": "daily UTC", "reset": "UTC midnight",
        "scope": "credential-selected-key",
        "account_identity_status": "unverified",
    }
    assert record["populated"] is True
    assert feed["summary"]["service_denominators"][
        "authoritative_registry"]["service_rows"] == 1
    assert feed["summary"]["service_denominators"][
        "quota_feed_model_records"] == 1
    assert feed["summary"]["service_denominators"][
        "endpoint_database"]["rows"] == 0
    assert feed["summary"]["catalogue_growth"][
        "dispatchable"]["qualified_routes"] == 0
    assert feed["quota_counter_reconciliation"][
        "public_projection"]["used"] is None


def test_duplicate_usage_keys_keep_axis_metric_unit_and_provenance(tmp_path):
    _write_json(tmp_path, "ops/quota/registry.json", {
        "services": [
            {"id": "test.model-a", "lane": "model",
             "provider": "TestProvider", "metric": "requests"},
            {"id": "jules.model-a", "lane": "model",
             "provider": "Jules", "metric": "requests"},
        ],
    })
    _write_json(tmp_path, "ops/quota/usage-series.json", {
        "axes": {
            "provider": [
                {"key": "jules", "title": "Jules - sessions",
                 "metric": "sessions", "unit": "sessions",
                 "kind": "activity-proxy", "provenance": "desk-feed sessions",
                 "points": [{"t": "2026-12-10T00:00:00Z", "v": 2}]},
                {"key": "jules", "title": "Jules - activities",
                 "metric": "activities", "unit": "activities",
                 "kind": "activity-proxy", "provenance": "desk-feed activities",
                 "points": [{"t": "2026-12-10T00:00:00Z", "v": 5}]},
            ],
            "service": [
                {"key": "test.model-a", "title": "Test requests",
                 "metric": "runs_delta", "unit": "runs/day",
                 "kind": "reconstructed", "provenance": "source runs",
                 "points": [{"t": "2026-12-10T00:00:00Z", "v": 3}]},
                {"key": "test.model-a", "title": "Test duration",
                 "metric": "minutes_est", "unit": "minutes/day",
                 "kind": "estimated", "provenance": "source minutes",
                 "points": [{"t": "2026-12-10T00:00:00Z", "v": 9}]},
            ],
            "events": [
                {"key": "test.model-a", "title": "Test rate-limit events",
                 "metric": "events", "unit": "events",
                 "kind": "event", "provenance": "rate-limit log",
                 "points": [{"t": "2026-12-10T00:00:00Z", "v": 1}]},
            ],
        },
    })

    feed = build(tmp_path)
    records = {
        record["id"]: record
        for family in feed["providers"] for record in family["records"]
    }
    service = records["test.model-a"]
    items = service["usage_series_items"]
    assert [item["metric"] for item in items] == [
        "runs_delta", "minutes_est", "events"]
    assert [item["axis"] for item in items] == ["service", "service", "events"]
    assert [item["unit"] for item in items] == [
        "runs/day", "minutes/day", "events"]
    assert [item["provenance"] for item in items] == [
        "source runs", "source minutes", "rate-limit log"]
    assert [item["series_identity"]["axis"] for item in items] == [
        "service", "service", "events"]
    assert service["usage_series"] == items[0]
    assert service["usage_series"]["metric"] == "runs_delta"
    assert service["populated"] is True

    jules_items = records["jules.model-a"]["usage_series_items"]
    assert [item["metric"] for item in jules_items] == [
        "sessions", "activities"]
    assert [item["unit"] for item in jules_items] == [
        "sessions", "activities"]
    assert [item["axis"] for item in jules_items] == [
        "provider", "provider"]


def test_repository_mapping_metrics_are_independent_of_population():
    root = Path(__file__).resolve().parents[1]
    feed = build(root)
    growth = feed["summary"]["catalogue_growth"]
    registry = json.loads((root / "ops/quota/registry.json").read_text())
    model_ids = {row["id"] for row in registry["services"]
                 if row.get("lane") == "model"}
    endpoint_rows = list(csv.DictReader(
        (root / "ops/quota/endpoints-db.csv").open(
            newline="", encoding="utf-8")))
    registered_pairs = set()
    mapped_pairs = set()
    mapped_by_record = {}
    provider_labels = set()
    for row in endpoint_rows:
        provider = (row.get("provider") or "").strip()
        model = (row.get("model") or "").strip()
        if not provider or not model:
            continue
        pair = (provider, model)
        registered_pairs.add(pair)
        provider_labels.add(provider)
        record_id = (row.get("quota_record") or "").strip()
        if record_id in model_ids:
            mapped_pairs.add(pair)
            mapped_by_record.setdefault(record_id, set()).add(pair)

    assert growth["registered"]["endpoint_models"] > 0
    assert growth["mapped"]["endpoint_models"] > 0
    assert growth["registered"]["endpoint_models"] == len(registered_pairs)
    assert growth["registered"]["endpoint_provider_labels"] == len(
        provider_labels)
    assert growth["mapped"]["endpoint_models"] == len(mapped_pairs)
    assert growth["mapped"]["model_quota_records"] == len(mapped_by_record)
    assert growth["mapped"]["endpoint_models"] <= (
        growth["registered"]["endpoint_models"])
    denominators = feed["summary"]["service_denominators"]
    authoritative = denominators["authoritative_registry"]
    endpoint_db = denominators["endpoint_database"]
    service_ids = {str(row.get("id")).strip()
                   for row in registry["services"] if row.get("id")}
    assert authoritative["source"] == "ops/quota/registry.json"
    assert authoritative["service_rows"] == len(registry["services"])
    assert authoritative["unique_service_ids"] == len(service_ids)
    assert authoritative["owner_corrected_registry_count"] == 172
    assert authoritative["owner_reference_floor"] == 172  # v1 compatibility alias
    assert authoritative["row_delta_vs_owner_corrected_count"] == 1
    assert authoritative["unique_id_delta_vs_owner_corrected_count"] == 1
    assert authoritative["row_delta_vs_floor"] == 1
    assert authoritative["unique_id_delta_vs_floor"] == 1
    assert authoritative["service_rows"] == 173
    assert authoritative["unique_service_ids"] == 173
    assert "delta +1 rows / +1 IDs" in authoritative["reconciliation_note"]
    assert denominators["quota_feed_model_records"] == len(model_ids) == 99
    assert endpoint_db["source"] == "ops/quota/endpoints-db.csv"
    assert endpoint_db["rows"] == len(endpoint_rows) == 9588
    assert endpoint_db["provider_labels"] == len(provider_labels) == 67
    assert endpoint_db["unique_endpoint_model_pairs"] == len(registered_pairs)
    record_by_id = {
        record["id"]: record
        for provider in feed["providers"] for record in provider["records"]
    }
    for record_id in ("gemini.api_free", "g4f.geminipro",
                      "openrouter.free_models", "g4f.openrouterfree"):
        assert record_by_id[record_id]["catalogue_mapping"][
            "endpoint_model_count"] == len(mapped_by_record[record_id])
    for family in ("agentrouter", "unorouter"):
        provider = next(p for p in feed["providers"]
                        if p["provider"] == family)
        assert provider["service_mapping"]["status"] == (
            "static_roster_link_only")
        assert provider["service_mapping"]["evidence"]
    assert growth["dispatchable"]["qualified_routes"] == 0
    assert growth["historical"]["api_verified_families"] == (
        feed["summary"]["live_verified_families"])
    assert feed["summary"]["records_populated"] == sum(
        record["populated"] for provider in feed["providers"]
        for record in provider["records"])


def test_fresh_measurements_and_historical_operations_keep_dates_and_scopes():
    feed = build(Path(__file__).resolve().parents[1])
    summary = feed["summary"]
    evidence = summary["activity_evidence"]
    fresh = evidence["fresh_measurement_epoch"]
    ledger = fresh["activity"]["inference_ledger_run"]

    assert fresh["epoch_at"] == "2026-12-09T19:22:04Z"
    assert fresh["source"]["path"] == (
        "docs/ops/flywheel-comms/channels/enrollment-activation-growth.jsonl")
    assert fresh["source"]["url"].endswith("enrollment-activation-growth.jsonl#L2")
    assert fresh["source"]["receipt_url"].endswith(
        "enrollment-activation-growth.jsonl#L3")
    assert fresh["quota_model_records"] == 99
    assert fresh["providers"] == 97
    assert fresh["remaining_nonnull_records"] == 0
    assert fresh["fresh_quota_qualified_routes"] == 0
    assert ledger["id"] == "48193600138"
    assert ledger["at"] == "2026-12-09T00:13:00Z"
    assert ledger["measured_calls_prior_24h"] == 0
    assert ledger["recent_ok_providers"] == 0
    assert ledger["url"].endswith("/actions/runs/48193600138")
    assert fresh["activity"]["epoch_calls"] == {
        "activation": 0, "enrollment": 0, "inference": 0}
    assert fresh["spend"] == {"amount": 0, "currency": "USD"}
    dispatchable = summary["catalogue_growth"]["dispatchable"]
    assert dispatchable["qualified_routes"] == 0
    assert dispatchable["evidence_as_of"] == fresh["epoch_at"]
    assert "fleet counts" in dispatchable["meaning"]

    snapshots = {row["id"]: row
                 for row in evidence["historical_operational_snapshots"]}
    nov18 = snapshots["owner-reported-active-endpoints"]
    assert nov18["snapshot_at"] == "2026-11-18T10:29:48Z"
    assert nov18["active_endpoints_reported"] == "80+"
    assert nov18["wired_endpoints_context"] == 89
    assert nov18["source"]["url"].endswith("issuecomment-6975871317")
    nov26 = snapshots["issue-5587-ledger-snapshot"]
    assert nov26["snapshot_at"] == "2026-11-26T21:15:33Z"
    assert nov26["endpoint_rows"] == nov26["on_duty_denominator"] == 9589
    assert nov26["provider_classes"] == 68
    assert nov26["wired_endpoints"] == 89
    assert nov26["fired_endpoints"] == 18
    assert nov26["activated_endpoints"] == 1
    assert nov26["activated_provider"] == "Baseten"
    assert nov26["agent_loop_proven_arms"] == 4
    assert nov26["on_duty_endpoints"] == 1
    assert nov26["source"]["url"].endswith("issuecomment-7203548241")

    denominators = summary["service_denominators"]
    assert denominators["authoritative_registry"]["service_rows"] == 173
    assert denominators["quota_feed_model_records"] == 99
    assert denominators["endpoint_database"]["rows"] == 9588
    assert denominators["endpoint_database"]["provider_labels"] == 67
