import importlib.util
import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


dispatch = load_module("dispatch_provenance", ROOT / "scripts/ops/dispatch_provenance.py")
stats = load_module("build_environment_stats", ROOT / "scripts/ops/build_environment_stats.py")


class DispatchProvenanceTests(unittest.TestCase):
    def stamp(self):
        instance_key = dispatch.canonical_doe_instance_key(
            "provider-a", "model-b", "b" * 64, "c" * 64, "builder", "builder", "build-dispatch"
        )
        return {
            "dispatch_id": "dispatch-1", "schema": dispatch.SCHEMA,
            "ts": "2026-12-03T19:00:00Z", "dispatch_timestamp": "2026-12-03T19:00:00Z",
            "task_class": "entry-build", "entry": "issue-1", "task_ref": "example/repo#1",
            "trigger": "workflow_dispatch", "provider": "provider-a", "model": "model-b",
            "model_version": "model-b@v1", "endpoint": "provider-a::model-b",
            "route_endpoint_id": "provider-a::model-b", "arm": "arm-a", "arm_id": "arm-a",
            "harness": "generic-agent-loop", "moniker": "builder", "role": "builder",
            "context": "build-dispatch", "instance_key": instance_key,
            "instance": {
                "provider": "provider-a", "model": "model-b",
                "system_prompt": {"ref": "prompt", "sha256": "b" * 64},
                "tools": {"ref": "tools", "sha256": "c" * 64},
                "role": "builder", "moniker": "builder", "context": "build-dispatch",
            },
            "run": {"session_id": None, "workflow": "build-dispatch.yml", "run_id": "123",
                    "run_attempt": 1, "url": "https://github.com/example/repo/actions/runs/123"},
            "run_id": "123", "set_index": 1, "cumulative_n": 1,
            "selection_reason": "eligible arm",
            "selection": {"arm": "arm-a", "basis": "eligible arm", "manager": "build-dispatch", "request": "1"},
            "outcome": {"status": "dispatched", "summary": "pending", "artifact": None,
                        "evidence_ref": "example/repo#1", "origin": "live",
                        "corroboration_state": "single-leg", "gate_call": None, "confirmed": None},
            "usage": {"status": "not_established", "tokens_in": None, "tokens_out": None,
                      "tokens": None, "cost": None, "latency_ms": None, "retries": 0,
                      "bucket_slice_id": "arm-a:primary"},
            "quota": {"pool": "provider-a", "slice": "primary", "cost_class": "standard"},
            "quota_class": "primary", "origin": "live", "arm_state": "unknown",
            "provider_model": {"provider": "provider-a", "model": "model-b", "version": "v1"},
            "doe_arm": {"tournament_id": "build-arm-pool-v1", "tournament_issue": 5151,
                        "arm_id": "arm-a", "harness": "generic-agent-loop", "set_index": 1,
                        "cumulative_n": 1, "selection_reason": "eligible arm", "quota_class": "primary"},
            "actions_run_ids": [{"workflow": "build-dispatch.yml", "run_id": "123", "run_attempt": 1,
                                 "url": "https://github.com/example/repo/actions/runs/123"}],
            "routing": {"route": "build-dispatch", "route_class": "runtime-selected-provider-arm",
                        "endpoint_id": "provider-a::model-b", "selection_reason": "eligible arm"},
            "context_available": {
                "repository": "example/repo", "source_ref": "build/issue-1", "source_sha": "a" * 40,
                "task_ref": "https://github.com/example/repo/issues/1", "task_body_sha256": "d" * 64,
                "task_title_sha256": "e" * 64, "task_title_bytes": 10, "task_body_bytes": 24, "reference_bytes_total": 100, "available_bytes_total": 134,
                "refs": [{"ref": "CLAUDE.md", "sha256": "a" * 64, "bytes": 100}],
            },
            "prompt_refs": [{"ref": "prompt", "sha256": "b" * 64},
                            {"ref": "example/repo#1:issue-title", "sha256": "e" * 64},
                            {"ref": "example/repo#1:issue-body", "sha256": "d" * 64}],
            "tool_refs": [{"ref": "tools", "sha256": "c" * 64}],
            "preflight_stamp": {
                "captured_at": "2026-12-03T19:00:00Z",
                "host": {"hostname": "runner", "os": "Linux", "release": "6.x",
                         "runner_os": "Linux", "runner_arch": "X64"},
                "resources": {"ram_total_kb": 1000000, "ram_available_kb": 700000,
                              "disk_total_bytes": 1000000000, "disk_free_bytes": 700000000,
                              "load1": 1.0, "headroom_ratio": 0.7, "headroom_state": "HEALTHY"},
            },
        }

    def test_union_stamp_requires_filled_dispatch_fields(self):
        dispatch.validate_stamp(self.stamp())

    def test_merge_preserves_dispatch_timestamp_and_builder_outcome(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            preflight = root / "preflight.json"
            target = root / "stamp.json"
            full = self.stamp()
            preflight.write_text(json.dumps(full))
            builder_stamp = self.stamp()
            builder_stamp["run"]["session_id"] = "session-1"
            builder_stamp["outcome"]["status"] = "completed"
            builder_stamp["usage"]["status"] = "measured"
            target.write_text(json.dumps(builder_stamp))
            merged = dispatch.merge_stamp(target, preflight)
            self.assertEqual(merged["dispatch_timestamp"], "2026-12-03T19:00:00Z")
            self.assertEqual(merged["outcome"]["status"], "completed")
            self.assertEqual(merged["usage"]["status"], "measured")
            self.assertEqual(merged["run"]["session_id"], "session-1")
            self.assertEqual(merged["selection"]["arm"], "arm-a")

    def test_emit_builds_real_baseten_and_gemini_dispatch_stamps(self):
        import argparse
        with tempfile.TemporaryDirectory() as tmp:
            body = Path(tmp) / "issue.json"
            body.write_text(json.dumps({"title": "QUE #6012", "body": "QUE #6012 acceptance task"}))
            for arm_id in ("baseten-gpt-oss", "gemini-cli"):
                args = argparse.Namespace(
                    registry=str(ROOT / "ops/dispatch/build-arms.json"),
                    arm_id=arm_id, issue="6012", repository="timerloggedout-spec/termux-monorepo",
                    task_body_file=str(body), selection_reason="eligible arm", quota_class="primary",
                    run_id="47171154225", run_attempt="2", trigger="workflow_dispatch",
                    source_sha="a" * 40, source_ref="build/issue-6012",
                    server_url="https://github.com", workflow="build-dispatch",
                )
                stamp = dispatch.build_stamp(args)
                dispatch.validate_stamp(stamp)
                self.assertEqual(stamp["actions_run_ids"][0]["run_attempt"], 2)
                self.assertEqual(stamp["provider_model"]["provider"], "baseten" if arm_id.startswith("baseten") else "google")
                self.assertEqual(stamp["doe_arm"]["arm_id"], arm_id)
                self.assertNotEqual(stamp["instance_key"], dispatch.NOT_ESTABLISHED)
                self.assertTrue(stamp["prompt_refs"][0]["sha256"])
                self.assertTrue(stamp["tool_refs"][0]["sha256"])
                self.assertTrue(stamp["preflight_stamp"]["captured_at"])
                context = stamp["context_available"]
                self.assertEqual(context["available_bytes_total"], context["task_title_bytes"] + context["task_body_bytes"] + context["reference_bytes_total"])

    def test_incomplete_provider_is_rejected(self):
        stamp = self.stamp()
        stamp["provider_model"]["provider"] = dispatch.NOT_ESTABLISHED
        with self.assertRaises(ValueError):
            dispatch.validate_stamp(stamp)


class EnvironmentStatsTests(unittest.TestCase):
    def sources(self, root, count=537, replacement=True):
        availability = root / "availability.jsonl"
        vm_state = root / "vm-state.jsonl"
        start = datetime.now(timezone.utc) - timedelta(minutes=30 * (count - 1) + 15)
        rows = []
        for index in range(count):
            ts = (start + timedelta(minutes=30 * index)).isoformat().replace("+00:00", "Z")
            rows.append({
                "ts_utc": ts, "vm_ram_total_gb": 7.75, "vm_ram_avail_gb": 2.0 + index / 1000,
                "disk_free_gb": 111.0, "load1": 1.25, "tailnet_peers": ["private-peer"],
            })
        unrelated = {"ts_utc": "2026-11-19T00:00:00Z", "leg": "unrelated-probe", "status": "ok"}
        availability.write_text(json.dumps(unrelated) + "\n" + "".join(json.dumps(row) + "\n" for row in rows))
        events = []
        if replacement:
            events = [
                {"ts_utc": rows[20]["ts_utc"], "event": "VM_REPLACED_OR_REBOOTED", "machine_id": "private-id"},
                {"ts_utc": rows[21]["ts_utc"], "event": "UNITS_RESTORED"},
            ]
        vm_state.write_text("".join(json.dumps(row) + "\n" for row in events))
        return availability, vm_state

    def test_build_renders_three_series_and_sanitizes_source(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability, vm_state = self.sources(root)
            out = root / "site"
            manifest = stats.build(availability, vm_state, out, 537, 1, "Muse VM: availability.jsonl")
            page = (out / "index.html").read_text()
            data = json.loads((out / "environment-stats.json").read_text())
            self.assertEqual(manifest["sample_count"], 537)
            self.assertEqual(manifest["replacement_count"], 1)
            self.assertEqual(manifest["replacement_event_sources"], ["vm-state.jsonl"])
            self.assertIn("RAM availability and use", page)
            self.assertIn("System load", page)
            self.assertIn("Replacement cycle markers", page)
            self.assertNotIn("private-peer", json.dumps(data))
            self.assertNotIn("private-id", json.dumps(data))
            self.assertNotIn("private-peer", page)
            self.assertNotIn("private-id", page)

    def test_minimum_reading_cohort_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            availability, vm_state = self.sources(Path(tmp), count=536)
            with self.assertRaisesRegex(ValueError, "at least 537"):
                stats.build(availability, vm_state, Path(tmp) / "site", 537, 1, "Muse VM: availability.jsonl")

    def test_availability_log_can_supply_replacement_markers(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            availability, vm_state = self.sources(root, replacement=False)
            rows = availability.read_text().splitlines()
            marker = {"ts_utc": json.loads(rows[2])["ts_utc"], "event": "VM_REPLACED_OR_REBOOTED"}
            availability.write_text("\n".join(rows + [json.dumps(marker)]) + "\n")
            manifest = stats.build(availability, vm_state, root / "site", 537, 1, "Muse VM: availability.jsonl")
            self.assertEqual(manifest["replacement_count"], 1)
            self.assertEqual(manifest["replacement_event_sources"], ["availability.jsonl"])

    def test_stale_source_window_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            availability, vm_state = self.sources(Path(tmp))
            with self.assertRaisesRegex(ValueError, "stale"):
                stats.build(availability, vm_state, Path(tmp) / "site", 537, 1, "Muse VM: availability.jsonl", 0)

    def test_replacement_marker_is_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            availability, vm_state = self.sources(Path(tmp), replacement=False)
            with self.assertRaisesRegex(ValueError, "replacement markers"):
                stats.build(availability, vm_state, Path(tmp) / "site", 537, 1, "Muse VM: availability.jsonl")


class WorkflowContractTests(unittest.TestCase):
    def test_dispatch_preflight_precedes_receipt_and_fanout(self):
        workflow = (ROOT / ".github/workflows/build-dispatch.yml").read_text()
        preflight = workflow.index("Capture task body and dispatch-time provenance")
        receipt = workflow.index("Post dispatch receipt (D-h/D-i)")
        merge = workflow.index("dispatch_provenance.py merge")
        fanout = workflow.index("actions/workflows/dispatch-stamp-fanout.yml/dispatches")
        self.assertLess(preflight, receipt)
        self.assertLess(merge, fanout)
        artifact = workflow[workflow.index("name: Preserve dispatch-time provenance artifact"):]
        self.assertIn("path: |", artifact)
        self.assertIn("/tmp/dispatch-provenance.json", artifact)
        self.assertIn("/tmp/build-dispatch-stamp.json", artifact)

    def test_environment_refresh_reads_vm_and_supports_change_event(self):
        workflow = (ROOT / ".github/workflows/environment-stats-refresh.yml").read_text()
        self.assertIn("repository_dispatch:", workflow)
        self.assertIn("mesh-availability-updated", workflow)
        self.assertIn("tailscale/github-action@v4", workflow)
        self.assertIn("availability.jsonl", workflow)
        self.assertIn("vm-state.jsonl", workflow)
        self.assertIn("--min-readings 537", workflow)
        self.assertIn("--max-age-minutes 90", workflow)
        self.assertIn('--source-ref "$GITHUB_REF"', workflow)

    def test_dispatch_schema_is_closed_and_requires_union_fields(self):
        schema = json.loads((ROOT / "docs/BUILD-DISPATCH-PROVENANCE.schema.json").read_text())
        self.assertFalse(schema["additionalProperties"])
        self.assertFalse(schema["properties"]["instance"]["additionalProperties"])
        required = set(schema["required"])
        self.assertTrue({"provider_model", "doe_arm", "actions_run_ids", "routing",
                         "context_available", "prompt_refs", "tool_refs", "preflight_stamp"}.issubset(required))
        context_required = set(schema["properties"]["context_available"]["required"])
        self.assertTrue({"task_title_sha256", "task_title_bytes", "task_body_sha256",
                         "task_body_bytes", "reference_bytes_total", "available_bytes_total"}.issubset(context_required))

    def test_canonical_pages_publisher_includes_environment_stats(self):
        workflow = (ROOT / ".github/workflows/tribute-dashboard-deploy.yml").read_text()
        self.assertIn("apps/environment-stats/**", workflow)
        self.assertIn("cp -a apps/environment-stats/generated/. _site/environment-stats/", workflow)


if __name__ == "__main__":
    unittest.main()
