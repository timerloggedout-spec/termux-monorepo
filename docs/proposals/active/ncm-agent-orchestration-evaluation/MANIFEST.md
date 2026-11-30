---
id: ncm-agent-orchestration-evaluation
title: "NCM bounded-artifact evaluation under ATES DoE/MVT"
author: ChatGPT
posted_at: 2026-11-30
source: source.md
status: draft
priority: P1
reviewers: []
related_prs: []
related_branches:
  - docs/ncm-doe-ates-evaluation
gates_required: [repo-gate, termux-smoke]
---

# MANIFEST — ncm-agent-orchestration-evaluation

## Summary

Evaluate Next-Concept Modeling (NCM) as an experimental generator for bounded text artifacts—summaries, structured plans, and review findings—using the repository's existing ATES DoE/MVT cohort manager, deterministic benchmark gates, trace schema, and promotion controls. Keep the orchestrator as the authority for cohort assignment, context admission, dispatch, and state; keep ATES as the evaluator and evidence reducer. This proposal authorizes research and isolated experiments only after the repository's review/acceptance process.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| ChatGPT | author | draft | 2026-11-30 | Initial design |
| timerloggedout-spec | operator-authorizer | requested | | Review scope and cohort contract |

## Review log

### 2026-11-30 — ChatGPT

- Disposition: commented
- Notes: Draft proposal created on an isolated documentation branch. DoE owns treatment/cohort design and assignment; ATES owns deterministic evaluation and reduction. No runtime routing or production behavior changes.

## Checklist (process)

- [ ] Registered in `docs/proposals/registry.yaml`
- [ ] ITEMS.md itemized
- [ ] At least one non-author review recorded
- [ ] Status → accepted before execution merges
- [ ] PRs cite `Implements: <ITEM-ID>`
- [ ] Gates green on merge
- [ ] Closed + moved to `closed/` when terminal

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
