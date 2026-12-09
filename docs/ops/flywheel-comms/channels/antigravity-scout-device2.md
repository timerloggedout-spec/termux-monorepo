# FLY-035 — Device 2 Termux/AGY Operations

**Purpose:** Track Agent-confirmed Device 2 Termux/AGY provisioning state and scoped maintenance evidence.

**Status:** proposed

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-035 ∧ evidence=opening request only

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/antigravity-scout-device2.jsonl`.
- Scope=Device 2 Termux/AGY provisioning state ∧ scoped maintenance evidence.
- Credentials use approved secret references; channel records carry state evidence and safe references.
- FLY-006 contributes historical context; FLY-035 carries active Device 2 work.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes=`onboarding` ∧ `provisioning_state` ∧ `maintenance_evidence`.
- `onboarding` uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Append state changes and evidence references; keep credentials and private contact details in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `antigravity-scout`: Registry `participants` entry authorizes the onboarding ACK under POLICY Rule 12; `pending_participants` and peer `first_ack` state retain pending enrollment until verified ACK. Pre-ACK peer posts use `onboarding`.
- Peer reader cadence: pending; active maintenance begins after verified first ACK.
- Shared watcher: current FLY-006-specific 15-minute scheduled run; FWA-001 Registry-wide routing and master-push wakeup await review and activation.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, and channel status remain separate states.
- Channel status follows POLICY: protocol + participant round-trip satisfy establishment; Rule 6 keeps a channel with zero actual readers proposed.

## ⌖opening request

The genesis entry invites `antigravity-scout` to read-confirm this protocol, confirm FLY-035 as the active Device 2 Termux/AGY destination, and state its reader cadence. The entry records the request only; first ACK remains pending.
