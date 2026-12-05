# scripts/temporal

Minimal Temporal smoke for the self-host lane.

## Prerequisites

1. Temporal frontend up:
   - `temporal server start-dev`, or
   - `docker compose -f mcp-docker/temporal/docker-compose.yml up -d`
2. Python package: `pip install temporalio`  
   Optional trajectories bridge: `pip install 'temporalio[langsmith]'`

## Run

```bash
export TEMPORAL_ADDRESS=localhost:7233
python3 scripts/temporal/hello_workflow.py
# → hello, termux-monorepo
```

With LangSmith Trajectories (external secret only):

```bash
export LANGSMITH_TRACING=true
export LANGSMITH_API_KEY=lsv2_...
export LANGSMITH_PROJECT=termux-monorepo-agents
python3 scripts/temporal/hello_workflow.py
```

See `docs/ops/TEMPORAL-LANGSMITH-ADAPTER.md`.

## §6 kill-and-resume harness + pass assets

Built for the Temporal durable-execution RFP (Oracle Method pass,
`docs/proposals/passes/temporal-durable-execution/`):

- `kill_resume_harness.py prove --address localhost:7233 --workdir <dir>` —
  the RFP §6 bounded build: kills a worker mid-activity, resumes on a
  second worker, asserts exactly one receipt + unknown-outcome
  reconciliation + history digest in an evidence envelope.
- `hitl_approval.py prove` — HITL approval: pause on signal, resume, complete.
- `envelope_schema.json` + `validate_envelope.py` / `validate_envelope.js` +
  `run_contract_fixture.py` — one schema, validators in 2 languages,
  aggregated violations (contract-first fixture).
- `skill_dry_walk.py` — serverless-skill dry-walk; cloud steps
  `specified_not_run` (card rule), local steps executed.
- `versioning_model.py` — Worker Versioning + autoscale model self-check.
- `doe_slice.py` — DoE 2⁴ factorial slice publishing canonical rows.

All assets: self-host dev server only, `pip install temporalio`, no
credentials.

## Provider observation Activity bridge

`provider_observation_activity.py` exposes `ProviderObservationWorkflow` and `normalize_provider_observation_activity`. Provider-specific Activities pass sanitized result metadata and DoE correlation; the adapter binds the authoritative Temporal workflow ID from ActivityInfo and emits `provider-observation/v1`.

`hello_workflow.py` runs a fixture smoke with `outcome=unknown` and `data_class=test-fixture`. This validates Temporal correlation and schema conversion while keeping provider invocation and DoE scoring separate.

## Admission-gated provider invocation

`provider_invocation_activity.py` reads the native execution roster from `llm_api_hub.server.research_providers.ENDPOINTS` and delegates admission to `research_providers.authorize` / `research_providers.complete`. `ProviderInvocationWorkflow` uses policy preflight by default; actual inference requires an explicit `execute=True` input.

The Activity enforces `data_class=public`, text-only bounded messages, `max_tokens ≤ 1024`, a 90-second provider timeout, and one Temporal Activity attempt. The provider policy supplies exact provider/model admission, free-account verification, terms acceptance, and expiry checks. Protocol identity follows the registered adapter: Cohere `cohere-v2`, Typhoon `typhoon-native`, remaining native endpoints `openai-compatible`. Provider catalog candidates without a registered native endpoint remain observation-only.

The self-host smoke uses a fixture request with `execute=False`, verifies the admission receipt, and records `inference_executed=false`.

## Bounded provider invocation client and worker

`provider_invocation_client.py` starts one `ProviderInvocationWorkflow` on task queue `provider-invocation`, launches `provider_invocation_worker.py`, awaits the workflow result, and exits. The worker requires `--exit-on-complete WORKFLOW_ID` and exits after the named workflow completes; it runs as a bounded process rather than a daemon.

Preflight command:

```bash
python3 scripts/temporal/provider_invocation_client.py \
  --request-file request.json \
  --correlation-file correlation.json
```

The client defaults to `execute=False`. Actual provider inference requires the explicit `--execute` flag, public-data request, exact-model admission, verified free account, accepted terms, active policy expiry, and provider credentials in the worker environment. The CLI keeps credentials outside arguments and telemetry.

## Existing DoE and ATES reducer bridges

The client streams the normalized provider event into the existing util-1 auditor:

```bash
python3 scripts/temporal/provider_invocation_client.py \
  --request-file request.json --correlation-file correlation.json \
  --execute --emit-observation-jsonl \
  | python3 experiments/doe/util-1-provider-rotation/scripts/util1_auditor.py --temporal-observations -
```

The client streams the corresponding closed ATES `tool_call` event into the existing throughput reducer:

```bash
python3 scripts/temporal/provider_invocation_client.py \
  --request-file request.json --correlation-file correlation.json \
  --execute --emit-ates-event-jsonl \
  | python3 scripts/ci/reduce_agent_throughput.py --events-file -
```

The util-1 request requires `selection_reason`, `dispatch_ts`, and an experiment/task instance key. The auditor records provider outcome separately and keeps `first_pass_success` awaiting downstream merge/rework evidence. The ATES projection emits only actual provider-call outcomes; preflight and unknown outcomes remain outside throughput scoring. Missing task complexity or sequential baseline preserves null WTCV/ATES. Both routes reuse the existing reducer contracts and records.

## Muse VM connection configuration

The client and bounded worker read `TEMPORAL_ADDRESS` and `TEMPORAL_NAMESPACE`; explicit `--address` and `--namespace` flags override those environment values. Both processes use the same configured target and namespace.

Fixture preflight files:
- `docs/ops/examples/provider-invocation-request.json`
- `docs/ops/examples/provider-invocation-correlation.json`

Run the fixture with the client and omit `--execute`. The fixture produces an admission receipt whose status reflects the active exact-model policy; omitting `--execute` guarantees zero inference whether policy admits or blocks it.
