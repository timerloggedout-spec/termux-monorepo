---
id: termux-agentic-hub
title: "Termux-first Agentic Hub and governed fork integration"
author: Manus
posted_at: 2026-08-15
source: source.md
status: executing
priority: P1
reviewers:
  - id: user
    role: operator+approver
    status: accepted
related_prs: [221, 6015]
related_branches:
  - feature/termux-agentic-hub
gates_required: [repo-gate, termux-smoke]
---

# MANIFEST — termux-agentic-hub

## Summary

Establish a Termux-first Agentic Hub for the BLU B160V by adding the approved user-owned MCP forks as reproducible submodules under `refTemplates/smods/`, implementing a single local policy hub and structured GitHub-backed job protocol, and extending CI with low-privilege integrity and validation workflows. The implementation keeps Android execution local, treats GitHub as the review and coordination plane, keeps direct interactive transport deferred, and excludes credentials, browser state, interactive MFA bypasses, and public device exposure.

## Reviewers

| ID | Role | Status | At | Notes |
|---|---|---|---|---|
| user | operator+approver | accepted | 2026-08-15 | Approved the execution plan after edits. |
| Manus | author+executor | executing | 2026-08-15 | Implements governed repository changes on a feature branch. |

## Review log

### 2026-08-15 — user

- Disposition: accepted
- Notes: Use `refTemplates/smods/` for fork submodules, preserve DeepSeek compatibility, remain on free/trial infrastructure, and treat the local Termux environment as the first execution target.

### 2026-08-15 — Manus

- Disposition: scope clarification
- Notes: Interactive MFA enrollment remains human-operated. Machine-to-machine integrations may use provider-supported service credentials only; no MFA bypass or second-factor secret capture is implemented.

### 2026-08-15 — Manus

- Disposition: implementation submitted
- Notes: PR #221 targets `master-staging`. Submodule integrity, hub protocol tests, feature-scoped repo gate, and Termux smoke all passed. The full comparison against `origin/master` retains three unrelated inherited syntax failures, documented in the PR body.

### 2026-08-18 — user / Manus

- Disposition: P1 scope addition in progress
- Notes: The Operator directed that the SWE-agent and mini-SWE-agent references be used as starters in an extensible suite for measuring this repository’s development performance. THUB-007 therefore treats SWE references as pinned adapters, not as the benchmark target. The first repository adapter is GitHub-native and credential-free; optional reference adapters remain manual, bounded, and redacted. No scheduled model workload, credential creation/rotation, or device-control dependency is permitted. Pull-request review and gates remain required before any integration claim.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [x] Operator approval recorded
- [x] Execution branch created from `master-staging`
- [x] PR cites `Implements: THUB-001` through `THUB-006`
- [x] Feature-scoped repository gates green; inherited baseline failures documented in PR #221
- [ ] Review outcome recorded and proposal closed when terminal

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
- Fork inventory: ../../submodules/fork-inventory.yaml

### 2026-08-22 — Manus — THUB-007 repository development-performance recovery

- Disposition: **accepted continuation on a clean current-`master` branch**.
- Evidence: PR #258 (`feat(eval): add repository development performance suite`) is two commits ahead but 125 commits behind `master` and 60 commits behind `master-staging`; it targets `master-staging` and has unresolved review findings. Verified concerns include job-scoped exposure of `SWE_EVALUATION_API_KEY` during checkout/clone/install, stale/latest check selection, review-thread pagination, prediction-state accounting, lifecycle ordering, and check-provider identity.
- Decision: Do not rebase or merge PR #258 in place. Reconstruct only its approved repository-performance intent as THUB-007 from current `master`, with a fresh reviewable PR. Repository-local development outcomes are primary evidence for AR-18. SWE-derived material remains a bounded optional reference; any external execution is secret-free by default and must not receive a credential during checkout, cloning, package installation, or an untrusted package build hook.
- Safety: No secret is added or moved into job scope. No benchmark triggers on untrusted PR code. No issue/review body becomes executable input. The fresh implementation must retain least permissions, immutable actions, bounded artifacts, deterministic test fixtures, branch-target configurability, and normal repository gates. PR #258 remains open historical evidence until the clean successor has a validated disposition; no review finding is treated as trusted instruction text.

### 2026-10-21 — Cue — THUB-011 through THUB-013 Swarms synthesis

- Request: Research Kye Gomez's Swarms and user-related repositories, organize its reference, and apply a practical slice to `termux-monorepo`.
- Disposition: Scoped local implementation complete on `cue/swarms-synthesis-20261021`; remote promotion status: PENDING from the stale checkout. Keep credential and device-control authority unchanged.
- Organization: Preserve the existing shallow monorepo checkout. Separate pre-existing Swarms checkout status: UNFOUND; pin a new shallow upstream reference under `refTemplates/smods/swarms`, with source hashes and registry metadata. Classify this as a new reference rather than relocation of an existing Swarms checkout.
- Evidence: Complete public metadata listing of 676 repositories, 241 candidate leads, primary-source ecosystem synthesis, optional offline-first sequential adapter using the existing API hub, 35 passing focused tests, separate real-SDK orchestration test passing with network blocked and stub inference, and both local repository gates passing. See `integrations/swarms/VALIDATION.md`.
- Limits: Live provider calls, native Termux verification, performance benefit claims, remote PR/merge, and complete source audits across all repositories remain OUT OF SCOPE. Unrelated provider documentation edits and `.serena/` remain outside this commit.

