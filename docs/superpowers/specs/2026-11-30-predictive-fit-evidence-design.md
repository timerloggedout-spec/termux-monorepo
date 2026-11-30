# Predictive Fit Evidence — Design

**Status:** operator-authorized design; implementation remains evidence-gated  
**Date:** 2026-11-30  
**Proposal:** [predictive-fit-evidence](../../proposals/active/predictive-fit-evidence/MANIFEST.md)

## Intent

Add a model-level predictive-fit evidence lane to the existing DoE / MVT / ATES / 3L0 / MoneyBall ecosystem. The lane measures how well a configured model predicts a frozen held-out corpus, keeps predictive fit distinct from elicited agent capability and verified task outcomes, and tests whether the signal improves model/manager selection.

The target is a better evidence-backed decision. Predictive-fit measurements augment the existing capability and outcome model; experiment identity, configured-instance provenance, execution evidence, and promotion gates remain authoritative.

## Naming and contract

Use **Predictive Fit Evidence (PFE)** as the human-facing lane name, **Model Fit** as the metric family, and `model_fit` as the event type.

Canonical contract identifier: `3l0.model_fit.v1`.

Use these stable names:

- `model_fit`: evidence event family;
- `mean_nll_nats_per_token`: model-local held-out next-token loss;
- `nll_nats_per_utf8_byte`: length-normalized corpus loss for cross-tokenizer analysis;
- `bits_per_utf8_byte`: byte-normalized loss expressed in bits;
- `exp_mean_nll`: derived geometric-mean inverse token probability, comparable only inside a compatible tokenizer/protocol group;
- `calibration_brier`, `calibration_ece`: calibration evidence, separate from predictive fit;
- `predictive_fit_evidence_id`: stable evidence reference.

The technical term *perplexity* remains part of the scientific literature and may appear in source references. It is excluded from the product, schema, event, metric-family, dashboard, and score names to prevent collision with the Perplexity AI service.

## Approaches considered

1. **Rename the existing MoneyBall/3L0 score.** Rejected. It conflates a model-level predictive measurement with integrated orchestration outcomes and breaks the existing plane boundaries.
2. **Add a standalone predictive-fit benchmark product.** Rejected as the primary architecture. It would duplicate the repository's DoE, MVT, ATES, evidence, and manager-tournament machinery.
3. **Add an append-only Model Fit evidence family and consume it through existing DoE/MVT and MoneyBall/3L0 adapters.** Selected. It preserves source-of-truth ownership, enables controlled experiments, and allows later score integration only after predictive validity is demonstrated.

## Existing architecture and touch points

Repository reconnaissance confirms these existing contracts; this design extends their current boundaries:

- `deepcli/deepcli/observatory/doe.py`: `full_factorial`, `taguchi_l9`, and `mvt_shuffle`.
- `.agents/skills/multivariate-doe/SKILL.md`: factor provenance, randomized/rotated order, stable cohorts, repetition, negative/skipped/censored evidence, and sequential design.
- `docs/ops/corpus/EXPERIMENT.schema.json`: shared DoE/MVT run record with cohort, treatment, configured-instance identity, metrics, provenance, and evidence references.
- `docs/ops/DOE-QUESTIONS-MATRIX.md`: 40 dimensions in six clusters, including configured instance, model, manager, task, measurement, cohort, and adaptation.
- `docs/ops/ATES-ORCHESTRATOR-DOE-MVT.md`: MVT invariants, first factorial slice, and primary/secondary outcomes.
- `docs/ops/MVT-DOE-ATES-SEPARATION.md`: MVT nested under DoE; ATES is the execution harness; each record has one primary home.
- `docs/ops/HEX-MONEYBALL-INTEGRATION.md`: `3l0.moneyball.v1`, privacy-preserving evidence, five canonical dataset grains, and validation.
- `docs/ops/MONEYBALL-PLANE.md`: MoneyBall and 3L0 remain separate functional planes and records.
- `docs/ops/EVOLUTIONARY-REPLAY.md`: replay scores are experiment features and remain separate from intelligence claims; online outcomes remain authoritative.
- `docs/ops/AGENT-OBSERVABILITY-RESEARCH-MATRIX.md`: JSONL/OTel evidence, ATES, complexity and external evaluators are separate measurement providers.

