# Work Items — agent-lifecycle-control-plane

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| ALCP-001 | P1 | posted | Canonical lifecycle event schema, native-event crosswalk, and offline normalizer. | Closed JSON Schema; deterministic fixtures for Kiro/Claude/Gemini/Cursor/ACP/GitHub Actions; unknown events fail with stable reason codes; event ID replay is idempotent; privacy canaries pass. |
| ALCP-002 | P1 | posted | Deterministic policy-decision contract and policy bundle semantics. | ALLOW/DENY/REVIEW decisions bind policy version/hash, operation class, reason code, source SHA, and adapter; destructive-operation failures default closed; advisory telemetry exception is explicit and tested. |
| ALCP-003 | P1 | posted | MCP tool-error envelope and category-aware recovery contract. | Protocol and execution errors remain distinct; tool failures return isError=true with actionable content; transient/validation/business/permission fixtures verify retry policy; empty success remains distinct; mutation retries require idempotency evidence. |
| ALCP-004 | P1 | posted | ATES, Action→Effect, MCP admission, and SHE evidence integration. | Existing evidence owners are reused; current schema compatibility is preserved or migrated explicitly; run/attempt/SHA/task/tool linkage is retained; no raw payloads enter artifacts; throughput/error metrics remain observational. |
| ALCP-005 | P1 | posted | Runtime adapter pilot and enforcement validation. | One selected runtime is capability-probed; observe-mode parity passes before narrow enforcement; pre-tool denial is proven to block the action; timeout/malformed-output behavior is verified; no broad fleet rollout occurs without separate acceptance. |

## Current authorization

All items are posted for review. Runtime implementation, installation, workflow mutation, production enforcement, and automatic remediation remain pending item-scoped acceptance.

## Disposition

Progress each item through the repository proposal lifecycle. Record test and workflow evidence against the exact candidate SHA. Keep unknown adapter capabilities and unavailable runtime surfaces explicitly unknown.
