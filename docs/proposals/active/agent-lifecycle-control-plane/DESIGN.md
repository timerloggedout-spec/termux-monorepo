# DESIGN — Agent Lifecycle Control Plane

## 1. Control flow

```text
SESSION START
    |
    v
RUN ID + POLICY VERSION + MINIMAL CONTEXT
    |
    v
BEFORE TOOL / BEFORE FILE / BEFORE COMMAND
    |
    v
NORMALIZE EVENT -> CLASSIFY OPERATION -> EVALUATE POLICY
    |                                  |
    |                                  +--> ALLOW
    |                                  +--> DENY
    |                                  +--> ESCALATE
    v
AUTONOMOUS EXECUTION + POLICY-GATED ESCALATION
    |
    +--> E0 agent self-recovery
    +--> E1 specialist-agent / peer review
    +--> E2 supervisor-agent / designated queue
    +--> E3 HITL approval when authority or risk requires it
    +--> E4 deny / abort / safe hold
    |
    v
AUTHORIZED TOOL / FILESYSTEM / NETWORK ACTION
    |
    v
AFTER TOOL -> RESULT CLASSIFICATION -> ACTION/EFFECT RECEIPT
    |
    +--> ATES JSONL / run evidence
    |
    v
STOP / TASK COMPLETE -> POSTCONDITIONS -> TERMINAL STATE
```

The normalized event is the interoperability envelope. Native Kiro, Claude Code, Gemini CLI, Cursor, Codex, ACP, and MCP events remain adapter inputs. A capability is considered implemented only when its runtime adapter and contract tests exist.

## 2. Canonical lifecycle envelope

Proposed contract identifier: `agent.lifecycle.v1`.

Required identity:
- `schema_version`
- `event_id`
- `event_type`
- `observed_at`
- `run_id`
- `producer`
- `policy_version`
- `repository` and `source_sha` when repository-scoped

Optional bounded context:
- `task_id`, `agent_id`, `tool_id`, `operation_class`
- `decision`: `ALLOW | DENY | ESCALATE`
- `reason_code`
- `input_digest`, `output_digest`
- `duration_ms`, `exit_code`, `changed_paths_digest`
- `action_id`, `effect_id`, `parent_event_id`
- `adapter_name`, `adapter_version`, `effective_config_hash`
- `escalation_id`, `escalation_tier`, `escalation_status`

Initial event types:
- `session_started`
- `before_tool`
- `policy_decision`
- `escalation_opened`
- `escalation_resolved`
- `tool_completed`
- `tool_failed`
- `after_file_change`
- `task_completed`
- `session_stopped`
- `hook_failed`

The contract uses closed objects and enumerations. Raw prompt text, completions, credentials, headers, arbitrary arguments, file contents, and raw tool output are excluded. Digest fields provide integrity and grouping signals; privacy guarantees rely on separate data-minimization controls.

## 3. Deterministic policy decision

Proposed contract identifier: `agent.policy-decision.v1`.

A decision binds:
- run/event/tool identity;
- operation class and resource class;
- policy ID, semantic version, and policy-bundle hash;
- `ALLOW | DENY | ESCALATE`;
- stable reason code;
- enforcement point and adapter version;
- timestamp and bounded evaluation duration;
- optional approval reference and expiry;
- source SHA and effective configuration hash.

Policy tiers:

| Operation class | Default |
|---|---|
| Read-only, scoped | ALLOW when identity and scope validate |
| Workspace write | ALLOW only inside declared workspace and branch scope |
| External network / MCP | Require admitted server, tool capability, and authorization scope |
| Destructive mutation | DENY unless an explicit policy and runtime approval authorize it |
| Credential access / secret mutation | ESCALATE to credential owner; HITL authorization required |
| Workflow / branch-protection / governance mutation | ESCALATE to repository operator authority; HITL authorization required |
| Unknown or unclassified | DENY for consequential operations |

Enforcement precedence:
1. OS/IAM/credential boundary and sandbox
2. MCP gateway/server authorization
3. runtime pre-tool policy hook
4. repository policy and workflow checks
5. prompt/skill guidance

The strongest available enforcement point owns the actual block. A prompt or skill records intent and guidance; enforcement points own authorization.

Failure defaults:
- Destructive, credential, external-write, and governance operations: fail closed on policy-engine failure, timeout, invalid output, or unavailable required evidence.
- Advisory telemetry and non-authoritative enrichment: bounded fail-open is permitted when the operation itself remains independently authorized; emit a hook-health observation.
- Review-capable runtimes: return ESCALATE and suspend the affected action until the approval reference is recorded.
- Runtimes that lack an escalation result return DENY and surface the configured escalation path.

## 4. HOTL (Human-Out-of-the-Loop) autonomy model and HITL policy