PFE adds one evidence family and campaign while reusing the current experiment engine, telemetry authority, manager, and score ledger.

## Goals

1. Define a versioned, privacy-safe Model Fit evidence contract.
2. Record frozen corpus identity, tokenizer identity, scoring method, model/configured-instance identity, token and byte counts, loss values, and provenance.
3. Distinguish held-out corpus scoring from generation-level log-probability measurements.
4. Separate predictive fit, confidence calibration, elicited capability, and verified task outcomes.
5. Use the existing DoE generators and EXPERIMENT records for controlled model/prompt/manager comparisons.
6. Estimate main effects and interactions with task blocking, repetitions, uncertainty, and pre-registered decision rules.
7. Expose PFE as an optional explanatory feature to MoneyBall/3L0 without changing existing weights or score contracts.
8. Preserve null, unavailable, skipped, censored, and incomparable observations as explicit states.

## Non-goals

- Rename or replace MoneyBall, 3L0, ATES, WTCV, TCV, DoE, or MVT.
- Claim a universal model-intelligence ranking from one corpus loss.
- Infer correctness from token confidence or likelihood.
- Compare raw token-normalized loss across incompatible tokenizers.
- Train or fine-tune model weights.
- Persist raw prompts, completions, source files, tool payloads, credentials, or private traces in telemetry.
- Change production routing weights or MoneyBall/3L0 weights in the first release.
- Make PFE a merge gate or promotion authority.

## Measurement model

### Held-out corpus predictive fit

For a frozen text corpus tokenized into (N) model tokens, with token probability (p_i) conditioned on the preceding context:

[
operatorname{NLL}_{token}=-sum_{i=1}^{N}ln p_i
]

[
H_{token}=rac{operatorname{NLL}_{token}}{N}
qquad
operatorname{exp_mean_nll}=exp(H_{token})
]

The last quantity is the geometric mean inverse probability per token. Lower (H_{token}) and lower `exp_mean_nll` indicate better predictive fit **within a compatible tokenizer and scoring protocol**.

For a corpus containing (B) UTF-8 bytes:

[
H_{byte}=rac{operatorname{NLL}_{token}}{B}
qquad
operatorname{bits_per_utf8_byte}=rac{H_{byte}}{ln 2}
]

Byte-normalized loss supports more careful analysis across tokenizers while preserving tokenizer, model, corpus, context-window, boundary, and scoring metadata. Tokenization and likelihood protocols retain distinct effects. Cross-model claims require identical corpus bytes and a compatible, documented scoring method.

Use natural logarithms and record `log_base = e`. Preserve missing log probabilities, truncated samples, unsupported endpoints, and non-comparable scoring methods as unavailable or censored observations with explicit coverage.

### Generation-level likelihood

For a generated completion with (M) token log probabilities (ell_j):

[
H_{generation}=-rac{1}{M}sum_{j=1}^{M}ell_j
qquad
operatorname{exp_mean_nll}_{generation}=exp(H_{generation})
]

This describes the sampled completion under its generating model and decoding configuration. It is a different experiment from scoring a frozen held-out corpus. Store the measurement kind explicitly.

### Calibration

For labeled binary predictions (p_i) and outcomes (y_iin{0,1}):

[
operatorname{Brier}=rac{1}{n}sum_{i=1}^{n}(p_i-y_i)^2
]

For confidence bins (B_k):

[
operatorname{ECE}=sum_{k=1}^{K}rac{|B_k|}{n}
left|operatorname{accuracy}(B_k)-operatorname{confidence}(B_k)ight|
]

