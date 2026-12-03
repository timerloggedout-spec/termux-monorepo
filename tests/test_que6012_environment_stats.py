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
        return {
            "dispatch_id": "dispatch-1",
            "schema": dispatch.SCHEMA,
            "dispatch_timestamp": "2026-12-03T19:00:00Z",
            "provider_model": {"provider": "provider-a", "model": "model-b", "version": "v1"},
            "doe_arm": {"tournament_id": "build-arm-pool-v1", "arm_id": "arm-a"},
            "actions_run_ids": [{"workflow": "build-dispatch.yml", "run_id": "123", "run_attempt": 1,
                                 "url": "https://github.com/example/repo/actions/runs/123"}],
            "routing": {"route": "build-dispatch", "route_class": "runtime-selected-provider-arm",
                        "endpoint_id": "provider-a::model-b", "selection_reason": "eligible arm"},
            "context_available": {
                "task_ref": "https://github.com/example/repo/issues/1",
                "source_sha": "a" * 40,
                "task_body_sha256": "d" * 64,
                "refs": [{"ref": "CLAUDE.md", "sha256": "a" * 64}],
            },
            "prompt_refs": [{"ref": "prompt", "sha256": "b" * 64}],
            "tool_refs": [{"ref": "tools", "sha256": "c" * 64}],
            "preflight_stamp": {"captured_at": "2026-12-03T19:00:00Z",
                                "resources": {"headroom_state": "HEALTHY"}},
        }

    def test_union_stamp_requires_filled_dispatch_fields(self):
        dispatch.validate_stamp(self.stamp())

    def test_merge_preserves_dispatch_timestamp_and_builder_outcome(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            preflight = root / "preflight.json"
            target = root / "stamp.json"
            full = self.stamp()
            full.update({
                "ts": full["dispatch_timestamp"], "provider": "provider-a", "model": "model-b",
                "model_version": "v1", "endpoint": "provider-a::model-b", "route_endpoint_id": "provider-a::model-b",
                "arm": "arm-a", "arm_id": "arm-a", "harness": "generic-agent-loop", "task_ref": "https://github.com/example/repo/issues/1",
                "trigger": "workflow_dispatch", "selection_reason": "eligible arm", "selection": {},
                "run": {}, "run_id": "123", "set_index": 1, "cumulative_n": 1, "quota": {},
                "quota_class": "primary", "instance": {}, "instance_key": "instance-a", "moniker": "builder",
                "role": "builder", "context": "build-dispatch", "task_class": "entry-build",
                "entry": "issue-1", "origin": "live", "arm_state": "unknown",
            })
            preflight.write_text(json.dumps(full))
            target.write_text(json.dumps({"dispatch_id": "dispatch-1",
                                          "outcome": {"status": "completed"},
                                          "usage": {"status": "measured"}}))
            merged = dispatch.merge_stamp(target, preflight)
            self.assertEqual(merged["dispatch_timestamp"], "2026-12-03T19:00:00Z")
            self.assertEqual(merged["outcome"]["status"], "completed")
            self.assertEqual(merged["usage"]["status"], "measured")

    def test_incomplete_provider_is_rejected(self):
        stamp = self.stamp()
        stamp["provider_model"]["provider"] = dispatch.NOT_ESTABLISHED
        with self.assertRaises(ValueError):
            dispatch.validate_stamp(stamp)


class EnvironmentStatsTests(unittest.TestCase):
    def sources(self, root, count=537, replacement=True):
        availability = root / "availability.jsonl"
        vm_state = root / "vm-state.jsonl"
        start = datetime(2026, 11, 20, tzinfo=timezone.utc)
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
            self.assertIn("RAM availability and use", page)
            self.assertIn("System load", page)
            self.assertIn("Replacement cycle markers", page)
            self.assertNotIn("private-peer", json.dumps(data))
            self.assertNotIn("private-id", json.dumps(data))

    def test_minimum_reading_cohort_is_enforced(self):
        with tempfile.TemporaryDirectory() as tmp:
            availability, vm_state = self.sources(Path(tmp), count=536)
            with self.assertRaisesRegex(ValueError, "at least 537"):
                stats.build(availability, vm_state, Path(tmp) / "site", 537, 1, "Muse VM: availability.jsonl")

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

    def test_environment_refresh_reads_vm_and_supports_change_event(self):
        workflow = (ROOT / ".github/workflows/environment-stats-refresh.yml").read_text()
        self.assertIn("repository_dispatch:", workflow)
        self.assertIn("mesh-availability-updated", workflow)
        self.assertIn("tailscale/github-action@v4", workflow)
        self.assertIn("availability.jsonl", workflow)
        self.assertIn("vm-state.jsonl", workflow)
        self.assertIn("--min-readings 537", workflow)

    def test_canonical_pages_publisher_includes_environment_stats(self):
        workflow = (ROOT / ".github/workflows/tribute-dashboard-deploy.yml").read_text()
        self.assertIn("apps/environment-stats/**", workflow)
        self.assertIn("cp -a apps/environment-stats/generated/. _site/environment-stats/", workflow)


if __name__ == "__main__":
    unittest.main()
