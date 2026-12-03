from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.ops.validate_execution_route_completion import (
    ExecutionRouteError,
    assess_completion,
    validate_completion,
)


FIXTURES = Path(__file__).resolve().parent / "fixtures" / "execution-route-completion"


def fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class ExecutionRouteCompletionTests(unittest.TestCase):
    def test_complete_provider_actions_receipt_passes(self):
        result = validate_completion(fixture("valid.json"))
        self.assertEqual(result["classification"], "COMPLETE")
        self.assertTrue(result["valid"])

    def test_missing_preflight_is_deviation_and_rejected(self):
        record = fixture("missing-preflight.json")
        result = assess_completion(record)
        self.assertEqual(result["classification"], "DEVIATION")
        self.assertIn("missing-preflight-stamp", result["reason_codes"])
        with self.assertRaises(ExecutionRouteError) as caught:
            validate_completion(record)
        self.assertEqual(caught.exception.classification, "DEVIATION")

    def test_seat_execution_is_deviation_even_with_all_stamps(self):
        record = fixture("seat-executed.json")
        result = assess_completion(record)
        self.assertEqual(result["classification"], "DEVIATION")
        self.assertIn("seat-executed", result["reason_codes"])
        with self.assertRaises(ExecutionRouteError):
            validate_completion(record)

    def test_post_dispatch_preflight_is_deviation(self):
        record = fixture("valid.json")
        record["preflight_stamp"]["captured_at"] = "2026-12-03T17:46:26Z"
        result = assess_completion(record)
        self.assertEqual(result["classification"], "DEVIATION")
        self.assertIn("preflight-after-dispatch", result["reason_codes"])

    def test_preflight_must_match_selected_arm_provider_and_model(self):
        record = fixture("valid.json")
        record["preflight_stamp"]["arm_id"] = "other-arm"
        record["preflight_stamp"]["provider"] = "other-provider"
        record["preflight_stamp"]["model"] = "other-model"
        result = assess_completion(record)
        self.assertEqual(result["classification"], "DEVIATION")
        self.assertEqual(set(result["reason_codes"]), {
            "preflight-arm-mismatch", "preflight-provider-mismatch", "preflight-model-mismatch"
        })

    def test_headroom_must_cover_required_capacity(self):
        record = fixture("valid.json")
        record["preflight_stamp"]["headroom"]["available"] = 100
        result = assess_completion(record)
        self.assertEqual(result["classification"], "DEVIATION")
        self.assertIn("headroom-insufficient", result["reason_codes"])


if __name__ == "__main__":
    unittest.main()
