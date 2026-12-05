# Agent Observability & Complexity Research Matrix

## Decision principle

**Quality > time.** Time-to-integration and wait latency are performance dimensions; they are not substitutes for correctness, integration quality, validation, or attribution confidence.

The research candidates should be compared as **parallel adapters/providers against the same evidence contract**, not adopted as mutually exclusive architecture.

## Priority matrix

| Candidate | Primary contribution | Integration target | Priority | Promotion stance |
|---|---|---|---|---|
| **Canonical JSONL + receipts** | repository-owned evidence source | runtime watcher / artifact ledger | **P0** | canonical evidence authority |
| OpenTelemetry | neutral trace/span interoperability | agent invocation + Actions boundary | **P0** | transport/interoperability layer |
| Temporal (self-host FOSS) | durable Workflow/Activity execution for long agents | mcp-docker/temporal + GHA temporal-self-host-smoke + Codespaces | P1 | optional runtime substrate; not dual-gate required |
| LangSmith Trajectories | flat chronological agent session path + online evals + SFT export | observational adapter over OTEL/JSONL; Temporal LangSmithPlugin bridge | P1 | observational; no source-of-truth authority |
| **ATES runtime evidence** | run/job/task throughput observations | workflow watcher + canonical JSONL | **P0** | observational execution spine |
| **Complexity contract** | normalized task/code difficulty | structural + provider feature pipeline | **P0** | measurement foundation |
| **Docker** | reproducible CI/research execution | instrument/evaluation parity harness | **P0** | environment substrate, not evidence source |
| Tree-sitter | structural syntax trees | complexity feature provider | P1 | measurement only |
| Lizard | multi-language NLOC/CCN/token/parameter metrics | fast baseline complexity provider | P1 | measurement only |
| Radon | Python CCN/Halstead/maintainability metrics | Python-specific complexity provider | P1 | measurement only |
| Langfuse | traces, datasets, experiments, scores | optional experiment/eval adapter | P1 | observational; no source-of-truth authority |
| Phoenix | open-source tracing, evals, datasets, experiments | optional experiment/eval adapter; Docker lab | P1 | observational; no source-of-truth authority |
| W&B Models | experiment tracking, sweeps, artifacts, model/dataset lineage | canonical EXPERIMENT + artifact-reference adapter | P1 | observational experiment lineage |
| W&B Weave | existing agent traces, evaluations, datasets, OpenTelemetry GenAI/framework instrumentation | compatibility/transition path; dual-ingestion continuity check | P1 | observational; new adapter work deferred pending successor reconciliation |
| CoreWeave Agent Lens | production trace analysis, failure clusters, monitors, custom judges, evaluation-case generation | primary successor candidate over approved OTel/native ingestion | P1 | observational; privacy, deployment and account-entitlement validation required |
| **Glama TDQS** | MCP/connector tool-definition quality | AEF tool-definition evaluation lane | **P1** | observational; no merge-quality authority |
| Codespaces | interactive reproduction | operator/agent reproduction lane | P1 | environment, not evidence source |
| MCP security/provenance | identity, delegation, tool-schema admission | MCP gateway/policy layer | P1 | deny-by-default research/prototype lane |
| MASEval / agent benchmark suites | multi-agent evaluation patterns | future manager tournament cohorts | P2 | research input; adopt only after local schema mapping |
| Langfuse/Phoenix persistence UX | hosted/vendor-specific persistence | adapters over canonical events | P2 | never replace canonical corpus |
| Edge/ARM/Android inference | local inference efficiency | device/runtime benchmark lane | P2 | benchmark/research only until reproducibility is demonstrated |

## TDQS lane

Glama's **Tool Definition Quality Score (TDQS)** is now explicitly represented
as a tool-definition evaluation provider. It measures the quality of what an
agent sees when selecting/invoking a tool, not whether the tool's runtime
behavior is correct.

The six dimensions are:

- Purpose Clarity — 25%
- Usage Guidelines — 20%
- Behavioral Transparency — 20%
- Parameter Semantics — 15%
- Conciseness & Structure — 10%
- Contextual Completeness — 10%

The monorepo implementation is intentionally split:

