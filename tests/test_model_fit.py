import json
import math
import unittest
from pathlib import Path

from she.metrics.model_fit import (
    CalibrationMetrics,
    calibration_metrics,
    comparability_group,
    expected_calibration_error,
    brier_score,
    predictive_fit,
)

ROOT = Path(__file__).resolve().parents[1]


class ModelFitReducerTest(unittest.TestCase):
    def test_predictive_fit_uses_negative_mean_log_probability(self):
        metrics = predictive_fit(
            [math.log(0.5), math.log(0.25)],
            expected_token_count=2,
            utf8_bytes=4,
        )
        self.assertEqual(metrics.status, "measured")
        self.assertEqual(metrics.token_count, 2)
        self.assertAlmostEqual(metrics.total_nll_nats, -math.log(0.5) - math.log(0.25))
        self.assertAlmostEqual(metrics.mean_nll_nats_per_token, -math.log(0.125) / 2)
        self.assertAlmostEqual(metrics.exp_mean_nll, math.sqrt(8.0))
        self.assertAlmostEqual(metrics.nll_nats_per_utf8_byte, metrics.total_nll_nats / 4)
        self.assertAlmostEqual(
            metrics.bits_per_utf8_byte,
            metrics.total_nll_nats / (4 * math.log(2)),
        )
        self.assertEqual(metrics.logprob_coverage, 1.0)

    def test_partial_logprob_coverage_is_censored(self):
        metrics = predictive_fit(
            [math.log(0.5)],
            expected_token_count=2,
            utf8_bytes=4,
        )
        self.assertEqual(metrics.status, "censored")
        self.assertEqual(metrics.logprob_coverage, 0.5)
        self.assertIsNotNone(metrics.mean_nll_nats_per_token)

    def test_missing_logprobs_remain_unavailable(self):
        metrics = predictive_fit([], expected_token_count=10, utf8_bytes=20)
        self.assertEqual(metrics.status, "unavailable")
        self.assertIsNone(metrics.total_nll_nats)
        self.assertIsNone(metrics.exp_mean_nll)
        self.assertEqual(metrics.logprob_coverage, 0.0)

    def test_invalid_logprob_domain_is_rejected(self):
        for values in ([0.1], [float("nan")], [float("inf")]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    predictive_fit(values)

    def test_invalid_counts_are_rejected(self):
        with self.assertRaises(ValueError):
            predictive_fit([math.log(0.5)], expected_token_count=0)
        with self.assertRaises(ValueError):
            predictive_fit([math.log(0.5)], utf8_bytes=0)

    def test_brier_score_matches_hand_calculation(self):
        self.assertAlmostEqual(brier_score([0.8, 0.2], [1, 0]), 0.04)
        self.assertIsNone(brier_score([], []))

    def test_calibration_summary_keeps_method_and_sample_count(self):
        metrics = calibration_metrics([0.8, 0.2], [1, 0], bins=2)
        self.assertIsInstance(metrics, CalibrationMetrics)
        self.assertEqual(metrics.sample_count, 2)
        self.assertEqual(metrics.ece_bins, 2)
        self.assertEqual(metrics.ece_method, "equal_width")
        self.assertAlmostEqual(metrics.brier_score, 0.04)
        self.assertAlmostEqual(metrics.ece, 0.2)
        self.assertIsNone(calibration_metrics([], [], bins=2))

    def test_brier_rejects_invalid_probabilities_and_lengths(self):
        with self.assertRaises(ValueError):
            brier_score([1.2], [1])
        with self.assertRaises(ValueError):
            brier_score([0.5], [1, 0])

    def test_ece_uniform_bins_matches_hand_calculation(self):
        # Each observation lands in its own bin with a 0.1 calibration gap.
        self.assertAlmostEqual(
            expected_calibration_error([0.1, 0.9], [0, 1], bins=2),
            0.1,
        )
        self.assertIsNone(expected_calibration_error([], [], bins=10))

    def test_token_comparability_requires_tokenizer_identity(self):
        base = {
            "corpus_sha256": "a" * 64,
            "scoring_protocol": "teacher_forced_next_token",
            "log_base": "e",
            "context_policy": "fixed-window-v1",
            "boundary_policy": "bos-eos-v1",
            "tokenizer_id": "tok-a@1",
        }
        other = dict(base, tokenizer_id="tok-b@1")
        self.assertNotEqual(
            comparability_group(base, normalization="token"),
            comparability_group(other, normalization="token"),
        )

    def test_byte_comparability_ignores_tokenizer_but_requires_same_corpus(self):
        base = {
            "corpus_sha256": "a" * 64,
            "scoring_protocol": "teacher_forced_next_token",
            "log_base": "e",
            "context_policy": "fixed-window-v1",
            "boundary_policy": "bos-eos-v1",
            "tokenizer_id": "tok-a@1",
        }
        other = dict(base, tokenizer_id="tok-b@1")
        changed_corpus = dict(other, corpus_sha256="b" * 64)
        self.assertEqual(
            comparability_group(base, normalization="byte"),
            comparability_group(other, normalization="byte"),
        )
        self.assertNotEqual(
            comparability_group(base, normalization="byte"),
            comparability_group(changed_corpus, normalization="byte"),
        )

    def test_comparability_is_unavailable_when_required_metadata_is_missing(self):
        self.assertIsNone(comparability_group({"corpus_sha256": "a" * 64}))


class ModelFitSchemaTest(unittest.TestCase):
    def test_schema_is_closed_and_uses_non_colliding_names(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(schema["properties"]["schema"]["const"], "3l0.model_fit.v1")
        self.assertEqual(schema["properties"]["event_type"]["const"], "model_fit")
        for forbidden in ("prompt", "completion", "tool_payload", "credentials", "secret", "token_text"):
            self.assertNotIn(forbidden, schema["properties"])
        self.assertIn("mean_nll_nats_per_token", schema["properties"])
        self.assertIn("exp_mean_nll", schema["properties"])
        self.assertIn("calibration", schema["properties"])
        self.assertIn("comparability_group", schema["properties"])


if __name__ == "__main__":
    unittest.main()
