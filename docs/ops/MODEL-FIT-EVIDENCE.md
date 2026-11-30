# Model Fit Evidence

**Human-facing lane:** Predictive Fit Evidence (PFE)  
**Event family:** `model_fit`  
**Contract:** `3l0.model_fit.v1`  
**Implementation:** `she/metrics/model_fit.py`

## Purpose

Record predictive-fit measurements as attributed evidence. The event describes model likelihood over a specified sample and scoring protocol; it does not assert task correctness, general intelligence, or production fitness.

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

Token-normalized values require a compatible tokenizer and scoring protocol. Byte-normalized values still require the same corpus hash, scoring, context, and boundary protocol. Preserve tokenizer identity in every record.

## Measurement kinds

- `held_out_corpus`: teacher-forced next-token scoring on a frozen corpus snapshot.
- `generation_logprobs`: likelihood of a sampled completion under its generating model and decoding configuration.

These kinds answer different questions and remain separate in analysis.

## Status and missingness

| Status | Meaning |
|---|---|
| `measured` | Complete token coverage under the declared protocol |
| `censored` | Partial log-probability coverage; partial values remain diagnostic |
| `unavailable` | No usable log probabilities |
| `incomparable` | Evidence exists but protocol/corpus identity prevents the requested comparison |
| `failed` | Measurement process failed and carries a classified failure reference |

Missing values remain JSON null. Missing evidence is not zero loss or zero quality.

## Calibration separation

The reducer also exposes Brier score and equal-width expected calibration error over labeled binary outcomes. These are calibration measures, not predictive-fit substitutes. ECE results must travel with their bin count and method; report Brier and reliability data alongside ECE.

## Privacy boundary

The contract is closed. It stores model/configuration identifiers, corpus hashes/counts, scalar metrics, timestamps, source SHA, and evidence references. It excludes raw corpus text, prompts, completions, token strings, tool payloads, credentials, and private traces.

## DoE/MVT integration

PFE records link to the existing experiment/cohort and configured-instance identity. Existing DoE/MVT/ATES contracts own treatment assignment and task execution. Predictive fit is a measured model attribute, not a randomized factor. Use task-level blocks and uncertainty for treatment effects; token count is a measurement denominator, not an experimental sample size.

## MoneyBall / 3L0 boundary

PFE is a read-only evidence provider. The first release leaves `3l0.moneyball.v1`, `moneyball-plane/v2`, Elo/role scores, manager weights, and routing behavior unchanged. Any later score axis requires out-of-sample incremental-value evidence and a separately versioned, intake-fixed decision rule.