Brier and ECE measure calibration against verified outcomes and remain distinct from next-token fit. ECE depends on binning; report bin count and binning method, and pair it with Brier and reliability data. Treat confidence as evidence and verify correctness independently.

### Task outcomes and treatment effects

Keep the existing outcome chain:

[
	ext{admission}ightarrow	ext{execution}ightarrow	ext{response completeness}
ightarrow	ext{correctness}ightarrow	ext{integration}
ightarrow	ext{regression}ightarrow	ext{resource cost}
]

For a blocked treatment comparison over (T) independently sampled tasks:

[
widehat{Delta}=rac{1}{T}sum_{t=1}^{T}
left(Y_{t, treatment}-Y_{t, control}ight)
]

Estimate uncertainty at the task/block level; treat tokens and repeated runs within one task as nested observations rather than independent samples. Use paired/block bootstrap or an appropriate mixed-effects model. For binary correctness, a pre-registered logistic mixed-effects model may include model, prompt, manager, their interactions, and task-family/task random effects.

Predictive fit is a measured model attribute. Its association with task success remains observational unless the design separately identifies a causal intervention. With a small number of models, model identity and model-level fit are strongly confounded; report the association as exploratory and validate on held-out models before using it predictively.

## Compared DoE / MVT minimum viable experiment

Campaign ID: `model-fit-x-manager-v1`.

### Hypotheses

- H1: held-out predictive-fit evidence has measurable association with independently verified task outcomes across a sufficiently diverse model population.
- H2: manager policy changes realized task outcomes independently of model identity and predictive fit.
- H3: model × prompt and model × manager interactions materially affect task outcomes.
- H4: calibration evidence improves failure-risk estimation beyond predictive fit alone.

### Measurement leg

Score each eligible configured model instance against the same immutable held-out corpus snapshot. Record corpus SHA-256, corpus byte count, dataset version, tokenizer ID/version, model/provider/version, context and boundary policy, scoring method, log-probability coverage, token count, byte count, NLL totals, normalized losses, and measurement availability.

Use a separate corpus from the agent task cohort where feasible to reduce task leakage and overfitting.

### MVT / factorial leg

First controlled slice: a (2	imes2	imes2) full factorial:

| Factor | Levels | Treatment rule |
|---|---|---|
| Model instance | baseline / candidate | exact provider, model version, prompt hash, tools hash, role, context, instance key |
| Prompt policy | baseline / candidate | immutable prompt refs and SHA-256 |
| Manager policy | incumbent / candidate | manager and policy version pinned independently |

This yields eight cells. Keep tool policy, task contract, benchmark version, environment fingerprint, deterministic scorer, context budget, and recovery policy fixed in the first slice. Expand factors only in a new pre-registered cohort.

Block by task family and task instance. Randomize treatment order within each block where execution state permits. Use isolated worktrees or resettable snapshots for mutating tasks. Record one EXPERIMENT observation per cohort × task × arm × repetition using the existing schema and identity rules.

Use `full_factorial` for the eight-cell design. Use `taguchi_l9` only for a later screening design whose interaction assumptions are explicit. `mvt_shuffle` supplies randomized assignment as a mechanism, separate from design-class taxonomy.

### MVT invariants and outcomes

Retain the existing ATES MVT hard-invariant cohort. Primary response: deterministic task correctness / acceptance under the frozen evaluator. Secondary responses: integration and regression, response completeness, boundary leakage, retries, conflicts, useful work, human intervention, time-to-integrated-result, token/resource cost, quota state, and attribution confidence.

Keep execution status, task outcome, correctness, integration, regression, and resource cost separate. A skipped route is an admission observation; model performance begins with an executed treatment. HTTP success and task success remain separate outcomes.

### Sample size and decision rule

Pre-register the primary response, minimum practically important effect (delta_{MPE}), alpha, target power, variance/baseline estimate, multiplicity correction, and stopping rule before treatment execution. Derive sample size from a pilot or historical task-level variance. A small pilot may establish feasibility and variance only; it cannot support a significance or generalization claim.

