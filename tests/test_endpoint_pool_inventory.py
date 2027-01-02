import json
import tempfile
import unittest
from pathlib import Path

from scripts.ops.endpoint_pool_inventory import (
    build_inventory,
    normalize_origin,
    parse_provider_config,
)


class EndpointPoolInventoryTests(unittest.TestCase):
    def test_provider_config_extracts_each_operation_without_expanding_paths(self):
        text = '''llm_providers:
  alpha:
    enabled: true
    base_url: "https://API.example.test/v1"
    endpoints:
      chat: "/chat/completions"
      models: "/models"
  beta:
    enabled: false
    base_url: "https://beta.example.test"
'''
        rows = parse_provider_config(text)
        self.assertEqual(rows, [
            {"provider": "alpha", "enabled": True, "operation": "chat", "origin": "https://api.example.test"},
            {"provider": "alpha", "enabled": True, "operation": "models", "origin": "https://api.example.test"},
            {"provider": "beta", "enabled": False, "operation": "base", "origin": "https://beta.example.test"},
        ])

    def test_normalize_origin_removes_default_port_and_preserves_non_default_port(self):
        self.assertEqual(normalize_origin("HTTPS://API.Example.test:443/v1/models"), "https://api.example.test")
        self.assertEqual(normalize_origin("http://api.example.test:8080/v1"), "http://api.example.test:8080")
        self.assertEqual(normalize_origin("https://[2001:db8::1]:443/v1"), "https://[2001:db8::1]")

    def test_normalize_origin_rejects_credentials_query_fragment_and_bad_port(self):
        for url in (
            "https://user:pass@example.test/v1",
            "https://example.test/v1?token=secret",
            "https://example.test/v1#frag",
            "https://example.test:bad/v1",
            "https://example.test:/v1",
            "file:///tmp/socket",
        ):
            with self.subTest(url=url), self.assertRaises(ValueError):
                normalize_origin(url)

    def test_inventory_deduplicates_origins_and_keeps_source_counts_separate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".github/connectors").mkdir(parents=True)
            (root / "data/g4f-working").mkdir(parents=True)
            (root / ".github/connectors/llm_providers.yaml").write_text(
                'llm_providers:\n  alpha:\n    enabled: true\n    base_url: "https://shared.example.test/v1"\n    endpoints:\n      chat: "/chat"\n', encoding="utf-8")
            (root / "data/g4f-working/working-endpoints.json").write_text(json.dumps({
                "schema": "g4f-working-endpoints/v1",
                "probed_at": "2026-11-01T00:00:00Z",
                "universe": {"providers_total": 3, "fork_pairs_distinct": 42, "upstream_pairs": 48, "pairs_total": 90},
                "attempted": 90,
                "inference_ok": 4,
                "providers_ok": {"Alpha": 4, "Beta": 1},
                "endpoints": [{"provider": "Alpha", "model": "private-model-name"}],
            }), encoding="utf-8")
            result = build_inventory(
                root,
                catalog_endpoints={"catalog-a": "https://shared.example.test/v1/models", "catalog-b": "https://catalog.example.test/v1/models"},
                admission_endpoints={"native-a": ("https://shared.example.test/v1/chat/completions", ("SECRET_ENV",))},
            )
        self.assertEqual(result["summary"]["declared_logical_endpoint_count"], 4)
        self.assertEqual(result["summary"]["unique_origin_count"], 2)
        self.assertEqual(result["sources"]["provider_config"]["logical_endpoint_count"], 1)
        self.assertEqual(result["sources"]["model_catalog"]["logical_endpoint_count"], 2)
        self.assertEqual(result["sources"]["native_admission"]["logical_endpoint_count"], 1)
        self.assertEqual(result["sources"]["g4f_snapshot"]["distinct_provider_model_pairs"], 42)
        self.assertEqual(result["sources"]["g4f_snapshot"]["http_origin_coverage"], "unavailable")
        self.assertEqual(result["runtime_observation"]["status"], "unobserved")
        self.assertIsNone(result["runtime_observation"]["active_socket_count"])
        self.assertNotIn("private-model-name", json.dumps(result))
        self.assertNotIn("SECRET_ENV", json.dumps(result))
        self.assertNotIn("/v1/models", json.dumps(result))

    def test_runtime_snapshot_supplies_only_explicit_nonnegative_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".github/connectors").mkdir(parents=True)
            (root / "data/g4f-working").mkdir(parents=True)
            (root / ".github/connectors/llm_providers.yaml").write_text("llm_providers:\n", encoding="utf-8")
            (root / "data/g4f-working/working-endpoints.json").write_text(json.dumps({
                "schema": "g4f-working-endpoints/v1", "probed_at": "2026-11-01T00:00:00Z",
                "universe": {"providers_total": 0, "fork_pairs_distinct": 0, "upstream_pairs": 0, "pairs_total": 0},
                "attempted": 0, "inference_ok": 0, "providers_ok": {}, "endpoints": [],
            }), encoding="utf-8")
            result = build_inventory(root, catalog_endpoints={}, admission_endpoints={}, runtime_snapshot={
                "schema": "runtime-transport-observation/v1",
                "observed_at": "2026-12-03T20:00:00Z",
                "source": "test-observer",
                "active_transport_count": 7,
                "active_socket_count": 11,
            })
        self.assertEqual(result["runtime_observation"]["status"], "observed")
        self.assertEqual(result["runtime_observation"]["active_transport_count"], 7)
        self.assertEqual(result["runtime_observation"]["active_socket_count"], 11)

    def test_malformed_runtime_snapshot_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".github/connectors").mkdir(parents=True)
            (root / "data/g4f-working").mkdir(parents=True)
            (root / ".github/connectors/llm_providers.yaml").write_text("llm_providers:\n", encoding="utf-8")
            (root / "data/g4f-working/working-endpoints.json").write_text(json.dumps({
                "schema": "g4f-working-endpoints/v1", "probed_at": "2026-11-01T00:00:00Z",
                "universe": {"providers_total": 0, "fork_pairs_distinct": 0, "upstream_pairs": 0, "pairs_total": 0},
                "attempted": 0, "inference_ok": 0, "providers_ok": {}, "endpoints": [],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "runtime snapshot"):
                build_inventory(root, catalog_endpoints={}, admission_endpoints={}, runtime_snapshot={"active_socket_count": -1})

    def test_provider_config_parser_rejects_malformed_provider_indentation(self):
        with self.assertRaisesRegex(ValueError, "provider declaration"):
            parse_provider_config('llm_providers:\n   alpha:\n    base_url: "https://alpha.example.test"\n')

    def test_provider_config_parser_rejects_endpoint_without_base_url(self):
        with self.assertRaisesRegex(ValueError, "base_url"):
            parse_provider_config('llm_providers:\n  alpha:\n    endpoints:\n      chat: "/chat"\n')


    def test_provider_config_parser_rejects_query_and_fragment_routes(self):
        for route in ('"/chat?token=secret"', '"/chat#fragment"'):
            with self.subTest(route=route), self.assertRaisesRegex(ValueError, "absolute path"):
                parse_provider_config(f'llm_providers:\n  alpha:\n    base_url: "https://alpha.example.test"\n    endpoints:\n      chat: {route}\n')

    def test_provider_config_parser_rejects_inline_endpoint_mapping(self):
        with self.assertRaisesRegex(ValueError, "inline endpoint mappings"):
            parse_provider_config('llm_providers:\n  alpha:\n    base_url: "https://alpha.example.test"\n    endpoints: {chat: "/chat"}\n')

    def test_provider_config_parser_rejects_query_and_fragment_routes(self):
        for route in ('"/chat?token=secret"', '"/chat#fragment"'):
            with self.subTest(route=route), self.assertRaisesRegex(ValueError, "absolute path"):
                parse_provider_config(f'llm_providers:\n  alpha:\n    base_url: "https://alpha.example.test"\n    endpoints:\n      chat: {route}\n')

    def test_provider_config_parser_rejects_malformed_endpoint_indentation(self):
        with self.assertRaisesRegex(ValueError, "endpoint declaration"):
            parse_provider_config('llm_providers:\n  alpha:\n    base_url: "https://alpha.example.test"\n    endpoints:\n       chat: "/chat"\n')

    def test_g4f_snapshot_rejects_missing_schema(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".github/connectors").mkdir(parents=True)
            (root / "data/g4f-working").mkdir(parents=True)
            (root / ".github/connectors/llm_providers.yaml").write_text("llm_providers:\n", encoding="utf-8")
            (root / "data/g4f-working/working-endpoints.json").write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "G4F snapshot schema"):
                build_inventory(root, catalog_endpoints={}, admission_endpoints={})

    def test_g4f_snapshot_rejects_non_object_endpoint_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".github/connectors").mkdir(parents=True)
            (root / "data/g4f-working").mkdir(parents=True)
            (root / ".github/connectors/llm_providers.yaml").write_text("llm_providers:\n", encoding="utf-8")
            (root / "data/g4f-working/working-endpoints.json").write_text(json.dumps({
                "schema": "g4f-working-endpoints/v1", "probed_at": "2026-11-01T00:00:00Z",
                "universe": {"providers_total": 0, "fork_pairs_distinct": 0, "upstream_pairs": 0, "pairs_total": 0},
                "attempted": 0, "inference_ok": 0, "providers_ok": {}, "endpoints": [None],
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "G4F snapshot"):
                build_inventory(root, catalog_endpoints={}, admission_endpoints={})

    @unittest.skipUnless((Path(__file__).resolve().parents[1] / ".github/connectors/llm_providers.yaml").is_file(), "requires repository checkout")
    def test_repository_static_endpoint_maps_load_without_network(self):
        repo_root = Path(__file__).resolve().parents[1]
        result = build_inventory(repo_root)
        self.assertEqual(result["schema"], "endpoint-pool-inventory/v1")
        self.assertGreater(result["summary"]["declared_logical_endpoint_count"], 0)
        self.assertGreater(result["summary"]["unique_origin_count"], 0)
        self.assertEqual(result["runtime_observation"]["status"], "unobserved")
        self.assertEqual(result["safety"]["network_requests"], 0)


if __name__ == "__main__":
    unittest.main()
