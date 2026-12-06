# Architecture category catalogue

**Purpose:** maintain one extensible comparison structure for the repository's growing integration and platform ecosystem.

## Canonical surfaces

- [Machine-readable architecture categories](architecture-categories.json) — category definitions, boundaries, interfaces, comparison dimensions, system evidence and registry cross-references.
- [Category record schema](schemas/architecture-category.schema.json) — validation contract for each category record.
- [Catalogue schema](schemas/architecture-catalogue.schema.json) — validation contract for the complete category collection.
- [Integration registry](registry.json) — vendor/product inventory and session/adapter lifecycle.
- [Integration portfolio](INTEGRATION-PORTFOLIO.md) — dated readiness evidence.
- [Platform comparison](PLATFORM-COMPARISON.md) — CEEL-specific evaluator comparison.
- [Unified provider and observability index](../ops/UNIFIED-PROVIDER-OBSERVABILITY-INDEX.md) — cross-system observability projection.

## Two orthogonal classification axes

1. Integration category (registry.json field category) describes the product's primary capability or market function.
2. Architecture category (architecture_category_ids) describes the architectural responsibility a system can fulfill in this repository.

A system may belong to multiple architecture categories. Membership is a comparison relationship; it does not establish implementation, availability, account entitlement, runtime validation or production promotion.

## Canonical category record

| Field | Contract |
|---|---|
| id | Stable lowercase kebab-case identifier; retain across renames |
| name | Human-readable category name |
| purpose | Responsibility the category compares |
| boundaries | Explicit ownership and separation from adjacent categories |
| interfaces | Protocols and contracts used to join systems |
| comparison_dimensions | Reusable dimensions for fair candidate comparison |
| systems | Systems with role, evidence state and source references |
| integration_ids | Many-to-many references into registry.json |

## Extending the catalogue

1. Reuse an existing category when responsibility and boundary match; add a system record and evidence references.
2. Create a category when a distinct architectural responsibility has a stable boundary and useful comparison dimensions.
3. Assign a permanent id; describe purpose and boundaries before listing products.
4. Add interfaces and comparison dimensions that apply consistently to candidates in that category.
5. Add system records with a concise role, explicit evidence state and repository source references.
6. Add matching architecture_category_ids to affected integration registry records; preserve existing category values.
7. Update the human-readable integration registry and focused comparison document in the same change.
8. Validate JSON against the schemas, check every integration_id reference and verify evidence paths.
9. Record the proposal item, commit SHA, test results and review state.

## Evidence-state vocabulary

Use the most specific state supported by repository evidence: research_seed; catalog_registered; proposal_partial; ephemeral_ci_verified; smoke_only; candidate_observational; existing_feed; existing_observational_feed; registry_investigate; validation_pending; planned; deferred_consent_gate; gated_stale_snapshot. Retain the exact condition in each system record. Refresh evidence before promotion or operational decisions.

## Comparison protocol

Compare candidates within a category using its shared dimensions. Record product/version, deployment model, interfaces, data authority, identity/scopes, privacy, failure behavior, cost, portability, maintenance and observed validation. Use the same fixtures and workload where practical. Separate discovery/catalogue evidence, session connector/skill visibility, repository adapter implementation, account authentication/entitlement, runtime execution/end-to-end validation and production promotion. Use UNKNOWN or PENDING for unobserved dimensions. Keep complementary roles separate and preserve multi-category relationships.

## Current coverage (2026-12-06)

The catalogue currently defines 15 categories, including the five-plane comparison in the Temporal/Bifrost/Gravitee/getDX/Witness RECON and adjacent provider, telemetry, research, deployment, identity, collaboration, documentation, requirements, edge and communications systems.

| Architecture category | Representative systems | Comparison focus |
|---|---|---|
| Request routing and gateway | Bifrost, AgentRouter, model-router / llm_api_hub | protocol coverage; routing/failover; policy and budgets |
| API publication and lifecycle management | Gravitee | lifecycle coverage; policy model; consumer management |
| Durable orchestration and workflow execution | Temporal, n8n | durability/replay; retry/idempotency; kill/resume |
| Measurement, observability and evaluation | getDX, ATES, 3L0, Langfuse, Phoenix, CoreWeave Agent Lens | signal coverage; trace fidelity; reproducibility |
| Provenance and artifact attestation | Witness | statement completeness; identity trust; signature verification |
| Provider and model discovery catalogue | Provider/model catalog, Native provider transports | source authority; ID fidelity; freshness/pagination |
| Telemetry, retention and interoperability | OpenTelemetry, HindSight | normalization; correlation; retention |
| Research and horizon intelligence | ForeSight, Consensus | source quality; freshness; citations |
| Deployment and runtime hosting | Platform201, Termux runtime | reproducibility; health; scaling |
| Identity, access and security policy | WorkOS | identity lifecycle; least privilege; token controls |
| Collaboration and coordination | Flow AI Collaboration, tldraw | identity mapping; sync direction; conflict resolution |
| Documentation, knowledge and publication | Mintlify, DeepWiki.com | freshness; version pinning; parity |
| Requirements and change-impact analysis | API Impact Mapper, AI Task Brief Builder | traceability; coverage; false positives |
| Edge, robotics and physical systems | Alloy | device identity; telemetry integrity; offline operation |
| Consent-based communications | Klaviyo | consent provenance; suppression; approval |

## Authority and maintenance

Repository files, Git history, CI, proposals, source code, workflow receipts and validated artifacts establish repository state. External documentation establishes bounded product claims. Keep category membership additive and evidence-backed.