Use confidence intervals and Holm correction for the declared family of confirmatory comparisons. Preserve all arms, failed runs, skipped/unavailable observations, and deviations. A winner requires the pre-registered effect threshold, uncertainty bound, invariant pass, acceptable resource/cost guardrails, and independent validation. A score change alone cannot promote a candidate.

For paired binary task outcomes, define `D_t = Y_treatment - Y_control` with values in `{−1, 0, 1}`, `delta = E[D_t]`, and `q = P(D_t ≠ 0) = E[D_t^2]`. Then:

\[
\operatorname{Var}(D_t)=q-\delta^2
\]

Use the pilot to estimate the discordance probability (q), then calculate confirmatory task blocks with an exact paired-proportion power method. The normal approximation for planning is:

\[
n_{blocks}=\left\lceil
\frac{(z_{1-\alpha/(2m)}+z_{1-\beta})^2(q-\delta^2)}{\delta^2}
\right\rceil
\]

For α=0.05, target power 1−β=0.80, and m=7 confirmatory contrasts, Wolfram evaluation gives `z_critical = 2.6901095272`, `z_power = 0.8416212336`, and squared-sum coefficient `12.4731221663`. The exact paired-proportion calculation and pilot-estimated `q` determine the locked confirmatory block count.

## 3L0 evidence view and MoneyBall boundary

PFE is a **3L0 measurement/evidence input** and a read-only diagnostic source.

Phase 1: emit append-only `model_fit` evidence and link it from existing EXPERIMENT records. Preserve `3l0.moneyball.v1`, `moneyball-plane/v2`, 3L0 Elo/role scoring, and MoneyBall weights.

Phase 2: add a read-only 3L0 diagnostic view that joins PFE with confirmed task outcomes, calibration, cost, and attribution confidence. Preserve raw values, provider/version, corpus/tokenizer identity, comparability group, calculation version, uncertainty, and evidence references. The diagnostic view leaves 3L0 score ledgers unchanged.

Phase 3: consider a versioned 3L0 scoring experiment after out-of-sample evidence demonstrates incremental decision value. Preserve Elo × role as the incumbent baseline through that experiment's independent gates. MoneyBall consumes 3L0 score artifacts through the existing in-repo seam; each plane owns its own records. A MoneyBall pass may consider a PFE-derived axis through its own versioned intake, evidence refs, and fixed-at-intake weights, using a 3L0-published feature projection. Pareto comparison is the default; a scalar utility requires pass-fixed weights and an explanation.

## Proposed event contract

A standalone schema avoids expanding the shared EXPERIMENT record or creating a competing MVT schema. Each PFE record links back to the existing experiment/cohort/instance identifiers.

Illustrative payload:

```json
{
  "schema": "3l0.model_fit.v1",
  "event_type": "model_fit",
  "evidence_id": "mf_<stable-id>",
  "measurement_kind": "held_out_corpus",
  "provider": "provider-id",
  "model_id": "model@version",
  "instance_key": "<64-char-sha256>",
  "corpus_id": "repository-code-heldout-v1",
  "corpus_sha256": "<64-char-sha256>",
  "corpus_bytes": 1200,
  "tokenizer_id": "tokenizer@version",
  "scoring_protocol": "teacher_forced_next_token",
  "context_policy": "fixed-window-v1",
  "boundary_policy": "bos-eos-v1",
  "log_base": "e",
  "token_count": 600,
  "expected_token_count": 600,
  "utf8_bytes": 1200,
  "total_nll_nats": 480.0,
  "mean_nll_nats_per_token": 0.8,
  "nll_nats_per_utf8_byte": 0.4,
  "bits_per_utf8_byte": 0.577078,
  "exp_mean_nll": 2.225541,
  "logprob_coverage": 1.0,
  "comparability": {
    "token": "<64-char-sha256>",
    "byte": "<64-char-sha256>"
  },
  "uncertainty": {
    "method": "document_block_bootstrap",
    "confidence_level": 0.95,
    "block_count": 12,
    "resample_count": 1000,
    "seed": 20261130,
    "algorithm_version": "block-bootstrap/v1",
    "mean_nll_lower": 0.75,
    "mean_nll_upper": 0.85
  },
  "status": "measured",
  "experiment_id": "model-fit-x-manager-v1",
  "cohort": "pfe-pilot-1",
  "observed_at": "2026-11-30T00:00:00Z",
  "source_sha": "<40-char-sha>",
  "calculation_id": "model-fit/v1",
  "calibration": {
    "sample_count": 20,
    "brier_score": 0.12,
    "ece": 0.08,
    "ece_bins": 10,
    "ece_method": "equal_width"
  },
  "evidence_refs": []
}
```

