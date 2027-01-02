# Source — Linear feedback issue rotation

## Owner direction

Rewrite the feedback-to-Linear integration from the beginning, evaluate the existing implementation, and use the Linear Free-plan 250-issue ceiling as a rotating capacity pool.

## Verified repository and workspace evidence

- Existing workflow: `.github/workflows/agent-feedback-linear-sync.yml` creates a parent issue and a new child issue for each accepted bot review event, then handles a usage-limit error by warning and skipping the event.
- Connected workspace: `termux-monorepo_linear` — <https://linear.app/termux-monorepo-linear>.
- The read-only Linear issue listing returned 250 non-archived issue IDs on its first page and `hasNextPage: true`; the workspace has at least 251 non-archived issues.
- The read-only `agent-feedback` + `completed` query returned zero issues. A read-only Triage sample showed 50 bot-feedback items, including parent rollups and duplicate per-event children.
- Linear's official billing guide states that workspaces over 250 issues cannot create new issues: <https://linear.app/docs/billing-and-plans>.
- Linear's official archive guide documents issue archives, activity retention, and restoration: <https://linear.app/docs/delete-archive-issues>.

## Authority boundary

The owner authorized the code rewrite and a future rotation policy for issues created by the rewritten integration. Existing legacy Linear issues remain unchanged; the owner reviews any specific legacy close or archive candidates before action.

## Candidate implementation and validation

- Replaced per-event parent-plus-child issue creation with a durable GitHub issue queue (`linear-feedback-pending`) and one same-PR Linear rollup with idempotent event comments.
- The serialized drain counts all non-archived workspace issues, preserves capacity-blocked events, and retries on a six-hour schedule. New managed rollups are completed only after their PR is verified merged; rotation archives only managed, completed, merged leaf rollups. Legacy same-PR rollups may receive comments, remain unmarked as integration-managed, and retain their existing status and archive state.
- Queue processing accepts only workflow-authored queue issues, validates the repository/event/PR identity, and keeps provider feedback quoted as source data. Archive candidates with sub-issues are excluded from rotation.
- Validation passed: `pytest -q tests/test_linear_feedback_sync.py tests/test_agent_review_auto_jules_contract.py` (12 tests); `actionlint` on the rewritten workflow; YAML parse; `python3 scripts/proposals/validate_registry.py`; `python3 scripts/ci/repo_gate.py --base origin/master`; `python3 scripts/ci/termux_smoke.py --light`; and `git diff --check`.
- Preserve all legacy Linear issue states and keep the live workspace read-only throughout this proposal. The workspace remains above the 250 active-issue ceiling; the read-only audit found zero eligible managed rollups, so events needing a new Linear issue remain queued until managed capacity exists or the owner approves specific legacy state changes.
