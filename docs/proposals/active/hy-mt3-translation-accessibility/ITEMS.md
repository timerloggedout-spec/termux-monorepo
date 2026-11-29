# ITEMS — hy-mt3-translation-accessibility

| ID | Work | Priority | Owner | Status | Evidence / acceptance criteria |
|---|---|---:|---|---|---|
| HYMT3-001 | Establish the source-backed proposal, design, and execution plan for the controlled translation pilot. | P1 | ChatGPT | done | MANIFEST, source proposal, design spec, and implementation plan committed on the feature branch. |
| HYMT3-002 | Define the versioned refTemplates registry, shared JSON Schema envelope, and typed template catalogue. | P1 | ChatGPT | done | 21 registered reference types; unique prefixes and template IDs; stable schema path; root refTemplates external-pin lane remains separate. |
| HYMT3-003 | Implement standard-library registry validation, focused tests, and Termux smoke integration. | P1 | ChatGPT | in_progress | Acceptance: registry/schema parse; all focused tests pass; malformed IDs, duplicate prefixes, unresolved internal edges, missing metadata, missing evidence, and sensitive field keys fail closed. |
| HYMT3-004 | Build a versioned benchmark corpus, glossary, notation inventory, and source manifest. | P1 | Linguist / Accessibility | queued | Every source item has a stable SRC reference, source revision, content hash, language direction, corpus class, and declared review scope. |
| HYMT3-005 | Execute the three-condition Hy-MT3 pilot and capture immutable run receipts and outputs. | P1 | Linguist / Evaluation | queued | Baseline, Hy-MT3 default, and Hy-MT3 constrained conditions run against the same source cohort and evaluation protocol. |
| HYMT3-006 | Evaluate results, adjudicate critical failures, and publish the adopt/refine/reject decision. | P1 | Review / Manager | queued | Every evaluation binds artifact and rubric versions; primary outcomes remain separately visible; decision cites evidence and limitations. |

## Delivery boundary

The current increment delivers HYMT3-001 through HYMT3-003. Corpus creation, model execution, human accessibility sessions, and adoption decisions remain later milestones with their own evidence receipts.
