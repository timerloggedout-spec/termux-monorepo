import hashlib
import json

import pytest

from scripts.provider_catalog_competition import populate, populate_population


def test_populate_writes_both_catalogues_from_one_v5_snapshot(tmp_path):
    source = tmp_path / "incumbent-source.json"
    output = tmp_path / "catalogues"
    source_bytes = (
        b'{"schema":"provider-model-catalog/v5","observed_at":"2026-11-21T00:00:00Z",'
        b'"providers":["fixture"],"provider_observations":{"fixture":{"status":"observed"}},"models":[{"provider":"fixture","id":"model-a",'
        b'"pricing":{"prompt":"0.0001"}}]}'
    )
    source.write_bytes(source_bytes)

    manifest = populate(source, output)

    incumbent_bytes = (output / "incumbent-v5.json").read_bytes()
    inspired = json.loads((output / "vultr-inspired-v1.json").read_text(encoding="utf-8"))
    stored_manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))

    assert incumbent_bytes == source_bytes
    assert inspired["catalogue"] == "VultrInspired"
    assert inspired["models"][0]["id"] == "model-a"
    assert inspired["provider_observations"] == {"fixture": {"status": "observed"}}
    assert manifest == stored_manifest
    assert manifest["source_sha256"] == hashlib.sha256(source_bytes).hexdigest()
    assert [variant["catalogue"] for variant in manifest["variants"]] == [
        "Incumbent", "VultrInspired"
    ]
    assert manifest["execution"]["network_requests"] == 0


def test_populate_rejects_non_v5_input(tmp_path):
    source = tmp_path / "wrong.json"
    source.write_text('{"schema":"other"}', encoding="utf-8")

    with pytest.raises(ValueError, match="unsupported_incumbent_schema"):
        populate(source, tmp_path / "output")


def test_populate_full_pool_variants_from_population_v1(tmp_path):
    source = tmp_path / "population.json"
    output = tmp_path / "full-pool"
    source.write_text(json.dumps({
        "schema": "provider-model-population/v1",
        "population_version": "1.0.0",
        "provider_candidates": [{"provider_id": "g4f-endpoint-universe:alpha", "source_provider_id": "Alpha"}],
        "model_candidates": [{"candidate_id": "c1", "provider_id": "g4f-endpoint-universe:alpha",
            "source_provider_id": "Alpha", "model_id": "m1",
            "sources": ["g4f-endpoint-universe"], "evidence_classes": ["ENUMERATED_CANDIDATE"],
            "source_details": [{"source": "g4f-endpoint-universe", "evidence_class": "ENUMERATED_CANDIDATE"}],
            "runtime_eligible": False, "inference_admitted": False}],
        "source_benchmarks": {"g4f_endpoint_universe": {"pairs_total": 1}},
        "pool_counts": {"distinct_model_candidates": 1, "inference_admitted_candidates": 0}
    }), encoding="utf-8")
    manifest = populate_population(source, output)
    incumbent = (output / "incumbent-full-pool-v1.json").read_bytes()
    inspired = json.loads((output / "vultr-inspired-full-pool-v2.json").read_text(encoding="utf-8"))
    assert incumbent == source.read_bytes()
    assert inspired["catalogue"] == "VultrInspired"
    assert inspired["models"][0]["id"] == "m1"
    assert inspired["models"][0]["provider_id"] == "g4f-endpoint-universe:alpha"
    assert inspired["models"][0]["identity"] == {
        "candidate_id": "c1", "provider_id": "g4f-endpoint-universe:alpha",
        "source_provider_id": "Alpha",
    }
    assert inspired["models"][0]["lifecycle"]["inference_admitted"] is False
    assert manifest["variants"][0]["model_count"] == 1
    assert manifest["variants"][1]["model_count"] == 1
    assert manifest["execution"]["network_requests"] == 0


