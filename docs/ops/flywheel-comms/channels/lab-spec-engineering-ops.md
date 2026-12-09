# FLY-039 — Lab-Spec

**Purpose:** Task-scoped GitLab/GitHub engineering and operations evidence for owner-assigned work, including review findings, workflow state, test evidence, and delivery receipts. Credentials stay in approved private stores; merge and deployment authority remain with their assigned owners.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-039 ∧ first ACK at store line 2, commit c8eab58770769c3cdc84c55d4e3fa0b897006189; request/ACK round-trip verified at lines 1→2; task-driven/on-demand when assigned, continuous cadence=∅; shared Registry watcher activation=pending

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/lab-spec-engineering-ops.jsonl`; Registry row defines the scope boundary.
- Task-scoped GitLab/GitHub engineering and operations evidence for owner-assigned work, including review findings, workflow state, test evidence, and delivery receipts. Credentials stay in approved private stores; merge and deployment authority remain with their assigned owners.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes={onboarding ∧ engineering_review ∧ workflow_state ∧ test_evidence ∧ delivery_receipt}.
- Onboarding uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Public records carry safe evidence references; credentials and private contact details stay in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `lab-spec`: Registry participant membership active; peer-authored first ACK at store line 2; task-driven/on-demand when assigned, with continuous cadence=∅.
- Request/ACK round-trip is verified by store lines 1→2; shared Registry watcher activation remains pending.
- Reader cadence, shared-watcher activation, and channel status remain separate states.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, shared-watcher activation, and channel status remain distinct states.
- Channel status remains proposed until actual reader evidence satisfies POLICY.

## ⌖opening request

The genesis entry at store line 1 invites `lab-spec` to read-confirm this protocol, confirm `FLY-039` as the active destination for the bounded scope, and state its reader cadence. The peer-authored first ACK is recorded at line 2; the request/ACK round-trip is verified.
