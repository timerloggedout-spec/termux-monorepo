# BRR → QUE / QDesk integration

## Decision

BRR is an observer and intake producer within the MESH allocation and QDesk self-repair/QUE flow. QDesk owns queue, rank, claim, lease, escalation, and promotion machinery; Muse and Hark own separate VM producer legs. BRR owns no second queue, task ranker, claim engine, or promotion engine.

Configured producers are distinct: QDesk full inventory + QUE intake every three hours; Muse VM daily API-compare-delta; Hark VM daily fallback (skip if Muse published). The standalone BRR workflow remains CI-only.

## MESH compute allocation + adaptive continuity

BRR is registered in `ops/compute/ALLOCATION.md`: Muse VM primary; Hark VM secondary continuity host. The current VM producer is API-compare-delta; local-clone/local-Git and branch-range split were retired by the 2026-11-26 owner order.

Current configured producer lanes:
- QDesk self-repair: `.github/workflows/qdesk-self-repair.yml`, cron `41 */3 * * *`, full inventory + QUE intake.
- Muse VM: `vm-brr-delta`, daily 05:52:19 America/Los_Angeles, timeout 7,200s.
- Hark VM: daily 07:30 PT fallback; skip if Muse published.
- Repo-export-sync: separate daily 03:40:44 user-local export lane, timeout 3,600s.

These are configured baselines, not proof of effective Dynamic mode. Dynamic decisions coordinate the distinct QDesk/Muse/Hark lanes using source SHA/watermark freshness, queue depth, prior outcome/duration, quota/API headroom, host availability/capacity, and export dependencies. Cadence mutations route through unified registry #5628 and scheduler design FLY-045. BRR owns no second scheduler.

FLY-050 is the append-only coordination surface. Emit separate run_receipt and skip_receipt events per producer lane. Acceptance requires live scheduler/workflow read-back, current source SHA/watermark, regression evidence, and comparable 24-hour BRR × repo-export parity. Effective Dynamic mode, live scheduler revision, last/next run, per-lane receipts, and parity remain pending evidence.

## Siglary DO Statements

### DO-01 — Observe all branches
**DO** enumerate every repository branch from the paginated GitHub branches API. **DO** fetch the corresponding remote refs and compare commit ancestry against the default branch. **DO** retain branch SHA, protection state, ahead/behind counts, linked PRs, PR base refs, and unresolved conditions. **DO NOT** infer completeness from a bounded search result or partial page.

Acceptance: inventory count equals the complete API result; every returned branch has a record or an explicit parse failure; schema is \`branch-reconciliation-registry/v1\`.

### DO-02 — Convert findings into QUE work
**DO** create/update idempotent \`que:self-repair\` issues for \`ahead-only\`, \`diverged\`, \`unresolved-local-ref\`, and \`unrelated-or-unavailable-history\`. **DO** include branch name, observed tip SHA, disposition, ahead/behind counts, linked PRs and declared base refs. **DO** use branch + tip SHA + disposition as the evidence identity. **DO NOT** create tickets for clean/behind-only branches unless a later policy explicitly adds a reason.

Acceptance: same-tip reruns update the same open issue; a changed tip creates a new evidence epoch; malformed schema fails closed.

### DO-03 — Reuse QUE task-plane machinery
**DO** pass the intake items through existing QUE ranking, auto-claim, lease/reclaim, escalation and Desk surfaces. **DO NOT** introduce a second queue, scheduler, claim system, or rank algorithm. A claim is assignment only, never merge authorization.

Acceptance: intake issues carry existing QUE labels and are visible to existing feed/claim consumers without changing their contracts.

### DO-04 — Preserve authority boundaries
**DO** retain QDesk/Desk review, independent DoE verification, exact-head CI, branch protection and owner gates. **DO NOT** merge, close, push, retarget, or delete branches from BRR or QUE intake. Unknown remains unresolved; behind-only does not mean disposable.

Acceptance: tests prove no branch mutation API is called; promotion remains a separately authorized operation.

### DO-05 — Operate without manual dispatch
**DO** run the QDesk full-inventory/QUE-intake lane on its existing schedule. **DO** keep the standalone BRR workflow CI-only. **DO** coordinate the distinct Muse VM delta and Hark VM fallback lanes through FLY-050 and unified registry #5628. **DO NOT** add an unregistered schedule or workflow_dispatch trigger.

Acceptance: QDesk produces full inventory/QUE intake on its registered cadence; VM delta/fallback producers remain separate registered lanes; CI validates changes without becoming another production poller.

### DO-06 — Retain evidence and recover safely
**DO** retain JSON and Markdown inventory artifacts for 90 days. **DO** expose per-cycle intake outcomes in the QDesk job summary. **DO** defer on API rate limits and retry on the next scheduled cycle. **DO NOT** call queued, running, skipped, cancelled, or failed runs successful.

Acceptance: artifact upload is required; missing inventory fails before issue filing; rate-limit states are explicit.

## Disposition → QUE mapping

| BRR state | QUE action |
|---|---|
| ahead-only | review unique commits |
| diverged | higher-priority reconciliation |
| unresolved-local-ref | evidence recovery; promotion blocked |
| unrelated-or-unavailable-history | ancestry recovery; promotion blocked |
| identical / behind-only | inventory only; never auto-archive/delete |

The existing per-cycle issue cap remains in force. The complete inventory is retained even when some candidate issues are deferred; the next scheduled cycle reconsiders them.

## Operational graph

```text
QDesk 3h full census → BRR inventory → QUE intake → rank/claim/lease/escalation → separate promotion decision
Muse daily API delta → BRR delta registry → FLY-050 receipts
Hark daily fallback (skip if Muse published) → BRR delta registry → FLY-050 receipts
Repo-export daily lane → separate export watermark → 24h parity join
Unified registry #5628 + scheduler design FLY-045 → Dynamic RUN/SKIP/BACKOFF/RETRY/EXPEDITE

## State discipline

A plan is not an implementation. A commit is not runtime evidence. A queued or running workflow is not success. A green CI run is not permission to promote. Missing evidence is unknown, not zero. Every operational state claim must cite the exact PR, SHA, and workflow run that proves it.


## Latest published VM BRR artifact — 2026-12-15

[Registry](https://github.com/timerloggedout-spec/muse-vm-workspace-backup/blob/main/compute-exports/brr/2026-12-15/registry.json) · [Delta summary](https://github.com/timerloggedout-spec/muse-vm-workspace-backup/blob/main/compute-exports/brr/2026-12-15/delta-summary.json).

Generated 2026-12-15T14:19:55.635396Z against master SHA `66c852c3e9db5fc7e8584e4b5020d66d4ac20e1f`; 4,564 branches; 3,074 DIVERGED; 1,489 BEHIND; 1 IN_MASTER; 0 AHEAD/UNKNOWN; 46,901 stranded-ahead commits; method=API-compare-delta, explicitly `no local git`. This artifact does not establish live scheduler read-back, separate run/skip receipts, or 24-hour parity.
