---
id: agent-lifecycle-control-plane
title: "Agent Lifecycle Control Plane — normalized hooks, deterministic policy, HOTL autonomous execution, and typed tool recovery"
author: ChatGPT
posted_at: 2026-11-30
source: "Operator request; Kiro Hooks, MCP tool error handling, Coding Agent Guide lifecycle policy"
status: posted
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: requested
related_issues: []
related_prs: [5981]
related_branches:
  - proposal/agent-lifecycle-control-plane
gates_required: [proposal-lifecycle, repo-gate, termux-smoke]
---

# MANIFEST — agent-lifecycle-control-plane

## Summary

Adapt three external patterns into the existing Agent Evidence Substrate:

1. Event-driven lifecycle hooks across IDE, CLI, local, and cloud agent surfaces.
2. Deterministic policy decisions before consequential tool actions, with bounded post-action verification.
3. MCP-compatible typed tool failures that give agents explicit recovery guidance.
4. HOTL (Human-Out-of-the-Loop) autonomous execution with a graduated agent-only E0–E2 escalation ladder; invoke HITL at E3 only for reserved human authority or exceptional unresolved risk.

The local architecture uses one normalized lifecycle contract and runtime-specific adapters. Existing repository JSONL/receipts, MCP admission evidence, Action→Effect records, ATES, provenance, and repository gates remain the owners of evidence, authorization, outcomes, and promotion. Escalation is a projection over canonical receipts, not a parallel event store.

## Source record

- Kiro Hooks: https://kiro.dev/docs/hooks/
- Kiro hook triggers: https://kiro.dev/docs/hooks/types/
- Kiro hook actions: https://kiro.dev/docs/hooks/actions/
- CertSafari, MCP Tool Errors: https://www.certsafari.com/anthropic/claude-certified-architect-foundations/learn/mcp-tool-errors-iserror-vs-protocol-errors
- Coding Agent Guide: https://codingagentguide.com/posts/coding-agent-lifecycle-hooks-policy-enforcement/

Observed source dates: Kiro docs crawled 2026-11-30; CertSafari lesson published 2026-10-20, docs checked 2026-10-14; Coding Agent Guide published/reviewed 2026-09-01.

## Canonical dependencies

- `docs/ops/AGENT-EVIDENCE-SUBSTRATE.md`
- `docs/ops/AGENT-THROUGHPUT-EVENT.schema.json`
- `docs/ops/AGENT-THROUGHPUT-METRICS.md`
- `docs/ops/MCP-ADMISSION-EVIDENCE.schema.json`
- `docs/ops/AGENT-TEAM-ORCHESTRATION.md`
- `docs/ops/CONTINUOUS-IMPROVEMENT-POLICY.md`
- `docs/proposals/PROCESS.md` and `docs/proposals/AGENTIC-PERMISSIONS.md`
- Existing OPS-EVENT HITL control plane proposal: `docs/proposals/active/ops-hitl-control-plane/MANIFEST.md`
- Escalation record contract: `docs/proposals/active/agent-lifecycle-control-plane/agent.escalation.v1.schema.json`

## Adoption boundary

This PR is proposal and contract design only. It registers the architecture and acceptance work. Runtime hook installation, workflow mutation, tool interception, policy enforcement, credential changes, and automatic remediation require accepted item scope and the applicable human/operator authority.

## Non-negotiable invariants

- HOTL means humans remain outside routine run-time execution, monitoring, review, and approval; agents execute within a pre-authorized policy envelope.
- E0 self-recovery, E1 specialist-agent review, and E2 supervisor-agent/automated-queue escalation are agent-only routes and precede E3 HITL unless policy reserves a decision to a named human authority.
- E3 HITL is an exceptional authorization gate; E4 preserves deny/abort/safe hold when authority or safe resumption is unavailable.
- Humans define policy and authority outside routine runs; an out-of-band emergency stop can halt execution but cannot authorize resumption.
- Human decisions are evaluated by authenticated role, scope, evidence, and decision rights; technical claims remain subject to reproducible validation.
- Human preference and risk acceptance remain distinct from technical correctness and authorization.
- Deterministic command hooks enforce hard policy; prompt hooks provide context and judgment.
- Runtime adapters translate native event names and payloads into one versioned repository event contract.
- Destructive and credential-bearing operations fail closed at the strongest available runtime/permission boundary.
- Advisory telemetry may use an explicitly bounded fail-open mode.
- Hooks complement sandboxing, branch protection, least-privilege credentials, and MCP admission.
- Tool-originated failures return actionable tool results with `isError: true`; malformed protocol requests remain protocol errors.
- Error category and retryability are explicit conventions; retry policy is bounded and category-aware.
- Successful empty results remain distinct from authorization failures.
- Logs retain identifiers, reason codes, hashes, timing, and outcomes; raw prompts, completions, credentials, headers, tool arguments, and file contents remain outside the evidence plane.
- ATES remains observational; correctness, review, dual gates, and explicit promotion remain authoritative.

## Promotion

Each implementation item requires deterministic fixtures, adapter contract tests, privacy tests, replayable decision receipts, and exact-head `proposal-lifecycle`, `repo-gate`, and `termux-smoke` evidence. Any production enforcement rollout requires a separate explicit acceptance decision for its runtime surface.