```text
MCP / connector definition
          │
          ▼
   she/metrics/tdqs.py
   deterministic signals
   hard gates + aggregation
          │
          ▼
  external/evaluator lane
  six LLM rubric dimensions
          │
          ▼
       TDQS evidence
          │
          ▼
    AEF / MoneyBall
```

This prevents TDQS from becoming a hidden model-ranking mechanism. Missing
runtime observations remain missing evidence; TDQS does not become a zero, a
merge gate, or a substitute for task outcome.

Upstream provenance:

- `glama-ai/tool-definition-quality-score`
- `timerloggedout-spec/tool-definition-quality-score_fork`
- `https://glama.ai/blog/2026-04-03-tool-definition-quality-score-tdqs`
- `https://glama.ai/mcp/methodology`

The fork is a reference specification, not a vendored dependency. Its
changelog records the six-dimension rubric, server coherence, and later
shadowing-risk work; the monorepo keeps the deterministic portion locally so
inputs, hashes, and historical evidence remain under the repository's own
contracts.

## Why Temporal + LangSmith Trajectories

**Temporal** (MIT) is the durable execution layer. Self-host first via GHA `.github/workflows/temporal-self-host-smoke.yml` (SUCCESS on master), `mcp-docker/temporal/`, or Codespaces. Cloud Free Tier optional after secrets exist.

**LangSmith Trajectories** project a multi-turn thread into a readable ordered message path. Online evaluators score the path; export to datasets / SFT.

**Bridge:** Temporal Python SDK experimental `LangSmithPlugin` for Worker-boundary continuity.

Ops: [`docs/ops/TEMPORAL-LANGSMITH-ADAPTER.md`](TEMPORAL-LANGSMITH-ADAPTER.md)

## Why Langfuse deserves attention

Langfuse supports datasets, experiments, scores, live traces, and OpenTelemetry-based experiment ingestion. Its experiment model is especially relevant to manager tournaments because the same dataset can be replayed across conditions and evaluated consistently.

Research links: https://langfuse.com/docs/evaluation/overview · https://langfuse.com/docs/evaluation/experiments/experiments-via-opentelemetry · https://langfuse.com/docs/evaluation/experiments/data-model

**Best fit here:** export the sanitized agent execution event stream into an adapter that can associate a cohort/experiment ID with traces and scores. Keep GitHub corpus/receipts authoritative and treat Langfuse as a research surface.

## Why Phoenix deserves a parallel lane

Phoenix is open source, uses OpenTelemetry/OpenInference, and combines tracing, evaluations, datasets, and experiments. Its experiment workflow explicitly compares versions against the same dataset and evaluation criteria; it also supports repetitions and dataset splits, which are useful for variance/consistency analysis in manager tournaments.

Research links: https://arize.com/docs/phoenix · https://arize.com/docs/phoenix/get-started/get-started-datasets-and-experiments · https://arize.com/docs/phoenix/datasets-and-experiments/how-to-experiments

**Best fit here:** a Docker/self-hostable research lane that consumes the same sanitized events and cohort definitions as the Langfuse adapter. Do not choose between Phoenix and Langfuse before a like-for-like comparison exists.

## CoreWeave Forge: Models, Weave, and Agent Lens

Weights & Biases remains a named product within CoreWeave Forge. The current portfolio exposes W&B Models and CoreWeave Agent Lens; W&B Weave remains documented as an existing trace/evaluation surface. Current Weave docs call Agent Lens its successor and state both services receive trace data in parallel, preserving continuity for existing integrations. The Agent Lens page describes the relationship as complementary and advertises zero-incremental-cost use alongside Weave. Record the official relationship as disputed (≟) until the migration/entitlement contract is clear.

- **W&B Models:** experiment tracking, sweeps, artifact/model lineage, and model management. Map run IDs, source SHAs, dataset versions, model versions, and artifact references to canonical EXPERIMENT records.
- **W&B Weave:** existing agent tracing, evaluations, datasets, and framework instrumentation. Preserve session/turn/step identity, spans, tool calls, evaluator versions, and cohort references through the compatibility path; verify dual-ingestion continuity.
- **CoreWeave Agent Lens:** successor candidate for production trace analysis, failure clustering, monitors, custom judges, and evaluation-case generation. Assess its ability to convert recurring failures into regression cases and feed curated evidence into the model/evaluation loop.

