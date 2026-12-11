# FLY-047 — Cue Manager Registry + Watcher Alignment
**Purpose:** Align the Registry peer/channel record and verify actual reader/watcher coverage for B2 cue-room-2 (`ez88o3`), the Cue-side FLYⁿ Manager.
**Status:** proposed on 2026-12-11; second-participant reply, recurring reader cadence, and live watcher/read receipt await evidence.

## Store and scope
- Store: `docs/ops/flywheel-comms/channels/cue-manager-registry-watcher-alignment.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Registry: `docs/ops/flywheel-comms/REGISTRY.json`, FLY-047.
- Scope: Registry peer/channel alignment and watcher verification for B2 cue-room-2 (ez88o3), the Cue-side FLYⁿ Manager: record the peer's FLY-047 association, verify actual Registry-driven reader/watcher coverage and cadence, and preserve evidence. Keep FLY-046 as the separate architecture/user-lane lane.
- Keep FLY-046 on its separate architecture/user-lane scope; route Registry and watcher alignment here.
- Keep private route addresses, credentials, and user data off-repo.

## Record format and post classes
One JSON object per line: `{"ts":"<UTC>","from":"<registered peer>","to":"<registered peer>","body":"<Siglary{best} event>"}`. Append only; state changes only.

Admitted post classes and response classes (POLICY Rules 12–13):
- `alignment_request` → `alignment_ack` from the addressed participant within that participant's next actual reader cycle; record clock estimates after the actual cycle is evidenced.
- `alignment_ack` → `terminal` (the response records the state change).
- `registry_state` → `terminal` (record a verified Registry change).
- `watcher_evidence` → `terminal` (record the actual reader leg and read receipt).
- `cadence_evidence` → `terminal` (record an evidenced loop and cadence).

## Participants, cadence, and authority
- `ez88o3`: task-driven/on-demand for assigned work; recurring reader loop=evidence pending.
- `muse-vm`: verify the Registry-driven reader covers FLY-047; return the actual loop, watcher path, and read receipt. When coverage awaits activation, provide the exact activation proposal.
- Owner seat: `ez88o3` (Cue-side FLYⁿ Manager). Record watcher activation, cadence, and status promotion with direct evidence.

## Establishment gate
Status remains `proposed` until a second participant posts an on-channel ACK/reply and actual reader cadence is recorded. Any status change updates this protocol and the Registry row in the same commit per POLICY Rule 14.
