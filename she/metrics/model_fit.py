"""Pure, privacy-safe reducers for model predictive-fit and calibration evidence.

The module consumes scalar log probabilities and labeled confidence values.
Raw model outputs, prompts, completions, corpus text, and provider APIs stay outside this reducer.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Mapping


def _finite_number(value: Any, label: str) -> float:
    """Convert a numeric input to a finite float or raise a clear error."""
    if isinstance(value, bool):
        raise ValueError(f"{label} must be a finite number")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a finite number") from exc
    if not math.isfinite(number):
        raise ValueError(f"{label} must be a finite number")
    return number


def _count(value: Any, label: str, *, allow_zero: bool = True) -> int:
    """Validate a non-negative integer count."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{label} must be an integer")
    if value < (0 if allow_zero else 1):
        raise ValueError(f"{label} is outside its allowed range")
    return value


@dataclass(frozen=True)
class ModelFitMetrics:
    """Immutable summary of one predictive-fit measurement."""

    token_count: int
    expected_token_count: int | None
    utf8_bytes: int | None
    total_nll_nats: float | None
    mean_nll_nats_per_token: float | None
    nll_nats_per_utf8_byte: float | None
    bits_per_utf8_byte: float | None
    exp_mean_nll: float | None
    logprob_coverage: float | None
    status: str

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible dictionary of the measurement."""
        return asdict(self)


@dataclass(frozen=True)
class ModelFitUncertainty:
    """Document-block bootstrap interval for mean token NLL."""

    method: str
    confidence_level: float
    block_count: int
    resample_count: int
    seed: int
    algorithm_version: str
    mean_nll_lower: float
    mean_nll_upper: float

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible dictionary of the interval."""
        return asdict(self)


@dataclass(frozen=True)
class CalibrationMetrics:
    """Immutable calibration summary with its binning protocol."""

    sample_count: int
    brier_score: float
    ece: float
    ece_bins: int
    ece_method: str = "equal_width"

    def to_dict(self) -> dict[str, Any]:
        """Return a JSON-compatible dictionary of the calibration summary."""
        return asdict(self)


def predictive_fit(
    logprobs: Iterable[float],
    *,
    expected_token_count: int | None = None,
    utf8_bytes: int | None = None,
) -> ModelFitMetrics:
    """Reduce observed token log probabilities into loss and normalized metrics.

    Log probabilities are finite and <= 0. Partial coverage receives censored
    status; empty evidence receives unavailable status. Partial values remain
    visible for diagnosis; complete cohort scores require full coverage.
    """
    values = [_finite_number(value, "log probability") for value in logprobs]
    if any(value > 0 for value in values):
        raise ValueError("log probabilities must be <= 0")
    observed = len(values)

    if expected_token_count is not None:
        expected_token_count = _count(expected_token_count, "expected_token_count", allow_zero=False)
        if expected_token_count < observed:
            raise ValueError("expected_token_count cannot be smaller than observed token count")
    if utf8_bytes is not None:
        utf8_bytes = _count(utf8_bytes, "utf8_bytes", allow_zero=False)

    coverage = (
        observed / expected_token_count if expected_token_count is not None else None
    )
    if observed == 0:
        return ModelFitMetrics(
            token_count=0,
            expected_token_count=expected_token_count,
            utf8_bytes=utf8_bytes,
            total_nll_nats=None,
            mean_nll_nats_per_token=None,
            nll_nats_per_utf8_byte=None,
            bits_per_utf8_byte=None,
            exp_mean_nll=None,
            logprob_coverage=coverage,
            status="unavailable",
        )

    total_nll = -sum(values)
    mean_nll = total_nll / observed
    byte_nll = total_nll / utf8_bytes if utf8_bytes is not None else None
    bits_per_byte = byte_nll / math.log(2) if byte_nll is not None else None
    try:
        exp_mean_nll = math.exp(mean_nll)
    except OverflowError as exc:
        raise ValueError("mean NLL is too large for the exponential transform") from exc

    status = (
        "censored"
        if expected_token_count is not None and observed < expected_token_count
        else "measured"
    )
    return ModelFitMetrics(
        token_count=observed,
        expected_token_count=expected_token_count,
        utf8_bytes=utf8_bytes,
        total_nll_nats=total_nll,
        mean_nll_nats_per_token=mean_nll,
        nll_nats_per_utf8_byte=byte_nll,
        bits_per_utf8_byte=bits_per_byte,
        exp_mean_nll=exp_mean_nll,
        logprob_coverage=coverage,
        status=status,
    )


