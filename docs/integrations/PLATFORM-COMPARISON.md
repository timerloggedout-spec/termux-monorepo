# Platform comparison — CEEL evaluators + CoreWeave Forge extension

**Purpose:** fair participant selection for CEEL and the DoE family.  
**Status:** candidate comparison design; external account, deployment, and runtime validation remain pending.

## 1. Candidate matrix

| Candidate | Proposed role | Evidence state | Required verification |
|---|---|---|---|
| Langfuse | Tracing, prompt lifecycle, datasets/experiments and scores | Existing evaluator-lane entry; observational | Exact cloud/self-host version, prompt lineage, trace export, dataset/eval semantics, retention, scopes and cost |
| PromptLayer | Prompt registry/version history, release labels and request analytics | Newly registered; not runtime-verified | Version pinning, commit/export API, prompt-to-request lineage, evaluator support, rollback and pricing |
| PostHog | Product/event analytics and experiment assignment/exposure | Newly registered; not runtime-verified | Assignment/exposure semantics, feature-flag versioning, event export, cohort/SRM support, privacy and pricing |
| Braintrust | Dataset/evaluation/experiment and scoring | Newly registered; not runtime-verified | Dataset/version semantics, scorer reproducibility, experiment lineage, API/export, deployment and pricing |
| Phoenix (Arize) | Existing open/self-hosted tracing/evaluation comparator | Existing evaluator-lane entry; observational | Version, storage/retention, instrumentation compatibility, evaluation reproducibility and operating cost |
| Opik | Full Apache-2.0 LLM/agent observability and evaluation platform: traces, datasets, experiments, judge metrics, PyTest, prompt/agent optimization, OpenTelemetry | Newly registered FOSS candidate; runtime-unverified | Exact fork pin, auth boundary, trace/span export, dataset/evaluator lineage, PyTest/OTel behavior, redaction, retention, resource profile and maintenance cost |
| W&B Models | Experiment tracking, sweeps, artifact/model lineage and model management | Discovered P1 companion; runtime-unverified | Run/project/artifact identity, dataset/model lineage, export, scopes, retention and cost |
| W&B Weave | Existing agent traces, evaluations, datasets and framework instrumentation | P1 compatibility/transition surface; Weave docs call Agent Lens successor (≟) | Dual-ingestion continuity, session/turn/step mapping, OpenTelemetry, dataset/scorer lineage, redaction, export and cost |
| CoreWeave Agent Lens | Production trace analysis, failure clustering, monitors, custom judges and evaluation-case generation | Discovered P1 candidate; complementary to Weave | OpenTelemetry/native ingestion, deployment, PII redaction, residency, export, retention and cost |
| Repository-native baseline | Git-pinned prompts/config, redacted JSONL receipts, local cohorts, ATES/DoE | Canonical evidence authority | Confirm native capability and fixture coverage |

Descriptions are comparison hypotheses, not verified current feature inventories. Product claims must be checked against official docs for a pinned product version/date and exercised with bounded tests.

## 1.1 CoreWeave Forge extension lane

Weights & Biases remains a named product within CoreWeave Forge. The relevant surfaces have separate roles: W&B Models supplies experiment/artifact lineage; W&B Weave supplies agent tracing and evaluation; CoreWeave Agent Lens supplies production trace analysis and failure-to-evaluation curation. Agent Lens explicitly complements W&B Weave.

Use a separate, preregistered multi-arm cohort alongside the existing four-factor CEEL design:

| Arm | Treatment | Purpose |
|---|---|---|
| F0 | Repository-native JSONL + OpenTelemetry | Canonical baseline |
| F1 | CoreWeave Agent Lens | Primary successor candidate for production failure analysis and evaluation-case curation |
| F2 | W&B Weave compatibility path | Existing trace/evaluation continuity baseline |
| F3 | Langfuse | Existing tracing/evaluation comparator |
| F4 | Phoenix | Existing open/self-hosted tracing/evaluation comparator |

