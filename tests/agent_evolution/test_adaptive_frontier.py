import unittest

from scripts.agent_evolution.adaptive_frontier import (
    AdaptiveCoverageState,
    CaseOutcome,
    static_coverage_score,
)


class AdaptiveCoverageTests(unittest.TestCase):
    def test_adaptive_frontier_removes_solved_cases_and_keeps_original_denominator(self):
        state = AdaptiveCoverageState(("r1", "r2", "r3", "r4", "r5"))
        state, first = state.evaluate(
            candidate_id="policy-v1",
            outcomes=(
                CaseOutcome("r1", "success"),
                CaseOutcome("r2", "failure"),
                CaseOutcome("r3", "skipped"),
                CaseOutcome("r4", "unavailable"),
                CaseOutcome("r5", "censored"),
            ),
        )
        self.assertEqual(state.frontier, ("r2", "r3", "r4", "r5"))
        self.assertEqual(first.newly_solved, ("r1",))
        self.assertEqual(first.adaptive_score, 1 / 5)

        state, second = state.evaluate(
            candidate_id="policy-v2",
            outcomes=(
                CaseOutcome("r2", "success"),
                CaseOutcome("r3", "failure"),
                CaseOutcome("r4", "failure"),
                CaseOutcome("r5", "failure"),
            ),
        )
        self.assertEqual(second.frontier_before, ("r2", "r3", "r4", "r5"))
        self.assertEqual(second.newly_solved, ("r2",))
        self.assertEqual(second.adaptive_score, 2 / 5)
        self.assertEqual(state.frontier, ("r3", "r4", "r5"))

    def test_no_progress_has_zero_score_and_preserves_frontier(self):
        state = AdaptiveCoverageState(("a", "b"), frozenset({"a"}))
        next_state, result = state.evaluate(
            candidate_id="policy-v3",
            outcomes=(CaseOutcome("b", "failure"),),
        )
        self.assertEqual(result.outcome, "no_progress")
        self.assertEqual(result.adaptive_score, 0.0)
        self.assertEqual(next_state, state)
        self.assertEqual(result.to_metrics()["unresolved_after"], 1)

    def test_failed_candidate_marks_frontier_failed_without_erasing_prior_success(self):
        state = AdaptiveCoverageState(("a", "b", "c"), frozenset({"a"}))
        next_state, result = state.evaluate(
            candidate_id="policy-crash",
            execution_status="failed",
        )
        self.assertEqual(next_state, state)
        self.assertEqual(result.outcome, "evaluation_failed")
        self.assertEqual(result.adaptive_score, 0.0)
        self.assertEqual(result.frontier_before, ("b", "c"))
        self.assertEqual([item.status for item in result.case_outcomes], ["failure", "failure"])

    def test_completed_evaluation_requires_exact_frontier_coverage(self):
        state = AdaptiveCoverageState(("a", "b"), frozenset({"a"}))
        with self.assertRaises(ValueError):
            state.evaluate(candidate_id="incomplete", outcomes=())
        with self.assertRaises(ValueError):
            state.evaluate(
                candidate_id="unknown",
                outcomes=(CaseOutcome("a", "success"),),
            )
        with self.assertRaises(ValueError):
            state.evaluate(
                candidate_id="duplicate",
                outcomes=(CaseOutcome("b", "failure"), CaseOutcome("b", "failure")),
            )

    def test_static_score_uses_the_full_cohort_denominator(self):
        score = static_coverage_score(
            ("a", "b", "c", "d"),
            (
                CaseOutcome("a", "success"),
                CaseOutcome("b", "failure"),
                CaseOutcome("c", "unavailable"),
                CaseOutcome("d", "success"),
            ),
        )
        self.assertEqual(score, 0.5)


if __name__ == "__main__":
    unittest.main()
