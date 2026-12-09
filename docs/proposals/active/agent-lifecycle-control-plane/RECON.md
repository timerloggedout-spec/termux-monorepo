# RECON — agent-lifecycle-control-plane

## 1. Kiro Hooks: transferable mechanics

Kiro defines project hook files under `.kiro/hooks/`, with a versioned JSON envelope containing named hooks, trigger, optional matcher, and an action. Command actions receive event context as JSON on STDIN. Agent actions inject a prompt into the active conversation.

The documented use cases map to four local concerns:

| Kiro capability | Local adaptation |
|---|---|
| PreToolUse | Runtime admission and deterministic policy decision before invocation |
| PostToolUse / file-save events | Action→Effect receipt, targeted validation, ATES observation |
| Prompt Submit / Session Start | Context hydration and policy-version disclosure |
| Agent Stop / task completion | Completion postconditions, evidence completeness, terminal-state classification |

Kiro's current documentation lists surface-specific trigger support. Standalone file/task hooks run in IDE and CLI V3; Web can store hook configuration for later local use ; file/task triggers execute in IDE and CLI V3 only. Runtime adapters must preserve these availability distinctions rather than assume a universal hook surface.

Kiro command actions signal success or failure through exit status. Successful stdout is added to agent context. Nonzero exit sends stderr to the agent; PreToolUse blocks the invocation and Prompt Submit blocks submission. Command timeout defaults to 60 seconds. These semantics belong to the Kiro adapter; each harness retains its documented behavior.

**Local decision:** adopt Kiro's declarative trigger/action pattern as an adapter reference. Keep policy evaluation and evidence schema repository-owned.

Sources:
- https://kiro.dev/docs/hooks/
- https://kiro.dev/docs/hooks/types/
- https://kiro.dev/docs/hooks/actions/

## 2. Coding Agent Guide: transferable mechanics

The guide recommends a four-stage control loop:

1. Start: create a run identity, pin policy version, load minimal required context.
2. Before tool: classify tool and operation; allow, deny, or request review with a reason code.
3. After tool: capture exit status, duration, and input/output digests; run focused validation when a change occurred.
4. Stop: verify hook output, required checks, and reviewable run evidence.

It recommends normalized events across runtimes, deterministic command hooks for hard rules, model judgment only for cases requiring contextual reasoning, policy versioning, bounded execution, and privacy-preserving decision logs.

It explicitly positions hooks as defense in depth. Hooks inherit runtime permissions; sandboxing, branch protection, and least-privilege credentials retain independent enforcement roles.

**Local decision:** integrate hook decisions with the existing MCP admission, provenance, Action→Effect, and ATES evidence owners. A hook serves as an adapter/control point within the existing authority plane.

Source: https://codingagentguide.com/posts/coding-agent-lifecycle-hooks-policy-enforcement/

## 3. MCP tool error semantics

The CertSafari lesson distinguishes two error channels:

| Failure point | Protocol channel | Agent visibility |
|---|---|---|
| Unknown tool, malformed CallToolRequest envelope, protocol/server failure | JSON-RPC error object | Request/protocol diagnosis |
| Tool invoked and execution fails | Normal tool result with `isError: true` and actionable content | Agent can choose recovery |

The lesson distinguishes transient, validation, business, and permission failures. Its recommended recovery is category-aware: retry transient failures within a budget, correct validation failures, explain business-rule failures, and request access/escalate permission failures.

The lesson also distinguishes successful empty results from access failures. It describes `errorCategory`, `isRetryable`, and structured content as application conventions rather than MCP-required fields.

**Local decision:** define a repository error envelope for tool execution failures. Preserve MCP's `isError` behavior and keep retry metadata in structured content or a local extension object. Encode an executed tool's business, validation, or API failure as a normal tool result with isError=true.

Source: https://www.certsafari.com/anthropic/claude-certified-architect-foundations/learn/mcp-tool-errors-iserror-vs-protocol-errors

## 4. Existing local capabilities to reuse

| Existing owner | Reuse |
|---|---|
| Agent Evidence Substrate | Canonical JSONL/receipts, immutable SHA/run linkage, privacy boundary |
| ATES event schema and reducer | Execution lifecycle and tool-call observations; throughput remains observational |
| MCP Admission Evidence | Server identity, schema hash, capability, authorization mode, policy decision, provenance |
| Action→Effect | Causal link between policy decision, invocation, and observed effect |
| Agent Team Orchestration | Manager/specialist ownership, bounded retries, handoff and escalation |
| Continuous Improvement Policy | Adaptation record, validation, version comparison, supersession |
| Repository gates | Correctness and promotion authority |

The current ATES schema is closed with `additionalProperties: false`. The implementation should use an explicitly versioned companion lifecycle contract or a deliberate schema-version migration. It must preserve existing producers and consumers.

## 5. Risks and open questions

1. Each harness has different event names, payloads, exit-code meanings, matcher rules, and configuration precedence. Adapter contracts require runtime-specific tests.
2. A local hook can be bypassed by another execution path. Strong enforcement must sit at the runtime, permission, IAM, sandbox, or gateway boundary.
3. A policy hook with broad matchers can unintentionally intercept unrelated tools. Matcher coverage and effective configuration hashes require tests.
4. A hook timeout or malformed output needs an explicit per-operation default. Destructive operations fail closed; advisory telemetry may fail open under a documented exception.
5. MCP error metadata is an application convention. The human-readable content remains sufficient for agent recovery when structured metadata is ignored.
6. Retries can duplicate side effects. Retry policy must require idempotency evidence or an operation-specific deduplication key before retrying a mutation.
7. Raw hook input/output may contain secrets or user data. Retain digests and allowlisted metadata only.
8. Prompt-based hooks remain advisory and require an independent authorization mechanism.

## 6. Recon conclusion

The three sources fit the existing architecture while preserving existing router, telemetry, and agent-manager ownership. The highest-value local adaptation is a versioned lifecycle event envelope, a deterministic policy-decision contract, and a typed MCP tool-error contract, all joined through existing run/task/tool/action/effect provenance.
