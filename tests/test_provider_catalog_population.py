import pytest
from scripts.provider_catalog_population import compile_population

def sources():
    return (
        {"schema":"desk-feed/v1.3","dispatch":{"provider_catalog":{
            "inference_only":{"class":"inference-only","model_records":2,
                "distinct_providers":["native-a","g4f/Alpha"],"registry_ids":["a","b"],
                "provider_classes":{"proven":{"providers":["native-a"]}}},
            "endpoint_census":{"verified_floor":7341,"counted_at":"2026-11-01","sources":{"catalog":{"models":20}}}
        }}},
        {"services":[{"id":"native-a.model","provider":"native-a","lane":"model"},
                     {"id":"github.ci","provider":"github","lane":"ci"}]},
        {"schema_version":"g4f-working-catalog-v1","summary":{"models_catalogued":2},
         "providers":[{"id":"Alpha","runtime_eligible":False,"evidence_class":"REFERENCE_ONLY",
             "model_count":2,"models":["m1","m2"],"working_models":[{"model":"m1","type":"text"}]}]},
        {"schema":"g4f-endpoint-universe/v1","g4f_version":"8.8.16","providers_total":1,
         "pairs_total":2,"counts_by_source":{"both":1,"upstream-g4f":1},
         "pairs":[{"provider":"Alpha","model":"m1","source":"both"},
                  {"provider":"Alpha","model":"m3","source":"upstream-g4f"}]},
    )

def test_full_pool_layers_and_evidence_classes():
    p=compile_population(*sources()); b=p["source_benchmarks"]
    assert b["quota_service_registry"]["service_records"] == 2
    assert b["dispatch_model_bench"]["model_records"] == 2
    assert b["g4f_working_catalog"]["providers"] == 1
    assert b["g4f_working_catalog"]["distinct_model_pairs"] == 2
    assert b["g4f_working_catalog"]["reported_working_pairs"] == 1
    assert b["g4f_endpoint_universe"]["pairs_total"] == 2
    assert b["historical_actions_verified_endpoint_floor"]["count"] == 7341
    assert p["pool_counts"]["distinct_model_candidates"] == 4
    assert p["pool_counts"]["inference_admitted_candidates"] == 0

def test_provider_model_candidates_keep_source_scoped_identity():
    p=compile_population(*sources())
    universe = next(x for x in p["model_candidates"]
                    if x["model_id"] == "m1" and x["provider_id"] == "g4f-endpoint-universe:alpha")
    catalog = next(x for x in p["model_candidates"]
                   if x["model_id"] == "m1" and x["provider_id"] == "g4f-working-catalog:alpha")
    assert universe["sources"] == ["g4f-endpoint-universe"]
    assert catalog["sources"] == ["g4f-working-catalog", "g4f-working-probe-summary"]
    assert universe["candidate_id"] != catalog["candidate_id"]
    assert universe["source_provider_id"] == catalog["source_provider_id"] == "Alpha"
    provider_ids = {x["provider_id"] for x in p["provider_candidates"]}
    assert universe["provider_id"] in provider_ids
    assert catalog["provider_id"] in provider_ids
    assert "ENUMERATED_CANDIDATE" in universe["evidence_classes"]
    assert catalog["runtime_eligible"] is False and catalog["inference_admitted"] is False


def test_same_source_casefolded_provider_pairs_deduplicate():
    desk, quota, catalog, universe = sources()
    universe["pairs"].extend([
        {"provider": "Alpha", "model": "m1", "source": "both"},
        {"provider": "alpha", "model": "m1", "source": "upstream-g4f"},
        {"provider": "alpha", "model": "m4", "source": "upstream-g4f"},
    ])
    universe["pairs_total"] = len(universe["pairs"])
    p = compile_population(desk, quota, catalog, universe)
    matches = [x for x in p["model_candidates"]
               if x["provider_id"] == "g4f-endpoint-universe:alpha" and x["model_id"] == "m1"]
    assert len(matches) == 1
    assert len(matches[0]["source_details"]) == 2
    casefolded = next(x for x in p["model_candidates"]
                      if x["provider_id"] == "g4f-endpoint-universe:alpha" and x["model_id"] == "m4")
    provider = next(x for x in p["provider_candidates"]
                    if x["provider_id"] == "g4f-endpoint-universe:alpha")
    assert casefolded["source_provider_id"] == provider["source_provider_id"] == "Alpha"


def test_source_provider_candidates_preserve_original_ids():
    p = compile_population(*sources())
    row = next(x for x in p["provider_candidates"]
               if x["provider_id"] == "g4f-working-catalog:alpha")
    assert row["source_provider_id"] == "Alpha"
    assert row["identity_key"] == "alpha"

def test_rejects_universe_count_mismatch():
    desk, quota, catalog, universe=sources(); universe["pairs_total"]=99
    with pytest.raises(ValueError,match="g4f_universe_pair_count_mismatch"):
        compile_population(desk,quota,catalog,universe)

def test_rejects_unknown_catalog_schema():
    desk, quota, catalog, universe=sources(); catalog["schema_version"]="other"
    with pytest.raises(ValueError,match="unsupported_g4f_catalog_schema"):
        compile_population(desk,quota,catalog,universe)


def test_empty_source_provider_identifiers_are_skipped_safely():
    desk, quota, catalog, universe = sources()
    universe["pairs"].extend([
        {"provider": "", "model": "empty-provider", "source": "upstream-g4f"},
        {"provider": "   ", "model": "blank-provider", "source": "fork-g4f"},
    ])
    universe["pairs_total"] = len(universe["pairs"])

    population = compile_population(desk, quota, catalog, universe)

    assert not any(row["model_id"] in {"empty-provider", "blank-provider"}
                   for row in population["model_candidates"])
    assert not any(row["provider_id"] == "g4f-endpoint-universe:"
                   for row in population["provider_candidates"])
    assert population["pool_counts"]["g4f_universe_candidates"] == 2


def test_bundle_staging_failure_cleans_partial_temp_file(tmp_path, monkeypatch):
    import scripts.provider_catalog_population as population_compiler

    output = tmp_path / "bundle"
    output.mkdir()
    manifest = output / "manifest.json"
    manifest.write_text('{"generation":"previous"}', encoding="utf-8")

    def fail_fsync(_descriptor):
        raise OSError("injected_staging_fsync_failure")

    monkeypatch.setattr(population_compiler.os, "fsync", fail_fsync)
    with pytest.raises(OSError, match="injected_staging_fsync_failure"):
        population_compiler._write_bundle({
            output / "population-v1.json": b'{"schema":"provider-model-population/v1"}',
            manifest: b'{"generation":"new"}',
        }, manifest)

    assert list(output.glob(".provider-pool-bundle-*.tmp")) == []
    assert manifest.read_text(encoding="utf-8") == '{"generation":"previous"}'