W&B Models is a supporting lineage factor for run, model, dataset, and artifact identity; it remains separately measured from the agent-observability arms. Current W&B Weave docs call Agent Lens its successor and state both services receive trace data in parallel, preserving continuity for existing integrations. The Agent Lens page calls the relationship complementary and advertises zero-incremental-cost use alongside Weave (≟). Run a dual-ingestion continuity check across both services, but keep a combined Weave + Agent Lens treatment outside the experiment until the relationship is resolved. Confirm account-specific entitlements before budget decisions. Freeze the task cohort, runtime, toolset, evaluator rubric, version identities, and cost ceiling before execution. Use sanitized synthetic fixtures for adapter feasibility and privacy tests before any account connection or customer-data path.

The original Langfuse/PromptLayer/PostHog/Braintrust 2^4 design remains unchanged. The Forge extension receives its own assignment, receipts, analysis, and held-out confirmation under the existing DoE/ATES contracts.

## 1.2 Opik FOSS extension lane

Opik is a full self-hostable platform, including its backend and web application, rather than an SDK-only reference. The reviewed upstream source is `comet-ml/opik@316de6f5b3a04e883048a944ba6e1d31b1401e50` (v2.4.8, Apache-2.0). The separate cohort compares repository-native evidence with Opik, Phoenix, and Langfuse:

| Arm | Treatment | Purpose |
|---|---|---|
| O0 | Repository-native JSONL receipts + OpenTelemetry | Canonical baseline |
| O1 | Opik OSS self-hosted | FOSS tracing, datasets, experiments, judge metrics and PyTest evaluation |
| O2 | Phoenix | Open/self-hosted tracing and evaluation comparator |
| O3 | Langfuse | Existing tracing/evaluation comparator |

Freeze task cohort, runtime, model@version, prompts, tools, dataset, evaluator rubric, and cost ceiling before execution. Use synthetic/redacted fixtures first. Validate trace/span correlation, export, dataset/evaluator lineage, redaction, retention, rate limits, retries, resource footprint, and operational burden. Keep this cohort separate from the original Langfuse/PromptLayer/PostHog/Braintrust 2^4 design and the CoreWeave Forge extension cohort.

**Security gate:** upstream open-source self-hosted Opik defaults to `AUTH_ENABLED=false`; SAML/OIDC/JWT are Enterprise features. Require an independently authenticated reverse proxy, VPN, or trusted network boundary. Android/Termux compatibility requires a separate validation pass; run the full stack on a supported host/container.

Source evidence: [Opik README at reviewed commit](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/README.md), [LICENSE](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/LICENSE), [SECURITY.md](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/SECURITY.md).

## 2. Evaluation dimensions

| Dimension | Measurement | Why |
|---|---|---|
| Prompt lifecycle | immutable version ID, source revision, approval/release state, rollback fidelity | Prevent hidden prompt drift |
| Invocation lineage | run → prompt → model@version → role → tools → dataset/evaluator | Causal attribution |
| Trace quality | span completeness, correlation IDs, missingness, redaction fidelity | Evidence trust |
| Experiment integrity | assignment, exposure, sample ratio, contamination, holdout | Prevent false uplift |
| Evaluation quality | dataset pinning, scorer version, inter-rater agreement, reproducibility | Prevent score gaming |
| Outcome validity | task success, correctness, integration and regression | Correctness outranks activity |
| Economics | tokens, requests, credits, storage, egress, seats, operations | Total cost |
| Portability | export format, API, schema stability, lock-in, self-hosting | Durable evidence |
| Governance | scopes, RBAC, retention, deletion, residency, privacy, auditability | Safe data movement |
| Reliability | rate limits, outage behavior, retry semantics, data loss/recovery | Failure isolation |
| Maintenance | setup/upgrade effort, dependencies, operational ownership | Long-run burden |

## 3. Four-factor complete factorial

Factors: L = Langfuse adapter; P = PromptLayer adapter; H = PostHog adapter; B = Braintrust adapter. Each is off/on. A complete 2^4 factorial has 16 combinations:

