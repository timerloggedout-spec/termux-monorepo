import json
from importlib import import_module
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deepcli"))

doe = import_module("deepcli.observatory.doe")
full_factorial = doe.full_factorial
randomized_block_order = doe.randomized_block_order


class ModelFitDoEContractTest(unittest.TestCase):
    """Protect the pre-registered Model Fit factorial and assignment contract."""

    @classmethod
    def setUpClass(cls):
        cls.design = json.loads(
            (ROOT / "experiments/doe/model-fit-x-manager/DESIGN.json").read_text(encoding="utf-8")
        )

    def test_design_is_registered_as_a_design_only_doe_candidate(self):
        self.assertEqual(self.design["campaign_id"], "model-fit-x-manager-v1")
        self.assertEqual(self.design["family"], "doe")
        self.assertEqual(self.design["status"], "design_only")
        self.assertTrue(self.design["registration"]["preregistered_in_repo"])
        self.assertRegex(self.design["base_sha"], r"^[0-9a-f]{40}$")

    def test_full_factorial_contains_eight_unique_arms(self):
        factors = self.design["design"]["factors"]
        arms = full_factorial(factors)
        self.assertEqual(len(arms), 8)
        self.assertEqual(
            len({json.dumps(arm, sort_keys=True) for arm in arms}),
            8,
        )

    def test_block_order_is_seeded_and_preserves_all_eight_arms(self):
        arms = full_factorial(self.design["design"]["factors"])
        first = randomized_block_order(arms, seed=20261130)
        second = randomized_block_order(arms, seed=20261130)
        self.assertEqual(first, second)
        self.assertCountEqual(first, arms)
        self.assertEqual(len(first), 8)

    def test_model_fit_is_a_covariate_and_separate_measurement(self):
        measurement = self.design["design"]["model_fit_measurement"]
        self.assertEqual(measurement["measurement_kind"], "held_out_corpus")
        self.assertIn("measured model covariate", measurement["role"])
        self.assertEqual(len(self.design["mvt_invariants"]), 7)

    def test_pilot_and_confirmatory_power_are_predeclared(self):
        pilot = self.design["pilot"]
        power = self.design["confirmatory_power"]
        self.assertEqual(pilot["task_blocks"], 12)
        self.assertEqual(pilot["arms_per_block"], 8)
        self.assertEqual(pilot["planned_experiment_records"], 96)
        self.assertEqual(power["minimum_practically_important_effect"], 0.05)
        self.assertEqual(power["alpha"], 0.05)
        self.assertEqual(power["target_power"], 0.8)
        self.assertEqual(power["confirmatory_contrasts"], 7)

    def test_shared_experiment_schema_remains_the_run_record_contract(self):
        schema = json.loads(
            (ROOT / "docs/ops/corpus/EXPERIMENT.schema.json").read_text(encoding="utf-8")
        )
        self.assertEqual(schema["title"], "DOE/MVT Experiment Record")
        self.assertIn("experiment_id", schema["properties"])
        self.assertIn("treatment", schema["properties"])
        self.assertIn("evidence_refs", schema["properties"])
        self.assertIn("metrics", schema["properties"])


if __name__ == "__main__":
    unittest.main()
