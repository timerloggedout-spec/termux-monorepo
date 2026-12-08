---
id: visual-artifact-workflow
title: "Cross-lane Visual Artifact Workflow — staged production, human review, QA, and reusable lessons"
author: ChatGPT
posted_at: 2026-12-04
source: source.md
status: in_review
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: requested
related_prs:
  - 6045
related_branches:
  - feat/visual-artifact-workflow-20261204
gates_required:
  - proposal-lifecycle
  - repo-gate
  - termux-smoke
---

# MANIFEST — visual-artifact-workflow

## Summary

Adapt the staged, evidence-backed production methodology demonstrated by Radiance Fields' Gaussian-splat walkthrough skill into a reusable repository skill and lane-specific integration guidance for Reverse Engineering, Game Development, and Certifications. Preserve each lane's authority, source-of-truth records, QA ownership, licensing, and promotion gates.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| timerloggedout-spec | operator-authorizer | requested | 2026-12-04 | Review cross-lane scope and acceptance criteria |
| ChatGPT | author+executor | executing | 2026-12-04 | Prepared source harvest, skill, and lane integration draft |

## Review log

### 2026-12-04 — ChatGPT

- Disposition: posted for review
- Notes: Source video and upstream skill inspected. Documentation and skill changes are proposed on a feature branch; promotion remains governed by review and repository gates.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [ ] At least one non-author review recorded
- [ ] Status → accepted before execution merges
- [ ] PRs cite `Implements: VAW-01`
- [ ] Gates green on merge
- [ ] Closed + moved to `closed/` when terminal

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
