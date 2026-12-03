# ITEMS — qdesk-self-repair

| ID | Item | Executor | Status |
| --- | --- | --- | --- |
| QSR-1 | Registry entry (#5214) | Hark | executing |
| QSR-2 | Kill switch QDESK_LOOP_ENABLED | Hark | executing |
| QSR-3 | Metrics publish path ops/que/self-repair/metrics.json | Hark | queued |
| QSR-4 | Auto-claim parser resolves only documented SWARM routes from issue bodies/comments; plain `.yml` route stamps are accepted and unknown/conflicting routes fail closed. | Cue | executing |

## Branch reconciliation (BRR) items

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| QSR-BRR-001 | P1 | executing | Build a paginated, read-only branch and PR census with Git ancestry classification. | Every API branch is represented; missing local refs are explicitly unresolved; JSON and Markdown inventories are deterministic and schema-versioned. |
| QSR-BRR-002 | P1 | executing | Project actionable BRR dispositions into the existing QUE self-repair intake. | Idempotency key includes branch, tip SHA and disposition; existing QUE labels and task-plane behavior are reused; malformed inventory fails closed. |
| QSR-BRR-003 | P1 | executing | Run BRR inside the existing scheduled QDesk cycle. | Manual dispatch and duplicate BRR schedules are excluded; census precedes intake; 90-day artifact upload is required. |
| QSR-BRR-004 | P1 | executing | Preserve independent review and promotion authority. | Branch mutation APIs remain unused; claim and promotion are separate phases; CI, DoE, Desk/QDesk, branch-protection and owner gates remain intact. |
| QSR-BRR-005 | P1 | executing | Validate exact-head behavior and runtime evidence. | Regression tests pass; QDesk scheduled cycle completes census, QUE intake and artifact upload; failures and deferred items are retained as evidence. |
| QSR-BRR-006 | P1 | executing | Map Brain/CNS and Fleet-Swarm issue↔PR relationships separately from the PR census; wire root Claude routes; create per-PR Flywheel channels for scoped open PRs through FLY-022. | `issue-pr-map.md` distinguishes closing links from cross-references and current PR states; paired Claude sources route issue sets to FLY-018/019 and channel creation to FLY-022; scoped channel artifacts follow Registry/Policy without impersonation or FLY-006 drift; all structural checks pass. |
