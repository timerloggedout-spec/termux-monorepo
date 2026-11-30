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
    |                                  +--> REVIEW / HUMAN HOLD
    v
TOOL / FILESYSTEM / NETWORK ACTION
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
- `decision`: `ALLOW | DENY | REVIEW | UNKNOWN`
- `reason_code`
- `input_digest`, `output_digest`
- `duration_ms`, `exit_code`, `changed_paths_digest`
- `action_id`, `effect_id`, `parent_event_id`
- `adapter_name`, `adapter_version`, `effective_config_hash`

Initial event types:
- `session_started`
- `before_tool`
- `policy_decision`
- `tool_completed`
- `tool_failed`
- `after_file_change`
- `task_completed`
- `session_stopped`
- `hook_failed`

The contract uses closed objects and enumerations. Raw prompt text, completions, credentials, headers, arbitrary arguments, file contents, and raw tool output are excluded. Digest fields are integrity/grouping signals, not anonymization.

## 3. Deterministic policy decision

Proposed contract identifier: `agent.policy-decision.v1`.

A decision binds:
- run/event/tool identity;
- operation class and resource class;
- policy ID, semantic version, and policy-bundle hash;
- `ALLOW | DENY | REVIEW`;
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
| Credential access / secret mutation | REVIEW or DENY under human-only authority |
| Workflow / branch-protection / governance mutation | REVIEW under repository operator authority |
| Unknown or unclassified | DENY for consequential operations |

Enforcement precedence:
1. OS/IAM/credential boundary and sandbox
2. MCP gateway/server authorization
3. runtime pre-tool policy hook
4. repository policy and workflow checks
5. prompt/skill guidance

The strongest available enforcement point owns the actual block. A prompt or skill records intent and guidance, not permission.

Failure defaults:
- Destructive, credential, external-write, and governance operations: fail closed on policy-engine failure, timeout, invalid output, or unavailable required evidence.
- Advisory telemetry and non-authoritative enrichment: bounded fail-open is permitted when the operation itself remains independently authorized; emit a hook-health observation.
- Review-capable runtimes: return REVIEW and suspend the action until the approval reference is recorded.
- Runtimes without a REVIEW result: DENY and surface the human escalation path.

## 4. MCP tool error contract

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
| business | No identical retry | Explain the rule and present allowed alternatives |
| permission | No | Request authorized access or escalate |
| protocol | Repair request/tool routing | Fix tool name or request envelope; surface server faults |

Protocol errors remain JSON-RPC errors for unknown tools, malformed request envelopes, and protocol/server failures. A valid tool call that returns zero matches is a successful empty result. Permission denial remains a tool execution error when the tool ran and access control rejected the operation.

Retry safeguards:
- Retry only when `is_retryable=true`, the category permits retry, and the retry budget remains.
- Mutating operations require an idempotency guarantee or deduplication key before retry.
- Validation retries require changed arguments.
- Business and permission failures stop the same operation path.
- Subagents perform safe bounded recovery locally and report unresolved failure, attempts, and sanitized partial results to the coordinator.

## 5. Adapter strategy

| Runtime | Adapter target | Initial role |
|---|---|---|
| Kiro IDE / CLI | `.kiro/hooks/*.json` command hooks | Reference adapter; verify per-trigger surface support |
| Claude Code | lifecycle command hooks | Pre/post tool and stop adapter |
| Gemini CLI | BeforeTool / AfterTool and lifecycle events | JSON-stdio adapter |
| Cursor | preToolUse / postToolUse and file/stop events | JSON-stdio adapter |
| Codex / ACP | runtime lifecycle events where supported | Capability-probed adapter |
| MCP servers | admission + tool-result normalization | Server-side error and authorization adapter |
| GitHub Actions | workflow/job/step boundaries | Unattended execution adapter |

The first pilot should implement a local, offline adapter fixture and one selected runtime. Cross-runtime rollout follows adapter parity tests; event-name similarity alone is not proof of behavioral parity.

## 6. Evidence and metrics integration

- Lifecycle observations append to the existing repository-owned JSONL/receipt evidence path.
- MCP server/tool identity and authorization bind to `MCP-ADMISSION-EVIDENCE.schema.json`.
- Tool invocation and outcome link through Action→Effect IDs.
- ATES receives execution duration, retries, status, and handoff observations through an explicitly versioned schema migration or companion adapter.
- SHE projects lifecycle/policy/error counts beside validation, attribution, realization, and promotion evidence.
- ATES and retry metrics remain observational. They never authorize a merge or a policy exception.
- Preserve `run_id + run_attempt + source_sha + task_id + agent_id + tool_id + policy_version` where evidence exists.

## 7. Acceptance tests

1. Native event fixtures normalize to the same canonical envelope.
2. Unknown event types and malformed JSON fail with stable reason codes.
3. Pre-tool DENY blocks invocation in every runtime claiming enforcement support.
4. REVIEW produces a durable approval hold where supported; otherwise the adapter denies and escalates.
5. Hook timeout and malformed output follow the operation-class failure default.
6. Duplicate hook delivery is idempotent by event ID.
7. Post-tool records exit status, duration, outcome, and digest without raw payload retention.
8. Changed-file validation runs only when a write event reports an actual change.
9. JSON-RPC protocol errors and tool execution errors use distinct channels.
10. Tool execution failures set `isError: true` and carry actionable content.
11. Retryability is category-consistent and bounded; mutation retries require idempotency evidence.
12. Empty successful query results remain distinct from permission failures.
13. Prompt, completion, credential, header, argument, and file-content canaries are absent from all receipts/artifacts.
14. Current-SHA repo-gate, termux-smoke, and proposal-lifecycle checks pass before promotion.

## 8. Phasing

- Phase 0 — proposal, contract review, and source/adapter capability matrix.
- Phase 1 — schemas, fixtures, pure normalizers, and offline validators.
- Phase 2 — one local runtime pilot in observe mode, then enforcement for a narrow allowlist.
- Phase 3 — MCP error adapters and retry policy, with idempotency tests.
- Phase 4 — additional runtime adapters and GitHub Actions integration.
- Phase 5 — longitudinal SHE/ATES projections and manager-policy experiments.

Each phase retains a separate evidence record and promotion decision. A later phase does not inherit production authorization from an earlier phase.