**System fit:** use Models for experiment and artifact lineage; preserve Weave as the compatibility/transition path; evaluate Agent Lens as the successor candidate for production failure discovery and regression-case curation. Compare Agent Lens against the native JSONL/OTel baseline, Langfuse, and Phoenix on a separately frozen cohort. Run a dual-ingestion trace-continuity check across Weave and Agent Lens. Keep a combined Weave + Agent Lens treatment outside the design until the official successor-versus-complement relationship is resolved. Preserve the existing four-factor CEEL 2^4 design.

**Privacy and authority:** retain allowlisted metadata, hashes, source SHA, versioned dataset/scorer identity, and outcome references. Keep raw prompts, completions, credentials, private traces, and customer data outside repository artifacts. Canonical JSONL receipts remain the evidence authority; OpenTelemetry remains the interoperability boundary; external scores remain observational.

Research links: https://www.coreweave.com/companies/weights-and-biases · https://www.coreweave.com/products/coreweave-forge · https://docs.coreweave.com/products/wandb/weave · https://coreweave.com/products/coreweave-forge/agent-lens · https://www.coreweave.com/products/coreweave-forge/weights-and-biases-models

## Complexity scoring track

The first implementation should preserve the existing structural fallback:

```text
C_structural = ln(1 + additions + deletions) × sqrt(files_changed)
```

Then add optional providers without changing the base metric contract:

```text
C_explicit       = declared task complexity when available
C_structural     = churn/files fallback
C_ast            = Tree-sitter structural features
C_ccn_multilang  = Lizard CCN/NLOC/token/parameter features
C_python         = Radon CCN/Halstead/maintainability features
```

Lizard provides NLOC, cyclomatic complexity, token count, and parameter count across many languages. Radon provides Python cyclomatic complexity plus raw, Halstead, and maintainability metrics. Tree-sitter provides concrete syntax trees suitable for structural analysis.

Research links: https://github.com/terryyin/lizard · https://radon.readthedocs.io/en/latest/ · https://tree-sitter.github.io/tree-sitter/using-parsers/2-basic-parsing.html

These are **feature providers**, not competing truth sources. The reducer should preserve provider name, version, raw features, derived complexity, and confidence so future formulas can be compared without rewriting history.

## Parallel experiment design

For a bounded comparable task cohort:

```text
                    SAME TASK COHORT
                           │
          ┌────────────────┼───────────────────┐
          ▼                ▼                   ▼
       GitHub JSONL     TDQS evaluator     Langfuse/Phoenix
       canonical        tool-definition    optional adapters
          │                │                   │
          └────────────────┼───────────────────┘
                           ▼
                    SAME EVIDENCE / EVALS
                           │
                           ▼
                    3L0 / Moneyball reducer
```

Compare:

- task completion and final acceptance;
- tool-definition quality and schema clarity;
- time-to-integration;
- feedback cycles;
- useful vs duplicate actions/tokens;
- retries and conflicts;
- human intervention;
- provider/model failures;
- attribution confidence;
- validation/check outcomes;
- realization ratio / Action→Effect follow-through;
- TCV/WTCV/TPV/RPI/action density/parallel yield/ATES;
- complexity-adjusted variants;
- variance across repetitions.

A provider wins an experiment only when it improves **evidence quality or decision quality** at acceptable operational cost. Convenience or dashboard polish is not sufficient.

## Docker + Codespaces

Docker and Codespaces should form the environment-parity track:

1. define the same sanitized event contract;
2. run the same bounded task cohort in reproducible environments;
3. capture identical lifecycle events;
4. compare environment-induced failures separately from model/provider failures;
5. preserve the environment fingerprint with the observation.

Credentials remain external to the image/workspace. Broad PAT/connector scope is not a reason to embed secrets in source, telemetry, or artifacts. The dangerous-operation boundary remains explicit.

## Canonical evidence contract

