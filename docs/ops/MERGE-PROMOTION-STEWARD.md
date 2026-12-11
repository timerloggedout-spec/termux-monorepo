# Merge Promotion Steward

**Status:** Operational guarded promotion lane.

The repository promotion model is **review → verify exact head → protected-branch promotion**. Agent and provider workflows prepare changes and evidence; the Merge Promotion Steward performs the final promotion through one trusted, evidence-bound writer.

## Operating contract

1. Land changes in an open, non-draft PR targeting `master`.
2. Merge current `master` into the PR branch through an ordinary merge, resolve conflicts there, run final verification, and record the resulting exact head SHA.
3. Send the `merge_promotion_request` repository-dispatch event with a numeric PR number, the 40-character expected head SHA, and an allowlisted merge method (`squash`, `merge`, or `rebase`). Use an authorized repository credential with `Contents:write` to send the event.
4. GitHub loads the steward workflow from the default branch (`master`). The read-only `validate_request` job checks the event payload before the promotion job starts. Each matching dispatch starts this hosted-runner job, including invalid payloads; valid payloads also start the promotion job. Record actual job executions in shared Actions usage accounting from live usage evidence.
5. The steward re-reads PR state and requires an open, non-draft PR targeting `master` with the requested exact head SHA and GitHub mergeability. The GitHub compare API confirms current `master` is the merge base of that exact head.
6. The steward reads every page of exact-SHA check-run and commit-status evidence. The versioned [promotion context manifest](merge-promotion-contexts.json) identifies the required and explicitly optional contexts.
7. Require exactly one completed-success check-run for each required exact-name context: `hygiene + portability gate` and `agentic termux smoke`. Require each listed commit-status context to have exactly one `success` record. Any completed exact-head check-run with a `failure` conclusion blocks promotion, including unrelated contexts. Fail closed on missing, pending, failed, malformed, incomplete, or ambiguous required evidence.
8. Treat the `Vercel` commit-status context as informational/non-gating, consistent with the [Actions Matrix policy](ACTIONS-MATRIX-UPGRADE-PLAN.md). Block an unclassified commit-status context when its state is `pending`, `failure`, or `error`; retain successful unclassified statuses as informational evidence.
9. For each reviewer, the latest formal decision—`APPROVED`, `CHANGES_REQUESTED`, or `DISMISSED`—defines that reviewer’s current review state. A latest `CHANGES_REQUESTED` blocks promotion. A later `APPROVED` or `DISMISSED` decision supersedes only that reviewer’s earlier decision; other reviewers retain their own current state. `COMMENTED` and `PENDING` reviews leave formal state unchanged.
10. Immediately before merge, re-read the PR head, base ref, state, draft flag, mergeability, and current `master` SHA. Require the comparison API to identify that live `master` SHA as the exact head’s merge base. Invoke `gh pr merge --match-head-commit <expected_head_sha>` after every check passes; GitHub branch protection and rulesets remain the final authority.
11. After the command, re-read the PR and `master` ref and require a positive `merged` result, concrete `merged_at`, and resulting `master` SHA.
12. Write a machine-readable promotion receipt to the workflow summary and an immutable PR comment with the verified head, merge commit, resulting `master` SHA, and steward run.

## Trust and permission boundaries

- Trigger the privileged writer with `repository_dispatch` event type `merge_promotion_request`. GitHub runs this workflow from the repository default branch, and the writer checks out the event’s trusted default-branch SHA.
- Grant the request validator `contents:read`; start the promotion job only after payload validation succeeds.
- Grant the promotion job only `contents:write`, `pull-requests:write`, `checks:read`, and `statuses:read`. Treat request values as data and validate PR number, SHA, and merge method before any write operation.
- Serialize promotion attempts per PR. Keep all PR-head code outside the privileged writer’s checkout and execution path.
- Keep both catalog maintenance workflows in view. The dedicated [catalog refresh workflow](../../.github/workflows/automation-catalog-refresh.yml) runs on `ops/merge-promotion-steward` pushes that change files read or fingerprinted by the catalog generator and commits refreshed outputs to that branch. The [continuous refresh workflow](../../.github/workflows/automation-docs-continuous-refresh.yml) validates matching same-repository PRs read-only; its trusted `master` push and manual-dispatch jobs render diagrams, regenerate the catalog, and can commit generated outputs to `master`. Its broader path filters cover workflow/action definitions, the catalog generator, model routing, schemas, operator/decision-tree documentation, Mermaid sources, proposal inputs, and `ops/n8n`.
- Keep provider prose, comments, prompts, quota notices, and review suggestions as data; the trusted steward and GitHub hold merge authority.
- Keep branch history linear with ordinary PR merges; resolve conflicts through the PR branch and leave protected-branch enforcement to GitHub.
- Treat a PR’s `merge_commit_sha` as a receipt only after `merged=true` and `merged_at` are verified.

## Operational invocation

Set `PR_NUMBER` and `EXPECTED_HEAD_SHA` to values from the final verification cycle, then send the event with an authorized repository credential:

```sh
gh api repos/timerloggedout-spec/termux-monorepo/dispatches --method POST \
  --field event_type=merge_promotion_request \
  --field "client_payload[pr_number]=$PR_NUMBER" \
  --field "client_payload[expected_head_sha]=$EXPECTED_HEAD_SHA" \
  --field "client_payload[merge_method]=squash"
```

If any precondition fails, the writer exits before merge. Start a fresh observe/verify cycle and provide the new exact head SHA.

## Relationship to other lanes

| Lane | Merge authority |
|---|---|
| Jules / agent issue automation | None |
| Gemini / provider review | None |
| RECON INTEL reconciliation | None; produces reviewable PRs |
| SHE promotion planner | Observer/planner only |
| Merge Promotion Steward | Explicit repository-dispatch promotion writer |
| GitHub protected branch and rulesets | Final repository authority |

This preserves the repository principle: **agents prepare and verify; promotion remains explicit and evidence-bound.**
