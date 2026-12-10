"""Evidence-stage contract for the public provider quota feed."""
import csv
import importlib.util
import json
from pathlib import Path
from datetime import datetime, timedelta, timezone

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "quota_swarm_feed", ROOT / "scripts/quota_swarm_feed.py")
FEED_BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(FEED_BUILDER)
build = FEED_BUILDER.build
from scripts.ops.provider_quota_attestation import mapping_sha256
from scripts.provider_quota_scope import credential_scope_ref
from tests.provider_quota_attestation_test_support import sign_records


def _write_json(root, relative, value):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def _counter_fixture_root(root, unit):
    _write_json(root, "ops/quota/registry.json", {"services": [
        {"id": "openrouter.free_models", "lane": "model",
         "provider": "openrouter", "metric": "free-model daily requests",
         "limit": None, "documented_tier_limit": "50/day", "unit": unit,
         "window": "daily UTC", "reset": "UTC midnight",
         "source": "https://openrouter.ai/docs"},
        {"id": "openrouter.key", "lane": "model-observation",
         "provider": "openrouter",
         "live": "GET https://openrouter.ai/api/v1/key"},
    ]})
    endpoint_path = root / "ops/quota/endpoints-db.csv"
    endpoint_path.parent.mkdir(parents=True, exist_ok=True)
    endpoint_path.write_text(
        "provider,model,source,probe_ok,endpoint_url,auth,quota_record,"
        "limit,window,limit_diagnostic\n", encoding="utf-8")
    _write_json(root, "ops/telemetry/integration-observability-index.json", {})


def _write_signed_key_counter(root, *, now=None, used=12, limit=73,
                              valid_until=None, source=None,
                              scope="credential-key-daily",
                              account_ref=None):
    now = now or datetime.now(timezone.utc)
    start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    credential_ref = credential_scope_ref("synthetic-openrouter-test-key")
    valid_until = valid_until or (now + timedelta(minutes=5))
    record = {
        "record_type": "provider-key-counter/v1",
        "provider": "openrouter", "service_id": "openrouter.key",
        "account_identity_status": "unverified",
        "account_or_project_ref": account_ref,
        "credential_scope_algorithm": "hmac-sha256-v1",
        "credential_scope_ref": credential_ref,
        "observed_at": now.isoformat().replace("+00:00", "Z"),
        "valid_until": valid_until.isoformat().replace("+00:00", "Z"),
        "source": source or {
            "type": "provider-origin", "provider": "openrouter",
            "ref": "https://openrouter.ai/api/v1/key",
            "origin_host": "openrouter.ai", "method": "GET",
            "read_only": True, "status_code": 200,
            "response_sha256": "a" * 64,
        },
        "counter_observation": {
            "key": "free_model_daily_requests", "used": used,
            "limit": limit, "remaining": limit - used, "unit": "requests",
            "scope": scope,
            "window_start": start.isoformat().replace("+00:00", "Z"),
            "window_end": end.isoformat().replace("+00:00", "Z"),
            "local_ledger": {
                "coverage": "incomplete",
                "account_use_scope": "credential-scope",
                "credential_scope_ref": credential_ref,
                "sources": [],
            },
        },
    }
    _write_json(root, "ops/quota/provider-quota-proof.json",
                sign_records([record], mapping_digests=mapping_sha256(root)))
    return credential_ref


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


