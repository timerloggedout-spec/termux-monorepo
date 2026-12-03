---
id: que-execution-route-schema
title: "QUE execution-route completion schema and validator"
author: ChatGPT
posted_at: 2026-12-03
source: issue-6010
status: executing
priority: P1
reviewers:
  - timerloggedout-spec
related_prs:
  - 6032
related_branches:
  - feat/que-6010-execution-route-schema
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — que-execution-route-schema

## Summary

Make QUE completion evidence route-aware. COMPLETE requires a provider/model identity, GitHub Actions workflow run IDs, the provider-actions route class, and a pre-flight headroom stamp captured before dispatch and bound to the selected arm. Seat-executed work is classified as DEVIATION.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| timerloggedout-spec | operator-authorizer | requested | 2026-12-03 | Issue #6010 |

## Review log

### 2026-12-03 — ChatGPT

- Disposition: posted
- Notes: Schema, stdlib validator, fixtures, and tests prepared for review.

## Checklist (process)

- [x] ITEMS.md itemized
- [x] Registered in docs/proposals/registry.yaml
- [ ] At least one non-author review recorded
- [ ] Status → accepted before execution merges
- [x] PR cites Implements: QER-001
- [ ] Gates green on merge
- [ ] Closed + moved to closed/ when terminal

## Links

- ITEMS: ./ITEMS.md
- Source: https://github.com/timerloggedout-spec/termux-monorepo/issues/6010
