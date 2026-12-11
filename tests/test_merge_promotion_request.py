#!/usr/bin/env python3
"""Regression tests for the promotion repository_dispatch payload contract."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/ci"))

from validate_merge_promotion_request import (  # noqa: E402
    RequestValidationError,
    validate_event,
)

SHA = "A" * 40


def event(*, pr_number=6101, expected_head_sha=SHA, merge_method="squash", action="merge_promotion_request"):
    return {
        "action": action,
        "client_payload": {
            "pr_number": pr_number,
            "expected_head_sha": expected_head_sha,
            "merge_method": merge_method,
        },
    }


class MergePromotionRequestValidation(unittest.TestCase):
    def test_numeric_pr_exact_sha_and_allowed_method_are_normalized(self):
        result = validate_event(event())
        self.assertEqual(result, {
            "pr_number": "6101",
            "expected_head_sha": "a" * 40,
            "merge_method": "squash",
        })

    def test_every_documented_merge_method_is_allowlisted(self):
        for method in ("merge", "squash", "rebase"):
            with self.subTest(method=method):
                self.assertEqual(validate_event(event(merge_method=method))["merge_method"], method)

    def test_event_action_and_payload_object_are_required(self):
        with self.assertRaisesRegex(RequestValidationError, "action"):
            validate_event(event(action="other"))
        with self.assertRaisesRegex(RequestValidationError, "client_payload"):
            validate_event({"action": "merge_promotion_request", "client_payload": []})

    def test_pr_number_requires_positive_json_integer(self):
        for value in ("6101", True, 0, -1, 1.5, None):
            with self.subTest(value=value):
                with self.assertRaisesRegex(RequestValidationError, "positive JSON integer"):
                    validate_event(event(pr_number=value))

    def test_sha_requires_exactly_40_hex_characters(self):
        for value in ("f" * 39, "f" * 41, "g" * 40, 123):
            with self.subTest(value=value):
                with self.assertRaisesRegex(RequestValidationError, "40 hexadecimal"):
                    validate_event(event(expected_head_sha=value))

    def test_merge_method_requires_exact_allowlisted_value(self):
        for value in ("", "squash; echo unsafe", "default", None):
            with self.subTest(value=value):
                with self.assertRaisesRegex(RequestValidationError, "allowlist"):
                    validate_event(event(merge_method=value))


if __name__ == "__main__":
    unittest.main()
