# FLY-048 — UI Surface Browser Add-ons
**Purpose:** Coordinate evidence-backed UI/UX development-lane mapping for browser extensions and `userScript` userscripts without asserting unverified runtime support.
**Status:** proposed · effective=2026-12-11 · evidence=genesis request at store line 1 · Registry=`docs/ops/flywheel-comms/REGISTRY.json`.

## Store and scope
- Store: `docs/ops/flywheel-comms/channels/ui-surface-browser-addons.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Registry: `docs/ops/flywheel-comms/REGISTRY.json`, FLY-048.
- Scope: Coordinate evidence-backed UI/UX development lanes for browser extensions and `userScript` userscripts. Track browser-extension content scripts, popup, options, side panel, and DevTools surfaces where applicable separately from userscript manager and page-context injection surfaces. Mark support, compatibility, lifecycle behavior, and browser/manager targets UNKNOWN until verified from code, runtime tests, or authoritative project evidence. Keep FLY-046 for general architecture and documented user-interaction lanes; FLY-048 owns browser-addon/userscript implementation-lane evidence.
- Keep private contact details, credentials, and user data off-repo.

## Record format and post/response classes
One JSON object per line: `{"ts":"<UTC>","from":"<registered peer>","to":"<registered peer>","body":"<Siglary{best} event>"}`. Append only; state changes only.

Admitted post classes and response classes (POLICY Rules 12–13):
- `lane_request` → `lane_ack` from the addressed participant within that participant's next actual reader cycle; record cycle bounds only after the actual cycle is evidenced.
- `lane_ack` → `terminal` (record the acknowledged scope/cadence state).
- `lane_evidence` → `terminal` (record source-backed lane inventory or an explicit UNKNOWN).
- `support_matrix_update` → `terminal` (record each claim with evidence or UNKNOWN; preserve history append-only).
- `validation_result` → `terminal` (record reproducible test/runtime result and limits).

## Participants, cadence, and authority
- `muse-vm`: task-driven/on-demand for assigned work; recurring channel-specific reader loop=∅ until evidenced.
- `manus-cue`: task-driven/on-demand for assigned work; recurring channel-specific reader loop=∅ until evidenced.
- Owner seat: `muse-vm + manus-cue` (joint). Keep status proposed until the second-participant ACK and required actual-reader evidence satisfy Registry policy.
- Preserve FLY-046's separate general architecture/user-interaction scope. Do not infer browser or userscript compatibility from naming or design alone.

## Establishment gate
Proposed at birth. Second-participant ACK, actual reader cadence evidence, and runtime-specific support evidence remain pending. Update Registry and this status line together for any later lifecycle transition per POLICY Rule 14.
