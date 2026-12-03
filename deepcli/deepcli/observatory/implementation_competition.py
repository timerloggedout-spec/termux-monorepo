"""Matched-cohort comparison for versioned tournament implementations.

This module compares immutable run receipts. It preserves missing observations,
reports paired uncertainty, and returns a human-review recommendation.
Promotion remains a separate owner-approved operation.
"""
from __future__ import annotations

import math
import statistics
from collections import defaultdict
from typing import Any

METRIC_DIRECTIONS = {
    "task_quality": "max",
    "acceptance_rate": "max",
    "grounding": "max",
    "calibration": "max",
    "reproducibility": "max",
    "latency_ms": "min",
    "compute_cost": "min",
    "inference_cost": "min",
    "human_effort": "min",
    "context_tokens": "min",
    "retry_count": "min",
    "integration_conflicts": "min",
    "policy_violations": "min",
}

REQUIRED_RECEIPT_FIELDS = (
    "schema",
    "implementation_id",
    "implementation_version",
    "competition_role",
    "cohort_id",
    "task_id",
    "task_contract_hash",
    "environment_fingerprint",
    "evaluator_version",
    "run_id",
    "outcome",
    "hard_gates",
    "metric_set",
    "metrics",
)

REQUIRED_HARD_GATES = (
    "task_contract_valid",
    "schema_valid",
    "security_and_policy",
    "provenance_complete",
    "deterministic_checks",
)

INTEGER_METRICS = {
    "context_tokens", "retry_count", "integration_conflicts", "policy_violations",
}

