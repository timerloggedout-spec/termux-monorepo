import importlib.util
import json
from pathlib import Path


SCRIPT = Path("experiments/doe/util-1-provider-rotation/scripts/util1_auditor.py")


def load_auditor():
    spec = importlib.util.spec_from_file_location("util1_auditor_under_test", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_agentrouter_dispatch_projection_preserves_identity_and_provider_metrics(tmp_path):
    auditor = load_auditor()
    auditor.ROOT = tmp_path
    auditor.FEED = tmp_path / "desk-feed.json"
    auditor.REG = tmp_path / "registry.json"
    auditor.OUT = tmp_path / "records"
    auditor.REG.write_text(json.dumps({"services": [{"provider": "agentrouter"}]}))
    auditor.FEED.write_text(json.dumps({
        "dispatches": [{
            "id": "entry-42",
            "provider": "agentrouter",
            "selection_reason": "approved rotation",
            "ts": "2026-11-05T12:00:00Z",
            "model_id": "account-pool/model-alpha",
            "protocol": "openai-compatible",
            "workflow_id": "provider-inference",
            "run_id": "123456789",
            "run_attempt": 2,
            "temporal_workflow_id": "temporal-abc",
            "request_id": "req-abc",
            "doe_campaign_id": "util-1-provider-rotation",
            "experiment_instance_key": "agentrouter/model-alpha",
            "instance_key": "challenge-entries-manager/d1-study/abc123",
            "input_tokens": 120,
            "output_tokens": 45,
            "total_tokens": 165,
            "quota_tokens": 165,
            "usage_cost": 0.001,
            "latency_ms": 840,
            "time_to_first_token_ms": 190,
            "tokens_per_second": 53.5,
            "provider_metrics": {
                "cache_read_tokens": {
                    "value": 64,
                    "unit": "tokens",
                    "source_timestamp": "2026-11-05T12:00:00.120Z"
                },
                "queue_wait_ms": 17,
                "authorization_header": {"value": 1},
                "raw_response_body": {"value": 1},
                "unsafe_text_metric": "must-not-be-copied",
                "non_finite_metric": {"value": float("nan")}
            }
        }]
    }))

    assert auditor.main() == 0
    record = json.loads((auditor.OUT / "latest-audit.json").read_text())["scored"][0]
    assert record["model_id"] == "account-pool/model-alpha"
    assert record["protocol"] == "openai-compatible"
    assert record["workflow_id"] == "provider-inference"
    assert record["run_id"] == "123456789"
    assert record["run_attempt"] == 2
    assert record["temporal_workflow_id"] == "temporal-abc"
    assert record["request_id"] == "req-abc"
    assert record["doe_campaign_id"] == "util-1-provider-rotation"
    assert record["experiment_instance_key"] == "agentrouter/model-alpha"
    assert record["instance_key"] == "challenge-entries-manager/d1-study/abc123"
    assert record["usage"]["input_tokens"] == 120
    assert record["usage"]["quota_tokens"] == 165
    assert record["usage"]["latency_ms"] == 840
    assert record["provider_metrics"]["cache_read_tokens"] == {
        "value": 64,
        "unit": "tokens",
        "provenance": "provider_reported",
        "source_timestamp": "2026-11-05T12:00:00.120Z",
    }
    assert record["provider_metrics"]["queue_wait_ms"]["value"] == 17
    assert "authorization_header" not in record["provider_metrics"]
    assert "raw_response_body" not in record["provider_metrics"]
    assert "unsafe_text_metric" not in record["provider_metrics"]
    assert "non_finite_metric" not in record["provider_metrics"]


def test_deepseek_routes_share_one_member_from_quota_crosswalk_and_keep_provenance(tmp_path):
    auditor = load_auditor()
    auditor.ROOT = tmp_path
    auditor.FEED = tmp_path / "desk-feed.json"
    auditor.REG = tmp_path / "registry.json"
    auditor.OUT = tmp_path / "records"
    quota_dir = tmp_path / "ops" / "quota"
    quota_dir.mkdir(parents=True)
    (quota_dir / "endpoint-mappings.csv").write_text(
        "provider,model,source,probe,quota_record,limit,window,limit_diagnostic\n"
        "DeepSeek,deepseek-chat,both,,deepseek.api,,,,\n"
        "DeepSeek,deepseek-r1,both,,deepseek.api,,,,\n"
        "DeepSeek,deepseek-v3,upstream-g4f,,deepseek.api,,,,\n"
    )
    (quota_dir / "endpoints-db.csv").write_text(
        "provider,model,source,probe_ok,endpoint_url,auth,quota_record,limit,window,limit_diagnostic\n"
        "DeepSeek,deepseek-chat,both,False,https://chat.deepseek.com,none,g4f.deepseek,,unknown,upstream-enforced\n"
        "DeepSeek,deepseek-r1,both,False,https://chat.deepseek.com,none,g4f.deepseek,,unknown,upstream-enforced\n"
        "DeepSeek,deepseek-v3,upstream-g4f,False,https://chat.deepseek.com,none,g4f.deepseek,,unknown,upstream-enforced\n"
    )
    services = [
        {
            "id": "deepseek.api", "provider": "DeepSeek", "lane": "model",
            "metric": "Direct DeepSeek API inference", "live": "provider route",
            "source": "direct-api-evidence", "limit": None,
            "limit_diagnostic": {"class": "unrecorded"}, "reset": "not established",
            "unit": "requests/tokens (NOT ESTABLISHED)", "window": "provider-side",
            "zone": "UTC",
        },
        {
            "id": "g4f.deepseek", "provider": "g4f/DeepSeek", "lane": "model",
            "metric": "g4f DeepSeek free/no-auth quota", "live": "REFERENCE_ONLY; runtime_eligible=false",
            "source": "g4f-source", "limit": None,
            "limit_diagnostic": {"class": "upstream-enforced"}, "reset": "unknown",
            "unit": "unmetered / unknown", "window": "unknown", "zone": "UTC",
        },
        {
            "id": "deepseek.build_dispatch", "provider": "github", "lane": "ci",
            "metric": "deepseek-ci and deepseek-termux-agent dispatches",
            "live": "Actions workflow dispatch plus device route", "source": "build-route-evidence",
            "limit": None, "limit_diagnostic": {"class": "not-a-quota"},
            "reset": "monthly (Actions)", "unit": "dispatches",
            "window": "Actions minutes plus device availability", "zone": "UTC",
        },
        {"id": "github.other", "provider": "github", "lane": "ci", "metric": "other GitHub route"},
    ]
    auditor.REG.write_text(json.dumps({"schema": "quota.registry.v2", "services": services}))
    dispatches = [
        {
            "id": "direct-api", "provider": "DeepSeek", "service_id": "deepseek.api",
            "selection_reason": "rotation", "ts": "2026-12-09T10:00:00Z",
            "model_id": "deepseek-chat", "workflow_id": "provider-inference",
            "run_id": "run-api", "run_attempt": 1,
        },
        {
            "id": "g4f-route", "provider": "g4f/DeepSeek", "service_id": "g4f.deepseek",
            "selection_reason": "reference route", "ts": "2026-12-09T10:01:00Z",
            "model_id": "deepseek-r1", "workflow_id": "g4f-observation",
            "run_id": "run-g4f", "run_attempt": 2,
        },
        {
            "id": "build-dispatch", "provider": "github",
            "service_id": "deepseek.build_dispatch",
            "selection_reason": "build arm", "ts": "2026-12-09T10:02:00Z",
            "model_id": "deepseek-ci-review", "workflow_id": "deepseek-ci.yml",
            "run_id": "run-build", "run_attempt": 3,
        },
    ]
    auditor.FEED.write_text(json.dumps({"dispatches": dispatches}))

    assert auditor.bench() == ["DeepSeek", "github"]
    assert auditor.main() == 0
    audit = json.loads((auditor.OUT / "latest-audit.json").read_text())
    summary = audit["summary"]
    assert summary["bench_size"] == summary["provider_pool"]["member_count"] == 2
    assert summary["provider_pool"]["member_ids"].count("DeepSeek") == 1
    routes = {
        route["service_id"]: route
        for route in summary["provider_pool"]["route_metadata"]["DeepSeek"]
    }
    assert set(routes) == {"deepseek.api", "g4f.deepseek"}
    assert routes["deepseek.api"]["identity_mapping"]["source_files"] == [
        "ops/quota/endpoint-mappings.csv"
    ]
    assert routes["g4f.deepseek"]["registry_provider"] == "g4f/DeepSeek"
    assert routes["g4f.deepseek"]["identity_mapping"]["source_files"] == [
        "ops/quota/endpoints-db.csv"
    ]
    assert routes["g4f.deepseek"]["identity_mapping"]["canonical_provider"] == "DeepSeek"
    assert "runtime_eligible=false" in routes["g4f.deepseek"]["live"]
    assert routes["g4f.deepseek"]["limit_diagnostic"] == {"class": "upstream-enforced"}

    by_id = {record["unit"]: record for record in audit["scored"]}
    expected = {
        "direct-api": ("DeepSeek", "deepseek.api", "run-api"),
        "g4f-route": ("g4f/DeepSeek", "g4f.deepseek", "run-g4f"),
        "build-dispatch": ("github", "deepseek.build_dispatch", "run-build"),
    }
    for unit, (raw_provider, route_id, run_id) in expected.items():
        record = by_id[unit]
        assert record["provider"] == raw_provider
        assert record["provider_route_id"] == route_id
        assert record["provider_member_basis"] == "service_id"
        assert record["run_id"] == run_id
        assert record["in_registry"] is True
    assert by_id["direct-api"]["provider_member"] == "DeepSeek"
    assert by_id["g4f-route"]["provider_member"] == "DeepSeek"
    assert by_id["build-dispatch"]["provider_member"] == "github"
    assert by_id["direct-api"]["provider_member_mapping"]["source_files"] == [
        "ops/quota/endpoint-mappings.csv"
    ]
    assert by_id["g4f-route"]["provider_member_mapping"]["source_files"] == [
        "ops/quota/endpoints-db.csv"
    ]
    assert "provider_member_mapping" not in by_id["build-dispatch"]
    assert by_id["direct-api"]["route_provenance"]["service_id"] == "deepseek.api"
    assert by_id["g4f-route"]["route_provenance"]["service_id"] == "g4f.deepseek"
    assert by_id["build-dispatch"]["route_provenance"]["workflow_id"] == "deepseek-ci.yml"


def test_unmapped_deepseek_named_routes_keep_registered_provider_identity(tmp_path):
    auditor = load_auditor()
    auditor.ROOT = tmp_path
    auditor.FEED = tmp_path / "desk-feed.json"
    auditor.REG = tmp_path / "registry.json"
    auditor.OUT = tmp_path / "records"
    auditor.REG.write_text(json.dumps({"services": [
        {"id": "g4f.deepseek", "provider": "g4f/DeepSeek"},
        {"id": "deepseek.build_dispatch", "provider": "github"},
    ]}))
    auditor.FEED.write_text(json.dumps({"dispatches": [
        {
            "id": "g4f", "provider": "g4f/DeepSeek", "service_id": "g4f.deepseek",
            "selection_reason": "observation", "ts": "2026-12-09T10:00:00Z",
            "model_id": "deepseek-r1",
        },
        {
            "id": "build", "provider": "github", "service_id": "deepseek.build_dispatch",
            "selection_reason": "build", "ts": "2026-12-09T10:01:00Z",
            "model_id": "deepseek-ci-review", "workflow_id": "deepseek-ci.yml",
        },
    ]}))

    assert auditor.bench() == ["g4f/DeepSeek", "github"]
    assert auditor.main() == 0
    records = {
        record["unit"]: record
        for record in json.loads((auditor.OUT / "latest-audit.json").read_text())["scored"]
    }
    assert records["g4f"]["provider_member"] == "g4f/DeepSeek"
    assert records["build"]["provider_member"] == "github"
    assert "provider_member_mapping" not in records["g4f"]
    assert "provider_member_mapping" not in records["build"]


def test_conflicting_quota_record_provider_labels_fail_closed(tmp_path):
    auditor = load_auditor()
    auditor.ROOT = tmp_path
    auditor.FEED = tmp_path / "desk-feed.json"
    auditor.REG = tmp_path / "registry.json"
    auditor.OUT = tmp_path / "records"
    quota_dir = tmp_path / "ops" / "quota"
    quota_dir.mkdir(parents=True)
    (quota_dir / "endpoint-mappings.csv").write_text(
        "provider,model,quota_record\nDeepSeek,deepseek-chat,deepseek.api\n"
    )
    (quota_dir / "endpoints-db.csv").write_text(
        "provider,model,quota_record\nOtherProvider,deepseek-chat,deepseek.api\n"
    )
    auditor.REG.write_text(json.dumps({"services": [
        {"id": "deepseek.api", "provider": "DeepSeek"},
        {"id": "g4f.deepseek", "provider": "g4f/DeepSeek"},
    ]}))
    auditor.FEED.write_text(json.dumps({"dispatches": [{
        "id": "conflicting-map", "provider": "DeepSeek", "service_id": "deepseek.api",
        "selection_reason": "rotation", "ts": "2026-12-09T10:00:00Z",
    }]}))

    assert auditor._quota_record_provider_map() == {}
    assert auditor.bench() == ["DeepSeek", "g4f/DeepSeek"]
    assert auditor.main() == 0
    record = json.loads((auditor.OUT / "latest-audit.json").read_text())["scored"][0]
    assert record["provider_member"] == "DeepSeek"
    assert "provider_member_mapping" not in record
