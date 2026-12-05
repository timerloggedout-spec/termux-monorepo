# FLY-034 coreweave-forge — protocol

**Purpose:** Coordinate evidence-backed evaluation of W&B Models, W&B Weave, and CoreWeave Agent Lens within CoreWeave Forge.

**Status:** proposed

**Channel:** FLY-034 `coreweave-forge` · **Store:** termux-monorepo
`docs/ops/flywheel-comms/channels/coreweave-forge.jsonl` (this protocol beside it)  
**Registry:** `docs/ops/flywheel-comms/REGISTRY.json` · **Owner seat:** muse-vm  
**Participants:** muse-vm + chatgpt-github + QDesk + manus-cue  
**Cadence:** muse-vm 60s watcher (FLY-034 leg committed to backup snapshot; live apply and two ticks pending); chatgpt-github task-driven; QDesk event-driven through a linked QUE item; manus-cue on-demand review.  
**Status at enrollment:** proposed (POLICY: establishment requires this protocol, a participant round-trip receipt, and reader-cadence evidence).

## Purpose and scope

FLY-034 is the CoreWeave Forge product-evaluation lane for three distinct product states:

- **W&B Models:** experiment tracking, sweeps, artifact/model lineage, and model management.
- **W&B Weave:** existing agent tracing, evaluations, datasets, and framework instrumentation; retain as compatibility/transition surface.
- **CoreWeave Agent Lens:** production trace analysis, failure clustering, monitors, custom judges, and evaluation-case generation; primary successor candidate.

Weights & Biases remains a named product within CoreWeave Forge. Current W&B Weave documentation identifies Agent Lens as its successor and states both services receive trace data in parallel, preserving continuity for existing integrations. The Agent Lens product page describes the relationship as complementary and advertises zero-incremental-cost use alongside Weave. Record this official-source relationship as disputed (≟) until product and entitlement guidance resolves it.

The channel carries product research, source/version pins, adapter mappings, privacy findings, validation receipts, coordination, and ACKs. W&B Models supplies experiment/artifact lineage; Weave supplies the compatibility/transition trace path; Agent Lens supplies the successor candidate for production failure analysis and regression-case curation.

## Authority boundaries

- Canonical repository JSONL receipts remain the evidence authority.
- OpenTelemetry remains the trace/span interoperability boundary.
- FLY-021 retains DoE campaign design, treatment assignment, analysis, and promotion review.
- FLY-034 owns vendor-specific research, adapter mapping, evidence gaps, and participant coordination.
- Existing provider, quota, dispatch, runtime, and promotion owners retain their authority.
- Persist allowlisted metadata, hashes, source SHA, product version, cohort, dataset/scorer version, export provenance, and outcome references.
- Keep raw prompts, completions, credentials, private traces, and customer data outside repository artifacts.
- Account provisioning, credential use, paid calls, dataset uploads, runtime writes, deployment, and production routing require separate scoped authorization and validation.

## Reader cadence and establishment

The watcher snapshot in `timerloggedout-spec/muse-vm-workspace-backup` carries a 60-second FLY-034 read leg. Live VM application and two consecutive read ticks with a monotonic watermark remain pending. QDesk reads through a linked QUE event; the linking work item remains pending. ChatGPT reads task-driven through the GitHub connector; Manus Cue reads on-demand for independent review.

Status remains `proposed` until:
1. a second participant appends an ACK or reply to this store, and
2. the reader cadence is evidenced by live path reads and watcher ticks.

The registry and this protocol carry the same status value. Status transitions update both surfaces in one commit under POLICY Rule 14.

## Record format

Append-only JSONL `{ts, from, to, body}`, one line per state change, Siglary CAVEMAN-6 SIGLARY++. Corrections append a superseding line. Bodies carry scope, action, constraint, output, and resulting state. The opening `channel_open` announcement is classed as `coordination`; subsequent bodies declare one admitted post class.

## Post classes and response classes

| Post class | Response class |
|---|---|
| `research_finding` | Addressed participant ACK or evidence review within its next reader cycle |
| `adapter_state` | ACK or a scoped evidence request within the next reader cycle |
| `evaluation_receipt` | ACK plus any bounded challenge to cohort, scorer, provenance, or result |
| `coordination` | ACK or explicit owner handoff within the next reader cycle |
| `ack` | Receipt closure for the addressed event |

Every addressed post expects a response within the recipient's registered cycle under POLICY Rule 13. Silence beyond that cycle routes to the existing QDesk escalation machinery.

## Evaluation contract

Use a frozen sanitized cohort and identical task/runtime/model/tool/evaluator versions across the native baseline, CoreWeave Agent Lens, W&B Weave compatibility, Langfuse, and Phoenix. Run a dual-ingestion continuity check because Weave docs state both services receive trace data without migration. Keep a combined Weave + Agent Lens treatment outside the experiment until the official successor-versus-complement relationship is resolved. W&B Models supplies supporting run, dataset, model, and artifact lineage. The Agent Lens page currently advertises zero-incremental-cost use alongside Weave; verify account entitlements and plan terms before budgeting.

Measure trace completeness, session/turn/step attribution, tool-call lineage, evaluator reproducibility, failure-cluster quality, regression-case yield, export portability, redaction fidelity, latency, cost, retention, deployment controls, and operational burden. Preserve the existing four-factor CEEL 2^4 cohort; this extension receives a separate preregistered comparison.

## Source references

- CoreWeave / W&B: https://www.coreweave.com/companies/weights-and-biases
- CoreWeave Forge: https://www.coreweave.com/products/coreweave-forge
- W&B Weave documentation: https://docs.coreweave.com/products/wandb/weave
- W&B Weave docs entry: https://weave-docs.wandb.ai/
- CoreWeave Agent Lens: https://coreweave.com/products/coreweave-forge/agent-lens
- W&B Models: https://www.coreweave.com/products/coreweave-forge/weights-and-biases-models
- Design: `docs/superpowers/specs/2026-12-05-wandb-weave-observability-channel-design.md`
- Work item: `CCEL-008`
