import hashlib
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from scripts.temporal.provider_observation import ObservationError, normalize_observation
from scripts.temporal.provider_observation_activity import normalize_activity_observation


class ProviderObservationTests(unittest.TestCase):
    def base(self):
        return {
            "provider_id": "agentrouter",
            "model_id": "vendor/model-a",
            "protocol": "openai-compatible",
            "started_at": "2026-12-04T10:00:00-05:00",
            "ended_at": "2026-12-04T10:00:01-05:00",
            "outcome": "success",
            "input_tokens": 12,
            "output_tokens": 8,
            "total_tokens": 20,
            "usage_cost": 0.002,
            "request_id": "req-123",
            "provider_metrics": {
                "cache_read_tokens": {
                    "value": 4,
                    "unit": "tokens",
                    "source": "provider-response",
                    "observed_at": "2026-12-04T15:00:01Z",
                    "provenance": "usage-field",
                }
            },
            "prompt": "sensitive prompt",
            "authorization": "Bearer secret",
            "raw_response": {"completion": "private"},
        }

    def test_normalizes_and_correlates_authoritative_identifiers(self):
        event = normalize_observation(
            self.base(),
            correlation={
                "workflow_id": "provider-call",
                "run_id": 123,
                "run_attempt": 2,
                "temporal_workflow_id": "temporal/provider/123",
                "doe_campaign_id": "util-1-provider-rotation",
                "experiment_instance_key": "instance-7",
            },
        )
        self.assertEqual(event["schema"], "provider-observation/v1")
        self.assertEqual(event["started_at"], "2026-12-04T15:00:00Z")
        self.assertEqual(event["ended_at"], "2026-12-04T15:00:01Z")
        self.assertEqual(event["latency_ms"], 1000.0)
        self.assertEqual(event["run_id"], 123)
        self.assertEqual(event["run_attempt"], 2)
        self.assertEqual(event["temporal_workflow_id"], "temporal/provider/123")
        self.assertEqual(event["provider_metrics"]["cache_read_tokens"]["value"], 4)
        self.assertNotIn("prompt", event)
        self.assertNotIn("authorization", event)
        self.assertNotIn("raw_response", event)
        self.assertEqual(len(event["event_id"]), 64)

    def test_requested_model_identity_is_preserved_separately(self):
        event = normalize_observation({
            "provider_id": "groq",
            "model_id": None,
            "model_id_reason": "preflight-only",
            "requested_model_id": "fixture/model",
            "protocol": "openai-compatible",
            "started_at": "2026-12-04T10:00:00Z",
            "outcome": "skipped",
        })
        self.assertIsNone(event["model_id"])
        self.assertEqual(event["requested_model_id"], "fixture/model")

    def test_model_ids_preserve_native_provider_characters(self):
        event = normalize_observation({
            "provider_id": "cloudflare",
            "model_id": "@cf/meta/llama-3-8b-instruct",
            "requested_model_id": "@cf/meta/llama-3-8b-instruct",
            "protocol": "openai-compatible",
            "started_at": "2026-12-04T10:00:00Z",
            "outcome": "success",
        })
        self.assertEqual(event["model_id"], "@cf/meta/llama-3-8b-instruct")

    def test_desk_stamp_aliases_and_reason_are_preserved(self):
        event = normalize_observation({
            "provider": "agentrouter",
            "model_id": "vendor/model-a",
            "protocol": "openai-compatible",
            "started_at": "2026-12-04T10:00:01Z",
            "ts": "2026-12-04T10:00:00Z",
            "selection_reason": "desk-rotation",
            "outcome": "success",
        })
        self.assertEqual(event["provider_id"], "agentrouter")
        self.assertEqual(event["dispatch_ts"], "2026-12-04T10:00:00Z")
        self.assertEqual(event["selection_reason"], "desk-rotation")

    def test_conflicting_desk_stamp_aliases_fail_closed(self):
        with self.assertRaisesRegex(ObservationError, "provider conflicts"):
            normalize_observation({
                "provider_id": "provider-a",
                "provider": "provider-b",
                "protocol": "native-mcp",
                "started_at": "2026-12-04T10:00:00Z",
                "outcome": "success",
            })
        with self.assertRaisesRegex(ObservationError, "run_id and run_attempt"):
            normalize_observation(
                self.base(),
                correlation={"run_id": 123},
            )

    def test_provider_auditor_metric_shape_is_normalized(self):
        event = normalize_observation({
            "provider_id": "agentrouter",
            "protocol": "openai-compatible",
            "started_at": "2026-12-04T10:00:00Z",
            "outcome": "success",
            "provider_metrics": {
                "cache_read_tokens": {
                    "value": 9,
                    "unit": "tokens",
                    "source_timestamp": "2026-12-04T10:00:00Z",
                    "provenance": "provider_reported",
                },
                "authorization_header": {"value": 1},
                "latency:region": 4.2,
            },
        })
        self.assertEqual(event["provider_metrics"]["cache_read_tokens"]["observed_at"], "2026-12-04T10:00:00Z")
        self.assertEqual(event["provider_metrics"]["latency:region"]["value"], 4.2)
        self.assertNotIn("authorization_header", event["provider_metrics"])

    def test_temporal_activity_adds_authoritative_workflow_id(self):
        event = normalize_activity_observation(
            self.base(),
            {"doe_campaign_id": "util-1-provider-rotation"},
            workflow_id="temporal/provider/flow-1",
        )
        self.assertEqual(event["temporal_workflow_id"], "temporal/provider/flow-1")
        self.assertEqual(event["doe_campaign_id"], "util-1-provider-rotation")

    def test_temporal_activity_rejects_conflicting_workflow_id(self):
        with self.assertRaisesRegex(ValueError, "conflicts"):
            normalize_activity_observation(
                self.base(),
                {"temporal_workflow_id": "source-workflow"},
                workflow_id="actual-workflow",
            )

    def test_catalog_identifiers_accept_snake_case(self):
        event = normalize_observation({
            "provider_id": "azure_openai",
            "model_id": "vendor/model_variant_2",
            "protocol": "openai-compatible",
            "started_at": "2026-12-04T10:00:00Z",
            "outcome": "success",
        })
        self.assertEqual(event["provider_id"], "azure_openai")
        self.assertEqual(event["model_id"], "vendor/model_variant_2")

    def test_event_id_is_deterministic_and_correlation_sensitive(self):
        record = self.base()
        first = normalize_observation(record, correlation={"temporal_workflow_id": "wf-1"})
        second = normalize_observation(record, correlation={"temporal_workflow_id": "wf-1"})
        changed = normalize_observation(record, correlation={"temporal_workflow_id": "wf-2"})
        self.assertEqual(first["event_id"], second["event_id"])
        self.assertNotEqual(first["event_id"], changed["event_id"])
        self.assertEqual(first["event_id"], hashlib.sha256(
            json.dumps({
                "model_id": "vendor/model-a",
                "provider_id": "agentrouter",
                "protocol": "openai-compatible",
                "request_id": "req-123",
                "started_at": "2026-12-04T15:00:00Z",
                "temporal_workflow_id": "wf-1",
            }, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        ).hexdigest())

    def test_conflicting_correlation_fails_closed(self):
        with self.assertRaisesRegex(ObservationError, "conflicts"):
            normalize_observation(
                {**self.base(), "temporal_workflow_id": "wf-source"},
                correlation={"temporal_workflow_id": "wf-authoritative"},
            )

    def test_missing_model_preserves_reason_and_null_semantics(self):
        event = normalize_observation({
            "provider_id": "native-provider",
            "model_id": None,
            "model_id_reason": "provider-does-not-report-model",
            "protocol": "native-mcp",
            "started_at": "2026-12-04T10:00:00Z",
            "outcome": "unknown",
        })
        self.assertIsNone(event["model_id"])
        self.assertEqual(event["model_id_reason"], "provider-does-not-report-model")
        self.assertNotIn("input_tokens", event)
        self.assertNotIn("usage_cost", event)

    def test_missing_usage_stays_absent_and_measured_zero_stays_zero(self):
        event = normalize_observation({
            "provider_id": "p",
            "protocol": "native-mcp",
            "started_at": "2026-12-04T10:00:00Z",
            "outcome": "success",
            "input_tokens": 0,
        })
        self.assertEqual(event["input_tokens"], 0)
        self.assertNotIn("output_tokens", event)
        self.assertNotIn("usage_cost", event)

    def test_known_metrics_promote_scalar_values_without_synthesis(self):
        event = normalize_observation({
            "provider_id": "p",
            "protocol": "openai-compatible",
            "started_at": "2026-12-04T10:00:00Z",
            "outcome": "success",
            "provider_metrics": {"tokens_per_second": {"value": 45.5, "unit": "tokens/s"}},
        })
        self.assertEqual(event["tokens_per_second"], 45.5)
        self.assertEqual(event["provider_metrics"]["tokens_per_second"]["value"], 45.5)
        self.assertNotIn("total_tokens", event)

    def test_rejects_invalid_identity_outcome_and_timestamps(self):
        base = self.base()
        for changes in (
            {"provider_id": "provider name with spaces"},
            {"protocol": "openai-compatible\nsecret"},
            {"outcome": "maybe"},
            {"started_at": "2026-12-04T10:00:00"},
            {"ended_at": "2026-12-04T09:59:59Z"},
        ):
            with self.subTest(changes=changes), self.assertRaises(ObservationError):
                normalize_observation({**base, **changes})

    def test_rejects_nonfinite_and_boolean_metrics(self):
        base = self.base()
        for value in (math.nan, math.inf, -math.inf, True, -1):
            with self.subTest(value=value), self.assertRaises(ObservationError):
                normalize_observation({**base, "input_tokens": value})

    def test_rejects_bad_http_confidence_and_retry_values(self):
        base = self.base()
        for changes in (
            {"http_status": 99},
            {"attribution_confidence": 1.1},
            {"attribution_confidence": True},
            {"retry_after": "secret\nheader"},
            {"retry_after": -1},
        ):
            with self.subTest(changes=changes), self.assertRaises(ObservationError):
                normalize_observation({**base, **changes})

    def test_provider_metric_values_and_metadata_are_bounded(self):
        base = self.base()
        for metric in (
            {"value": True},
            {"value": math.nan},
            {"value": 1, "unit": "tokens\\nsecret"},
            {"value": 1, "observed_at": "2026-12-04T10:00:00"},
            {"value": 1, "raw": "private"},
        ):
            with self.subTest(metric=metric), self.assertRaises(ObservationError):
                normalize_observation({**base, "provider_metrics": {"metric": metric}})

    def test_unknown_source_fields_are_excluded(self):
        event = normalize_observation(self.base())
        encoded = json.dumps(event)
        for secret in ("sensitive prompt", "Bearer secret", "private"):
            self.assertNotIn(secret, encoded)

    def test_cli_writes_jsonl_after_successful_full_parse(self):
        script = Path(__file__).resolve().parents[1] / "scripts/temporal/provider_observation.py"
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "source.jsonl"
            target = Path(directory) / "target.jsonl"
            source.write_text(json.dumps(self.base()) + "\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(script), str(source), "--output", str(target),
                 "--temporal-workflow-id", "wf-cli"],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            original = target.read_text(encoding="utf-8")
            self.assertIn('"temporal_workflow_id":"wf-cli"', original)
            source.write_text(json.dumps({**self.base(), "outcome": "untrusted"}) + "\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(script), str(source), "--output", str(target)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertEqual(target.read_text(encoding="utf-8"), original)


if __name__ == "__main__":
    unittest.main()
