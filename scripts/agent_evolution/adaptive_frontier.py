"""Adaptive coverage scoring for bounded candidate-workflow experiments.

This module transfers the dataset-specialized scoring pattern described by
Meissner et al. (2026) into a repository-native, data-only contract. It consumes
per-case outcomes supplied by an external, fixed validator; it does not execute
candidate code, call providers, or mutate repository state.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal

CaseStatus = Literal["success", "failure", "skipped", "unavailable", "censored"]
ExecutionStatus = Literal["completed", "failed"]
_CASE_STATUSES = {"success", "failure", "skipped", "unavailable", "censored"}
_EXECUTION_STATUSES = {"completed", "failed"}


@dataclass(frozen=True)
class CaseOutcome:
    """One externally evaluated case; success means the fixed validator passed."""

    case_id: str
    status: CaseStatus

    def __post_init__(self) -> None:
        if not self.case_id:
            raise ValueError("case_id is required")
        if self.status not in _CASE_STATUSES:
            raise ValueError(f"unsupported case status: {self.status}")


@dataclass(frozen=True)
class AdaptiveEvaluation:
    """Immutable outcome for one candidate evaluated on the current frontier."""

    candidate_id: str
    execution_status: ExecutionStatus
    outcome: str
    total_cases: int
    solved_before: tuple[str, ...]
    newly_solved: tuple[str, ...]
    frontier_before: tuple[str, ...]
    case_outcomes: tuple[CaseOutcome, ...]
    adaptive_score: float

    def to_metrics(self) -> dict[str, int | float | str]:
        """Return scalar fields accepted by the DOE/MVT experiment schema."""
        counts = {status: 0 for status in ("success", "failure", "skipped", "unavailable", "censored")}
        for result in self.case_outcomes:
            counts[result.status] += 1
        solved_after = len(self.solved_before) + len(self.newly_solved)
        return {
            "candidate_id": self.candidate_id,
            "adaptive_score": self.adaptive_score,
            "total_cases": self.total_cases,
            "solved_before": len(self.solved_before),
            "newly_solved": len(self.newly_solved),
            "solved_after": solved_after,
            "frontier_before": len(self.frontier_before),
            "classified_cases": len(self.case_outcomes),
            "unresolved_after": self.total_cases - solved_after,
            "success_count": counts["success"],
            "failure_count": counts["failure"],
            "skipped_count": counts["skipped"],
            "unavailable_count": counts["unavailable"],
            "censored_count": counts["censored"],
            "execution_status": self.execution_status,
        }


@dataclass(frozen=True)
class AdaptiveCoverageState:
    """Fixed evaluation cohort plus the cases already validated as solved."""

    case_ids: tuple[str, ...]
    solved_ids: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not self.case_ids:
            raise ValueError("case_ids must contain at least one case")
        if any(not case_id for case_id in self.case_ids):
            raise ValueError("case_ids must be non-empty strings")
        if len(set(self.case_ids)) != len(self.case_ids):
            raise ValueError("case_ids must be unique")
        if not self.solved_ids.issubset(set(self.case_ids)):
            raise ValueError("solved_ids must be members of case_ids")

    @property
    def frontier(self) -> tuple[str, ...]:
        """Return unsolved case IDs in stable original-cohort order."""
        return tuple(case_id for case_id in self.case_ids if case_id not in self.solved_ids)

    def evaluate(
        self,
        *,
        candidate_id: str,
        outcomes: Iterable[CaseOutcome] = (),
        execution_status: ExecutionStatus = "completed",
    ) -> tuple["AdaptiveCoverageState", AdaptiveEvaluation]:
        """Score a candidate against every currently unsolved case.

        Completed runs must supply exactly one outcome for each frontier case.
        Failed candidate runs classify the full current frontier as failures,
        matching the source paper's failed-evaluation treatment. Prior solved
        cases remain immutable and excluded from later adaptive batches.
        """
        if not candidate_id:
            raise ValueError("candidate_id is required")
        if execution_status not in _EXECUTION_STATUSES:
            raise ValueError(f"unsupported execution_status: {execution_status}")
        frontier = self.frontier
        if not frontier:
            raise ValueError("all cohort cases are already solved")

        supplied = tuple(outcomes)
        if execution_status == "failed":
            if supplied:
                raise ValueError("failed execution must not include partial case outcomes")
            ordered_outcomes = tuple(CaseOutcome(case_id, "failure") for case_id in frontier)
        else:
            ids = tuple(result.case_id for result in supplied)
            if len(set(ids)) != len(ids):
                raise ValueError("case outcomes must have unique case_id values")
            if set(ids) != set(frontier):
                raise ValueError("completed evaluation must classify every frontier case exactly once")
            by_id = {result.case_id: result for result in supplied}
            ordered_outcomes = tuple(by_id[case_id] for case_id in frontier)

        status_by_id = {result.case_id: result.status for result in ordered_outcomes}
        newly_solved = tuple(case_id for case_id in frontier if status_by_id[case_id] == "success")
        next_state = AdaptiveCoverageState(
            self.case_ids,
            self.solved_ids.union(newly_solved),
        )
        # Paper-defined adaptive score: cumulative validated coverage on the
        # original denominator; no-progress candidates receive score 0.
        score = (
            len(next_state.solved_ids) / len(self.case_ids)
            if newly_solved
            else 0.0
        )
        outcome = (
            "evaluation_failed"
            if execution_status == "failed"
            else "new_validated_coverage"
            if newly_solved
            else "no_progress"
        )
        evaluation = AdaptiveEvaluation(
            candidate_id=candidate_id,
            execution_status=execution_status,
            outcome=outcome,
            total_cases=len(self.case_ids),
            solved_before=tuple(case_id for case_id in self.case_ids if case_id in self.solved_ids),
            newly_solved=newly_solved,
            frontier_before=frontier,
            case_outcomes=ordered_outcomes,
            adaptive_score=score,
        )
        return next_state, evaluation


def static_coverage_score(
    case_ids: Iterable[str],
    outcomes: Iterable[CaseOutcome],
) -> float:
    """Score one full-cohort pass using successes / original cohort size."""
    cohort = tuple(case_ids)
    if not cohort or any(not case_id for case_id in cohort):
        raise ValueError("case_ids must contain non-empty IDs")
    if len(set(cohort)) != len(cohort):
        raise ValueError("case_ids must be unique")
    results = tuple(outcomes)
    ids = tuple(result.case_id for result in results)
    if len(set(ids)) != len(ids):
        raise ValueError("case outcomes must have unique case_id values")
    if set(ids) != set(cohort):
        raise ValueError("static evaluation must classify every cohort case exactly once")
    return sum(result.status == "success" for result in results) / len(cohort)
