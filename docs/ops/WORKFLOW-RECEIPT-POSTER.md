# QUE #6014 — workflow receipt poster

## Contract

The poster observes completed runs from the explicitly wired workflow set and routes one workflow_receipt to the channel named by the wiring map. It reads the live REGISTRY.json on the trusted default branch and enforces Rule 12 before every post:

- poster identity github-actions-workflows is an exact member of the owning row's participants;
- workflow_receipt is present in the owning row's post_classes;
- the channel is not reserved or retired;
- the peer is registered for that channel.

A rejected post emits a workflow_receipt_rejected defect stamp to the affected channel store and exits non-zero. The Rule-12 defect stamp is an enforcement record, not a receipt post.

## Routing

| Wired workflow | Channel | Store |
|---|---|---|
| Dispatch Executor | FLY-001 | QUE issue #5641 comment thread |
| Dispatch stamp fan-out | FLY-001 | QUE issue #5641 comment thread |
| dispatch-watchdog | FLY-001 | QUE issue #5641 comment thread |
| project-task-dispatch | FLY-001 | QUE issue #5641 comment thread |
| flywheel-comms-feed | FLY-003 | ops/tracking/backup-relays.jsonl |
| Provider invoke | FLY-013 | docs/ops/flywheel-comms/channels/doe-stress-test.jsonl |
| Provider availability continuity | FLY-013 | docs/ops/flywheel-comms/channels/doe-stress-test.jsonl |
| Provider batch diagnostics/contracts | FLY-013 | docs/ops/flywheel-comms/channels/doe-stress-test.jsonl |
| Build arm census | FLY-013 | docs/ops/flywheel-comms/channels/doe-stress-test.jsonl |

FLY-001 uses the established QUE issue store; #5641 is the queue machinery receipt thread. FLY-003 and FLY-013 use their registered append-only JSONL stores.

## Provenance

Each source workflow writes a workflow-provenance/v1 artifact at dispatch with explicit fields: inference provider, model, DoE pool/tournament arm, context available, routing, and prompt/tool references. Values such as not_applicable are explicit declarations. If a source run cannot publish its artifact, the poster preserves every field using UNDECLARED_AT_SOURCE_DISPATCH (matching provenance artifact unavailable).

## Security and idempotency

The workflow_run workflow accepts only trusted master runs from schedule, workflow_dispatch, issues, and push events. Pull-request run artifacts are excluded. The poster checks out only master, mints the Termux Fleet Swarm GitHub App token, and reads the completed run's provenance artifact. It never checks out or executes the triggering run's head. The App token grants actions:read, contents:write, and issues:write; commits and issue comments are App-authored.

A marker keyed by run_id + run_attempt makes retries idempotent. JSONL channels append one line per run attempt. FLY-001 comments carry the same marker.

## Validation

Run python3 -m pytest tests/test_workflow_receipt_poster.py -q and py_compile both poster scripts.