The final schema must encode nullable/unavailable semantics, valid status enums, numeric ranges, stable identity, and strict privacy fields. Raw corpus text, token strings, prompts, completions, secrets, and tool payloads remain outside the record.

## Architecture

```text
Frozen held-out corpus ──► Model Fit scorer ──► 3l0.model_fit.v1
                                               │
Existing DoE / MVT ──► ATES execution ──► EXPERIMENT records
                                               │
                                               ▼
                                  shared evidence / provenance
                                               │
                          ┌────────────────────┴──────────────────┐
                          ▼                                       ▼
                 ATES / WTCV / TCV                       PFE analysis
                 task execution outcomes                fit / calibration
                          │                                       │
                          └────────────────────┬──────────────────┘
                                               ▼
                                  3L0 read-only diagnostic view
                                               │
                                               ▼
                                  existing 3L0 score authority
                                               │
                                               ▼
                                  MoneyBall consumes 3L0 outputs
                                  through its existing seam
```

## Validation and promotion

- Schema validation rejects unknown fields, invalid hashes, impossible counts, inconsistent null/status combinations, and forbidden raw-content fields.
- Metric tests cover hand-computed NLL, geometric mean, byte normalization, zero/one probability boundaries, missing logprobs, and tokenizer comparability.
- Calibration tests cover Brier, ECE binning, empty bins, and missing labels.
- DoE tests verify factor hashing, deterministic arm enumeration, randomized assignment reproducibility, block identity, and preservation of skipped/censored rows.
- Reducer tests verify that PFE preserves ATES/WTCV/TCV and MoneyBall/3L0 values.
- Independent fixtures validate every derived formula; Wolfram symbolic checks confirmed the exponential/geometric-mean identity, derivative identities, and algebraic equivalence of the Wilson interval center expression.
- Same-SHA repo-gate, Siglary validator, Termux smoke, and independent review remain required for promotion.

## Research basis

- OpenAI, *Perplexity and Intelligence* (2026-11-22): https://openai.com/index/perplexity-and-intelligence/ — motivation for fixed-corpus predictive-fit measurements and explicit limits on cross-lab/task comparability.
- OpenAI Cookbook, *Using logprobs*: https://developers.openai.com/cookbook/examples/using_logprobs — generation-level log-probability and uncertainty measurements.
- OpenAI, *Evaluate agent workflows*: https://developers.openai.com/api/docs/guides/agent-evals — trace-first diagnosis followed by repeatable dataset/evaluation runs.
- Repository contracts listed in “Existing architecture and touch points”.

## Calls made

- PFE / Model Fit naming avoids service-brand collision.
- Existing DoE/MVT/ATES records remain the experiment and execution authorities.
- A separate `3l0.model_fit.v1` evidence schema is preferred over modifying `3l0.moneyball.v1`.
- The first MVT uses model instance × prompt × manager as factors; fit remains a measured covariate.
- MoneyBall/3L0 consume PFE read-only until out-of-sample predictive value is demonstrated.
