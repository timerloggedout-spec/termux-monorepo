---
id: linear-feedback-issue-rotation
title: Free-tier Linear feedback intake with per-PR rollups and 250-issue rotation
author: Cue
posted_at: 2026-12-10
source: source.md
status: executing
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
  - id: Cue
    role: author+executor
    status: executing
related_prs: []
related_branches:
  - cue/sie-paper2code-integration-20261210
gates_required:
  - proposal-lifecycle
  - repo-gate
  - termux-smoke
---

# MANIFEST — linear-feedback-issue-rotation

## Summary

Replace per-event Linear parent-plus-subtask creation with one stable rollup issue per pull request, idempotent feedback comments, an explicit 250 non-archived issue ceiling, managed completed-issue rotation, and a durable GitHub pending queue. Preserve every legacy Linear issue state for owner review.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| timerloggedout-spec | operator-authorizer | accepted | 2026-12-10 | Direct owner request authorizes the workflow rewrite and capacity rotation; legacy issue-state changes remain review-gated. |
| Cue | author+executor | executing | 2026-12-10 | Implement and validate on the current work branch. |

## Review log

### 2026-12-10 — timerloggedout-spec

- Disposition: accepted
- Notes: Rewrite the existing feedback-to-Linear workflow and reuse the Free-plan 250-issue ceiling through rotation. Review existing issue-state changes separately before applying them.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [x] At least one non-author review recorded
- [ ] Status → accepted before execution merges
- [ ] PRs cite `Implements: LFR-001`
- [ ] Gates green on merge
- [ ] Closed + moved to `closed/` when terminal

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
