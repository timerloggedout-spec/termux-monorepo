import hashlib
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import importlib.util

from llm_api_hub.server import research_providers
from scripts.temporal.provider_invocation_activity import invoke_admitted_provider, provider_execution_catalog
from scripts.temporal.que_dispatch_adapter import build_provider_payload, _git_blob_sha
from scripts.temporal.provider_observation import ObservationError, normalize_observation
from scripts.temporal.provider_observation_ates import to_ates_tool_event
from she.metrics.agent_throughput import reduce_events

ROOT = Path(__file__).resolve().parents[1]

def _dispatch_instance_key():
    return {
        "system_prompt_ref": ".github/workflows/dispatch-executor.yml",
        "system_prompt_sha256": _git_blob_sha(ROOT / ".github/workflows/dispatch-executor.yml"),
        "tools_ref": "scripts/ops/dispatch_executor.py",
        "tools_sha256": _git_blob_sha(ROOT / "scripts/ops/dispatch_executor.py"),
        "role": "dispatch-executor",
        "moniker": "fleet-dispatch-executor",
        "context": "admitted-dispatch-executor #5176",
    }

_UTIL1_PATH = ROOT / "experiments/doe/util-1-provider-rotation/scripts/util1_auditor.py"
_UTIL1_SPEC = importlib.util.spec_from_file_location("util1_auditor", _UTIL1_PATH)
_UTIL1_AUDITOR = importlib.util.module_from_spec(_UTIL1_SPEC)
_UTIL1_SPEC.loader.exec_module(_UTIL1_AUDITOR)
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

    def provider_request(self):
        return {
            "provider_id": "groq",
            "model_id": "fixture/model",
            "protocol": "openai-compatible",
            "data_class": "public",
            "messages": [{"role": "user", "content": "Public fixture request."}],
            "max_tokens": 16,
        }

    def test_doe_provider_invocation_requires_authoritative_desk_stamp(self):
        request = self.provider_request()
        with patch.object(research_providers, "authorize") as authorize, \
             patch.object(research_providers, "complete") as complete:
            with self.assertRaisesRegex(ValueError, "requires selection_reason and dispatch_ts"):
                invoke_admitted_provider(
                    request,
                    {"doe_campaign_id": "util-1-provider-rotation", "experiment_instance_key": "unit-17"},
                    workflow_id="temporal/doe/1",
                    execute=True,
                )
        authorize.assert_not_called()
        complete.assert_not_called()

    def test_provider_metadata_and_correlation_validate_before_inference(self):
        request = self.provider_request()
        request["selection_reason"] = "unsafe\\nreason"
        with patch.object(research_providers, "authorize") as authorize, \
             patch.object(research_providers, "complete") as complete:
            with self.assertRaisesRegex(ValueError, "selection_reason"):
                invoke_admitted_provider(request, workflow_id="temporal/preflight/3", execute=True)
        authorize.assert_not_called()
        complete.assert_not_called()

        with patch.object(research_providers, "authorize") as authorize, \
             patch.object(research_providers, "complete") as complete:
            with self.assertRaisesRegex(ValueError, "run_id and run_attempt"):
                invoke_admitted_provider(
                    self.provider_request(), {"run_id": 123},
                    workflow_id="temporal/preflight/4", execute=True
                )
        authorize.assert_not_called()
        complete.assert_not_called()

    def test_que_dispatch_stamp_maps_to_admission_gated_temporal_request(self):
        arm = {
            "arm_id": "groq-free",
            "endpoint": {"provider": "groq", "route_id": "groq::fixture/model"},
            "model": "fixture/model",
            "model_version": "fixture-v1",
        }
        stamp = {
            "schema": "dispatch-executor/stamp-v1",
            "outcome": "fired",
            "quota_class": "free-tier",
            "dispatch_id": "executor-123-17",
            "timestamp": "2026-12-04T10:00:00Z",
            "selection_reason": "executor-rotation: free-tier first",
            "route_id": "groq::fixture/model",
            "model": "fixture/model",
            "model_version": "fixture-v1",
            "arm_instance_key": {
                "arm_id": "groq-free",
                "route_id": "groq::fixture/model",
                "model": "fixture/model",
            },
            "instance_key": _dispatch_instance_key(),
            "entry": "admitted-dispatch-executor",
            "task_ref": "#17",
            "trigger": "dispatch-executor",
            "set_index": 1,
            "cumulative_n": 1,
            "usage": {"quota_class": "free-tier"},
            "preflight": {
                "bucket": "groq-free-tier",
                "source": "quota-ledger",
                "ts": "2026-12-04T09:59:00Z",
                "headroom": 2,
            },
        }
        request, correlation = build_provider_payload(
            stamp,
            [{"role": "user", "content": "Public build task."}],
            {"arms": [arm]},
            data_class="public",
            correlation={"doe_campaign_id": "util-1-provider-rotation", "agent_id": "agent-a"},
        )
        self.assertEqual(request["provider_id"], "groq")
        self.assertEqual(request["model_id"], "fixture/model")
        self.assertEqual(request["selection_reason"], stamp["selection_reason"])
        self.assertEqual(request["dispatch_ts"], stamp["timestamp"])
        self.assertEqual(correlation["experiment_instance_key"], stamp["dispatch_id"])
        self.assertEqual(correlation["task_id"], stamp["dispatch_id"])

    def test_que_dispatch_adapter_preserves_quota_and_route_gates(self):
        stamp = {
            "schema": "dispatch-executor/stamp-v1",
            "outcome": "fired",
            "quota_class": "credit-funded",
            "dispatch_id": "executor-123-18",
            "timestamp": "2026-12-04T10:00:00Z",
            "selection_reason": "explicit-request",
            "route_id": "groq::fixture/model",
            "model": "fixture/model",
            "model_version": "fixture-v1",
            "arm_instance_key": {"arm_id": "groq-free", "route_id": "groq::fixture/model", "model": "fixture/model"},
            "instance_key": _dispatch_instance_key(),
            "entry": "admitted-dispatch-executor",
            "task_ref": "#18",
            "trigger": "dispatch-executor",
            "set_index": 1,
            "cumulative_n": 1,
            "usage": {"quota_class": "credit-funded"},
            "preflight": {"bucket": "groq-free-tier", "source": "quota-ledger", "ts": "2026-12-04T09:59:00Z", "headroom": 2},
        }
        arms = {"arms": [{
            "arm_id": "groq-free",
            "endpoint": {"provider": "groq", "route_id": "groq::fixture/model"},
            "model": "fixture/model",
            "model_version": "fixture-v1",
        }]}
        with self.assertRaisesRegex(ValueError, "free-tier"):
            build_provider_payload(
                stamp, [{"role": "user", "content": "Public task."}], arms, data_class="public"
            )
        stamp["quota_class"] = "free-tier"
        stamp["route_id"] = "groq::wrong-route"
        with self.assertRaisesRegex(ValueError, "route_id"):
            build_provider_payload(
                stamp, [{"role": "user", "content": "Public task."}], arms, data_class="public"
            )

    def test_temporal_observation_projects_into_existing_util1_auditor(self):
        observation = {
            "event_id": "event-1",
            "provider_id": "groq",
            "model_id": "actual/model",
            "requested_model_id": "fixture/model",
            "protocol": "openai-compatible",
            "selection_reason": "desk-rotation",
            "dispatch_ts": "2026-12-04T10:00:00Z",
            "doe_campaign_id": "util-1-provider-rotation",
            "experiment_instance_key": "unit-17",
            "temporal_workflow_id": "provider-invocation/unit-17",
            "outcome": "success",
            "input_tokens": 7,
            "output_tokens": 11,
            "provider_metrics": {"cache_read_tokens": {"value": 2, "observed_at": "2026-12-04T10:00:02Z"}},
        }
        row, reason = _UTIL1_AUDITOR.temporal_event_to_dispatch(observation)
        self.assertIsNone(reason)
        self.assertEqual(row["provider"], "groq")
        self.assertEqual(row["ts"], "2026-12-04T10:00:00Z")
        self.assertEqual(row["selection_reason"], "desk-rotation")
        self.assertEqual(row["provider_outcome"], "success")
        self.assertEqual(row["requested_model_id"], "fixture/model")
        self.assertNotIn("first_pass_success", row)

    def test_temporal_preflight_and_unknown_events_are_flagged(self):
        base = {"event_id": "event-2", "doe_campaign_id": "util-1-provider-rotation"}
        self.assertEqual(_UTIL1_AUDITOR.temporal_event_to_dispatch({**base, "outcome": "skipped"})[1], "provider_invocation_skipped")
        self.assertEqual(_UTIL1_AUDITOR.temporal_event_to_dispatch({**base, "outcome": "unknown"})[1], "activity_outcome_unknown")

    def test_provider_observation_projects_to_existing_ates_tool_event(self):
        observation = {
            "provider_id": "groq",
            "outcome": "success",
            "started_at": "2026-12-04T10:00:00Z",
            "ended_at": "2026-12-04T10:00:02Z",
            "latency_ms": 2000,
            "input_tokens": 7,
            "output_tokens": 11,
            "agent_id": "agent-a",
            "task_id": "task-17",
            "run_id": 123,
            "run_attempt": 2,
            "source_sha": "a" * 40,
            "provider_metrics": {"inference_seconds": {"value": 1.5}},
        }
        event = to_ates_tool_event(observation)
        self.assertEqual(event["event"], "tool_call")
        self.assertEqual(event["tool"], "provider:groq")
        self.assertEqual(event["status"], "success")
        self.assertEqual(event["duration_ms"], 2000)
        self.assertEqual(event["tokens_in"], 7)
        self.assertEqual(event["tokens_out"], 11)
        self.assertEqual(event["inference_seconds"], 1.5)
        self.assertEqual(event["gha_run_id"], 123)
        self.assertEqual(event["gha_run_attempt"], 2)
        metrics = reduce_events([event])
        self.assertEqual(metrics.tool_actions, 1)
        self.assertEqual(metrics.agents, 1)
        self.assertIsNone(metrics.wtcv_per_min)
        self.assertIsNone(metrics.ates)

    def test_ates_cli_reduces_closed_event_jsonl(self):
        event = {
            "timestamp": "2026-12-04T10:00:02Z",
            "event": "tool_call",
            "tool": "provider:groq",
            "status": "success",
            "duration_ms": 2000,
            "tokens_in": 7,
            "tokens_out": 11,
            "agent_id": "agent-a",
            "task_id": "task-17",
        }
        script = Path(__file__).resolve().parents[1] / "scripts/ci/reduce_agent_throughput.py"
        result = subprocess.run(
            [sys.executable, str(script), "--events-file", "-"],
            input=json.dumps(event) + "\\n",
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        metrics = json.loads(result.stdout)
        self.assertEqual(metrics["tool_actions"], 1)
        self.assertIsNone(metrics["ates"])
        invalid = subprocess.run(
            [sys.executable, str(script), "--events-file", "-"],
            input=json.dumps({**event, "prompt": "private"}) + "\\n",
            capture_output=True,
            text=True,
        )
        self.assertEqual(invalid.returncode, 1)
        self.assertIn("unsupported fields", invalid.stderr)

    def test_provider_preflight_and_unknown_outcomes_stay_out_of_ates(self):
        for outcome in ("skipped", "unknown"):
            self.assertIsNone(to_ates_tool_event({
                "provider_id": "groq",
                "outcome": outcome,
                "started_at": "2026-12-04T10:00:00Z",
            }))

    def test_provider_worker_is_bounded_and_client_defaults_to_preflight(self):
        root = Path(__file__).resolve().parents[1]
        worker = (root / "scripts/temporal/provider_invocation_worker.py").read_text()
        client = (root / "scripts/temporal/provider_invocation_client.py").read_text()
        self.assertIn('--exit-on-complete', worker)
        self.assertIn('required=True', worker)
        self.assertIn('ProviderInvocationWorkflow', worker)
        self.assertIn('action="store_true"', client)
        self.assertIn('default=False', client)
        self.assertIn('TASK_QUEUE = "provider-invocation"', client)

    def test_provider_protocol_comes_from_registered_adapter(self):
        from scripts.temporal.provider_invocation_activity import provider_protocol
        self.assertEqual(provider_protocol("groq"), "openai-compatible")
        self.assertEqual(provider_protocol("cohere"), "cohere-v2")
        self.assertEqual(provider_protocol("typhoon"), "typhoon-native")
        self.assertIsNone(provider_protocol("agentrouter"))

    def test_provider_execution_catalog_tracks_registered_native_endpoints(self):
        catalog = provider_execution_catalog()
        self.assertEqual(catalog, tuple(sorted(research_providers.ENDPOINTS)))
        self.assertIn("groq", catalog)
        self.assertNotIn("agentrouter", catalog)

    def test_provider_preflight_uses_admission_and_skips_inference(self):
        with patch.object(research_providers, "authorize", return_value="sensitive-secret") as authorize, \
             patch.object(research_providers, "complete") as complete:
            result = invoke_admitted_provider(
                self.provider_request(), workflow_id="temporal/preflight/1", execute=False
            )
        authorize.assert_called_once_with("groq", "fixture/model")
        complete.assert_not_called()
        self.assertEqual(result["preflight_status"], "admitted")
        self.assertIsNone(result["response_text"])
        event = result["observation"]
        self.assertEqual(event["outcome"], "skipped")
        self.assertEqual(event["model_id_reason"], "preflight-only")
        self.assertEqual(event["requested_model_id"], "fixture/model")
        self.assertEqual(event["temporal_workflow_id"], "temporal/preflight/1")

    def test_provider_policy_denial_emits_blocked_receipt(self):
        denial = research_providers.ProviderAdmissionError(403, "blocked", "provider_not_admitted")
        with patch.object(research_providers, "authorize", side_effect=denial), \
             patch.object(research_providers, "complete") as complete:
            result = invoke_admitted_provider(
                self.provider_request(), workflow_id="temporal/preflight/2", execute=False
            )
        complete.assert_not_called()
        self.assertEqual(result["preflight_status"], "blocked")
        self.assertEqual(result["observation"]["error_class"], "provider_not_admitted")
        self.assertEqual(result["observation"]["outcome"], "skipped")

    def test_provider_execution_records_only_sanitized_usage_metadata(self):
        response = {
            "id": "req-456",
            "model": "actual/model",
            "choices": [{"message": {"role": "assistant", "content": "safe answer"}}],
            "usage": {
                "prompt_tokens": 2,
                "completion_tokens": 3,
                "total_tokens": 5,
                "cost": 0.0,
                "cache_read_tokens": 1,
                "raw_response": "private response body",
            },
        }
        with patch.object(research_providers, "complete", return_value=response) as complete:
            result = invoke_admitted_provider(
                {
                    **self.provider_request(),
                    "selection_reason": "desk-rotation",
                    "dispatch_ts": "2026-12-04T10:00:00Z",
                },
                {
                    "doe_campaign_id": "util-1-provider-rotation",
                    "experiment_instance_key": "unit-17",
                    "agent_id": "agent-a",
                    "task_id": "task-17",
                    "run_id": 123,
                    "run_attempt": 2,
                    "source_sha": "a" * 40,
                },
                workflow_id="temporal/invoke/1",
                execute=True,
            )
        complete.assert_called_once()
        args, kwargs = complete.call_args
        self.assertEqual(args[0:2], ("groq", "fixture/model"))
        self.assertEqual(kwargs["timeout"], 90.0)
        self.assertEqual(result["preflight_status"], "completed")
        self.assertEqual(result["response_text"], "safe answer")
        event = result["observation"]
        self.assertEqual(event["model_id"], "actual/model")
        self.assertEqual(event["requested_model_id"], "fixture/model")
        self.assertEqual(event["input_tokens"], 2)
        self.assertEqual(event["output_tokens"], 3)
        self.assertEqual(event["total_tokens"], 5)
        self.assertEqual(event["usage_cost"], 0.0)
        self.assertEqual(event["provider_metrics"]["cache_read_tokens"]["value"], 1)
        self.assertEqual(event["agent_id"], "agent-a")
        self.assertEqual(event["task_id"], "task-17")
        self.assertEqual(event["source_sha"], "a" * 40)
        self.assertEqual(result["ates_event"]["agent_id"], "agent-a")
        self.assertEqual(result["ates_event"]["task_id"], "task-17")
        self.assertEqual(result["ates_event"]["gha_run_id"], 123)
        self.assertEqual(result["ates_event"]["source_sha"], "a" * 40)
        self.assertNotIn("safe answer", json.dumps(event))
        self.assertNotIn("private response body", json.dumps(event))

    def test_provider_execution_requires_public_data(self):
        request = self.provider_request()
        request["data_class"] = "confidential"
        with patch.object(research_providers, "authorize") as authorize, \
             patch.object(research_providers, "complete") as complete:
            with self.assertRaisesRegex(ValueError, "data_class=public"):
                invoke_admitted_provider(request, workflow_id="temporal/private/1", execute=True)
        authorize.assert_not_called()
        complete.assert_not_called()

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
