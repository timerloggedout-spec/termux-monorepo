# Agent Evaluation Lane Registry

**Status:** active design contract; adapters are observational and do not become merge authority.

## Purpose
The repository has several evaluation surfaces with different scopes. The control-plane mistake to avoid is treating a single vendor, benchmark, or dashboard as the canonical measure of agent quality.

The canonical evidence boundary remains the repository's redacted JSON/JSONL receipts, SHA/run linkage, task cohort, validation results, attribution confidence, and Action→Effect records.

External evaluators consume that evidence through bounded adapters.

## Lane taxonomy

| Lane | Measures | Use here | Authority |
|---|---|---|---|
| Repository-native development evaluation | lifecycle, review, checks, task outcome, integration evidence | promotion evidence and longitudinal corpus | canonical repository evidence |
| ATES / WTCV / TCV / TPV / RPI | execution and throughput behavior | action/effect and efficiency analysis | canonical derived metrics |
| TDQS / Glama | MCP/tool-definition quality | tool-selection and schema-quality evidence | observational |
| Gamut AI / ATF / ACRS / MAESTRO | agent governance, capability exposure, assurance and threat-model evidence | governance/assurance adapter when scope is appropriate | observational; framework-scoped |
| **GAMUT benchmark** | factual completeness of open-ended generation | research benchmark for completeness/factuality cohorts | observational; benchmark-scoped |
| Langfuse | traces, datasets, experiments, scores | hosted experiment/evaluation adapter; CEEL candidate | observational |
| Phoenix | traces, evaluations, datasets, experiments | open/self-hosted experiment/evaluation adapter | observational |
| Opik | open-source agent/LLM trace trees, datasets, experiments, LLM-as-a-judge, PyTest evaluation, prompt/agent optimization, and OpenTelemetry | separate FOSS observability/evaluation lane; compare on a frozen cohort | observational; auth boundary and runtime validation required |
| Weights & Biases Models | experiment tracking, sweeps, artifacts, model/dataset lineage | supporting experiment metadata and model-version lineage | observational |
| Weights & Biases Weave | existing agent traces, evaluations, datasets, OpenTelemetry/framework instrumentation | compatibility/transition surface; dual-ingestion continuity check | observational; new adapter work deferred |
| CoreWeave Agent Lens | production trace analysis, failure clustering, monitors, custom judges, evaluation-case generation | primary successor candidate for production agent observability | observational; account entitlement pending |
| PromptLayer | prompt registry/version lineage and request analytics (candidate hypotheses; verify by version) | prompt lifecycle comparison participant | observational; not runtime-verified |
| PostHog | event analytics, experiment assignment/exposure and cohorts (candidate hypotheses; verify by version) | product/experiment measurement participant | observational; not runtime-verified |
| Braintrust | evaluation datasets, scorers and experiment lineage (candidate hypotheses; verify by version) | evaluation comparison participant | observational; not runtime-verified |
| SWE-style reference suites | issue-to-patch/software-engineering task outcomes | bounded external reference comparison | observational |
| Local cohort harnesses | project-specific task success, cost, latency, regressions | highest-fidelity manager experiments | evidence source owned by this repository |

### Gamut is not one thing

Two current uses of the name must not be silently conflated:

1. **Gamut AI** documents a governance/assurance platform with ATF, ACRS, MAESTRO and runtime enforcement surfaces. Its documentation describes Gamut as a governance and evidence system rather than merely an agent orchestrator.
2. **GAMUT** is also the name used by a 2026 research benchmark for factual completeness in open-ended generation.

If a future lane selects either one, the adapter must record the exact product/framework/benchmark identifier and version/date. A name-only gamut label is insufficient provenance.


CoreWeave Forge groups these product surfaces while preserving their distinct identities: W&B Models, W&B Weave, and CoreWeave Agent Lens. Current Weave documentation calls Agent Lens its successor and states both services receive trace data in parallel, preserving continuity for existing integrations; the Agent Lens page describes the relationship as complementary and advertises zero-incremental-cost use alongside Weave. Record the relationship as disputed (≟); preserve Weave compatibility and evaluate Agent Lens as the successor candidate. Account-specific entitlement, deployment, export, retention, and runtime validation remain separate evidence requirements.

## Admission contract

An external lane is eligible only when:
1. its scope matches the question being evaluated;
2. the task cohort and evidence schema are frozen;
3. the external adapter is version-pinned or otherwise reproducibly identified;
4. credentials, if any, are runtime-injected and absent from artifacts;
5. raw provider output is redacted before retention;
6. the result can be linked to the same cohort, repository SHA, runtime fingerprint and evaluator version;
7. missing or unsupported measurements remain null/missing rather than synthetic zeroes.

## Comparison design

```text
                         SAME COHORT
                              |
          +-------------------+-------------------+
          |                   |                   |
          v                   v                   v
     Repository          Gamut adapter       Other adapter
     canonical           (optional)        Langfuse/Phoenix/
     evidence                               SWE/local/etc.
          |                   |                   |
          +-------------------+-------------------+
                              |
                              v
                    Evidence normalization
                              |
                              v
                    3L0 / MoneyBall analysis
```

Compare task outcome, integration quality, time, useful/duplicate actions, retries, conflicts, human intervention, provider failures, attribution confidence, validation results and cost. Do not collapse unlike scopes into one leaderboard number.

## Selection rule

Use **parallel adapters before replacement**. A lane is retained when it adds decision-relevant evidence at acceptable operational cost. A lane is retired when it duplicates existing evidence without improving coverage, reproducibility, or decision quality.

No external score is a universal model-quality score and no external dashboard is a merge gate by itself.

## Current alternatives

The current research set contains Langfuse, Phoenix, W&B Models, W&B Weave, CoreWeave Agent Lens, TDQS, Tree-sitter/Lizard/Radon complexity providers, SWE-style reference evaluation, Docker/Codespaces parity, and repository-local cohorts. Gamut therefore belongs in the same adapter registry rather than receiving a privileged routing branch.

## Sources

- Gamut AI framework overview: https://docs.gamutassure.com/frameworks/overview/
- Gamut AI agentic stack: https://docs.gamutassure.com/agentic/overview/
- Gamut AI ATF: https://docs.gamutassure.com/frameworks/atf/
- Gamut AI ACRS: https://docs.gamutassure.com/frameworks/acrs/
- Gamut AI MAESTRO: https://docs.gamutassure.com/frameworks/maestro/
- GAMUT factual-completeness benchmark: https://arxiv.org/abs/2607.19322

## CEEL multi-platform comparison

Langfuse, PromptLayer, PostHog and Braintrust remain the four original observational candidate factors in the frozen 2^4 CEEL design. CoreWeave Agent Lens enters as the successor candidate; W&B Weave remains the compatibility baseline for trace continuity. Compare Agent Lens with the native baseline, Langfuse, and Phoenix in a separate preregistered lane. W&B Models supplies experiment and artifact lineage. The combined Weave + Agent Lens treatment remains outside the design until the official relationship is resolved. Each adapter satisfies the admission contract; missing data stays unknown and vendor scores remain observational.

The native repository evidence path remains canonical. Phoenix, DSPy, SWE-style cohorts and local harnesses remain existing participants; CEEL adds comparison links rather than duplicating their machinery.