def test_unsigned_openrouter_status_counter_is_ignored(tmp_path):
    unit = "requests/day (dynamic tier; endpoint supplies limit)"
    _counter_fixture_root(tmp_path, unit)
    _write_json(tmp_path, "docs/ops/generated/quota-status.json", {
        "schema": "quota.readings.v2",
        "generated_at": "2026-12-10T12:00:00Z",
        "readings": [{
            "resource_id": "openrouter.free_models", "status": "confirmed",
            "used": 12, "limit": 50, "remaining": 38, "unit": unit,
            "reset": "UTC midnight", "evidence_status": "confirmed",
            "horizon": "H0", "observed_at": "2026-12-10T12:00:00Z",
            "public_counter": {
                "key": "free_model_daily_requests", "unit": "requests",
                "window": "daily UTC", "reset": "UTC midnight",
                "scope": "credential-selected-key",
                "account_identity_status": "unverified",
            },
            "account_ref": "PRIVATE-ACCOUNT-CANARY",
            "api_key": "PRIVATE-KEY-CANARY",
        }],
    })

    feed = build(tmp_path)
    record = feed["providers"][0]["records"][0]
    assert record["id"] == "openrouter.free_models"
    assert record["limit"] is None
    assert record["readings"]["status"] == "missing"
    assert record["readings"]["used"] is None
    assert record["readings"]["limit"] is None
    assert record["readings"]["remaining"] is None
    assert record["readings"]["public_counter"] is None
    assert record["readings"]["observed_at"] is None
    assert record["populated"] is False
    serialized = json.dumps(feed)
    assert "PRIVATE-ACCOUNT-CANARY" not in serialized
    assert "PRIVATE-KEY-CANARY" not in serialized
    assert feed["quota_counter_reconciliation"]["public_projection"][
        "status"] == "missing"
    assert feed["summary"]["service_denominators"][
        "authoritative_registry"]["service_rows"] == 2
    assert feed["summary"]["service_denominators"][
        "quota_feed_model_records"] == 1
    assert feed["summary"]["service_denominators"][
        "endpoint_database"]["rows"] == 0
    assert feed["summary"]["catalogue_growth"][
        "dispatchable"]["qualified_routes"] == 0


def test_verified_public_handoff_flows_without_changing_denominators(tmp_path):
    unit = "requests/day (dynamic tier; endpoint supplies limit)"
    _counter_fixture_root(tmp_path, unit)
    now = datetime.now(timezone.utc)
    credential_ref = _write_signed_key_counter(tmp_path, now=now)
    _write_json(tmp_path, "docs/ops/generated/quota-status.json", {
        "schema": "quota.readings.v2", "generated_at": now.isoformat(),
        "readings": [{
            "resource_id": "openrouter.free_models", "status": "unknown",
            "used": 41, "limit": 50, "remaining": 9,
            "unit": unit, "public_counter": {"scope": "forged"},
        }],
    })

    feed = build(tmp_path)
    record = feed["providers"][0]["records"][0]
    reading = record["readings"]
    assert record["id"] == "openrouter.free_models"
    assert record["limit"] is None  # static 50/day cap is not the live counter
    assert (reading["used"], reading["limit"], reading["remaining"]) == (
        12, 73, 61)
    assert reading["unit"] == "requests"
    assert reading["status"] == "fresh"
    assert reading["window_start"].endswith("T00:00:00Z")
    assert reading["window_end"].endswith("T00:00:00Z")
    assert reading["valid_until"] > reading["observed_at"]
    assert reading["public_counter"] == {
        "key": "free_model_daily_requests", "unit": "requests",
        "window": "daily UTC", "reset": "UTC midnight",
        "scope": "credential-selected-key",
        "account_identity_status": "unverified",
    }
    assert reading["source"] == {
        "endpoint": "https://openrouter.ai/api/v1/key",
        "method": "GET", "read_only": True,
    }
    assert record["populated"] is True
    comparison = feed["quota_counter_reconciliation"]["comparison"]
    assert comparison["status"] == "not_comparable"
    assert "used" not in comparison["provider_observation"]
    assert feed["summary"]["service_denominators"][
        "authoritative_registry"]["service_rows"] == 2
    assert feed["summary"]["service_denominators"][
        "quota_feed_model_records"] == 1
    assert feed["summary"]["service_denominators"][
        "endpoint_database"]["rows"] == 0
    serialized = json.dumps(feed)
    assert credential_ref not in serialized
    assert "synthetic-openrouter-test-key" not in serialized
    assert "a" * 64 not in serialized
    assert "PRIVATE-KEY-CANARY" not in serialized
    assert "PRIVATE-ACCOUNT-CANARY" not in serialized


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