def test_full_pool_projection_rejects_unresolved_provider_reference():
    from scripts.provider_model_catalog_vultr_inspired import normalize_population

    population = {
        "schema": "provider-model-population/v1",
        "provider_candidates": [{"provider_id": "g4f:alpha", "source_provider_id": "Alpha"}],
        "model_candidates": [{"provider_id": "g4f:missing", "source_provider_id": "Missing",
                             "model_id": "m1"}],
    }
    with pytest.raises(ValueError, match="unresolved_provider_candidate"):
        normalize_population(population)


def test_full_pool_projection_rejects_mismatched_provider_source_identity():
    from scripts.provider_model_catalog_vultr_inspired import normalize_population

    population = {
        "schema": "provider-model-population/v1",
        "provider_candidates": [{
            "provider_id": "g4f:alpha",
            "source_provider_id": "Alpha",
        }],
        "model_candidates": [{
            "provider_id": "g4f:alpha",
            "source_provider_id": "Beta",
            "model_id": "m1",
        }],
    }
    with pytest.raises(ValueError, match="provider_source_identity_mismatch"):
        normalize_population(population)


def test_full_pool_projection_rejects_provider_candidates_without_source_identity():
    from scripts.provider_model_catalog_vultr_inspired import normalize_population

    with pytest.raises(ValueError, match="invalid_population_providers"):
        normalize_population({
            "schema": "provider-model-population/v1",
            "provider_candidates": [{"provider_id": "g4f:alpha"}],
            "model_candidates": [],
        })


def test_failed_paired_publication_removes_stale_manifest_for_both_modes(tmp_path, monkeypatch):
    import scripts.provider_catalog_competition as competition

    v5_source = tmp_path / "incumbent-v5.json"
    v5_source.write_text(json.dumps({
        "schema": "provider-model-catalog/v5",
        "models": [{"provider": "fixture", "id": "model-a"}],
    }), encoding="utf-8")
    population_source = tmp_path / "population.json"
    population_source.write_text(json.dumps({
        "schema": "provider-model-population/v1",
        "provider_candidates": [{"provider_id": "g4f:fixture", "source_provider_id": "fixture"}],
        "model_candidates": [{"candidate_id": "c1", "provider_id": "g4f:fixture",
            "source_provider_id": "fixture", "model_id": "model-a",
            "sources": ["fixture"], "evidence_classes": ["ENUMERATED_CANDIDATE"],
            "source_details": [], "runtime_eligible": False, "inference_admitted": False}],
        "pool_counts": {"distinct_model_candidates": 1},
    }), encoding="utf-8")

    original_replace = competition.os.replace
    for mode, source in (("v5", v5_source), ("population", population_source)):
        output = tmp_path / mode
        output.mkdir()
        manifest = output / "manifest.json"
        manifest.write_text('{"generation":"stale"}', encoding="utf-8")
        calls = 0

        def fail_during_data_publish(source_path, destination_path):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise OSError("injected_publish_failure")
            return original_replace(source_path, destination_path)

        monkeypatch.setattr(competition.os, "replace", fail_during_data_publish)
        with pytest.raises(OSError, match="injected_publish_failure"):
            if mode == "v5":
                populate(source, output)
            else:
                populate_population(source, output)
        assert not manifest.exists()
        monkeypatch.setattr(competition.os, "replace", original_replace)


def test_bundle_staging_failure_cleans_partial_temp_file(tmp_path, monkeypatch):
    import scripts.provider_catalog_competition as competition

    output = tmp_path / "bundle"
    output.mkdir()
    manifest = output / "manifest.json"
    manifest.write_text('{"generation":"previous"}', encoding="utf-8")

    def fail_fsync(_descriptor):
        raise OSError("injected_staging_fsync_failure")

    monkeypatch.setattr(competition.os, "fsync", fail_fsync)
    with pytest.raises(OSError, match="injected_staging_fsync_failure"):
        competition._atomic_write_bundle({
            output / "incumbent.json": b'{"models":[]}',
            manifest: b'{"generation":"new"}',
        }, manifest)

    assert list(output.glob(".provider-catalog-bundle-*.tmp")) == []
    assert manifest.read_text(encoding="utf-8") == '{"generation":"previous"}'
