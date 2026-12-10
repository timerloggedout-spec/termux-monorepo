import copy
import hashlib
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "tests/fixtures/flywheel-utilization"
sys.path.insert(0, str(ROOT / "scripts/ops"))
import flywheel_utilization as observer


class FlywheelUtilizationTests(unittest.TestCase):
    def setUp(self):
        self.registry_bytes = (FIXTURES / "registry.json").read_bytes()
        self.observations_bytes = (FIXTURES / "observations.json").read_bytes()
        self.registry = json.loads(self.registry_bytes)
        self.observations = json.loads(self.observations_bytes)

    def report(self, registry=None, observations=None, window=None):
        registry_bytes = self.registry_bytes if registry is None else json.dumps(registry, sort_keys=True).encode()
        observations_bytes = self.observations_bytes if observations is None else json.dumps(observations, sort_keys=True).encode()
        return observer.build_report(registry_bytes, observations_bytes, window)

    def channel(self, report, channel_id="FLY-005"):
        return next(item for item in report["channels"] if item["report_key"]["channel"] == channel_id)

    def test_registry_drives_active_reports_and_retired_is_history_only(self):
        report = self.report()
        ids = [item["report_key"]["channel"] for item in report["channels"]]
        self.assertEqual(ids, ["FLY-003", "FLY-005", "FLY-009"])
        self.assertEqual(report["retired_history"][0]["channel"], "FLY-002")
        self.assertNotIn("FLY-002", ids)
        self.assertEqual(self.channel(report, "FLY-009")["registry_status"], "proposed")

    def test_metrics_cadence_requests_and_citations_are_explicit(self):
        channel = self.channel(self.report())
        self.assertEqual(channel["metrics"]["event_coverage"]["numerator"], 1)
        self.assertEqual(channel["metrics"]["event_coverage"]["denominator"], 2)
        self.assertEqual(channel["metrics"]["event_coverage"]["ratio"], 0.5)
        self.assertEqual(channel["metrics"]["cadence_coverage"]["ratio"], 0.75)
        self.assertEqual(channel["metrics"]["request_closure"]["ratio"], 0.5)
        self.assertEqual(channel["checks"]["round_trip"]["status"], "PASS")
        self.assertEqual(channel["checks"]["cadence_misses"]["details"]["proven_misses"], 1)
        self.assertEqual(channel["checks"]["overdue_requests"]["details"]["overdue_requests"], 1)
        self.assertEqual(channel["checks"]["append_only"]["status"], "PASS")
        self.assertTrue(channel["checks"]["schema"]["evidence"])
        self.assertEqual(channel["checks"]["confirmation_routing"]["status"], "DEFECT")
        self.assertEqual(channel["checks"]["semantic_convention"]["status"], "DRIFT")
        self.assertTrue(channel["review_flags"][0]["review_required"])

    def test_schema_and_append_only_defects_are_machine_deterministic(self):
        observations = copy.deepcopy(self.observations)
        records = observations["channels"]["FLY-005"]["source_snapshot"]["records"]
        del records[0]["body"]
        report = self.report(observations=observations)
        self.assertEqual(self.channel(report)["checks"]["schema"]["status"], "DEFECT")

        observations = copy.deepcopy(self.observations)
        observations["channels"]["FLY-005"]["source_snapshot"]["records"][0]["body"] = "changed"
        report = self.report(observations=observations)
        self.assertEqual(self.channel(report)["checks"]["append_only"]["status"], "DEFECT")

    def test_round_trip_and_path_drift_are_checked_separately(self):
        observations = copy.deepcopy(self.observations)
        observations["channels"]["FLY-005"]["round_trip"]["reply"] = {"from": "muse-vm", "to": "manus-cue"}
        observations["channels"]["FLY-005"]["observed_path"] = "cue/archive.jsonl"
        channel = self.channel(self.report(observations=observations))
        self.assertEqual(channel["checks"]["round_trip"]["status"], "DEFECT")
        self.assertEqual(channel["checks"]["path_drift"]["status"], "DRIFT")

    def test_missing_runtime_proof_is_unknown_and_zero_denominators_are_na(self):
        missing = {"window": "w", "channels": {}}
        channel = self.channel(self.report(observations=missing))
        for metric in ("event_coverage", "cadence_coverage", "request_closure"):
            self.assertEqual(channel["metrics"][metric]["status"], "UNKNOWN")
        self.assertEqual(channel["checks"]["cadence_misses"]["status"], "UNKNOWN")

        empty = copy.deepcopy(self.observations)
        data = empty["channels"]["FLY-005"]
        data["events"] = []
        data["requests"] = []
        data["cadence"] = {
            "expected_cycles": 0,
            "observed_cycles": 0,
            "expected_proof_ref": "expected-proof",
            "observed_proof_ref": "observed-proof",
        }
        channel = self.channel(self.report(observations=empty))
        for metric in ("event_coverage", "cadence_coverage", "request_closure"):
            self.assertIsNone(channel["metrics"][metric]["ratio"])
            self.assertIn("N/A", channel["metrics"][metric]["note"])

    def test_permission_gap_requires_live_access_proof(self):
        observations = copy.deepcopy(self.observations)
        data = observations["channels"]["FLY-005"]
        self.assertEqual(self.channel(self.report(observations=observations))["checks"]["permission_access"]["status"], "UNKNOWN")
        data["access_check"]["live"] = True
        data["access_check"]["proof_ref"] = "live-probe-run-17"
        channel = self.channel(self.report(observations=observations))
        self.assertEqual(channel["checks"]["permission_access"]["status"], "DEFECT")

    def test_confirmation_route_passes_only_at_registered_target(self):
        observations = copy.deepcopy(self.observations)
        observations["channels"]["FLY-005"]["routing_events"][0]["route_channel"] = "FLY-003"
        channel = self.channel(self.report(observations=observations))
        self.assertEqual(channel["checks"]["confirmation_routing"]["status"], "PASS")

    def test_secret_evidence_is_never_echoed(self):
        report_text = json.dumps(self.report())
        self.assertNotIn("ghp_aaaaaaaa", report_text)
        self.assertNotIn("hypothetical-secret", report_text)
        self.assertNotIn("password=", report_text)

    def test_report_is_deterministic_and_keyed_by_channel_window_and_source_sha(self):
        report_a = self.report()
        report_b = self.report()
        self.assertEqual(report_a, report_b)
        key = self.channel(report_a)["report_key"]
        self.assertEqual(key["window"], "2026-12-01/2026-12-07")
        self.assertEqual(len(key["source_sha256"]), 64)
        changed_window = self.report(window="2026-12-08/2026-12-09")
        self.assertNotEqual(key, self.channel(changed_window)["report_key"])

    def test_cli_keeps_source_fixture_bytes_unchanged(self):
        paths = [FIXTURES / "registry.json", FIXTURES / "observations.json"]
        before = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts/ops/flywheel_utilization.py"), "--registry", str(paths[0]), "--observations", str(paths[1])],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=False,
        )
        after = [hashlib.sha256(path.read_bytes()).hexdigest() for path in paths]
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, after)
        self.assertEqual(json.loads(result.stdout)["observer"], "flywheel-utilization/v1")

    def test_no_observation_file_still_emits_unknown_with_registry_discovery(self):
        report = observer.build_report(self.registry_bytes)
        self.assertEqual(len(report["channels"]), 3)
        self.assertIsNone(report["sources"]["observations_sha256"])
        self.assertEqual(self.channel(report)["metrics"]["event_coverage"]["status"], "UNKNOWN")


if __name__ == "__main__":
    unittest.main()
