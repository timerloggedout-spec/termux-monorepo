# Swarms: what runs and what is still missing

## THUB-017 / MSM-005 implementation continuation (unmerged, undeployed)

The candidate closes the gaps described in the historical snapshot below: genuine hash-verified AdvancedResearch orchestration with bounded injected dependencies, shared durable hub quota admission/reservation/reconciliation, correlated Python/Rust child requests and existing 3L0 evidence ingestion, and integer paper accounting in the existing MarketGraph event journal. See [the implemented runtime](ADVANCED-RESEARCH.md) and [shared hub contract](../../llm_api_hub/RESEARCH-CORRELATION-CONTRACT.md). The offline planner remains a planner; deterministic tests use fake inference/search only. Evidence scope: Linux host validation, with native Android, live-provider, paid-fallback, merge and deployment proof kept distinct. Exact-candidate Actions receipts carry remote evidence; this status text summarizes the current scope.

Historical GitHub API snapshot checked 2026-11-25 19:31Z: PR #1470 is recorded at head `5e57dcd3d1e8d2a417ad213cdf96622d126df7cf` with mergeability unresolved; its API reports base SHA `5e9e5d0fa8c83f1c250cf7675e900348b85f81e4`, while the live `master` ref is `ecf3e59f9214d6403ad2d769af1ecad8c820d065`. A fresh #1540 API recheck at 19:32Z reports `merged=true`, merge commit `2791d2aacddd01d253e772715a1b07aeebdee351`, merged at `2026-11-13T16:57:36Z`; that commit is an ancestor of #1470. PR #1541 is recorded open, dirty, and non-mergeable at head `e9fb8f1d813f9ca8e89f5df7de29a329afdba034`; its API reports base SHA `d2778bcc25966533ccd2f5bc1991aab672fb9cbe`, while its named base branch ref points to #1470's `5e57dcd3d1e8d2a417ad213cdf96622d126df7cf` head. The local candidate then carried a non-committing merge of that exact #1470 head; remote PR-head inclusion remained unverified. The dated snapshot leaves merge and deployment proof pending. #1531 records proposals. Native tracking is #1520/#1522–#1525 and #1521/#1526–#1529. The MSM-005 journal stores existing market events plus paper issuance/reserve/settle/release/void/expiry; MSM-012 remains a rebuildable CSV subordinate to the journal. Restart, contention, idempotency, conservation, four wager/offer scopes and stale/edited CSV are tested. CSV settlement authority and point creation remain outside this contract.

## Existing registries and adjacent subsystem map

This source map documents existing registries, ledgers, and owner assignments. Kye Gomez remains the Swarms behavioral origin. Repository evidence leaves the estimate of 130+ provider mappings and thousands of inference endpoints unverified; record owners and runtime status as unknown pending proof.

