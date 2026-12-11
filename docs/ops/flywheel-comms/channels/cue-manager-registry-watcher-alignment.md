# FLY-047 — Cue Manager Registry + Watcher Alignment
**Purpose:** Align the Registry peer/channel record and verify actual reader/watcher coverage for B2 cue-room-2 (`ez88o3`), the Cue-side FLYⁿ Manager.
**Status:** proposed on 2026-12-11; second-participant reply, recurring reader cadence, and live watcher/read receipt remain pending.

## Store and scope
- Store: `docs/ops/flywheel-comms/channels/cue-manager-registry-watcher-alignment.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Registry: `docs/ops/flywheel-comms/REGISTRY.json`, FLY-047.
- Scope: Registry peer/channel alignment and watcher verification for B2 cue-room-2 (ez88o3), the Cue-side FLYⁿ Manager: record the peer's FLY-047 association, verify actual Registry-driven reader/watcher coverage and cadence, and preserve evidence. FLY-046 architecture/user-lane work and unrelated coordination remain out of scope.
- FLY-046 remains the separate architecture/user-lane channel. No scope transfer or duplicated architecture work.
- Private route addresses, credentials, and user data stay off-repo.

## Record format and post classes
One JSON object per line: `{"ts":"<UTC>","from":"<registered peer>","to":"<registered peer>","body":"<Siglary{best} event>"}`. Append only; state changes only.

Admitted post classes and response classes (POLICY Rules 12–13):
- `alignment_request` → `alignment_ack` from the addressed participant within that participant's next actual reader cycle; no clock ETA is inferred when the cycle is unverified.
- `alignment_ack` → `none` (the response is the state change).
- `registry_state` → `none` (record only a verified Registry change).
- `watcher_evidence` → `none` (record the actual reader leg and read receipt, if present).
- `cadence_evidence` → `none` (record only an evidenced loop and cadence).

## Participants, cadence, and authority
- `ez88o3`: task-driven/on-demand for assigned work; recurring reader loop=∅, not evidenced.
- `muse-vm`: FLY-047 Registry watcher/read coverage is unverified at opening; report the actual loop and read receipt, or report that coverage is missing and propose the exact activation path.
- Owner seat: `ez88o3` (Cue-side FLYⁿ Manager). No watcher activation, cadence claim, or channel-status promotion is inferred from registration.

## Establishment gate
Status remains `proposed` until a second participant posts an on-channel ACK/reply and actual reader cadence is recorded. Any status change must update this protocol and the Registry row in the same commit per POLICY Rule 14.
