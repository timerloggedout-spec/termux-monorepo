# Merge Promotion Steward

**Status:** Operational guarded promotion lane.

The repository's merge model is **review → verify exact head → protected-branch promotion**. Agent and provider workflows may prepare changes and evidence, but they do not receive general merge authority. The Merge Promotion Steward makes the final promotion path executable without turning PR events or untrusted PR code into an automatic writer.

## Operating contract

1. Work lands in an open, non-draft PR targeting `master`.
2. An operator observes the exact PR head SHA after the final verification cycle.
3. The operator manually dispatches **Merge Promotion Steward** with the PR number and that exact SHA.
4. The steward re-reads the PR and refuses promotion if the PR is closed, draft, not based on `master`, has moved to another SHA, or is reported unmergeable.
5. The steward re-reads check-runs for the exact SHA. Any completed `failure`, `timed_out`, or `action_required` result blocks promotion. The `hygiene + portability gate` and `termux smoke` checks must be successful.
6. For each reviewer, the latest formal decision—`APPROVED`, `CHANGES_REQUESTED`, or `DISMISSED`—defines that reviewer’s current review state. A latest `CHANGES_REQUESTED` blocks promotion. A later `APPROVED` or `DISMISSED` decision supersedes only that reviewer’s earlier decision; other reviewers retain their own current state. `COMMENTED` and `PENDING` reviews leave formal state unchanged.
7. GitHub remains the final protected-branch authority: `gh pr merge --match-head-commit <expected_head_sha>` is invoked only after the preceding checks pass, and GitHub can still reject the merge if the head changes before promotion.
8. After the command, the steward re-reads the PR and `master` ref and requires a positive `merged` result plus a concrete `merged_at` and resulting `master` SHA.
9. A machine-readable promotion receipt is written to the workflow summary and an immutable PR comment records the verified head, merge commit, resulting `master` SHA, and steward run.

## Safety boundaries

- The **merge writer** is reachable only through explicit `workflow_dispatch`; PR lifecycle events cannot invoke it.
- The workflow does not checkout or execute PR head code in the promotion job.
- The exact expected head SHA is mandatory, is checked immediately before merge, and is bound to the merge command with `--match-head-commit`.
- Concurrency is serialized per PR so two promotion attempts cannot run concurrently through this workflow.
- Provider prose, comments, prompts, quota notices, and review suggestions are data; they do not grant merge authority.
- A cancelled optional workflow is not converted into a false failure or false success. Protected-branch policy remains authoritative for required checks.
- The workflow never force-pushes, rewrites history, synthesizes conflict resolution, or merges a non-`master` PR.
- The same workflow has a narrow branch-only push trigger solely to refresh generated automation documentation; that path has `promote` explicitly disabled and cannot merge.
- A PR's `merge_commit_sha` is treated as a receipt only after `merged=true` and `merged_at` are verified; it is never used as advance evidence of a merge.

## Operational invocation

From the repository Actions UI, run **Merge Promotion Steward** and provide:

- `pr_number`: the PR to promote
- `expected_head_sha`: the exact SHA observed during the final verification cycle
- `merge_method`: normally `squash`

If any precondition fails, the steward stops without writing a merge. Start a fresh observe/verify cycle rather than reusing an old SHA.

## Relationship to other lanes

| Lane | Merge authority |
|---|---|
| Jules / agent issue automation | None |
| Gemini / provider review | None |
| RECON INTEL reconciliation | None; produces reviewable PRs |
| SHE promotion planner | Observer/planner only |
| Merge Promotion Steward | Explicitly dispatched final promotion writer |
| GitHub protected branch | Final repository authority |

This preserves the repository's existing principle: **agents can prepare and verify; promotion is an explicit, evidence-bound operation.**
