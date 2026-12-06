# Work Items: integration-portfolio-expansion

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| IPX-001 | P1 | executing | Extend Integration Intelligence with the 24 requested integrations, a dated evidence-backed readiness audit, and Mintlify navigation. | 32 unique registry IDs; all requested services represented; session/skill/account/adapter/runtime states remain distinct; JSON and docs navigation parse; no secret values or private data; repo gate, Termux smoke, and proposal lifecycle pass on the same PR head. |
| IPX-002 | P1 | executing | Add an extensible architectural-category taxonomy, schema-backed category catalogue, many-to-many integration crosswalk, and reusable comparison template. | Category records validate against the schema; every integration has valid architecture_category_ids; every referenced source path resolves; product category and architecture category remain orthogonal; documentation and machine-readable catalogue agree; repository gates pass on one SHA. |

## Disposition

IPX-001 is executing on `docs/integration-portfolio-expansion-20261105`. Provider-specific runtime adapters, paid-plan activation, and account provisioning remain separate follow-on work.
