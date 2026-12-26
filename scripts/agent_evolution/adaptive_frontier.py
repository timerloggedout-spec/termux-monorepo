"""Evidence-bound adaptive coverage scoring for bounded workflow experiments.

This module adapts the unresolved-case strategy in Meissner et al. (2026).
It consumes outcomes from a fixed external validator; it never executes
candidate code, invokes providers, persists state, or promotes changes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal

CaseStatus = Literal["validated", "failed", "skipped", "unavailable", "censored"]
ExecutionStatus = Literal["completed", "failed"]
_CASE_STATUSES = {"validated", "failed", "skipped", "unavailable", "censored"}
_EXECUTION_STATUSES = {"completed", "failed"}


def _require_text(value: str, field: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} is required")


@dataclass(frozen=True)
class ValidationReceipt:
    """Evidence reference for a case accepted by the configured validator."""

    case_id: str
    evidence_ref: str

    def __post_init__(self) -> None:
        _require_text(self.case_id, "case_id")
        _require_text(self.evidence_ref, "evidence_ref")


@dataclass(frozen=True)
class CaseOutcome:
    """One frontier-case result emitted by a fixed, task-specific validator."""

    case_id: str
    status: CaseStatus
    evidence_ref: str

    def __post_init__(self) -> None:
        _require_text(self.case_id, "case_id")
        _require_text(self.evidence_ref, "evidence_ref")
        if self.status not in _CASE_STATUSES:
            raise ValueError(f"unsupported case status: {self.status}")


@dataclass(frozen=True)
class AdaptiveEvaluation:
    """Immutable result for one candidate evaluated on the unresolved frontier."""

    cohort_id: str
    candidate_id: str
    run_id: str
    evaluation_ref: str
    validator_id: str
    validator_version: str
    execution_status: ExecutionStatus
    outcome: str
    total_cases: int
    solved_before: tuple[str, ...]
    newly_solved: tuple[str, ...]
    frontier_before: tuple[str, ...]
    case_outcomes: tuple[CaseOutcome, ...]
    cumulative_coverage: float
    adaptive_score: float

    def to_metrics(self) -> dict[str, int | float | str]:
        """Return compact, scalar evidence for a caller-owned experiment record."""
        counts = {status: 0 for status in sorted(_CASE_STATUSES)}
        for result in self.case_outcomes:
            counts[result.status] += 1
        solved_after = len(self.solved_before) + len(self.newly_solved)
        metrics: dict[str, int | float | str] = {
            "cohort_id": self.cohort_id,
            "candidate_id": self.candidate_id,
            "run_id": self.run_id,
            "evaluation_ref": self.evaluation_ref,
            "validator_id": self.validator_id,
            "validator_version": self.validator_version,
            "execution_status": self.execution_status,
            "outcome": self.outcome,
            "adaptive_score": self.adaptive_score,
            "cumulative_coverage": self.cumulative_coverage,
            "total_cases": self.total_cases,
            "cases_evaluated": len(self.case_outcomes),
            "case_results_complete": self.execution_status == "completed",
            "solved_before": len(self.solved_before),
            "newly_solved": len(self.newly_solved),
            "solved_after": solved_after,
            "frontier_before": len(self.frontier_before),
            "unresolved_after": self.total_cases - solved_after,
        }
        metrics.update({f"{status}_count": count for status, count in counts.items()})
        return metrics


@dataclass(frozen=True)
class StaticCoverageAudit:
    """Full-cohort result used to expose regressions hidden by adaptive sampling."""

    cohort_id: str
    candidate_id: str
    run_id: str
    evaluation_ref: str
    validator_id: str
    validator_version: str
    execution_status: ExecutionStatus
    total_cases: int
    case_outcomes: tuple[CaseOutcome, ...]
    validated_case_ids: tuple[str, ...]
    newly_validated_case_ids: tuple[str, ...]
    regressed_case_ids: tuple[str, ...]
    coverage_score: float | None

    @property
    def audit_complete(self) -> bool:
        """Whether every case in the fixed cohort was evaluated."""
        return self.execution_status == "completed"

    @property
    def regression_free(self) -> bool | None:
        """Whether this complete audit retains prior proof; None means unknown."""
        if not self.audit_complete:
            return None
        return not self.regressed_case_ids

    def to_metrics(self) -> dict[str, int | float | str | bool | None]:
        return {
            "cohort_id": self.cohort_id,
            "candidate_id": self.candidate_id,
            "run_id": self.run_id,
            "evaluation_ref": self.evaluation_ref,
            "validator_id": self.validator_id,
            "validator_version": self.validator_version,
            "execution_status": self.execution_status,
            "audit_complete": self.audit_complete,
            "regression_status": (
                "inconclusive"
                if not self.audit_complete
                else "regressed"
                if self.regressed_case_ids
                else "regression_free"
            ),
            "coverage_score": self.coverage_score,
            "total_cases": self.total_cases,
            "cases_evaluated": len(self.case_outcomes),
            "validated_cases": len(self.validated_case_ids),
            "newly_validated_cases": len(self.newly_validated_case_ids),
            "regressed_cases": len(self.regressed_case_ids),
            "regression_free": self.regression_free,
        }


@dataclass(frozen=True)
class AdaptiveCoverageState:
    """Fixed cohort and validator identity plus prior validated-case receipts.

    This is an in-memory value object, not a ledger. Persist its receipts only
    through the existing experiment/evidence owners. A changed cohort or
    validator version requires a fresh state rather than merged coverage.
    """

    cohort_id: str
    case_ids: tuple[str, ...]
    validator_id: str
    validator_version: str
    validated: tuple[ValidationReceipt, ...] = ()

    def __post_init__(self) -> None:
        _require_text(self.cohort_id, "cohort_id")
        _require_text(self.validator_id, "validator_id")
        _require_text(self.validator_version, "validator_version")
        case_ids = tuple(self.case_ids)
        validated = tuple(self.validated)
        if not case_ids:
            raise ValueError("case_ids must contain at least one case")
        if any(not isinstance(case_id, str) or not case_id.strip() for case_id in case_ids):
            raise ValueError("case_ids must contain non-empty strings")
        if len(set(case_ids)) != len(case_ids):
            raise ValueError("case_ids must be unique")
        if any(not isinstance(receipt, ValidationReceipt) for receipt in validated):
            raise ValueError("validated entries must be ValidationReceipt values")
        validated_ids = tuple(receipt.case_id for receipt in validated)
        if len(set(validated_ids)) != len(validated_ids):
            raise ValueError("validated case IDs must be unique")
        if not set(validated_ids).issubset(set(case_ids)):
            raise ValueError("validated case IDs must belong to case_ids")
        object.__setattr__(self, "case_ids", case_ids)
        object.__setattr__(self, "validated", validated)

    @property
    def validated_ids(self) -> frozenset[str]:
        return frozenset(receipt.case_id for receipt in self.validated)

    @property
    def frontier(self) -> tuple[str, ...]:
        """Return unresolved case IDs in stable original-cohort order."""
        return tuple(case_id for case_id in self.case_ids if case_id not in self.validated_ids)

    @property
    def cumulative_coverage(self) -> float:
        return len(self.validated) / len(self.case_ids)

    def _check_evaluation_identity(
        self,
        *,
        candidate_id: str,
        run_id: str,
        evaluation_ref: str,
        validator_id: str,
        validator_version: str,
    ) -> None:
        _require_text(candidate_id, "candidate_id")
        _require_text(run_id, "run_id")
        _require_text(evaluation_ref, "evaluation_ref")
        if validator_id != self.validator_id or validator_version != self.validator_version:
            raise ValueError("evaluation validator must match the cohort's fixed validator identity")

    @staticmethod
    def _ordered_results(
        expected_ids: tuple[str, ...], outcomes: Iterable[CaseOutcome]
    ) -> tuple[CaseOutcome, ...]:
        supplied = tuple(outcomes)
        if any(not isinstance(result, CaseOutcome) for result in supplied):
            raise ValueError("outcomes must contain CaseOutcome values")
        ids = tuple(result.case_id for result in supplied)
        if len(set(ids)) != len(ids):
            raise ValueError("case outcomes must have unique case_id values")
        if set(ids) != set(expected_ids):
            raise ValueError("evaluation must classify every expected case exactly once")
        by_id = {result.case_id: result for result in supplied}
        return tuple(by_id[case_id] for case_id in expected_ids)

    def evaluate(
        self,
        *,
        candidate_id: str,
        run_id: str,
        evaluation_ref: str,
        validator_id: str,
        validator_version: str,
        outcomes: Iterable[CaseOutcome] = (),
        execution_status: ExecutionStatus = "completed",
    ) -> tuple["AdaptiveCoverageState", AdaptiveEvaluation]:
        """Evaluate one candidate on unsolved cases and retain validated receipts.

        A failed candidate execution yields no case-level claims and leaves
        coverage unchanged. A completed evaluation must classify the full
        current frontier.
        The adaptive score is cumulative validated coverage when this candidate
        adds at least one validated case; the score is zero for no-progress
        candidates, as in the source paper. ``cumulative_coverage`` remains a
        separate truthful historical measure.
        """
        self._check_evaluation_identity(
            candidate_id=candidate_id,
            run_id=run_id,
            evaluation_ref=evaluation_ref,
            validator_id=validator_id,
            validator_version=validator_version,
        )
        if execution_status not in _EXECUTION_STATUSES:
            raise ValueError(f"unsupported execution_status: {execution_status}")
        frontier = self.frontier
        if not frontier:
            raise ValueError("all cohort cases are already validated")

        supplied = tuple(outcomes)
        if execution_status == "failed":
            if supplied:
                raise ValueError("failed execution must not include partial case outcomes")
            ordered_outcomes = ()
        else:
            ordered_outcomes = self._ordered_results(frontier, supplied)

        new_receipts = tuple(
            ValidationReceipt(result.case_id, result.evidence_ref)
            for result in ordered_outcomes
            if result.status == "validated"
        )
        next_state = AdaptiveCoverageState(
            cohort_id=self.cohort_id,
            case_ids=self.case_ids,
            validator_id=self.validator_id,
            validator_version=self.validator_version,
            validated=self.validated + new_receipts,
        )
        newly_solved = tuple(receipt.case_id for receipt in new_receipts)
        adaptive_score = next_state.cumulative_coverage if newly_solved else 0.0
        outcome = (
            "evaluation_failed"
            if execution_status == "failed"
            else "new_validated_coverage"
            if newly_solved
            else "no_progress"
        )
        evaluation = AdaptiveEvaluation(
            cohort_id=self.cohort_id,
            candidate_id=candidate_id,
            run_id=run_id,
            evaluation_ref=evaluation_ref,
            validator_id=self.validator_id,
            validator_version=self.validator_version,
            execution_status=execution_status,
            outcome=outcome,
            total_cases=len(self.case_ids),
            solved_before=tuple(case_id for case_id in self.case_ids if case_id in self.validated_ids),
            newly_solved=newly_solved,
            frontier_before=frontier,
            case_outcomes=ordered_outcomes,
            cumulative_coverage=next_state.cumulative_coverage,
            adaptive_score=adaptive_score,
        )
        return next_state, evaluation

    def audit_full_cohort(
        self,
        *,
        candidate_id: str,
        run_id: str,
        evaluation_ref: str,
        validator_id: str,
        validator_version: str,
        outcomes: Iterable[CaseOutcome] = (),
        execution_status: ExecutionStatus = "completed",
    ) -> StaticCoverageAudit:
        """Re-evaluate the complete cohort and report losses against prior proof.

        This audit is deliberately separate from adaptive exploration. It does
        not update the adaptive state or authorize promotion.
        """
        self._check_evaluation_identity(
            candidate_id=candidate_id,
            run_id=run_id,
            evaluation_ref=evaluation_ref,
            validator_id=validator_id,
            validator_version=validator_version,
        )
        if execution_status not in _EXECUTION_STATUSES:
            raise ValueError(f"unsupported execution_status: {execution_status}")
        supplied = tuple(outcomes)
        if execution_status == "failed":
            if supplied:
                raise ValueError("failed execution must not include partial case outcomes")
            return StaticCoverageAudit(
                cohort_id=self.cohort_id,
                candidate_id=candidate_id,
                run_id=run_id,
                evaluation_ref=evaluation_ref,
                validator_id=self.validator_id,
                validator_version=self.validator_version,
                execution_status=execution_status,
                total_cases=len(self.case_ids),
                case_outcomes=(),
                validated_case_ids=(),
                newly_validated_case_ids=(),
                regressed_case_ids=(),
                coverage_score=None,
            )
        ordered_outcomes = self._ordered_results(self.case_ids, supplied)

        validated_ids = tuple(
            result.case_id for result in ordered_outcomes if result.status == "validated"
        )
        validated_set = set(validated_ids)
        prior_set = self.validated_ids
        newly_validated = tuple(
            case_id for case_id in self.case_ids if case_id in validated_set - prior_set
        )
        regressed = tuple(
            case_id for case_id in self.case_ids if case_id in prior_set - validated_set
        )
        return StaticCoverageAudit(
            cohort_id=self.cohort_id,
            candidate_id=candidate_id,
            run_id=run_id,
            evaluation_ref=evaluation_ref,
            validator_id=self.validator_id,
            validator_version=self.validator_version,
            execution_status=execution_status,
            total_cases=len(self.case_ids),
            case_outcomes=ordered_outcomes,
            validated_case_ids=validated_ids,
            newly_validated_case_ids=newly_validated,
            regressed_case_ids=regressed,
            coverage_score=len(validated_ids) / len(self.case_ids),
        )
