---
id: adaptive-thinking-style-orchestration
title: "Adaptive Thinking-Style Orchestration — versioned profiles, DoE tournament, and Brain Strategy integration"
author: ChatGPT
posted_at: 2026-12-03
source: "Project conversation synthesis; repository Brain/DoE/ATES/QUE contracts; QUE #5584 DOE-NAME tournament precedent"
status: accepted
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: accepted
  - id: ChatGPT
    role: author+executor
    status: complete
related_issues: [5584]
related_prs: [6033, 6037, 6039]
related_branches: [feat/adaptive-thinking-style-orchestration-20261203-r3, feat/tso002-brain-strategy-adapter-20261203]
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — adaptive-thinking-style-orchestration

## Summary

Define a repository-native, evidence-backed reasoning-strategy layer. Thinking styles are composable treatments; profiles are versioned compositions; adaptive selection is a preregistered manager policy; providers/models remain executor identity. A three-round DoE/MVT tournament compares at least three profiles with per-arm receipts, blind weighted ballots, uncertainty, preserved disagreement, and explicit owner promotion.

## Non-negotiable boundaries

- Brain remains provider-neutral and non-executing.
- QUE/QDesk owns admission and lifecycle.
- DoE owns design and analysis; MVT owns assignment and canonical per-run EXPERIMENT records; ATES remains the execution harness.
- Existing EXPERIMENT, ATES, MVT, DoE, SHE, Moneyball/3L0, and provider-routing contracts remain canonical.
- Raw prompts, completions, hidden reasoning traces, raw tool payloads, secrets, and private session content remain outside tournament evidence.
- Preserve runtime route, quota, admission, queue-rank, and policy behavior throughout this increment.
- Promotion remains an explicit owner decision.

## Review log

### 2026-12-03 — timerloggedout-spec

- Disposition: accepted
- Notes: Operator instruction authorizes the high-detail report, proposal registration, bounded documentation/schema implementation, and FLY-021 filing. Acceptance covers TSO-001; TSO-002 through TSO-004 retain their proposed status pending domain-owner review.

### 2026-12-03 — merge receipt

- Disposition: complete
- PR: #6033
- Production commit: `97be5ffcb023146b46cd63f47e188b046ea34f2b`
- Evidence: exact-head repo gate, DO-statement style, proposal-lifecycle, Flywheel adapter validation, Termux smoke, repository development evaluation, orchestration regression guard, PR scope guard, PR production ledger, and sweep accountability completed successfully.
- Scope: TSO-001 documentation/schema increment merged to `master`; TSO-002 through TSO-004 remain proposed.

### 2026-12-03 — TSO-002 adapter candidate

- Disposition: submitted as draft PR #6039 for owner review; TSO-002 remains proposed.
- Implementation: pure Strategy-stage profile resolver, exact profile-version matching, task-class validation, bounded composition, deterministic baseline fallback, and typed metadata.
- Evidence: `https://github.com/timerloggedout-spec/termux-monorepo/pull/6039` at head `5a6ab1b8a64f8a07e2fe38987010e51115793edf`.
- Required review: Brain, QUE/QDesk, DoE, Routing, and Linguist owners.
- Device availability: independent gate for device-bound work; pure Brain crate checks remain device-independent.

## Canonical dependencies

- `CLAUDE.md`, `docs/proposals/registry.yaml`, `docs/proposals/PROCESS.md`
- `docs/icm/objects/operations/brain-kernel.md` and `brain/README.md`
- `docs/ops/DOE-TAXONOMY.md`
- `docs/ops/MVT-DOE-ATES-SEPARATION.md`
- `docs/ops/MVT-ATES-SCORING-INTAKE.md`
- `docs/ops/GVS5H-DOE-POOL-TOURNAMENT-INTEGRATION.md`
- `docs/ops/THINKING-STYLE-ORCHESTRATION.md`
- `docs/ops/THINKING-STYLE-TOURNAMENT.schema.json`
- FLY-021 — GVS5H DoE Routing Arena
- QUE #5584 — DOE-NAME tournament

## Promotion

The documentation/schema increment is eligible for merge after proposal validation, JSON syntax validation, Siglary validation, repo gate, Termux smoke, exact-head Actions, and review disposition. Runtime profile selection and live tournament execution require separate owner-reviewed items, a frozen preregistered cohort, complete per-arm receipts, three completed rounds, uncertainty-aware scoring, and an explicit recorded decision.
