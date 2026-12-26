import unittest

from scripts.agent_evolution.adaptive_frontier import (
    AdaptiveCoverageState,
    CaseOutcome,
    ValidationReceipt,
)


class AdaptiveCoverageTests(unittest.TestCase):
    def setUp(self):
        self.state = AdaptiveCoverageState(
            cohort_id="repo-cohort-v1",
            case_ids=("task-a", "task-b", "task-c", "task-d"),
            validator_id="repo-gates",
            validator_version="2026-12-10",
        )

    def outcome(self, case_id, status, evidence_ref=None):
        return CaseOutcome(
            case_id=case_id,
            status=status,
            evidence_ref=evidence_ref or f"artifact://runs/{case_id}",
        )

    def evaluate(self, state, candidate, outcomes, *, run_id=None):
        return state.evaluate(
            candidate_id=candidate,
            run_id=run_id or f"run-{candidate}",
            evaluation_ref=f"artifact://evaluations/{candidate}",
            validator_id="repo-gates",
            validator_version="2026-12-10",
            outcomes=outcomes,
        )

    def test_adaptive_frontier_retires_only_validated_cases(self):
        state, first = self.evaluate(
            self.state,
            "candidate-v1",
            (
                self.outcome("task-d", "unavailable"),
                self.outcome("task-b", "validated", "artifact://valid/task-b"),
                self.outcome("task-a", "failed"),
                self.outcome("task-c", "skipped"),
            ),
        )
        self.assertEqual(state.frontier, ("task-a", "task-c", "task-d"))
        self.assertEqual(first.frontier_before, ("task-a", "task-b", "task-c", "task-d"))
        self.assertEqual(first.newly_solved, ("task-b",))
        self.assertEqual(first.cumulative_coverage, 0.25)
        self.assertEqual(first.adaptive_score, 0.25)
        self.assertEqual(state.validated[0], ValidationReceipt("task-b", "artifact://valid/task-b"))

    def test_cumulative_score_keeps_original_cohort_denominator(self):
        state, _ = self.evaluate(
            self.state,
            "candidate-v1",
            (self.outcome("task-a", "validated"), self.outcome("task-b", "failed"),
             self.outcome("task-c", "failed"), self.outcome("task-d", "failed")),
        )
        next_state, second = self.evaluate(
            state,
            "candidate-v2",
            (self.outcome("task-d", "failed"), self.outcome("task-c", "validated"),
             self.outcome("task-b", "failed")),
        )
        self.assertEqual(second.newly_solved, ("task-c",))
        self.assertEqual(second.total_cases, 4)
        self.assertEqual(second.cumulative_coverage, 0.5)
        self.assertEqual(second.adaptive_score, 0.5)
        self.assertEqual(next_state.frontier, ("task-b", "task-d"))

    def test_no_progress_has_zero_candidate_score_and_retains_history(self):
        state, _ = self.evaluate(
            self.state,
            "candidate-v1",
            (self.outcome("task-a", "validated"), self.outcome("task-b", "failed"),
             self.outcome("task-c", "failed"), self.outcome("task-d", "failed")),
        )
        next_state, result = self.evaluate(
            state, "candidate-v2", (self.outcome("task-b", "failed"),
                                    self.outcome("task-c", "unavailable"),
                                    self.outcome("task-d", "censored")),
        )
        self.assertEqual(result.outcome, "no_progress")
        self.assertEqual(result.adaptive_score, 0.0)
        self.assertEqual(result.cumulative_coverage, 0.25)
        self.assertEqual(next_state, state)

    def test_failed_execution_records_batch_failure_without_case_claims(self):
        state, _ = self.evaluate(
            self.state,
            "candidate-v1",
            (self.outcome("task-a", "validated"), self.outcome("task-b", "failed"),
             self.outcome("task-c", "failed"), self.outcome("task-d", "failed")),
        )
        next_state, result = state.evaluate(
            candidate_id="candidate-crash",
            run_id="run-crash",
            evaluation_ref="artifact://evaluations/crash",
            validator_id="repo-gates",
            validator_version="2026-12-10",
            execution_status="failed",
        )
        self.assertEqual(result.outcome, "evaluation_failed")
        self.assertEqual(result.adaptive_score, 0.0)
        self.assertEqual(result.frontier_before, ("task-b", "task-c", "task-d"))
        self.assertEqual(result.case_outcomes, ())
        self.assertEqual(result.to_metrics()["cases_evaluated"], 0)
        self.assertFalse(result.to_metrics()["case_results_complete"])
        self.assertEqual(next_state, state)

    def test_completed_run_must_classify_frontier_exactly_once(self):
        state = AdaptiveCoverageState(
            cohort_id="repo-cohort-v1",
            case_ids=("task-a", "task-b"),
            validator_id="repo-gates",
            validator_version="v1",
            validated=(ValidationReceipt("task-a", "artifact://valid/task-a"),),
        )
        args = {
            "candidate_id": "candidate",
            "run_id": "run",
            "evaluation_ref": "artifact://evaluation",
            "validator_id": "repo-gates",
            "validator_version": "v1",
        }
        with self.assertRaisesRegex(ValueError, "every expected case exactly once"):
            state.evaluate(**args)
        with self.assertRaisesRegex(ValueError, "every expected case exactly once"):
            state.evaluate(**args, outcomes=(self.outcome("task-a", "validated"),))
        with self.assertRaisesRegex(ValueError, "unique case_id"):
            state.evaluate(**args, outcomes=(self.outcome("task-b", "failed"),
                                             self.outcome("task-b", "failed")))

    def test_unvalidated_status_cannot_retire_case(self):
        state, _ = self.evaluate(
            self.state,
            "candidate-v1",
            (self.outcome("task-a", "failed"), self.outcome("task-b", "skipped"),
             self.outcome("task-c", "unavailable"), self.outcome("task-d", "censored")),
        )
        self.assertEqual(state.frontier, self.state.case_ids)

    def test_validation_requires_evidence_reference(self):
        with self.assertRaisesRegex(ValueError, "evidence_ref is required"):
            CaseOutcome("task-a", "validated", "  ")
        with self.assertRaisesRegex(ValueError, "evidence_ref is required"):
            ValidationReceipt("task-a", "")

    def test_full_cohort_audit_detects_regression_and_keeps_state_immutable(self):
        state = AdaptiveCoverageState(
            cohort_id="repo-cohort-v1",
            case_ids=("task-a", "task-b", "task-c"),
            validator_id="repo-gates",
            validator_version="v1",
            validated=(ValidationReceipt("task-a", "artifact://valid/task-a"),),
        )
        audit = state.audit_full_cohort(
            candidate_id="candidate-v2",
            run_id="audit-run",
            evaluation_ref="artifact://audit",
            validator_id="repo-gates",
            validator_version="v1",
            outcomes=(self.outcome("task-c", "validated"),
                      self.outcome("task-a", "failed"),
                      self.outcome("task-b", "failed")),
        )
        self.assertEqual(audit.coverage_score, 1 / 3)
        self.assertEqual(audit.validated_case_ids, ("task-c",))
        self.assertEqual(audit.newly_validated_case_ids, ("task-c",))
        self.assertEqual(audit.regressed_case_ids, ("task-a",))
        self.assertFalse(audit.regression_free)
        self.assertEqual(state.validated_ids, frozenset({"task-a"}))

    def test_full_cohort_audit_uses_all_cases_and_reports_regression_free_gain(self):
        state = AdaptiveCoverageState(
            cohort_id="repo-cohort-v1",
            case_ids=("task-a", "task-b", "task-c"),
            validator_id="repo-gates",
            validator_version="v1",
            validated=(ValidationReceipt("task-a", "artifact://valid/task-a"),),
        )
        audit = state.audit_full_cohort(
            candidate_id="candidate-v2",
            run_id="audit-run",
            evaluation_ref="artifact://audit",
            validator_id="repo-gates",
            validator_version="v1",
            outcomes=(self.outcome("task-a", "validated"),
                      self.outcome("task-b", "failed"),
                      self.outcome("task-c", "validated")),
        )
        self.assertEqual(audit.coverage_score, 2 / 3)
        self.assertTrue(audit.regression_free)
        self.assertEqual(audit.regressed_case_ids, ())
        self.assertEqual(audit.newly_validated_case_ids, ("task-c",))

    def test_failed_full_cohort_audit_is_inconclusive_not_a_regression(self):
        state = AdaptiveCoverageState(
            cohort_id="repo-cohort-v1",
            case_ids=("task-a", "task-b", "task-c"),
            validator_id="repo-gates",
            validator_version="v1",
            validated=(ValidationReceipt("task-a", "artifact://valid/task-a"),),
        )
        audit = state.audit_full_cohort(
            candidate_id="candidate-v2",
            run_id="audit-crash",
            evaluation_ref="artifact://audit-crash",
            validator_id="repo-gates",
            validator_version="v1",
            execution_status="failed",
        )
        metrics = audit.to_metrics()
        self.assertFalse(audit.audit_complete)
        self.assertIsNone(audit.coverage_score)
        self.assertIsNone(audit.regression_free)
        self.assertEqual(audit.case_outcomes, ())
        self.assertEqual(audit.regressed_case_ids, ())
        self.assertEqual(metrics["regression_status"], "inconclusive")
        self.assertEqual(metrics["total_cases"], 3)
        self.assertEqual(metrics["cases_evaluated"], 0)
        self.assertEqual(state.validated_ids, frozenset({"task-a"}))

    def test_full_cohort_audit_rejects_missing_cases(self):
        with self.assertRaisesRegex(ValueError, "every expected case exactly once"):
            self.state.audit_full_cohort(
                candidate_id="candidate",
                run_id="audit-run",
                evaluation_ref="artifact://audit",
                validator_id="repo-gates",
                validator_version="2026-12-10",
                outcomes=(self.outcome("task-a", "validated"),),
            )

    def test_validator_version_change_requires_fresh_cohort_state(self):
        with self.assertRaisesRegex(ValueError, "fixed validator identity"):
            self.state.evaluate(
                candidate_id="candidate",
                run_id="run",
                evaluation_ref="artifact://evaluation",
                validator_id="repo-gates",
                validator_version="vNext",
                outcomes=tuple(self.outcome(case_id, "failed") for case_id in self.state.case_ids),
            )

    def test_all_validated_state_has_no_adaptive_frontier(self):
        state = AdaptiveCoverageState(
            cohort_id="repo-cohort-v1",
            case_ids=("task-a",),
            validator_id="repo-gates",
            validator_version="v1",
            validated=(ValidationReceipt("task-a", "artifact://valid/task-a"),),
        )
        with self.assertRaisesRegex(ValueError, "already validated"):
            state.evaluate(
                candidate_id="candidate",
                run_id="run",
                evaluation_ref="artifact://evaluation",
                validator_id="repo-gates",
                validator_version="v1",
            )

    def test_state_rejects_duplicate_or_out_of_cohort_receipts(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            AdaptiveCoverageState(
                cohort_id="cohort",
                case_ids=("task-a", "task-a"),
                validator_id="validator",
                validator_version="v1",
            )
        with self.assertRaisesRegex(ValueError, "belong to case_ids"):
            AdaptiveCoverageState(
                cohort_id="cohort",
                case_ids=("task-a",),
                validator_id="validator",
                validator_version="v1",
                validated=(ValidationReceipt("outside", "artifact://valid/outside"),),
            )


if __name__ == "__main__":
    unittest.main()