HOTL means the human is outside the operational control loop. The agent executes routine work autonomously inside a versioned, pre-authorized envelope. Routine execution proceeds autonomously; humans remain outside routine monitoring, approval, review, and intervention. The agent enforces policy, records evidence, validates postconditions, and resolves recoverable failures through bounded agent-side escalation. Humans define and authorize the policy envelope outside the run; they enter the operational loop only when a specific escalation requires a reserved human decision.

HITL (human-in-the-loop) is the exceptional authorization gate. Invoke it after applicable agent-side recovery and escalation, except when policy reserves a decision to a named human authority; those actions route directly to HITL before execution. A human decision is bound to the exact action, resource, policy version, source SHA, scope, and expiry.

### Escalation ladder

| Tier | Route | Agent behavior | Human involvement |
|---|---|---|---|
| E0 | Agent self-recovery | Diagnose, validate, bounded retry, or choose a safe alternative within current authorization | None; autonomous recovery |
| E1 | Specialist agent / peer review | Delegate bounded analysis with least privilege; reconcile evidence and return a recommendation | None; agent-to-agent escalation |
| E2 | Supervisor agent / automated operations queue | Re-evaluate policy, scope, evidence quality, and recovery budget; isolate the affected action | None; automated supervisory resolution |
| E3 | HITL decision | Hold the affected action and present a decision packet to the required role | Explicit approval, rejection, or risk acceptance |
| E4 | Deny / abort / safe hold | Preserve state, stop the affected path, record reason and recovery options | Human involvement only through a new, authorized HITL decision or policy change |

### Escalation triggers

Escalate from E0 when the retry budget is exhausted, validation remains ambiguous, evidence conflicts, adapter behavior is unknown, or a specialist can materially reduce uncertainty. Escalate from E1 to E2 when peer analysis leaves the issue unresolved or policy scope is unclear. Escalate to E3 when:
- a policy requires a named human authority;
- an action is irreversible, high-impact, externally visible, or crosses a trust boundary;
- credentials, secret material, permissions, governance, branch protection, or production controls are affected;
- residual uncertainty exceeds the operation's risk threshold;
- the agent proposes an exception, policy change, or risk acceptance.

E4 applies when authorization is absent, the approval deadline expires, the escalation route is unavailable, or the requested action violates a hard invariant. Keep the affected action paused; continue only independently authorized, reversible work.

### Decision packet and authority

The closed JSON Schema at `agent.escalation.v1.schema.json` defines the durable record. Every escalation record carries: `escalation_id`, tier, severity, stable reason code, affected action/resource, policy version/hash, evidence references, uncertainty statement, attempted recovery and outcomes, impact/radius, reversible alternatives, recommended action, required role, deadline, and safe fallback.

Resolve decisions by separating:
- technical truth: tests, tool evidence, schemas, and reproducible observations;
- authorization: role, scope, and policy;
- preference: an authorized owner's choice among compliant alternatives;
- risk acceptance: explicit acceptance by the designated accountable role.

Assess human input through authenticated role, scope, evidence, and decision rights. Evaluate each instruction against reproducible technical evidence and the authority assigned to its role. Human authority selects policy-compliant options and accepts risks explicitly delegated to that role. Hard security, privacy, and repository invariants remain binding across every human decision. Agent confidence remains advisory and carries zero authorization.

### HOTL operating rules

- Execute routine authorized work autonomously; keep humans outside the run-time decision and execution loop.
- Resolve routine failures through bounded E0/E1/E2 agent escalation while human paging and approval remain reserved for E3 cases.
- Route only policy-reserved decisions, exceptional residual risk, and unresolved high-impact cases to E3 HITL.
- Preserve an out-of-band emergency stop capability as a safety boundary; resumption requires a fresh compliant authorization.
- Require a durable receipt for every escalation, decision, override, and resumed action.
- Bind approvals to action, resource, policy version, source SHA, scope, and expiry; invalidate approvals when those bindings change.
- Treat silence, timeout, unavailable approvers, and ambiguous approval as unresolved; preserve the safe hold.
- Keep a human stop/override distinct from a policy exception. Resumption requires a new compliant authorization; a policy exception requires the designated policy owner and a recorded rationale.

## 5. MCP tool error contract

Proposed contract identifier: `agent.tool-error.v1`.

A tool execution failure returns a normal tool result with `isError: true`. Its content carries a concise, actionable explanation. A structured metadata object may carry:
- `error_category`: `transient | validation | business | permission`
- `is_retryable`: boolean
- `retry_after_ms`: optional non-negative integer
- `reason_code`: stable local code
- `field_errors`: allowlisted field/rule identifiers
- `operation_id` / `idempotency_key`: when safe and relevant
- `partial_result_ref`: reference to sanitized partial output
- `attempts_made`: bounded integer
- `escalation_owner`: optional role/queue

Recovery contract:

| Category | Retry | Agent action |
|---|---|---|
| transient | Yes, bounded; honor retry-after and idempotency | Retry after backoff, then escalate with attempts and partial results |
| validation | After changing invalid input | Name field/rule; correct once from evidence |
| business | Stop identical retries | Explain the rule and present allowed alternatives |
| permission | Stop retries | Request authorized access or escalate |
| protocol | Repair request/tool routing | Fix tool name or request envelope; surface server faults |

