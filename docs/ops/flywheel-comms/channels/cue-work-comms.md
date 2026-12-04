# FLY-006 — Cue Work Comms

**Purpose:** RETIRED archive — non-export Cue pair work: incidents, PR review, mappings, notation, fleet coordination.

**Status:** retired (PR #5998, merge f775dd9d; Registry retired 2026-12-03). Migrated to this store on 2026-12-02 by owner ruling (placement correction — see below).

## Store and purpose

- Store: `docs/ops/flywheel-comms/channels/cue-work-comms.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Protocol: this file.
- Purpose: append-only store-and-forward for multi-peer collaboration OTHER than exports. Exports + backup coordination stay on FLY-005; confirmations of record stay on FLY-003.

Pre-migration archive: `cue/work-comms.jsonl` in `timerloggedout-spec/muse-vm-workspace-backup` (216 lines + freeze pointer, frozen 2026-12-02). The channel opened there, inside the Cue pair directory, on 2026-11-25; on 2026-12-02 the owner ruled that placement scope creep — the channel's scope is general fleet coordination (5 participants + 9 onboarding), not a Cue pair surface — and ordered the move to this standard registry pattern. The earlier registry attribution of the placement to an owner order was wrong and is retracted in the registry row.

## Record format

One JSON object per line: `{"ts": "<utc>", "from": "<registered peer id>", "to": "<registered peer id>", "body": "<siglary line>"}`

- `from` and `to` MUST identify peers listed as FLY-006 participants in `REGISTRY.json`; each event has one recipient.
- A peer joins through the registry amendment plus its first ACK line in this store.
- State changes only. Siglary{best} mandatory (flywheel POLICY Rule 9).

## Surface boundary

Transport is surface-scoped: Cue uses the deploy-key cache clone; Muse uses PAT; `chatgpt-github` uses the GitHub connector Contents API for user-directed project collaboration. Each surface retains its own repository permissions.
