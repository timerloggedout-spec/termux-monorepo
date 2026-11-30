# Model Fit Evidence

**Human-facing lane:** Predictive Fit Evidence (PFE)  
**Event family:** `model_fit`  
**Contract:** `3l0.model_fit.v1`  
**Implementation:** `she/metrics/model_fit.py`

## Purpose

Record predictive-fit measurements as attributed evidence. The event describes model likelihood over a specified sample and scoring protocol; task correctness, general intelligence, and production fitness receive independent evaluation.

## Metric definitions

For token log probabilities `logp_i`:

```text
total_nll_nats = -sum(logp_i)
mean_nll_nats_per_token = total_nll_nats / token_count
exp_mean_nll = exp(mean_nll_nats_per_token)
```

When the exact corpus UTF-8 byte count is available:

```text
nll_nats_per_utf8_byte = total_nll_nats / utf8_bytes
bits_per_utf8_byte = nll_nats_per_utf8_byte / ln(2)
```

Token-normalized values require a compatible tokenizer and scoring protocol. Byte-normalized values still require the same corpus hash, scoring, context, and boundary protocol. Preserve tokenizer identity and separate token/byte comparability-group hashes in every record. Estimate mean-NLL uncertainty with document-block bootstrap so within-document token dependence stays clustered.

## Measurement kinds

- `held_out_corpus`: teacher-forced next-token scoring on a frozen corpus snapshot.
- `generation_logprobs`: likelihood of a sampled completion under its generating model and decoding configuration.

These kinds answer different questions and remain separate in analysis.

## Status and missingness

| Status | Meaning |
|---|---|
| `measured` | Complete token coverage under the declared protocol |
| `censored` | Partial log-probability coverage; partial values remain diagnostic |
| `unavailable` | Zero usable log-probability observations |
| `incomparable` | Evidence exists but protocol/corpus identity prevents the requested comparison |
| `failed` | Measurement process failed and carries a classified failure reference |

Preserve missing values as JSON null with an explicit status; reserve zero for a measured zero value.

## Uncertainty

The pure reducer exposes a deterministic document-block bootstrap over document-level log-probability blocks. Each resample draws the original number of documents with replacement and computes a token-weighted mean NLL. Persist the method, confidence level, block count, resample count, seed, algorithm version, and interval bounds. Token-level resampling treats dependent tokens as independent observations and receives lower methodological priority.

## Calibration separation

The reducer exposes a calibration summary over labeled binary outcomes: sample count, Brier score, equal-width ECE, bin count, and method. Store it in the optional calibration object and keep it analytically distinct from predictive-fit metrics.

## Privacy boundary

The contract is closed. It stores model/configuration identifiers, corpus hashes/counts, scalar metrics, timestamps, source SHA, and evidence references. It excludes raw corpus text, prompts, completions, token strings, tool payloads, credentials, and private traces.

## DoE/MVT integration

PFE records link to the existing experiment/cohort and configured-instance identity. Existing DoE/MVT/ATES contracts own treatment assignment and task execution. Predictive fit remains a measured model attribute; randomized factors are defined by the experiment design. Use task-level blocks and uncertainty for treatment effects; token count serves as a measurement denominator, while task instances determine experimental sample size.

## MoneyBall / 3L0 boundary

PFE is a 3L0-owned measurement input and read-only diagnostic view. The first release leaves `3l0.moneyball.v1`, `moneyball-plane/v2`, Elo/role score records, manager weights, and routing behavior unchanged. MoneyBall consumes 3L0 score artifacts through its existing in-repo seam. Any later PFE-derived score axis requires out-of-sample incremental-value evidence and a separately versioned, intake-fixed decision rule.