The repository-owned evidence contract is defined in [`AGENT-EVIDENCE-SUBSTRATE.md`](AGENT-EVIDENCE-SUBSTRATE.md). Provider integrations consume the same cohort/event contract and preserve source SHA, version, raw features, derived values, confidence, and evidence status.

## Current-state rule

Historical PR state must not be presented as current execution state. Re-fetch the live branch/commit before describing a PR, workflow, corpus, or promotion state. Observer/status commits are evidence epochs, not substitutes for the execution artifact they describe.

## Phase gates

### Phase A — contract + reducer **[IMPLEMENTED]**

Canonical JSONL event schema, pure ATES reducer, immutable SHA/run linkage, and
missing-evidence semantics.

### Phase B — runtime evidence **[IMPLEMENTED]**

A read-only GitHub Actions `workflow_run` observer emits sanitized task lifecycle
events and reducer artifacts. It never executes the triggering SHA.

### Phase C — comparable baseline **[IN PROGRESS]**

Declare task-contract and environment fingerprints, measure explicit serial
repetitions, store median task durations, and resolve a sequential baseline only
from exact task fingerprints. Missing or incomparable tasks fail closed.

### Phase D — tool-definition + complexity providers

TDQS deterministic context extraction, then structural/Lizard/Radon/Tree-sitter
providers. Provider observations remain separate from ATES truth.

### Phase E — parallel evaluation

Run equivalent cohorts through GitHub-only, TDQS, Langfuse-adapter, and
Phoenix-adapter paths (optional LangSmith Trajectories adapter), plus the separately preregistered CoreWeave Forge Weave/Agent Lens comparison lane.

### Phase F — environment parity

Docker and Codespaces reproduction lanes; classify environment failures
independently.

### Phase G — manager tournament

Compare orchestration policies, not isolated model leaderboard scores. Retain experiment history, cull weak policies, and preserve useful behaviors.

## Non-goals

- no speed-only merge gate;
- no TDQS-only merge gate;
- no vendor becomes the canonical evidence source;
- no synthetic zeroes for missing complexity/telemetry;
- no causal attribution from trace timing alone;
- no benchmark score treated as universal model quality;
- no secret/PAT material in telemetry or artifacts.

## External evaluation lane registry

Gamut is now treated as **one optional adapter**, not a privileged routing lane. Two distinct current uses of the name require disambiguation: Gamut AI's governance/assurance frameworks (ATF/ACRS/MAESTRO) and the 2026 GAMUT factual-completeness research benchmark. The exact product/framework/benchmark identifier must be recorded before results enter the evidence corpus.

The parallel alternatives are repository-native development evaluation, ATES/WTCV/TCV/TPV/RPI, TDQS, Langfuse, Phoenix, W&B Models, W&B Weave, CoreWeave Agent Lens, SWE-style reference suites, local project cohorts, and complexity providers. Each consumes the same bounded cohort/evidence contract and remains observational unless a separate promotion policy explicitly says otherwise.

See docs/ops/AGENT-EVALUATION-LANE-REGISTRY.md for the admission, provenance, redaction, and comparison contract.

## GitHub App capability boundary

Issue #184 remains the credential SSOT by **name only**. PR #800 exposed a concrete failure mode: ECC Tools could produce analysis evidence but check publication was unavailable because the installed App lacked the required Checks permission. The repository therefore adds a manual, read-only capability probe rather than assuming that an App credential exists or that its installation permissions are current.

The probe uses GitHub's official actions/create-github-app-token action with a repository configuration variable APP_CLIENT_ID and Actions secret APP_PRIVATE_KEY, then inspects the effective installation permissions. It requires Checks: write and never creates a check, comment, branch, commit, or PR. App permission changes still require the App/installation owner to approve them.

## Flywheel Compounding Efficiency adapter

FCE is a repository-native derived metric over the existing canonical JSONL/Action→Effect/ATES evidence spine. It does not introduce a new telemetry vendor. The scorer retains benefit/cost components and provenance; optional adapters (Hex, Phoenix, Langfuse) consume the same observation only after schema/privacy validation. The manager tournament should compare matched FCE distributions beside correctness, integration, attribution, retries, conflicts, and intervention—not rank by FCE alone.
