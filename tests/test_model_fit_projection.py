import copy
import unittest

from she.metrics.model_fit import comparability_groups
from she.metrics.model_fit_projection import project_model_fit_view


class ModelFitProjectionTest(unittest.TestCase):
    def setUp(self):
        self.instance_key = "a" * 64
        self.pfe = {
            "schema": "3l0.model_fit.v1",
            "event_type": "model_fit",
            "evidence_id": "mf-001",
            "measurement_kind": "held_out_corpus",
            "provider": "provider-a",
            "model_id": "model-a@1",
            "instance_key": self.instance_key,
            "corpus_id": "heldout-v1",
            "corpus_sha256": "b" * 64,
            "corpus_bytes": 1000,
            "tokenizer_id": "tokenizer-a@1",
            "scoring_protocol": "teacher_forced_next_token",
            "context_policy": "fixed-window-v1",
            "boundary_policy": "bos-eos-v1",
            "log_base": "e",
            "token_count": 500,
            "expected_token_count": 500,
            "utf8_bytes": 1000,
            "total_nll_nats": 400.0,
            "mean_nll_nats_per_token": 0.8,
            "nll_nats_per_utf8_byte": 0.4,
            "bits_per_utf8_byte": 0.577078,
            "exp_mean_nll": 2.225541,
            "logprob_coverage": 1.0,
            "comparability": {"token": "d" * 64, "byte": "e" * 64},
            "status": "measured",
            "cohort": "cohort-1",
            "source_sha": "c" * 40,
            "calculation_id": "model-fit/v1",
            "evidence_refs": ["https://example.test/pfe/mf-001"],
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
        }
        self.pfe["comparability"] = comparability_groups(self.pfe)

    def experiment(self, experiment_id, status, *, cohort="cohort-1", instance_key=None):
        return {
            "experiment_id": experiment_id,
            "cohort": cohort,
            "status": status,
            "treatment": {
                "instance": {
                    "provider": "provider-a",
                    "model": "model-a@1",
                    "instance_key": instance_key or self.instance_key,
                }
            },
            "evidence_refs": [f"https://example.test/experiments/{experiment_id}"],
        }

    def test_joins_only_matching_instance_and_cohort(self):
        experiments = [
            self.experiment(f"run-{i}", "passed" if i < 7 else "failed")
            for i in range(10)
        ]
        experiments.extend([
            self.experiment("skip-1", "skipped"),
            self.experiment("blocked-1", "blocked"),
            self.experiment("other-cohort", "passed", cohort="cohort-2"),
            self.experiment("other-instance", "passed", instance_key="d" * 64),
        ])
        view = project_model_fit_view([self.pfe], experiments)[0]
        outcomes = view["task_outcomes"]
        self.assertEqual(view["view_version"], "3l0.model_fit_diagnostic.v1")
        self.assertEqual(view["fit"]["status"], "measured")
        self.assertEqual(view["fit"]["uncertainty"]["method"], "document_block_bootstrap")
        self.assertEqual(outcomes["completed_runs"], 10)
        self.assertEqual(outcomes["passed"], 7)
        self.assertEqual(outcomes["failed"], 3)
        self.assertEqual(outcomes["skipped"], 1)
        self.assertEqual(outcomes["blocked"], 1)
        self.assertAlmostEqual(outcomes["success_rate"], 0.7)
        self.assertAlmostEqual(outcomes["wilson_low"], 0.39677814746)
        self.assertAlmostEqual(outcomes["wilson_high"], 0.89220873259)
        self.assertEqual(len(outcomes["experiment_ids"]), 12)
        self.assertEqual(len(outcomes["completed_experiment_ids"]), 10)
        self.assertEqual(len(view["evidence_refs"]), 13)

    def test_unscoped_pfe_evidence_remains_unjoined(self):
        pfe = dict(self.pfe, cohort=None)
        view = project_model_fit_view([pfe], [self.experiment("run-1", "passed")])[0]
        self.assertEqual(view["task_outcomes"]["status"], "unavailable")
        self.assertEqual(view["task_outcomes"]["reason"], "cohort_unscoped")
        self.assertEqual(view["task_outcomes"]["completed_runs"], 0)

    def test_unavailable_fit_and_missing_comparability_stay_explicit(self):
        pfe = dict(
            self.pfe,
            status="unavailable",
            comparability={"token": None, "byte": None},
            uncertainty=None,
            measurement_kind="generation_logprobs",
            corpus_id=None,
            corpus_sha256=None,
            corpus_bytes=None,
            token_count=0,
            expected_token_count=None,
            utf8_bytes=None,
            total_nll_nats=None,
            logprob_coverage=None,
            mean_nll_nats_per_token=None,
            nll_nats_per_utf8_byte=None,
            bits_per_utf8_byte=None,
            exp_mean_nll=None,
        )
        view = project_model_fit_view([pfe], [])[0]
        self.assertEqual(view["fit"]["status"], "unavailable")
        self.assertIsNone(view["comparability"]["token"])
        self.assertIsNone(view["comparability"]["byte"])
        self.assertEqual(view["task_outcomes"]["status"], "unavailable")

    def test_projection_rejects_stale_comparability_hashes(self):
        bad = dict(
            self.pfe,
            comparability={
                "token": "f" * 64,
                "byte": self.pfe["comparability"]["byte"],
            },
        )
        with self.assertRaises(ValueError):
            project_model_fit_view([bad], [])

    def test_projection_preserves_all_input_records(self):
        pfe_records = [self.pfe]
        experiment_records = [self.experiment("run-1", "passed")]
        before = copy.deepcopy((pfe_records, experiment_records))
        project_model_fit_view(pfe_records, experiment_records)
        self.assertEqual((pfe_records, experiment_records), before)

    def test_duplicate_pfe_evidence_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            project_model_fit_view([self.pfe, dict(self.pfe)], [])

    def test_invalid_confidence_level_is_rejected(self):
        with self.assertRaises(ValueError):
            project_model_fit_view([self.pfe], [], confidence_level=1.0)


if __name__ == "__main__":
    unittest.main()