T_CRITICAL_95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571,
    6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
    11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131,
    16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
    21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060,
    26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
}


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _validate_receipts(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    if not isinstance(receipts, list) or not receipts:
        raise ValueError("receipts must be a non-empty list")
    grouped: dict[tuple[str, str], dict[str, dict[str, Any]]] = defaultdict(dict)
    fingerprints = set()
    contracts = set()
    evaluators = set()
    cohorts = set()
    run_ids: set[str] = set()
    roles_by_implementation: dict[tuple[str, str], str] = {}
    metric_sets: set[tuple[str, ...]] = set()
    for index, receipt in enumerate(receipts):
        if not isinstance(receipt, dict):
            raise ValueError(f"receipt[{index}] must be an object")
        missing = [field for field in REQUIRED_RECEIPT_FIELDS if field not in receipt]
        if missing:
            raise ValueError(f"receipt[{index}] missing fields: {', '.join(missing)}")
        if receipt["schema"] != "tournament.implementation-receipt.v1":
            raise ValueError(f"receipt schema at index {index} must be tournament.implementation-receipt.v1")
        implementation = (receipt["implementation_id"], receipt["implementation_version"])
        task_id = receipt["task_id"]
        identity_fields = (*implementation, receipt["cohort_id"], task_id,
                           receipt["task_contract_hash"], receipt["environment_fingerprint"],
                           receipt["evaluator_version"], receipt["run_id"])
        if not all(isinstance(value, str) and value for value in identity_fields):
            raise ValueError(f"receipt[{index}] has an empty identity or provenance field")
        role = receipt["competition_role"]
        if role not in {"incumbent", "challenger"}:
            raise ValueError(f"receipt[{index}] competition_role must be incumbent or challenger")
        if implementation in roles_by_implementation and roles_by_implementation[implementation] != role:
            raise ValueError(f"implementation {implementation[0]} has inconsistent competition roles")
        roles_by_implementation[implementation] = role
        if task_id in grouped[implementation]:
            raise ValueError(f"duplicate receipt for {implementation[0]} task {task_id}")
        if receipt["run_id"] in run_ids:
            raise ValueError(f"duplicate run_id {receipt['run_id']}")
        run_ids.add(receipt["run_id"])
        if not isinstance(receipt["metrics"], dict) or not isinstance(receipt["hard_gates"], dict):
            raise ValueError(f"receipt[{index}] metrics and hard_gates must be objects")
        metric_set = receipt["metric_set"]
        if (not isinstance(metric_set, list) or not metric_set
                or any(not isinstance(metric, str) or metric not in METRIC_DIRECTIONS
                       for metric in metric_set)
                or len(metric_set) != len(set(metric_set))):
            raise ValueError(f"receipt[{index}] metric_set must list unique supported metric IDs")
        if set(receipt["metrics"]) != set(metric_set):
            raise ValueError(f"receipt[{index}] metrics keys must match metric_set; use null for missing observations")
        for metric, value in receipt["metrics"].items():
            if value is not None and not _number(value):
                raise ValueError(f"receipt[{index}] metric {metric} must be finite numeric or null")
            if metric in INTEGER_METRICS and value is not None and (
                    isinstance(value, bool) or not isinstance(value, int)):
                raise ValueError(f"receipt[{index}] metric {metric} must be integer or null")
        metric_sets.add(tuple(sorted(metric_set)))
        grouped[implementation][task_id] = receipt
        fingerprints.add(receipt["environment_fingerprint"])
        contracts.add(receipt["task_contract_hash"])
        evaluators.add(receipt["evaluator_version"])
        cohorts.add(receipt["cohort_id"])
    if len(grouped) != 2:
        raise ValueError("exactly two implementation versions are required")
    if len(metric_sets) != 1:
        raise ValueError("all receipts must share the same declared metric_set")
    if len(cohorts) != 1 or len(contracts) != 1 or len(fingerprints) != 1 or len(evaluators) != 1:
        raise ValueError("implementations require the same cohort, task contract, environment and evaluator")
    if set(roles_by_implementation.values()) != {"incumbent", "challenger"}:
        raise ValueError("receipts must identify one incumbent and one challenger")
    role_keys = {role: key for key, role in roles_by_implementation.items()}
    incumbent_key, challenger_key = role_keys["incumbent"], role_keys["challenger"]
    left_tasks, right_tasks = set(grouped[incumbent_key]), set(grouped[challenger_key])
    if left_tasks != right_tasks:
        raise ValueError("implementations must cover the same matched task IDs")
    return {
        "grouped": grouped,
        "implementations": [incumbent_key, challenger_key],
        "task_ids": sorted(left_tasks),
        "cohort_id": next(iter(cohorts)),
        "task_contract_hash": next(iter(contracts)),
        "environment_fingerprint": next(iter(fingerprints)),
        "evaluator_version": next(iter(evaluators)),
        "metric_set": list(next(iter(metric_sets))),
    }


def _gate_failures(receipts: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    failures = []
    for task_id, receipt in sorted(receipts.items()):
        failed = [gate for gate in REQUIRED_HARD_GATES if receipt["hard_gates"].get(gate) is not True]
        if receipt["outcome"] != "SUCCEEDED":
            failed.append(f"outcome:{receipt['outcome']}")
        if failed:
            failures.append({"task_id": task_id, "failed_gates": failed})
    return failures


def _metric_summary(incumbent: dict[str, dict[str, Any]],
                    challenger: dict[str, dict[str, Any]],
                    metric: str,
                    direction: str) -> dict[str, Any]:
    pairs = []
    non_finite_pairs = 0
    for task_id in sorted(set(incumbent) & set(challenger)):
        left = incumbent[task_id]["metrics"].get(metric)
        right = challenger[task_id]["metrics"].get(metric)
        if _number(left) and _number(right):
            raw_delta = float(right) - float(left)
            if not math.isfinite(raw_delta):
                non_finite_pairs += 1
                continue
            pairs.append({"task_id": task_id, "incumbent": float(left),
                          "challenger": float(right), "delta": raw_delta,
                          "improvement": raw_delta if direction == "max" else -raw_delta})
    if not pairs:
        return {"direction": direction, "sample_count": 0, "incumbent_mean": None,
                "challenger_mean": None, "paired_delta_mean": None,
                "improvement_mean": None, "ci95": None,
                "interval_status": "non_finite_endpoint" if non_finite_pairs else "no_observations",
                "non_finite_pair_count": non_finite_pairs, "pairs": []}
    incumbent_values = [item["incumbent"] for item in pairs]
    challenger_values = [item["challenger"] for item in pairs]
    improvements = [item["improvement"] for item in pairs]
    mean = statistics.fmean(improvements)
    ci95 = None
    interval_status = "insufficient_samples"
    if len(improvements) >= 2:
        sample_sd = statistics.stdev(improvements)
        if sample_sd > 0:
            degrees_of_freedom = len(improvements) - 1
            critical_value = T_CRITICAL_95.get(degrees_of_freedom, 1.96)
            margin = critical_value * sample_sd / math.sqrt(len(improvements))
            lower, upper = mean - margin, mean + margin
            if math.isfinite(lower) and math.isfinite(upper):
                ci95 = [lower, upper]
                interval_status = "estimated"
            else:
                interval_status = "non_finite_interval"
        else:
            interval_status = "zero_observed_variance"
    return {
        "direction": direction,
        "sample_count": len(pairs),
        "incumbent_mean": statistics.fmean(incumbent_values),
        "challenger_mean": statistics.fmean(challenger_values),
        "paired_delta_mean": statistics.fmean(item["delta"] for item in pairs),
        "improvement_mean": mean,
        "ci95": ci95,
        "interval_status": interval_status,
        "non_finite_pair_count": non_finite_pairs,
        "pairs": pairs,
    }


def compare_implementations(receipts: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare exactly two implementation versions on one matched cohort."""
    validated = _validate_receipts(receipts)
    incumbent_key, challenger_key = validated["implementations"]
    grouped = validated["grouped"]
    incumbent = grouped[incumbent_key]
    challenger = grouped[challenger_key]
    incumbent_failures = _gate_failures(incumbent)
    challenger_failures = _gate_failures(challenger)
    metric_names = validated["metric_set"]
    metrics = {
        metric: _metric_summary(incumbent, challenger, metric, METRIC_DIRECTIONS[metric])
        for metric in metric_names
    }
    comparable = {
        metric: summary for metric, summary in metrics.items()
        if summary["sample_count"] > 0
    }
    unobserved_metrics = [
        metric for metric, summary in metrics.items()
        if summary["sample_count"] == 0
    ]
    incomplete_metrics = [
        metric for metric, summary in metrics.items()
        if 0 < summary["sample_count"] < len(validated["task_ids"])
    ]
    evidence_complete = bool(comparable) and not unobserved_metrics and not incomplete_metrics
    candidate_dominates = evidence_complete and all(
        summary["ci95"] is not None and summary["ci95"][0] >= 0
        for summary in comparable.values()
    ) and any(summary["ci95"][0] > 0 for summary in comparable.values())
    incumbent_dominates = evidence_complete and all(
        summary["ci95"] is not None and summary["ci95"][1] <= 0
        for summary in comparable.values()
    ) and any(summary["ci95"][1] < 0 for summary in comparable.values())
    if incumbent_failures or challenger_failures:
        recommendation = "blocked_by_hard_gate"
    elif candidate_dominates:
        recommendation = "challenger_for_human_review"
    elif incumbent_dominates:
        recommendation = "retain_incumbent"
    else:
        recommendation = "pareto_tradeoff_or_insufficient_evidence"
    return {
        "schema": "tournament.implementation-comparison.v1",
        "receipt_schema": "tournament.implementation-receipt.v1",
        "cohort_id": validated["cohort_id"],
        "task_contract_hash": validated["task_contract_hash"],
        "environment_fingerprint": validated["environment_fingerprint"],
        "evaluator_version": validated["evaluator_version"],
        "metric_set": validated["metric_set"],
        "matched_task_count": len(validated["task_ids"]),
        "task_ids": validated["task_ids"],
        "incumbent": {"implementation_id": incumbent_key[0],
                      "version": incumbent_key[1], "hard_gate_failures": incumbent_failures},
        "challenger": {"implementation_id": challenger_key[0],
                       "version": challenger_key[1], "hard_gate_failures": challenger_failures},
        "metrics": metrics,
        "unobserved_metrics": unobserved_metrics,
        "incomplete_metrics": incomplete_metrics,
        "recommendation": recommendation,
        "promotion_authorized": False,
        "promotion_gate": ["held_out_validation", "owner_approval", "rollback_target"],
    }
