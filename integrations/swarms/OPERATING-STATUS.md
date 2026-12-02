# Swarms: what runs and what is still missing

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