def _binary_pairs(
    probabilities: Iterable[float], outcomes: Iterable[int | bool]
) -> tuple[list[float], list[int]]:
    """Validate and align binary confidence/outcome observations."""
    probs = [_finite_number(value, "probability") for value in probabilities]
    labels_raw = list(outcomes)
    if len(probs) != len(labels_raw):
        raise ValueError("probabilities and outcomes must have equal lengths")
    labels: list[int] = []
    for probability, outcome in zip(probs, labels_raw):
        if probability < 0 or probability > 1:
            raise ValueError("probabilities must be within [0, 1]")
        if outcome not in (0, 1, False, True):
            raise ValueError("binary outcomes must be 0 or 1")
        labels.append(int(outcome))
    return probs, labels


def brier_score(
    probabilities: Iterable[float], outcomes: Iterable[int | bool]
) -> float | None:
    """Return the binary Brier score; empty evidence remains unavailable."""
    probs, labels = _binary_pairs(probabilities, outcomes)
    if not probs:
        return None
    return (
        sum((probability - outcome) ** 2 for probability, outcome in zip(probs, labels))
        / len(probs)
    )


def expected_calibration_error(
    probabilities: Iterable[float],
    outcomes: Iterable[int | bool],
    *,
    bins: int = 10,
) -> float | None:
    """Return equal-width expected calibration error for binary outcomes.

    ECE is binning-dependent; callers must persist the bin count and method
    beside the result. Empty evidence remains unavailable.
    """
    bins = _count(bins, "bins", allow_zero=False)
    probs, labels = _binary_pairs(probabilities, outcomes)
    if not probs:
        return None

    bucket_probs: list[list[float]] = [[] for _ in range(bins)]
    bucket_labels: list[list[int]] = [[] for _ in range(bins)]
    for probability, label in zip(probs, labels):
        index = min(int(probability * bins), bins - 1)
        bucket_probs[index].append(probability)
        bucket_labels[index].append(label)

    count = len(probs)
    error = 0.0
    for bucket_confidence, bucket_outcomes in zip(bucket_probs, bucket_labels):
        if not bucket_confidence:
            continue
        confidence = sum(bucket_confidence) / len(bucket_confidence)
        accuracy = sum(bucket_outcomes) / len(bucket_outcomes)
        error += (len(bucket_confidence) / count) * abs(accuracy - confidence)
    return error


def calibration_metrics(
    probabilities: Iterable[float],
    outcomes: Iterable[int | bool],
    *,
    bins: int = 10,
) -> CalibrationMetrics | None:
    """Return Brier and ECE together with sample count and binning method."""
    probs, labels = _binary_pairs(probabilities, outcomes)
    if not probs:
        _count(bins, "bins", allow_zero=False)
        return None
    brier = brier_score(probs, labels)
    ece = expected_calibration_error(probs, labels, bins=bins)
    assert brier is not None and ece is not None
    return CalibrationMetrics(
        sample_count=len(probs),
        brier_score=brier,
        ece=ece,
        ece_bins=bins,
    )


def _linear_quantile(values: list[float], probability: float) -> float:
    """Return a linearly interpolated empirical quantile."""
    ordered = sorted(values)
    position = probability * (len(ordered) - 1)
    lower = int(math.floor(position))
    upper = int(math.ceil(position))
    fraction = position - lower
    return ordered[lower] + (ordered[upper] - ordered[lower]) * fraction


