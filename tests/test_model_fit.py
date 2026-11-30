import json
import math
import unittest

import jsonschema
from pathlib import Path

from she.metrics.model_fit import (
    CalibrationMetrics,
    block_bootstrap_mean_nll,
    build_model_fit_record,
    calibration_metrics,
    comparability_group,
    comparability_groups,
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

    def test_document_block_bootstrap_is_reproducible(self):
        blocks = [
            [math.log(0.5), math.log(0.5)],
            [math.log(0.25)],
            [math.log(0.75), math.log(0.75)],
        ]
        first = block_bootstrap_mean_nll(blocks, resamples=200, seed=19)
        second = block_bootstrap_mean_nll(blocks, resamples=200, seed=19)
        self.assertEqual(first, second)
        self.assertEqual(first.method, "document_block_bootstrap")
        self.assertEqual(first.block_count, 3)
        self.assertEqual(first.resample_count, 200)
        self.assertLessEqual(first.mean_nll_lower, first.mean_nll_upper)

    def test_document_block_bootstrap_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            block_bootstrap_mean_nll([[math.log(0.5)]], resamples=200)
        with self.assertRaises(ValueError):
            block_bootstrap_mean_nll([[math.log(0.5)], []], resamples=200)
        with self.assertRaises(ValueError):
            block_bootstrap_mean_nll([[0.1], [math.log(0.5)]], resamples=200)
        with self.assertRaises(ValueError):
            block_bootstrap_mean_nll([[math.log(0.5)], [math.log(0.25)]], resamples=99)
        with self.assertRaises(ValueError):
            block_bootstrap_mean_nll([[math.log(0.5)], [math.log(0.25)]], seed=True)
        with self.assertRaises(ValueError):
            block_bootstrap_mean_nll(
                [[math.log(0.5)], [math.log(0.25)]], confidence_level=1.0
            )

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
        self.assertEqual(
            comparability_groups({"corpus_sha256": "a" * 64}),
            {"token": None, "byte": None},
        )


class ModelFitSchemaTest(unittest.TestCase):
    def valid_record(self):
        return {
            "schema": "3l0.model_fit.v1",
            "event_type": "model_fit",
            "evidence_id": "mf-001",
            "measurement_kind": "held_out_corpus",
            "provider": "provider-a",
            "model_id": "model-a@1",
            "instance_key": "a" * 64,
            "corpus_id": "heldout-v1",
            "corpus_sha256": "b" * 64,
            "corpus_bytes": 1200,
            "tokenizer_id": "tokenizer-a@1",
            "scoring_protocol": "teacher_forced_next_token",
            "context_policy": "fixed-window-v1",
            "boundary_policy": "bos-eos-v1",
            "log_base": "e",
            "token_count": 600,
            "expected_token_count": 600,
            "utf8_bytes": 1200,
            "total_nll_nats": 480.0,
            "mean_nll_nats_per_token": 0.8,
            "nll_nats_per_utf8_byte": 0.4,
            "bits_per_utf8_byte": 0.577078,
            "exp_mean_nll": 2.225541,
            "logprob_coverage": 1.0,
            "comparability": {"token": "c" * 64, "byte": "e" * 64},
            "status": "measured",
            "experiment_id": "model-fit-x-manager-v1",
            "cohort": "pfe-pilot-1",
            "observed_at": "2026-11-30T00:00:00Z",
            "source_sha": "d" * 40,
            "calculation_id": "model-fit/v1",
            "uncertainty": {
                "method": "document_block_bootstrap",
                "confidence_level": 0.95,
                "block_count": 12,
                "resample_count": 1000,
                "seed": 20261130,
                "algorithm_version": "block-bootstrap/v1",
                "mean_nll_lower": 0.75,
                "mean_nll_upper": 0.85,
            },
            "calibration": {
                "sample_count": 20,
                "brier_score": 0.12,
                "ece": 0.08,
                "ece_bins": 10,
                "ece_method": "equal_width",
            },
            "evidence_refs": [],
        }

    def metadata(self, *, measurement_kind="held_out_corpus"):
        held_out = measurement_kind == "held_out_corpus"
        return {
            "evidence_id": "mf-builder-001",
            "measurement_kind": measurement_kind,
            "provider": "provider-a",
            "model_id": "model-a@1",
            "instance_key": "a" * 64,
            "corpus_id": "heldout-v1" if held_out else None,
            "corpus_sha256": "b" * 64 if held_out else None,
            "corpus_bytes": 4 if held_out else None,
            "tokenizer_id": "tokenizer-a@1",
            "scoring_protocol": "teacher_forced_next_token",
            "context_policy": "fixed-window-v1",
            "boundary_policy": "bos-eos-v1",
            "log_base": "e",
            "experiment_id": "model-fit-x-manager-v1",
            "cohort": "pfe-pilot-1",
            "observed_at": "2026-11-30T00:00:00Z",
            "source_sha": "d" * 40,
            "calculation_id": "model-fit/v1",
            "evidence_refs": [],
        }

    def test_record_builder_produces_schema_valid_held_out_event(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        metrics = predictive_fit(
            [math.log(0.5), math.log(0.25)],
            expected_token_count=2,
            utf8_bytes=4,
        )
        uncertainty = block_bootstrap_mean_nll(
            [[math.log(0.5)], [math.log(0.25)]], resamples=100, seed=7
        )
        calibration = calibration_metrics([0.8, 0.2], [1, 0], bins=2)
        record = build_model_fit_record(
            self.metadata(),
            metrics,
            uncertainty=uncertainty,
            calibration=calibration,
        )
        jsonschema.validate(record, schema)
        self.assertEqual(set(record["comparability"]), {"token", "byte"})
        self.assertIsNotNone(record["comparability"]["token"])
        self.assertIsNotNone(record["comparability"]["byte"])

    def test_record_builder_produces_schema_valid_generation_event(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        metrics = predictive_fit([math.log(0.5)], expected_token_count=1, utf8_bytes=1)
        record = build_model_fit_record(
            self.metadata(measurement_kind="generation_logprobs"),
            metrics,
        )
        jsonschema.validate(record, schema)
        self.assertEqual(record["comparability"], {"token": None, "byte": None})
        self.assertIsNone(record["uncertainty"])

    def test_record_builder_rejects_private_or_inconsistent_metadata(self):
        metrics = predictive_fit([math.log(0.5)], expected_token_count=1, utf8_bytes=1)
        with self.assertRaises(ValueError):
            build_model_fit_record(dict(self.metadata(), prompt="private"), metrics)
        with self.assertRaises(ValueError):
            build_model_fit_record(dict(self.metadata(), corpus_sha256=None), metrics)

    def test_schema_validates_complete_held_out_record(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.validate(self.valid_record(), schema)

    def test_schema_accepts_generation_record_with_null_corpus_identity(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        record = self.valid_record()
        record.update({
            "measurement_kind": "generation_logprobs",
            "corpus_id": None,
            "corpus_sha256": None,
            "corpus_bytes": None,
            "comparability": {"token": None, "byte": None},
            "uncertainty": None,
        })
        jsonschema.validate(record, schema)

    def test_schema_accepts_censored_partial_coverage(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        record = self.valid_record()
        record.update({
            "status": "censored",
            "token_count": 1,
            "expected_token_count": 2,
            "total_nll_nats": 0.8,
            "mean_nll_nats_per_token": 0.8,
            "nll_nats_per_utf8_byte": 0.0006667,
            "bits_per_utf8_byte": 0.000962,
            "exp_mean_nll": 2.225541,
            "logprob_coverage": 0.5,
        })
        jsonschema.validate(record, schema)

    def test_schema_accepts_unavailable_measurement_with_null_metrics(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        record = self.valid_record()
        record.update({
            "status": "unavailable",
            "token_count": 0,
            "expected_token_count": 600,
            "total_nll_nats": None,
            "mean_nll_nats_per_token": None,
            "nll_nats_per_utf8_byte": None,
            "bits_per_utf8_byte": None,
            "exp_mean_nll": None,
            "logprob_coverage": 0.0,
            "uncertainty": None,
        })
        jsonschema.validate(record, schema)

    def test_schema_rejects_raw_prompt_payload(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json").read_text(encoding="utf-8")
        )
        record = self.valid_record()
        record["prompt"] = "private input"
        with self.assertRaises(jsonschema.ValidationError):
            jsonschema.validate(record, schema)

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
        self.assertIn("comparability", schema["properties"])
        self.assertIn("uncertainty", schema["properties"])


if __name__ == "__main__":
    unittest.main()