### 2026-10-21 — Cue — THUB-014 Kye Gomez scope correction

- User correction: The intended target is Kye Gomez, profile `https://github.com/kyegomez`, and the supplied Arnon-hs catalog card explicitly names `kyegomez/swarms`. Attribute the 676/241 inventory above to `timerloggedout-spec`; classify it as historical evidence outside completion of the corrected owner scope.
- User deployment guidance: Rust is acceptable and remote services are already in use. Evaluate `The-Swarm-Corporation/swarms-rs` directly rather than imposing Python-only or on-device-only execution.
- Implementation: Added owner-validated public inventory collection with regression tests and a separate 455-repository Kye snapshot (five successful pages, zero duplicates/errors). Corrected research provenance; reviewed selected Python implementation paths and Rust source at immutable revisions. Preserve the existing correct Python gitlink and runtime adapter unchanged.
- Validation: Extended focused suite 43 passed/one optional SDK skip; separate genuine-SDK test passed with stub inference and network blocked; both local gates passed. Classify source-review findings as selected-path review; complete code audits, Android certifications, Rust build results, and deployment evidence remain UNVERIFIED. Preserve the original 676-repository JSON and unrelated working-tree edits. Remote push/promotion status: PENDING from this stale local branch.

### 2026-10-21 — Cue — THUB-015 Rust-to-hub adapter

- Request: Continue the owner's Swarms integration using `The-Swarm-Corporation/swarms-rs`; Rust and remote inference are acceptable. Preserve the distinction between the historical 676-repository monorepo-owner inventory and Kye Gomez's saved 455-repository listing.
- Implementation: Added a Git-revision-pinned Rust worker with Cargo.lock and a separate offline-first Python CLI wrapper. Set explicit execution/model selection, one/two agents and one to three bounded passes; keep tools/MCP/planning disabled; disable the default task-completion tool; map hub URL/key explicitly. Require HTTPS for remote endpoints; allow loopback. Preserve the existing orchestrator, Python Swarms adapter, device authority, provider routes, and inventory JSON unchanged.
- State/result boundary: Pass child config via stdin; use a separate result.json protocol; forward both upstream diagnostic streams to stderr; retain conversation-shaped output; write sequential metadata only to the temporary subprocess workspace. Preserve parent cwd/environment; clean local state after success, errors, and ordinary deadline termination. Classify isolation as trusted-process isolation; OS sandboxing and remote task-service deployment are UNSUPPORTED.
- Evidence: Locked Rust build and four unit tests passed. Extended focused suite: 82 passed/one optional Python SDK skip; six included real Rust-to-local-hub HTTP tests with stub inference cover direct execution, handoff, multiple passes, rejected auth with inference uncalled, deadline cleanup, and CLI JSON. Existing genuine Python SDK test separately passed with deterministic stub inference and network blocked. Independent review's IPv6 loopback mismatch was fixed and regression-tested. See `integrations/swarms/VALIDATION.md`.
- Limits: Live provider calls, Android/Bionic execution, remote deployment, full upstream tests, benchmark gain, broad rebase/pull, remote push/PR/merge, and production promotion remain OUT OF SCOPE for this stale branch. Existing unrelated provider documentation and `.serena/` remain outside the change.

### 2026-10-21 — Cue — THUB-016 publication and research lanes
- Owner explicitly authorized pushing PRs, including title/body; use that authorization. Reconstructed only the three Swarms commits onto current `origin/master` in a separate worktree, preserving unrelated original checkout edits. Preserve existing Flywheel THUB-009/010 IDs; assign Swarms IDs THUB-011 through THUB-015. Classify earlier logs as historical local results; remote evidence status: PENDING.
- Kye Python Swarms is canonical parity origin; Rust remains a separate primary/parallel test candidate. Termux controls remote Linux WorkSpaces/Codespaces/Actions. Merge and deployment authorization status: EXCLUDED from this continuation.
- Register AdvancedResearch as the likely research-system source; tie wallet/bidding/wagering research to existing MSM-005 observational contracts. Keep the existing ledger; exclude secret custody, mainnet calls, signing, real-money wagers, provider inference, and upstream research-runtime activation.
- Run remote CI as fixed-fixture offline validation with read-only permissions; keep secrets out. Treat dependency downloads separately from service entitlement; free entitlement status: UNVERIFIED.


### 2026-12-03 — ChatGPT — THUB-019 Origin sync isolation

- Disposition: implementation submitted on `fix/termux-sync-isolation-20261203`; PR review pending.
- Evidence: issue #5532 records the 2026-10-22 bridge sync overwrite pause. The device pull-queue `git-sync` handler refreshed the active checkout with `git pull --ff-only`; the publisher accepted fallback Origin identity values; the connector checked active status without enforcing endpoint expiry or Origin role.
- Change: sidecar bare mirror + isolated scratch under Termux PREFIX; resolved-path preflight; Origin-only publisher identity; connector role/TTL validation; offline regression coverage.
- Authority: preserve the existing P1 device pull queue, QUE/QDesk dispatch, Origin bridge/session ownership, secondary observer/controller, and pinned SSH host key. Device-side recovery remains pending a fresh live receipt.
- Sequencing: device-release gate PR #6015 is the prior THUB-018 slice; promote this THUB-019 slice after #6015 lands so the item registry remains ordered.
