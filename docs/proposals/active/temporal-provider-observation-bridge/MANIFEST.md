---
id: temporal-provider-observation-bridge
title: "Temporal × provider catalogue × DoE × ATES execution evidence bridge"
author: ChatGPT
posted_at: 2026-12-04
source: source.md
status: executing
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
  - id: ChatGPT
    role: author-executor
    status: executing
related_issues:
  - 5632
related_prs: []
related_branches:
  - feat/temporal-provider-observation-bridge-20261204
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — temporal-provider-observation-bridge

## Summary

Connect the canonical provider catalogue, Temporal execution plane, DoE attribution, and ATES/WTCV measurement through one versioned, privacy-safe evidence envelope. Preserve each system's ownership, source authority, null semantics, and promotion gates.

## Architecture

Provider catalogue and admission → Temporal Workflow/Activity → provider invocation → canonical execution envelope → DoE attribution and ATES/WTCV reducers → existing results projections and SHE consumers.

## Review log

### 2026-12-04 — timerloggedout-spec

- Disposition: accepted
- Notes: Operator authorized continued implementation and per-step commit/push cadence in this conversation.

## Checklist

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [x] Operator authorization recorded
- [x] Temporal observation Activity and fixture workflow smoke implemented
- [x] Admission-gated native provider invocation Activity and preflight workflow smoke implemented
- [x] Bounded provider invocation client and per-workflow worker implemented
- [x] Temporal observation JSONL adapter for existing util-1 DoE auditor
- [x] Provider-to-ATES tool-call projection and closed JSONL reducer CLI
- [ ] First admitted public provider invocation and downstream DoE/ATES receipt verified
- [ ] QUE/VM producer and scheduled-lane receipts verified
- [ ] Repo gate, Siglary validator, and Termux smoke green on exact candidate SHA
- [ ] PR merged after exact-head evidence

## Links

- Governing task: [Issue #5632](https://github.com/timerloggedout-spec/termux-monorepo/issues/5632)
- Source: ./source.md
- Items: ./ITEMS.md