Protocol errors remain JSON-RPC errors for unknown tools, malformed request envelopes, and protocol/server failures. A valid tool call that returns zero matches is a successful empty result. Permission denial remains a tool execution error when the tool ran and access control rejected the operation.

Retry safeguards:
- Retry only when `is_retryable=true`, the category permits retry, and the retry budget remains.
- Mutating operations require an idempotency guarantee or deduplication key before retry.
- Validation retries require changed arguments.
- Business and permission failures stop the same operation path.
- Subagents perform safe bounded recovery locally and report unresolved failure, attempts, and sanitized partial results to the coordinator.

## 6. Adapter strategy

| Runtime | Adapter target | Initial role |
|---|---|---|
| Kiro IDE / CLI | `.kiro/hooks/*.json` command hooks | Reference adapter; verify per-trigger surface support |
| Claude Code | lifecycle command hooks | Pre/post tool and stop adapter |
| Gemini CLI | BeforeTool / AfterTool and lifecycle events | JSON-stdio adapter |
| Cursor | preToolUse / postToolUse and file/stop events | JSON-stdio adapter |
| Codex / ACP | runtime lifecycle events where supported | Capability-probed adapter |
| MCP servers | admission + tool-result normalization | Server-side error and authorization adapter |
| GitHub Actions | workflow/job/step boundaries | Unattended execution adapter |

The first pilot should implement a local, offline adapter fixture and one selected runtime. Cross-runtime rollout follows adapter parity tests; event-name similarity requires behavioral parity tests before equivalence claims.

## 7. Evidence and metrics integration

- Lifecycle observations append to the existing repository-owned JSONL/receipt evidence path.
- MCP server/tool identity and authorization bind to `MCP-ADMISSION-EVIDENCE.schema.json`.
- Tool invocation and outcome link through Action→Effect IDs.
- ATES receives execution duration, retries, status, and handoff observations through an explicitly versioned schema migration or companion adapter.
- SHE projects lifecycle/policy/error counts beside validation, attribution, realization, and promotion evidence.
- ATES and retry metrics remain observational. Merge and policy-exception authority resides in explicit repository gates.
- Preserve `run_id + run_attempt + source_sha + task_id + agent_id + tool_id + policy_version` where evidence exists.
- Escalation, approval, override, and resumption receipts join the same evidence chain; the escalation ledger is a view over canonical receipts, as the single source of truth.

## 8. Acceptance tests

1. Native event fixtures normalize to the same canonical envelope.
2. Unknown event types and malformed JSON fail with stable reason codes.
3. Pre-tool DENY blocks invocation in every runtime claiming enforcement support.
4. ESCALATE creates a durable hold; runtimes that lack escalation support return DENY and route to the configured queue.
5. HOTL routine work executes autonomously within pre-authorized scope, while routine human monitoring, approval, and intervention remain outside the run path.
6. E0/E1/E2 recovery precedes HITL unless a reserved-authority trigger requires direct HITL.
7. E3 approvals bind to action, resource, policy hash, source SHA, scope, and expiry; stale approvals fail closed.
8. The escalation schema validates closed records and rejects missing identity, malformed bindings, and unknown tiers/statuses.
9. E4 timeout, absent authority, or hard-invariant conflict preserves the safe hold.
10. Conflicting human assertions are checked against evidence and role authority; confidence or title alone grants zero authority.
11. Hook timeout and malformed output follow the operation-class failure default.
12. Duplicate hook delivery is idempotent by event ID.
13. Post-tool records exit status, duration, outcome, and digest while raw payload retention remains excluded.
14. Changed-file validation runs only when a write event reports an actual change.
15. JSON-RPC protocol errors and tool execution errors use distinct channels.
16. Tool execution failures set `isError: true` and carry actionable content.
17. Retryability is category-consistent and bounded; mutation retries require idempotency evidence.
18. Empty successful query results remain distinct from permission failures.
19. Prompt, completion, credential, header, argument, and file-content canaries are absent from all receipts/artifacts.
20. Current-SHA repo-gate, termux-smoke, and proposal-lifecycle checks pass before promotion.

## 9. Phasing

- Phase 0 — proposal, contract review, and source/adapter capability matrix.
- Phase 1 — schemas, fixtures, pure normalizers, and offline validators.
- Phase 2 — one local runtime pilot in observe mode, then enforcement for a narrow allowlist.
- Phase 3 — MCP error adapters and retry policy, with idempotency tests.
- Phase 4 — additional runtime adapters and GitHub Actions integration.
- Phase 5 — longitudinal SHE/ATES projections, autonomous operations, and escalation calibration.

Each phase retains a separate evidence record and promotion decision. Production authorization requires a phase-specific promotion decision.