def block_bootstrap_mean_nll(
    document_logprobs: Iterable[Iterable[float]],
    *,
    resamples: int = 1000,
    confidence_level: float = 0.95,
    seed: int = 0,
) -> ModelFitUncertainty:
    """Estimate mean token NLL uncertainty by resampling document blocks.

    Each bootstrap draw samples the original number of documents with
    replacement and computes a token-weighted mean over the sampled blocks.
    """
    if isinstance(resamples, bool) or not isinstance(resamples, int) or resamples < 100:
        raise ValueError("resamples must be an integer of at least 100")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    confidence_level = _finite_number(confidence_level, "confidence_level")
    if not 0 < confidence_level < 1:
        raise ValueError("confidence_level must be between zero and one")

    blocks = [
        [_finite_number(value, "log probability") for value in block]
        for block in document_logprobs
    ]
    if len(blocks) < 2 or any(not block for block in blocks):
        raise ValueError("at least two non-empty document blocks are required")
    if any(value > 0 for block in blocks for value in block):
        raise ValueError("log probabilities must be <= 0")

    rng = random.Random(seed)
    estimates: list[float] = []
    for _ in range(resamples):
        sampled = rng.choices(blocks, k=len(blocks))
        token_count = sum(len(block) for block in sampled)
        total_nll = -sum(value for block in sampled for value in block)
        estimates.append(total_nll / token_count)

    tail = (1 - confidence_level) / 2
    return ModelFitUncertainty(
        method="document_block_bootstrap",
        confidence_level=confidence_level,
        block_count=len(blocks),
        resample_count=resamples,
        seed=seed,
        algorithm_version="block-bootstrap/v1",
        mean_nll_lower=_linear_quantile(estimates, tail),
        mean_nll_upper=_linear_quantile(estimates, 1 - tail),
    )


