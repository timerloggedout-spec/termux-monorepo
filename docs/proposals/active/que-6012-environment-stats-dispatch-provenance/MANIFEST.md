---
id: que-6012-environment-stats-dispatch-provenance
title: "Environment Stats page and dispatch-time provenance telemetry"
author: ChatGPT
posted_at: 2026-12-03
source: "QUE #6012"
status: executing
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
related_issues: [6012, 6010, 5584]
related_prs: [6028]
related_branches: [build/issue-6012]
gates_required: [repo-gate, termux-smoke, siglary-validator]
---

# MANIFEST — QUE #6012 Environment Stats + Dispatch Provenance

## Summary

Build a read-only Environment Stats Page from the Muse VM availability history and add an immutable dispatch-time provenance stamp to every build-dispatch execution. Preserve the existing DoE/3L0/Moneyball stamp lineage and disclose the pending fleet rename under QUE #5584.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| timerloggedout-spec | operator-authorizer | accepted | 2026-12-03 | Explicit task order in QUE #6012 |
| ChatGPT | author+executor | executing | 2026-12-03 | Implementation and validation |

## Review log

### 2026-12-03 — ChatGPT

- Disposition: executing
- Notes: PR #6028 opened; dispatch title/body fingerprints, reconciled context byte inventory, full v2 stamp validation with canonical DoE instance-key parity, dual-stamp artifact retention, replacement-event source attribution, and a 90-minute freshness gate are implemented. Runtime evidence gates remain active.


### 2026-12-03 — timerloggedout-spec

- Disposition: accepted
- Notes: Operator task order authorizes the scoped implementation in QUE #6012.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [x] PR #6028 opened
- [ ] Exact-head repo-gate, termux-smoke, and Siglary validation
- [ ] Dispatch artifact and fan-out read-back
- [ ] Pages deployment and route verification
- [ ] Close after all acceptance evidence lands

## Links

- ITEMS: ./ITEMS.md
- Source: QUE #6012
