---
id: master-staging-reconciliation
title: "Master-staging reconciliation and scope-aware Termux validation"
author: ChatGPT
posted_at: 2026-11-29
source: source.md
status: executing
priority: P0
reviewers:
  - id: timerloggedout-spec
    role: operator+approver
    status: accepted
  - id: ChatGPT
    role: author+executor
    status: executing
related_prs: [5844]
related_branches:
  - master-staging
  - termux-smoke
  - reconcile/master-staging-current-20261129
gates_required:
  - repo-gate
  - termux-smoke
---

# Master-staging reconciliation

## Objective

Extract valid staging-only work onto canonical `master` through bounded, evidence-backed, independently reviewable changes. Scope Termux runtime validation to Termux runtime and device operations.

## Authority and source refs

- Canonical integration branch: `master`
- Candidate source branch: `master-staging`
- Separate Termux runtime source lane: `termux-smoke`
- Prior reconciliation PR: #5844 — stale candidate; retain as evidence and repair source.
- Operator directive: 2026-11-24, recorded in the prior reconciliation proposal branch.

## Operating controls

- Preserve every source branch and commit identity during extraction.
- Classify each staging workstream as represented, extractable, superseded, blocked, or pending evidence.
- Integrate coherent workstreams through fresh current-master branches and reviewable PRs.
- Require `repo-gate` for repository changes.
- Require `termux-smoke` for Termux runtime, Android device, and Termux operational changes.
- Keep quota, provider, general CI, and repository governance tests in their owning workflows.
- Bind every validation receipt to the exact candidate SHA.
- Preserve the 56 staging-only commits as extraction sources; keep the divergent histories intact.

## Review log

### 2026-11-24 — Operator directive (carried forward)

- Disposition: accepted
- Evidence: prior proposal manifest on PR #5844 head `f64dada2de7fc1075f9e7ca627534d75dbc227c2`
- Notes: Reconcile `master-staging` with `master`; scope Termux smoke to Termux-related operations.

### 2026-11-29 — Reconciliation refresh

- Disposition: executing
- Evidence: [current reconciliation ledger](../../../ops/MASTER-STAGING-RECONCILIATION-2026-11-29.md)
- Notes: Refreshed branch ancestry, source SHAs, open staging PR inventory, and prior PR review findings. Current-master extraction remains the integration method.

## Checklist

- [x] Register proposal in `docs/proposals/registry.yaml`
- [x] Itemize work in ITEMS.md
- [ ] Complete current-master baseline and source-ref inventory
- [ ] Correct scope-aware validation and promotion consumers
- [ ] Separate bucket-headroom contract workflow
- [ ] Extract each remaining staging workstream through a focused PR
- [ ] Validate exact candidate SHA with applicable gates and tests
- [ ] Record promotion evidence and terminal item outcomes

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
- Ledger: ../../../ops/MASTER-STAGING-RECONCILIATION-2026-11-29.md
- Prior PR: https://github.com/timerloggedout-spec/termux-monorepo/pull/5844
