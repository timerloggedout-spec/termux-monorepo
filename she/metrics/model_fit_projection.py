"""Read-only diagnostic projection for 3L0 Model Fit evidence.

The projection joins model-fit observations to matching DoE/MVT outcomes.
It returns a derived view and leaves every source record unchanged.
"""
from __future__ import annotations

import math
from collections import Counter
from statistics import NormalDist
from typing import Any, Iterable, Mapping

from she.metrics.model_fit import comparability_groups


def _wilson_interval(
    successes: int, trials: int, *, confidence_level: float
) -> tuple[float | None, float | None]:
    """Return a Wilson score interval for a binomial proportion."""
    if trials <= 0:
        return None, None
    proportion = successes / trials
    z = NormalDist().inv_cdf(0.5 + confidence_level / 2)
    z2 = z * z
    denominator = 1 + z2 / trials
    center = (proportion + z2 / (2 * trials)) / denominator
    half_width = (
        z
        * math.sqrt(
            proportion * (1 - proportion) / trials
            + z2 / (4 * trials * trials)
        )
        / denominator
    )
    return max(0.0, center - half_width), min(1.0, center + half_width)


def _experiment_instance(record: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """Return the configured-instance stamp from an experiment record."""
    treatment = record.get("treatment")
    if not isinstance(treatment, Mapping):
        return None
    instance = treatment.get("instance")
    return instance if isinstance(instance, Mapping) else None


def _matching_experiments(
    fit_record: Mapping[str, Any],
    experiment_records: list[Mapping[str, Any]],
) -> list[Mapping[str, Any]]:
    """Select experiment records with the exact instance and cohort identity."""
    cohort = fit_record.get("cohort")
    if not isinstance(cohort, str) or not cohort:
        return []

    instance_key = fit_record.get("instance_key")
    provider = fit_record.get("provider")
    model_id = fit_record.get("model_id")
    matches: list[Mapping[str, Any]] = []
    for record in experiment_records:
        if record.get("cohort") != cohort:
            continue
        instance = _experiment_instance(record)
        if instance is None or instance.get("instance_key") != instance_key:
            continue
        if instance.get("provider") != provider or instance.get("model") != model_id:
            raise ValueError("instance_key joins conflicting provider/model identities")
        matches.append(record)
    return matches


def _task_outcomes(
    fit_record: Mapping[str, Any],
    matches: list[Mapping[str, Any]],
    *,
    confidence_level: float,
) -> dict[str, Any]:
    """Summarize confirmed terminal experiment statuses for one cohort."""
    status_counts = Counter(str(record.get("status", "unknown")) for record in matches)
    passed = status_counts.get("passed", 0)
    failed = status_counts.get("failed", 0)
    completed = passed + failed
    low, high = _wilson_interval(
        passed, completed, confidence_level=confidence_level
    )
    if completed:
        status = "measured"
        reason = None
    elif not fit_record.get("cohort"):
        status = "unavailable"
        reason = "cohort_unscoped"
    elif matches:
        status = "unavailable"
        reason = "admission_or_observation_only"
    else:
        status = "unavailable"
        reason = "no_matching_experiment_records"

    return {
        "status": status,
        "reason": reason,
        "confidence_level": confidence_level,
        "completed_runs": completed,
        "passed": passed,
        "failed": failed,
        "skipped": status_counts.get("skipped", 0),
        "blocked": status_counts.get("blocked", 0),
        "running": status_counts.get("running", 0),
        "observed": status_counts.get("observed", 0),
        "superseded": status_counts.get("superseded", 0),
        "success_rate": passed / completed if completed else None,
        "wilson_low": low,
        "wilson_high": high,
        "experiment_ids": sorted(
            str(record["experiment_id"])
            for record in matches
            if record.get("experiment_id")
        ),
        "completed_experiment_ids": sorted(
            str(record["experiment_id"])
            for record in matches
            if record.get("experiment_id")
            and record.get("status") in {"passed", "failed"}
        ),
        "status_counts": dict(sorted(status_counts.items())),
    }


def project_model_fit_view(
    model_fit_records: Iterable[Mapping[str, Any]],
    experiment_records: Iterable[Mapping[str, Any]],
    *,
    confidence_level: float = 0.95,
) -> list[dict[str, Any]]:
    """Build a stable, read-only 3L0 diagnostic view for Model Fit evidence.

    Joins use configured instance identity and exact cohort identity.
    Skipped, blocked, running, and observational records retain separate
    counts; task-success intervals use passed/failed executions only.
    """
    if (
        isinstance(confidence_level, bool)
        or not isinstance(confidence_level, (int, float))
        or not math.isfinite(float(confidence_level))
        or not 0 < float(confidence_level) < 1
    ):
        raise ValueError("confidence_level must be between zero and one")
    confidence_level = float(confidence_level)

    fits = list(model_fit_records)
    experiments = list(experiment_records)
    seen_ids: set[str] = set()
    views: list[dict[str, Any]] = []

    for fit in fits:
        evidence_id = fit.get("evidence_id")
        instance_key = fit.get("instance_key")
        if not isinstance(evidence_id, str) or not evidence_id:
            raise ValueError("each Model Fit record requires evidence_id")
        if evidence_id in seen_ids:
            raise ValueError("duplicate Model Fit evidence_id")
        seen_ids.add(evidence_id)
        if not isinstance(instance_key, str) or not instance_key:
            raise ValueError("each Model Fit record requires instance_key")

        computed_comparability = comparability_groups(fit)
        recorded_comparability = fit.get("comparability")
        if not isinstance(recorded_comparability, Mapping):
            raise ValueError("each Model Fit record requires a comparability object")
        if any(
            recorded_comparability.get(key) != computed_comparability[key]
            for key in ("token", "byte")
        ):
            raise ValueError("stored comparability groups differ from protocol metadata")

        matches = _matching_experiments(fit, experiments)
        refs = set(
            ref for ref in fit.get("evidence_refs", [])
            if isinstance(ref, str) and ref
        )
        for record in matches:
            refs.update(
                ref for ref in record.get("evidence_refs", [])
                if isinstance(ref, str) and ref
            )

        views.append({
            "view_version": "3l0.model_fit_diagnostic.v1",
            "evidence_id": evidence_id,
            "cohort": fit.get("cohort"),
            "instance": {
                "instance_key": instance_key,
                "provider": fit.get("provider"),
                "model_id": fit.get("model_id"),
            },
            "fit": {
                "status": fit.get("status"),
                "measurement_kind": fit.get("measurement_kind"),
                "token_count": fit.get("token_count"),
                "logprob_coverage": fit.get("logprob_coverage"),
                "mean_nll_nats_per_token": fit.get("mean_nll_nats_per_token"),
                "nll_nats_per_utf8_byte": fit.get("nll_nats_per_utf8_byte"),
                "bits_per_utf8_byte": fit.get("bits_per_utf8_byte"),
                "exp_mean_nll": fit.get("exp_mean_nll"),
                "uncertainty": dict(fit["uncertainty"])
                if isinstance(fit.get("uncertainty"), Mapping)
                else None,
            },
            "comparability": computed_comparability,
            "calibration": dict(fit["calibration"])
            if isinstance(fit.get("calibration"), Mapping)
            else None,
            "task_outcomes": _task_outcomes(
                fit, matches, confidence_level=confidence_level
            ),
            "provenance": {
                "corpus_id": fit.get("corpus_id"),
                "corpus_sha256": fit.get("corpus_sha256"),
                "tokenizer_id": fit.get("tokenizer_id"),
                "scoring_protocol": fit.get("scoring_protocol"),
                "calculation_id": fit.get("calculation_id"),
                "source_sha": fit.get("source_sha"),
            },
            "evidence_refs": sorted(refs),
        })

    return sorted(
        views,
        key=lambda view: (
            view["instance"]["provider"] or "",
            view["instance"]["model_id"] or "",
            view["evidence_id"],
        ),
    )