| Surface | Existing source and verified boundary | Owner / status |
|---|---|---|
| Runtime quota and provider index | [`ops/quota/registry.json`](../../ops/quota/registry.json) is the runtime quota/service registry used with [shared hub admission](../../llm_api_hub/RESEARCH-CORRELATION-CONTRACT.md). [`docs/icm/routing/providers/registry.md`](../../docs/icm/routing/providers/registry.md) is a governance index; runtime provider configuration lives elsewhere. | Runtime registry ownership is absent from these sources; inventory completeness is unverified. |
| Resource catalog | [`docs/research/resource-registry.yaml`](../../docs/research/resource-registry.yaml) and `data/foresight/resource-registry.jsonl` catalog research resources/evidence; these serve as research catalogs rather than quota authorities or participant rosters. | Roster ownership remains unidentified. |
| DoE participant pools | [`dspy_doe.py`](../../scripts/model_selection_market/dspy_doe.py) records caller-supplied tasks, arms, factors, and outcomes; participant-pool selection and enrollment remain external. MSM-005 cull/pool events in [`MarketGraph`](../../scripts/model_selection_market/market.py) describe paper-account lifecycle rather than experimental cohorts. | DoE participant roster and explicit ownership remain unidentified. |
| ATES | [`ATES-ORCHESTRATOR-DOE-MVT.md`](../../docs/ops/ATES-ORCHESTRATOR-DOE-MVT.md) and the [`ATES reducer`](../../she/metrics/ates_orchestrator.py) describe observational evidence/reduction, separate from provider inventory and quota control. Production cohort-to-receipt linkage remains unverified. | Explicit individual ownership remains unidentified. |
| Temporal / Hindsight | [`_v1_hindsight.py`](../../deepcli/_v1_hindsight.py) implements retain/recall/reflect memory; Temporal workflow-engine integration remains unverified. The server references `deepcli/_v1_hindsight_router.py`, which is absent; finish-path retain and shared quota admission remain unverified. | Explicit ownership and deployed runtime remain unidentified. |
| Bifrost | [`mcp-hub/catalog.json`](../../mcp-hub/catalog.json), the Bifrost proposal, and the [routing orchestration map](../../docs/ops/ROUTING-ORCHESTRATION-MAP.md) document a catalog/evaluation lane; In-repository Bifrost runtime status remains unverified. A mocker smoke leaves Bifrost execution unverified. | Proposal metadata names Grok as author/executor; runtime ownership and production use remain unverified. |
| Telemetry | [`TermuxTelemetryLogger`](../../src/telemetry.py), [`research_evidence.py`](../../scripts/telemetry/research_evidence.py), and the [`OTel-shaped projection`](../../she/telemetry/otel_projection.py) feed/map existing evidence; the projection serves as a local view rather than an external exporter. Local fixture evidence documents test behavior; live-provider and deployed end-to-end proof remain pending. | Explicit subsystem ownership, external exporter, and deployment remain unidentified. |
| Paper wallet | [`MarketGraph`](../../scripts/model_selection_market/market.py) is the canonical MSM-005 event journal; [`paper_wallet.py`](../../scripts/model_selection_market/paper_wallet.py) is a rebuildable CSV view (MSM-012), separate from the ledger. | Canonical ownership remains the MSM-005 proposal lane; this work leaves separate wallet authority outside its scope. |

## Historical foundation snapshot


## The short answer

The Python and Rust Swarms entry points can explicitly execute agent workflows through the existing model hub. Automatic deployment for both: DISABLED; execution requires an explicit invocation. **AdvancedResearch status: REGISTERED FOR INVESTIGATION; integration and execution: PENDING. Correlated Swarms execution evidence in Quota Management and 3L0: PENDING for these adapters.** Paper wallets are CSV projections of MSM-005; blockchain-wallet capability: EXCLUDED.

This audit traces the PR #1470 base `ad5d100d`, its adapters, the hub client/server and the existing quota/telemetry contracts. Evidence class: code inspection; live-provider and deployment receipts: UNVERIFIED.

## How agents are called

```sh
# Offline mode: skip SDK imports, model requests, and agent execution.
python3 scripts/swarms/run.py --task 'Analyze supplied evidence'
python3 scripts/swarms/run-rust.py --task 'Analyze supplied evidence'

# Explicit execution, after installing/configuring the selected backend and hub.
python3 scripts/swarms/run.py --task 'Analyze supplied evidence' \
  --model 'your-configured-hub-route' --execute
python3 scripts/swarms/run-rust.py --task 'Analyze supplied evidence' \
  --model 'your-configured-hub-route' --execute
```

The [Python adapter](../../src/swarms_adapter.py) creates Swarms `Agent` instances in a `SequentialWorkflow`: researcher then reviewer, with one or two agents and one to three workflow passes. `_HubLLM.run()` delegates to [the OpenAI-compatible hub client](../../llm_api_hub/clients/openai_compat.py). The [Rust adapter](../../src/swarms_rust_adapter.py) launches the separately built pinned worker against that hub. These are parallel implementations; behavioral parity status: UNVERIFIED.

