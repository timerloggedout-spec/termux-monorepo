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
    assert growth["historical"]["api_verified_families"] == 0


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
    assert authoritative["owner_reference_floor"] == 172
    assert authoritative["row_delta_vs_floor"] == (
        len(registry["services"]) - 172)
    assert authoritative["unique_id_delta_vs_floor"] == len(service_ids) - 172
    assert authoritative["service_rows"] == 173
    assert authoritative["unique_service_ids"] == 173
    assert authoritative["row_delta_vs_floor"] == 1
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