| Arm | L | P | H | B | Interpretation |
|---|---:|---:|---:|---:|---|
| A00 | 0 | 0 | 0 | 0 | Native Git/JSONL baseline |
| A01 | 1 | 0 | 0 | 0 | Langfuse only |
| A02 | 0 | 1 | 0 | 0 | PromptLayer only |
| A03 | 0 | 0 | 1 | 0 | PostHog only |
| A04 | 0 | 0 | 0 | 1 | Braintrust only |
| A05 | 1 | 1 | 0 | 0 | Langfuse + PromptLayer |
| A06 | 1 | 0 | 1 | 0 | Langfuse + PostHog |
| A07 | 1 | 0 | 0 | 1 | Langfuse + Braintrust |
| A08 | 0 | 1 | 1 | 0 | PromptLayer + PostHog |
| A09 | 0 | 1 | 0 | 1 | PromptLayer + Braintrust |
| A10 | 0 | 0 | 1 | 1 | PostHog + Braintrust |
| A11 | 1 | 1 | 1 | 0 | Langfuse + PromptLayer + PostHog |
| A12 | 1 | 1 | 0 | 1 | Langfuse + PromptLayer + Braintrust |
| A13 | 1 | 0 | 1 | 1 | Langfuse + PostHog + Braintrust |
| A14 | 0 | 1 | 1 | 1 | PromptLayer + PostHog + Braintrust |
| A15 | 1 | 1 | 1 | 1 | All four adapters |

This estimates all main effects and interactions, subject to replication and valid assignment. An arm is executable only when every enabled adapter passes admission, cost, privacy and read-only runtime proof. If a platform is unavailable, mark the arm blocked/not executable; never silently substitute. A smaller screening design must declare aliasing and cannot claim all interactions are identified.

## 4. Cohorts and blocks

Use two task families with separate outcomes:
1. Prompt lifecycle: prompt change → review → release → invocation → rollback/reproduction.
2. Agent evaluation: fixed task/dataset → invocation → trace/evaluation → outcome and regression verification.

Block by task family, model@version, configured-instance identity, runtime and time window. Match task instances across treatments and randomize treatment order. Keep inputs, prompt bytes, model settings, tools and evaluator versions identical except declared factors.

One dispatched/executed run is one observation and one canonical experiment record. Repeated runs on the same task are not independent task replications.

## 5. Outcomes and analysis

Primary: proportion of tasks meeting frozen correctness + integration acceptance contract.

Secondary: trace completeness, prompt lineage, assignment integrity, evaluation reproducibility, regression detection, missingness, latency, tokens/credits, human intervention, retries, export portability, security findings and operator effort.

Set practical improvement and non-inferiority margins, sample-size/power approach, missing-data handling, stopping rule and confirmation cohort before execution. Report uncertainty. No significance claim from an unpowered screening sample.

Estimate main effects and interactions; check sample-ratio mismatch before analysis; report per-cohort outcomes and missingness; compare correctness first, then reliability, privacy/security, cost, latency and maintenance. Produce a Pareto frontier rather than an opaque weighted score. Confirm finalists on held-out tasks. Retain combinations only when marginal benefit exceeds integration/maintenance cost. Retain distinct evidence providers when they add decision value.

## 6. Required evidence and disposition

For each candidate retain official documentation URL/retrieval date, exact product/deployment/version, API and least-privilege scopes, redacted fixtures, prompt/model/run lineage, cost/latency/retention/export observations, failure/rate-limit/retry behavior, privacy/security review, canonical experiment refs, limitations and unknowns.

The original four CEEL candidates and the three CoreWeave Forge surfaces remain discovered candidates. This documentation change records product evidence and adapter hypotheses; account connection, API-key provisioning, billable calls, dataset uploads, and adapter deployment remain separately authorized steps. Native baseline, Phoenix, DSPy, SWE, and local cohort lanes remain participants.