Supplied agent capabilities exclude shell, filesystem tools, MCP tools, and autonomous browsing. Treat “researcher” as a role name; AdvancedResearch package and search-tool execution status: UNVERIFIED. Upstream Python telemetry is deliberately disabled and temporary SDK state is cleaned up; this opt-out leaves the separate local telemetry facility unchanged.

## Quota and 3L0: execution connection status

| Boundary | Current behavior | Missing evidence |
|---|---|---|
| Adapter → hub | Explicit model and chat messages; Python extracts assistant text | Per-run/agent/attempt correlation, admission receipt, token/cost accounting, and cooldown receipt: ABSENT |
| Hub → provider | [`chat_completions`](../../llm_api_hub/server/app.py) selects configured wrappers/upstreams or explicitly admitted native research providers | Native provider eligibility leaves quota unreserved. Shared quota admission hook for these swarm requests: UNESTABLISHED in this slice |
| Quota observation | [`quota_poll.py`](../../scripts/quota_poll.py) writes quota records and `3l0.quota-weights.v1` routing multipliers | These adapters leave record consumption and freshness/reset/cooldown enforcement OUT OF SCOPE |
| Local telemetry | [`TermuxTelemetryLogger`](../../src/telemetry.py) writes the existing event shape | Neither swarm adapter emits correlated events to it |
| 3L0 export | [`hex_moneyball_export.py`](../../scripts/hex_moneyball_export.py) sanitizes supplied NDJSON into `3l0.moneyball.v1` | Connected Swarms event stream: ABSENT; current export fields exclude token, cost, and quota |

Deployment-specific hub controls, if configured, remain UNVERIFIED by this code inspection. Treat loop counts, deadlines, and token limits as distinct from quota admission. Classify a successful model response separately from correctness and learning outcomes. Paper CSV export leaves routing weights and performance-ledger outcomes unchanged.

## Research frameworks remain assigned work

[`research-plan.py`](../../scripts/swarms/research-plan.py) emits `status: planned` and `execution: not_performed`. AdvancedResearch execution status: PENDING. The pinned [AdvancedResearch source](https://github.com/The-Swarm-Corporation/AdvancedResearch/blob/a262cb9d9703681c5a5066f03eb9fb89ad4d9cae/advanced_research/main.py) constructs director/worker agents with provider defaults, loads dotenv at import, supplies Exa tools, and collects concurrent workers in completion order. Importing it unmodified would bypass the existing adapter's explicit-model and state-isolation assumptions.

THUB-017 keeps that integration open. Completion requires an explicit framework boundary, hub-routed director/worker requests, controlled search/tool authority and environment loading, request-level quota admission, correlated outcome/usage receipts, and tests through the existing 3L0 ingestion path. Report completion only after the required runtime boundary, quota admission, correlated receipts, and ingestion tests pass; source pinning, offline planning, and the “researcher” role alone fall short of completion. Paper wallets remain separate from this work and cannot substitute for its completion criteria.

## Paper CSV accounting

MSM-012 derives stake/card/offer rows from an MSM-005 `MarketGraph` snapshot. Chain adapter, signer, RPC, real payment, funded account, and second canonical ledger: EXCLUDED. Balance-based paper trading engine, reservation, and settlement system: PENDING.

```sh
python3 -m scripts.model_selection_market.market --demo > /tmp/market-snapshot.json
python3 -m scripts.model_selection_market.paper_wallet export \
  /tmp/market-snapshot.json /tmp/paper-wallet.csv
```

The export labels every row paper-only and neutralizes spreadsheet formula-leading strings. Preserve the original snapshot as authority; CSV edits remain projections and leave the market and model routing unchanged.

## Validation of the paper-scope correction

Local checks: 75 focused pytest tests passed, eight optional SDK/Rust-worker tests skipped because their runtimes are absent; nine existing market unittests passed. The paper snapshot → CSV → view CLI ran successfully. Both repository gates passed locally. Research execution, live provider requests, quota enforcement, and deployment remain UNVERIFIED by these checks.