def comparability_group(
    record: Mapping[str, Any], *, normalization: str = "token"
) -> str | None:
    """Return a stable comparability key when required protocol metadata exists.

    Token-normalized comparisons include tokenizer identity. Byte-normalized
    comparisons omit tokenizer identity but still require the exact corpus
    snapshot and scoring/context/boundary protocol.
    """
    if normalization not in {"token", "byte"}:
        raise ValueError("normalization must be 'token' or 'byte'")
    fields = [
        "corpus_sha256",
        "scoring_protocol",
        "log_base",
        "context_policy",
        "boundary_policy",
    ]
    if normalization == "token":
        fields.append("tokenizer_id")
    values: dict[str, str] = {}
    for field in fields:
        value = record.get(field)
        if not isinstance(value, str) or not value.strip():
            return None
        values[field] = value.strip()
    digest = values.get("corpus_sha256", "")
    if len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
        return None
    payload = json.dumps(
        {"normalization": normalization, "fields": values},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def comparability_groups(record: Mapping[str, Any]) -> dict[str, str | None]:
    """Return both token-normalized and byte-normalized comparison groups."""
    return {
        "token": comparability_group(record, normalization="token"),
        "byte": comparability_group(record, normalization="byte"),
    }


def build_model_fit_record(
    metadata: Mapping[str, Any],
    metrics: ModelFitMetrics,
    *,
    uncertainty: ModelFitUncertainty | None = None,
    calibration: CalibrationMetrics | None = None,
) -> dict[str, Any]:
    """Build a closed, privacy-safe Model Fit evidence event."""
    if not isinstance(metadata, Mapping):
        raise ValueError("metadata must be a mapping")
    allowed = {
        "evidence_id",
        "measurement_kind",
        "provider",
        "model_id",
        "instance_key",
        "corpus_id",
        "corpus_sha256",
        "corpus_bytes",
        "tokenizer_id",
        "scoring_protocol",
        "context_policy",
        "boundary_policy",
        "log_base",
        "experiment_id",
        "cohort",
        "observed_at",
        "source_sha",
        "calculation_id",
        "evidence_refs",
    }
    extra = set(metadata) - allowed
    if extra:
        raise ValueError("metadata contains fields outside the evidence allowlist")
    fields = dict(metadata)
    fields.setdefault("corpus_id", None)
    fields.setdefault("corpus_sha256", None)
    fields.setdefault("corpus_bytes", None)
    fields.setdefault("experiment_id", None)
    fields.setdefault("cohort", None)
    fields.setdefault("evidence_refs", [])
    fields.setdefault("log_base", "e")

    required_strings = (
        "evidence_id",
        "measurement_kind",
        "provider",
        "model_id",
        "instance_key",
        "tokenizer_id",
        "scoring_protocol",
        "context_policy",
        "boundary_policy",
        "observed_at",
        "source_sha",
        "calculation_id",
    )
    for key in required_strings:
        value = fields.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{key} must be a non-empty string")
    if fields["measurement_kind"] not in {"held_out_corpus", "generation_logprobs"}:
        raise ValueError("measurement_kind is outside the supported contract")
    if fields["log_base"] != "e":
        raise ValueError("log_base must be e")
    if len(fields["instance_key"]) != 64 or any(
        char not in "0123456789abcdef" for char in fields["instance_key"]
    ):
        raise ValueError("instance_key must be a lowercase SHA-256 digest")
    if len(fields["source_sha"]) != 40 or any(
        char not in "0123456789abcdef" for char in fields["source_sha"]
    ):
        raise ValueError("source_sha must be a lowercase Git SHA")
    if fields["experiment_id"] is not None and not isinstance(fields["experiment_id"], str):
        raise ValueError("experiment_id must be a string or null")
    if fields["cohort"] is not None and not isinstance(fields["cohort"], str):
        raise ValueError("cohort must be a string or null")
    refs = fields["evidence_refs"]
    if not isinstance(refs, list) or any(
        not isinstance(ref, str) or not ref for ref in refs
    ):
        raise ValueError("evidence_refs must be a list of non-empty strings")

    if fields["measurement_kind"] == "held_out_corpus":
        corpus_sha = fields.get("corpus_sha256")
        corpus_bytes = fields.get("corpus_bytes")
        if not isinstance(fields.get("corpus_id"), str) or not fields["corpus_id"]:
            raise ValueError("held-out corpus evidence requires corpus_id")
        if not isinstance(corpus_sha, str) or len(corpus_sha) != 64 or any(
            char not in "0123456789abcdef" for char in corpus_sha
        ):
            raise ValueError("held-out corpus evidence requires a SHA-256 corpus hash")
        if isinstance(corpus_bytes, bool) or not isinstance(corpus_bytes, int) or corpus_bytes < 1:
            raise ValueError("held-out corpus evidence requires positive corpus_bytes")
    elif any(fields.get(key) is not None for key in ("corpus_id", "corpus_sha256", "corpus_bytes")):
        raise ValueError("generation log-probability evidence uses null corpus identity")

    if not isinstance(metrics, ModelFitMetrics):
        raise ValueError("metrics must be ModelFitMetrics")
    if metrics.status not in {"measured", "censored", "unavailable"}:
        raise ValueError("metrics status is outside the reducer contract")
    if uncertainty is not None and not isinstance(uncertainty, ModelFitUncertainty):
        raise ValueError("uncertainty must be ModelFitUncertainty")
    if calibration is not None and not isinstance(calibration, CalibrationMetrics):
        raise ValueError("calibration must be CalibrationMetrics")
    if metrics.status == "unavailable" and uncertainty is not None:
        raise ValueError("unavailable fit evidence carries null uncertainty")
    if fields["measurement_kind"] == "generation_logprobs" and uncertainty is not None:
        raise ValueError("generation log-probability uncertainty requires a separate completion-block method")

    record = {
        "schema": "3l0.model_fit.v1",
        "event_type": "model_fit",
        **fields,
        **metrics.to_dict(),
        "comparability": comparability_groups(fields),
        "uncertainty": uncertainty.to_dict() if uncertainty is not None else None,
        "calibration": calibration.to_dict() if calibration is not None else None,
    }
    return record
