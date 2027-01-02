# Work Items — adaptive-thinking-style-orchestration

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| TSO-001 | P1 | in_review | Publish taxonomy, high-detail orchestration report, and companion tournament schema. | Ten stable style IDs; bounded profiles; schema uses closed objects; canonical EXPERIMENT references remain authoritative; privacy exclusions explicit; JSON and proposal validators pass. |
| TSO-002 | P1 | proposed | Implement a pure Brain Strategy-stage profile reference/validation adapter with deterministic fallback and typed stage metadata. | Adapter accepts only registered profile versions; validates task-class scope and composition; preserves seven-stage Brain order; pure transformation with zero provider/tool/network/filesystem side effects; focused Rust tests and Brain crate checks pass. |
| TSO-003 | P1 | proposed | Implement tournament assignment/receipt/ballot tooling using existing DoE/MVT/ATES and EXPERIMENT contracts. | At least three arms; three rounds; per-arm receipts; randomized blocked assignment; blind ballot references; correct terminal-state accounting; schema and focused tests pass. |
| TSO-004 | P1 | proposed | Run a shadow cohort and publish an uncertainty-aware evaluation and explicit promotion recommendation. | Preregistered task/rubric/environment; complete run receipts; independent ballots; 95% uncertainty interval; practical threshold; dissent/missingness/cost reported; owner decision recorded. |
| TSO-005 | P2 | documentation_complete | Publish the Cognitive Strategy Engine skill and operator registry; connect root collaborator guidance and ICM navigation. | Skill and registry are discoverable; root and ICM routes resolve; authority boundaries and source qualification are explicit; paired ICM machine aliases remain byte-identical. |

## Dependencies

- TSO-001 establishes identifiers and the evidence contract.
- TSO-002 consumes TSO-001 profile definitions.
- TSO-003 consumes TSO-001 schema and existing DoE/MVT/ATES contracts.
- TSO-004 consumes validated outputs from TSO-002 and TSO-003.

## Disposition

TSO-001 is complete. TSO-002 has a pure adapter implementation candidate in draft PR #6039; its status remains proposed pending Brain/QUE and DoE/Routing/Linguist review and scope acceptance. TSO-003 and TSO-004 remain proposed. Runtime route state and live tournament dispatch remain unchanged under this proposal.
