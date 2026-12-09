# KrakenD FOSS Benefits Assessment and Adoption Recommendation

**Status:** Research consolidated · conditional CE adoption recommended · production adoption gated  
**Assessment date:** 2026-12-08  
**Target:** KrakenD Community Edition (CE), Apache License 2.0  
**Pinned POC:** KrakenD CE 3.0.6 · config version 4  
**Related implementation:** [PR #6022](https://github.com/timerloggedout-spec/termux-monorepo/pull/6022), branch `chatgpt/krakend-ce-poc`, head `90614936b90abf8db91fe45d0cfe90166a1fe740`  
**Related validation packet:** [PR #6068](https://github.com/timerloggedout-spec/termux-monorepo/pull/6068), branch `chatgpt/krakend-runtime-validation`, head `16c5c3cd8e496329c59555d24231d04f0a4ab547`

---

## Thinking — auditable decision trace

This section records the evidence-to-decision path, alternatives, and points of convergence/divergence. It is an inspectable rationale summary, not private internal deliberation.

### 1. Frame the decision

`⌖scope`: decide whether KrakenD FOSS adds material value as an API edge in `timerloggedout-spec/termux-monorepo`.

`▶action`: assess CE capabilities, licensing, operating model, architecture fit, alternatives, security boundaries, and the already-built POC.

`⊗constraints`:
- `model-router` remains authoritative for provider/model selection, fallback, policy, and inference routing.
- Bifrost remains a separate AI-inference-gateway evaluation.
- Existing review/ops, chat, and MCP planes remain distinct.
- Evidence quality outranks throughput; missing proof remains pending.
- The decision must preserve the existing secret-separation and metadata-first SHE evidence contracts.

`⤵output`: recommend KrakenD CE only as an optional API-edge layer, conditional on POC and live-contract gates.

### 2. Evidence → inference

| Evidence | What it establishes | Decision consequence |
|---|---|---|
| KrakenD CE is Apache 2.0, self-hosted, stateless, and has no per-request license fee | A FOSS deployment path exists with infrastructure and operations as the main cost centers | CE merits a bounded evaluation |
| CE includes routing, aggregation, transformation, rate limiting, JWT validation, circuit breaking, and OpenTelemetry | It covers general API-edge concerns without requiring a model-routing role | Fit is strongest in front of existing services |
| CE can proxy existing MCP servers through MCP Gateway | Existing MCP endpoints can receive gateway controls at the edge | Evaluate MCP proxying; keep MCP server ownership where it is |
| CE 3.x removes custom Go plugins; Lua remains | Extension choices and migration compatibility are narrower than older CE versions | Keep the POC on native CE components; assess Lua only for a concrete gap |
| KrakenD AI Router, prompt guard, semantic cache, token budgets, token monitoring, and MCP Server are Enterprise AI Gateway capabilities | The strongest AI-specific differentiators are license-gated | Exclude them from the FOSS benefit case |
| Repository routing SSOT assigns model/provider selection to `model-router` and preserves three planes | A second model-selection authority would duplicate control and increase operational ambiguity | Keep KrakenD out of inference decisions |
| Existing POC passes config/runtime startup but has a deterministic mocker body-hash mismatch | The gateway can start and route fixtures; end-to-end fidelity is still failing | Conditional adoption only; resolve the fidelity defect first |

### 3. Alternatives considered

| Alternative | Benefits | Trade-offs | Disposition |
|---|---|---|---|
| Keep direct service access; add no gateway | Zero new runtime, configuration, or operational surface | Repeated edge policy, rate limiting, aggregation, and telemetry integration remain distributed across clients/services | Valid baseline and control cohort |
| KrakenD CE as API edge | Apache 2.0; stateless; declarative; no per-request fee; broad API gateway features; existing-MCP proxying | Adds another service/configuration; CE lacks Enterprise AI Gateway capabilities and custom Go plugins | Preferred bounded adoption candidate |
| KrakenD Enterprise AI Gateway | Integrated AI provider inventory/router, prompt guard, token budgets, semantic cache, token-level monitoring, and API-to-MCP server | Licensed features; overlaps with current model-router and Bifrost evaluation; changes authority boundaries | Defer; outside the FOSS recommendation |
| Bifrost | AI-focused provider gateway, OpenAI-compatible surface, MCP capabilities, benchmark tooling | Its role is inference/provider gateway, not a replacement for a general API edge; already an evaluation candidate | Keep as a separate comparison, not a competing model router inside KrakenD |
| Move orchestration into one gateway/host | Centralized deployment surface | Concentrates secrets and policy; collapses current planes; increases blast radius and migration scope | Reject for this architecture |

### 4. Convergence and divergence

**Convergence — adoptable overlap**
- KrakenD CE and the repository architecture agree on a separable HTTP/API edge.
- Both support declarative routing and explicit operational boundaries.
- Existing service APIs and MCP endpoints can be proxied without changing model-selection ownership.
- OpenTelemetry can feed existing observability pipelines, subject to exporter and field validation.

**Divergence — preserve explicit boundaries**
- KrakenD Enterprise AI Router selects LLM providers; repository `model-router` already owns this decision. Keep the latter authoritative.
- KrakenD Enterprise MCP Server exposes APIs as MCP tools; CE MCP Gateway proxies existing MCP servers. Treat these as different capabilities.
- General OpenTelemetry traces/metrics are not equivalent to provider/model token accounting or the repository's SHE evidence reducer.
- A successful CE container/config check is not evidence of production latency, live authentication parity, streaming MCP compatibility, or production admission.

### 5. Decision rule

`⊢` CE is a credible FOSS API-edge candidate.  
`⊢` Its strongest repository fit is routing/aggregation/security/traffic controls around existing services.  
`≟` Production benefit, performance overhead, live MCP compatibility, and telemetry completeness remain unproven.  
`⇒` Adopt CE as an optional edge only after all mandatory validation gates pass; retain direct paths as the baseline and rollback route.  
`∎` This is a conditional adoption recommendation, not a production rollout authorization.

---

## Executive recommendation

**Recommend KrakenD CE as an optional, self-hosted API gateway in front of selected existing HTTP services and MCP endpoints.** Use it for API-edge routing, aggregation, request/response transformation, rate limiting, JWT validation where deliberately assigned, circuit breaking, and OpenTelemetry instrumentation.

Keep the existing model-router authoritative for provider/model selection, policy, fallback, and routing. Keep Bifrost as a separate inference-gateway evaluation. Do not purchase or adopt KrakenD Enterprise as part of this FOSS decision.

The repository already has a pinned CE 3.0.6 POC and a runtime-validation execution packet. The POC's latest recorded run passed schema/config validation and gateway startup, but failed deterministic mocker response-body parity. Resolve that defect and complete the live-contract gates before production use.

## KrakenD CE: FOSS benefits

### License and cost model

- Community Edition is published under Apache License 2.0.
- It is free to download, self-host, and modify under the license terms.
- The CE product is described as having no per-request fees.
- Deployment costs remain: compute, network, storage/log retention, operations, upgrades, monitoring, and any supporting infrastructure.
- Stateless operation and the absence of a required gateway database reduce shared-state and coordination requirements; they do not eliminate operational ownership.

### Architecture and runtime

- Declarative configuration supports GitOps-style review, versioning, and promotion.
- Stateless gateway instances can be replicated behind existing load-balancing infrastructure.
- API composition can aggregate multiple backend services behind a client-facing endpoint.
- Request/response manipulation and encoding controls can reduce client coupling to backend formats.
- Native traffic-management and resilience components cover rate limiting and circuit breaking.
- CE supports JWT validation and OpenTelemetry metrics/traces.
- CE MCP Gateway can place existing MCP servers behind an API edge for authorization, throttling, and observability controls supported by the selected configuration.

### Fit for a multi-plane repository

KrakenD can provide a narrow, replaceable HTTP edge while the existing components retain their responsibilities:
- Review/ops plane: ephemeral workflows and model-router dispatch.
- Chat plane: `llm_api_hub` and existing model/provider adapters.
- MCP plane: `mcp-hub` and its existing MCP hosts.
- API edge: optional KrakenD CE instance, with upstream ownership unchanged.

This placement adds a shared edge policy surface without consolidating orchestration, credentials, or inference decisions into one host.

## CE versus Enterprise: capability boundary

| Capability | Community Edition | Enterprise / AI Gateway | Assessment |
|---|---|---|---|
| API routing, aggregation, transformation | Included | Included | Core FOSS value |
| Rate limiting and circuit breaking | Included | Included, with additional options | Validate configured semantics |
| JWT validation | Included | Included, with advanced security options | Assign one clear auth authority |
| OpenTelemetry metrics/traces | Included | Included, with additional enterprise options | Export completeness must be measured |
| MCP Gateway for existing MCP servers | Included | Included | CE use case for this repository |
| Custom Lua extension | Included | Included | Use only for a demonstrated gap |
| Custom Go plugins | Excluded from CE 3.x | Enterprise | Avoid Go-plugin dependency in CE |
| AI Router and LLM provider inventory | Enterprise AI Gateway | Included | Keep model-router authoritative |
| Prompt Guard / AI data masking | Enterprise AI Gateway | Included | Outside FOSS feature scope |
| Token budgets and per-provider/model token accounting | Enterprise AI Gateway | Included | SHE/ATES evidence remains separate |
| Semantic cache | Enterprise AI Gateway | Included | Do not count as CE benefit |
| MCP Server exposing arbitrary APIs as MCP tools | Enterprise AI Gateway | Included | Distinct from CE MCP Gateway |

**Edition conclusion:** KrakenD CE is an API gateway, not a free version of the Enterprise AI Gateway. The FOSS case rests on general API-edge capabilities and MCP proxying. The AI-specific governance feature set is outside this recommendation.

## Repository fit and authority boundaries

### Existing routing authority

`docs/ops/ROUTING-ORCHESTRATION-MAP.md` establishes three separate planes and assigns triage/review/invoke model choice to `.github/actions/model-router` and `scripts/model_router.py`. The chat plane exposes `llm_api_hub` as an OpenAI-compatible service; the MCP plane remains in `mcp-hub` and its existing hosts.

KrakenD CE should:
1. accept client-facing API requests;
2. apply explicitly configured edge controls;
3. forward to the existing service endpoint;
4. preserve request identity/correlation metadata;
5. emit sanitized telemetry.

KrakenD CE should not:
- select or substitute an LLM provider/model;
- implement a second provider failover tree;
- override model-router policy or quota decisions;
- absorb provider credentials that currently belong to the provider dispatch plane;
- become the authoritative MCP catalog or replace MCP server ownership.

### Bifrost relationship

The existing Bifrost RECON positions Bifrost as an AI inference gateway and MCP-capable candidate. Its integration contract remains evaluation: use the mocker and benchmark tooling, compare against `llm_api_hub` and existing provider paths, and require dual-gate plus recorded `results.json` before promotion.

The tools occupy different primary roles:
- KrakenD CE: general API gateway / edge.
- Bifrost: AI inference/provider gateway.
- model-router: repository-owned model/provider selection authority.
- SHE: evidence reducer and quality/telemetry contract.

A future comparison may test direct → KrakenD → Bifrost → provider, but each layer must have a separately justified responsibility and measured overhead.

## Existing POC and observed evidence

### POC implementation

PR [#6022](https://github.com/timerloggedout-spec/termux-monorepo/pull/6022) adds `experiments/krakend-ce-poc/` and `.github/workflows/krakend-ce-poc.yml`. It pins `krakend:3.0.6`, uses config version 4, and compares direct and proxied requests for:
- deterministic local mocker;
- `llm_api_hub` chat completions;
- an existing MCP endpoint.

The package includes a configuration, Python harness, measurement schema, mock upstream fixtures, result verifier, runtime runbook, benchmark plan, and CI workflow. The harness records request metadata and hashes rather than bearer-token values or response bodies.

### Latest recorded POC evidence

The runtime-validation packet in PR [#6068](https://github.com/timerloggedout-spec/termux-monorepo/pull/6068) records workflow run [47507567421](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47507567421) for POC head `90614936b90abf8db91fe45d0cfe90166a1fe740`.

| Check | Recorded result |
|---|---|
| Python compile and JSON parse | PASS |
| Pull pinned CE 3.0.6 image | PASS |
| `krakend check --lint -t -d` | PASS — `Syntax OK!` |
| Deterministic upstream fixtures | PASS |
| Gateway container startup / health | PASS |
| Five alternating smoke blocks | Executed |
| Direct/proxy response verifier | FAIL — mocker body-hash mismatch |
| Artifact upload | PASS |

The first mocker response had direct SHA-256 `e9f3c20456327ccbf8c8905f7e5f6e07bddce967631d43b993c0aeff88061328` and proxied SHA-256 `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a` (the hash of an empty JSON object). The recorded evidence establishes a fidelity mismatch; it does not establish the root cause.

**Current POC verdict:** schema/config/runtime/startup PASS; deterministic response fidelity FAIL; live upstream validation PENDING. Overall POC status remains incomplete.

## Security, identity, and protocol considerations

1. **Authentication authority:** the current POC forwards `Authorization` to upstream services and does not validate JWTs at KrakenD. The upstream remains the authentication authority. A production design must explicitly choose whether JWT validation occurs at the edge or upstream, then test equivalent allow/deny outcomes.
2. **Client identity:** the POC limiter uses caller-supplied `X-Client-ID`. This is a lab convenience. Production client buckets require a trusted identity injected after authentication or a gateway-validated key; client-controlled identity is spoofable.
3. **Secrets:** keep provider credentials in their current provider dispatch/secret plane. KrakenD should receive only the credentials required for its assigned upstream authentication function. Use environment/secret-manager injection and short-lived least-privilege credentials.
4. **MCP transport:** the POC assumes JSON-RPC POST at `/mcp`. Confirm the deployed endpoint path, method, headers, and transport. SSE or Streamable HTTP requires a separate compatibility campaign for streaming headers, framing, lifetime, cancellation, and reconnect behavior.
5. **Circuit breaker semantics:** the POC uses `no-op` encoding. The standard CE breaker detects connectivity/network, timeout, security, and component failures; ordinary HTTP 500 pass-through is not counted as a breaker error in this configuration. Test HTTP 500 separately.
6. **Rate-limit scope:** the sample client limiter is per client and endpoint. Each backend proxy limiter is scoped to its backend entry; three backend entries do not share one global 100 RPS bucket.
7. **Telemetry:** CE OpenTelemetry metrics/traces are general gateway observability, not token-level AI accounting. Validate actual exported spans/metrics and correlation IDs. A response header alone does not prove exporter completeness.
8. **Privacy:** retain metadata-first evidence. Keep prompts, completions, credentials, bearer values, cookies, tool payloads, and arbitrary message bodies out of logs and artifacts. Use hashes and sanitized metadata.
9. **Availability and failure isolation:** define timeouts, retries, circuit-breaker behavior, health checks, and rollback before routing production traffic through the gateway.
10. **Upgrade discipline:** pin image digest as well as tag in production, track CE changelog/security updates, and rerun config/runtime checks on every version change.

## DoE / MVT validation plan

The existing POC benchmark plan and runtime-validation packet provide the starting protocol. Treat all thresholds below as proposed acceptance criteria, not measured outcomes.

### Experiment design

| Arm | Path | Purpose |
|---|---|---|
| A | Client → upstream direct | Baseline |
| B | Client → KrakenD CE → same upstream | Isolate CE edge overhead |
| C | Client → existing model-router → upstream | Preserve and measure current decision authority |
| D | Client → KrakenD CE → model-router → upstream | Measure combined edge + router path |
| E | Client → Bifrost → selected provider path | Separate AI gateway comparison; run only under its own evaluation contract |

For each arm, keep upstream build/data, request payload, auth state, network placement, client identity, and concurrency matched. Alternate execution order across blocks. Record image digest, config SHA-256, code SHA, environment, request IDs, raw JSONL, aggregate CSV, and sanitized logs.

### Required validation gates

| Dimension | Proposed gate |
|---|---|
| Deterministic response fidelity | 100% exact status, Content-Type, and body-hash parity |
| LLM response correctness | 100% schema validity; 100% selected model/provider identity parity; ≥98% agreed semantic-rubric pass |
| p50 overhead | Proxy delta ≤ max(5 ms, 5% of direct p50) |
| p95 overhead | Proxy delta ≤ max(10 ms, 10% of direct p95), with block-aware 95% CI within budget |
| p99 overhead | Mocker/MCP only with ≥5,000 requests per path/cell; delta ≤ max(25 ms, 15% of direct p99) |
| Healthy-run proxy error rate | ≤0.5% absolute |
| Error-rate delta | ≤+0.2 percentage points versus direct |
| Authentication | 100% equivalent valid/invalid/missing-token outcomes |
| Rate limiting | Correct per-client and per-backend scope; independent clients/backends remain isolated |
| Resilience | Zero gateway restarts/panics; recovery within 2 minutes after fault removal |
| MCP | 100% JSON-RPC envelope/ID validity; separate stream transport test when applicable |
| Telemetry | 100% request correlation in the tested cohort; required spans/metrics visible at the configured collector |
| Resource cost | Gateway and upstream CPU/memory sampled over time; compare incremental cost at equal throughput |
| Security/privacy | No credential/body leakage in artifacts; trusted identity drives production limits |

Use at least five measured blocks and alternate direct-first/proxy-first order. Apply block-aware confidence intervals; treat requests within a block as correlated. The CI smoke test is a wiring/fidelity gate, not a production performance benchmark.

### MVT success condition

The minimum viable test succeeds when:
- the existing deterministic body-fidelity defect is diagnosed and fixed;
- the pinned CE runtime/config check passes;
- all three upstream route contracts pass;
- auth and rate-limit behavior match the declared policy;
- model/provider identity remains unchanged through the model-router;
- MCP transport compatibility is established for the actual service;
- telemetry is exported and correlated;
- the mandatory latency/error/resource gates pass on the target deployment class;
- a complete evidence manifest is retained and independently reviewed.

## Adoption sequence and kill criteria

### Phase 0 — close current POC defects

- Diagnose the empty-object proxied mocker response.
- Add a regression test that fails on request-body loss or response-body mutation.
- Rerun the pinned CE runtime and deterministic verifier.
- Preserve the failed artifact and link the passing rerun; do not overwrite evidence.

### Phase 1 — live contract validation

- Obtain upstream owner confirmation for `llm_api_hub` and MCP path/method/transport.
- Validate authentication parity with short-lived test credentials.
- Replace caller-supplied client identity with trusted identity for production-like tests.
- Verify rate-limit scope and HTTP 500/circuit-breaker semantics.

### Phase 2 — performance and operations MVT

- Run direct/proxy paired cohorts at controlled concurrency.
- Capture time-series gateway/upstream resources and OpenTelemetry exports.
- Evaluate rollback, config promotion, image pinning, and upgrade workflow.
- Compare against the no-gateway baseline and the separate Bifrost evaluation.

### Phase 3 — limited adoption

- Add KrakenD only to a named service boundary with a documented benefit and owner.
- Keep direct upstream access available as rollback.
- Route a bounded, observable cohort first; expand only after the evidence gate passes.
- Reassess quarterly or after material CE/runtime changes.

### Kill / pause criteria

Pause or reject adoption for the target service when:
- deterministic request/response fidelity remains unexplained;
- model/provider identity or router policy changes across the gateway;
- production authentication or trusted client identity cannot be established;
- the actual MCP transport is incompatible;
- telemetry omits required correlation or leaks sensitive payloads;
- latency/error/resource costs exceed the accepted budgets;
- gateway operational burden exceeds the measured benefit;
- the required capability depends on Enterprise-only functionality or custom Go plugins.

## Decision and ownership

**Decision:** conditional adopt KrakenD CE as an optional API-edge gateway; maintain the direct path as baseline and fallback. No production traffic migration is authorized by this assessment.

**Architecture owner:** existing model-router and service owners retain routing and upstream authority.  
**POC owner:** operator assigned to PR #6022.  
**Evidence owner:** POC operator publishes run/artifact/config hashes; SHE consumes sanitized metadata only.  
**Promotion gate:** repo dual gates, POC validation gates, independent review, and explicit operator approval.

## Source register

### Repository sources

- [Routing & Orchestration Map](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/ROUTING-ORCHESTRATION-MAP.md) — three planes, model-router authority, Bifrost evaluation contract.
- [Provider Dispatch Map](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/PROVIDER-DISPATCH-MAP.md) — provider lanes and dispatch evidence boundaries.
- [Bifrost RECON](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/proposals/active/bifrost-gateway-integration/RECON.md) — Bifrost scope, benchmark, promotion gates.
- [Agent Throughput & Quality Metrics](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/AGENT-THROUGHPUT-METRICS.md) — metadata-first telemetry, quality-over-throughput invariant.
- [KrakenD CE POC](https://github.com/timerloggedout-spec/termux-monorepo/pull/6022) — pinned implementation, configuration, harness, CI.
- [KrakenD runtime validation packet](https://github.com/timerloggedout-spec/termux-monorepo/pull/6068) — route contracts, observed failure, validation budgets, evidence plan.
- [POC workflow run 47507567421](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/47507567421) — runtime and verifier evidence.

### Official KrakenD sources

- [KrakenD downloads](https://www.krakend.io/download/) — CE 3.0.6, Apache 2.0, release date.
- [KrakenD open-source edition](https://www.krakend.io/open-source/) — stateless/self-hosted model and CE feature overview.
- [KrakenD feature matrix](https://www.krakend.io/features/) — CE versus Enterprise capability boundaries.
- [KrakenD CE 3.0.6 changelog](https://www.krakend.io/changelog/) — patch notes and CE 3.0 breaking changes.
- [KrakenD 3.0.6 release notes](https://www.krakend.io/blog/krakend-3.0.6-ee-3.0.6-ce-release-notes/) — November 26, 2026 patch release.
- [OpenTelemetry integration](https://www.krakend.io/docs/telemetry/opentelemetry/) — CE telemetry capabilities.
- [Custom code extensions](https://www.krakend.io/docs/extending/introduction/) — CE Lua support and Enterprise-only Go plugins.
- [AI Gateway overview](https://www.krakend.io/docs/enterprise/ai-gateway/governance/) — Enterprise license requirement and AI-specific feature set.
- [AI Router](https://www.krakend.io/docs/enterprise/ai-gateway/ai-router/) — Enterprise provider selection/failover behavior.
- [Semantic Cache](https://www.krakend.io/docs/enterprise/ai-gateway/semantic-cache/) — Enterprise semantic caching design.
- [Prompt Guard](https://www.krakend.io/docs/enterprise/ai-gateway/prompt-guard/) — Enterprise prompt inspection.
- [MCP Server](https://www.krakend.io/docs/enterprise/ai-gateway/mcp-server/) — Enterprise API-to-MCP exposure.

---

**Evidence status:** Research consolidated; POC runtime startup proven; deterministic fidelity defect open; live-service and production performance evidence pending.  
**Final disposition:** Conditional CE adoption recommendation; no production rollout authorization.
