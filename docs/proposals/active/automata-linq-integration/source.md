# Source reconnaissance — automata-linq-integration

**Observed:** 2026-12-04  
**Vendor:** Automata Technologies — LINQ Cloud  
**Scope:** vendor capability assessment and integration planning for Research & Intelligence and CELL: THE LIVING MACHINE.

## Primary sources

| Source | Evidence used |
|---|---|
| https://www.automata.tech/linq/cloud | Product positioning, LINQ Cloud, Canvas, Python SDK, MCP connectivity, concurrent workflow design, GitHub synchronization, run management, REST integration |
| https://docs.automata.tech/ | SDK/API architecture, CLI, core concepts, workcells, instruments, workflows, tasks, planning |
| https://docs.automata.tech/planning-validation | Validation and intelligent scheduling semantics, hard constraints, soft timing targets, optimization configuration |
| https://docs.automata.tech/client | Python client operations for workflow creation, listing, validation, planning, plan status/results, deployment and runtime controls |
| https://docs.automata.tech/getting-started | Python SDK setup, API/Auth0 domain and client ID configuration, organization membership and interactive authentication |
| https://docs.automata.tech/workflow-execution | Publish, deploy, start and monitor lifecycle |
| https://docs.automata.tech/workflow-notifications | Run, task, safety, labware-movement and new-plan webhook event types and payload fields |
| https://docs.automata.tech/data-manipulation | Per-run data store, HTTP/S3 connectors, LIMS/ELN and external data movement |
| https://docs.automata.tech/workflow | Planner and executor options, failure behavior |
| https://docs.automata.tech/installation | Python 3.11+ and PyPI package `automata-linq-sdk` |
| https://www.automata.tech/linq/developer-experience | REST API, Python SDK, simulation, digital twin, webhooks, queues, API run controls, LIMS/ELN and AI integration |

## Verified vendor-documented capabilities

1. LINQ exposes a Python SDK built on a RESTful API and a CLI built on the SDK.
2. The domain model includes workcells, instruments, workflows, tasks, labware, and plans.
3. Workflow validation precedes planning. Validation checks structural/configuration correctness and can optionally perform execution-level and infeasibility checks.
4. The Intelligent Scheduling Engine produces a concrete schedule from a validated workflow; hard dependencies and time constraints are preserved while soft targets and optimization settings guide scheduling.
5. The client documents workflow CRUD, validation, planning, plan status/results, deployment, workcell status, error handling, start/pause/resume/stop/reset, and publishing operations.
6. Webhooks cover run state, task state, safety state, labware movement, and newly generated plans.
7. The per-run data store supports data exchange through HTTP/S3 and connectors for systems such as LIMS and ELN.
8. The product describes Canvas, simulation, remote run management, concurrent workflow authoring/execution, GitHub synchronization, version selection, MCP connectivity, and custom REST integration.
9. The SDK installation guide specifies Python 3.11 or later and the `automata-linq-sdk` package.

## Evaluation

**Fit: strong for physical laboratory orchestration; conditional for this project.**

LINQ adds a specialist capability absent from generic agent orchestration: mapping task dependencies and resource constraints into an optimized physical workcell schedule, then exposing planning and runtime lifecycle events.

Research & Intelligence can use LINQ as an optional adapter for protocol planning, scheduling studies, simulation comparison, and normalized experiment evidence. CELL can use the same concepts as a real-world reference for virtual workcells, factory scheduling, resource allocation, and digital-twin learning paths.

LINQ should remain a provider adapter. The project-owned workflow envelope, experiment IDs, source provenance, event schema, and evaluation logic remain canonical. The adapter translates to and from LINQ-specific workflow, plan, task, instrument, labware, and run identifiers.

## Evidence distinctions

- Vendor capability statements are documented claims; independent performance validation remains pending.
- Workflow validation establishes structural plannability; successful physical execution requires separate runtime evidence.
- A generated plan is a scheduling result; deployment and run completion require separate runtime evidence.
- Simulation results remain distinct from physical observations.
- Webhook receipt is an event observation; event authenticity, delivery guarantees, ordering, retries, and replay semantics require technical verification.
- Product marketing describes MCP connectivity; the exact MCP server protocol, tool schemas, permission model, and tenant configuration require separate verification.

## Open diligence questions

1. Commercial pricing, contract minimums, licensing, usage limits, support tiers, and service-level commitments.
2. Data residency, retention, deletion, backup, encryption, tenant isolation, audit export, and incident response.
3. Published API schema/OpenAPI availability, compatibility policy, rate limits, pagination, idempotency, and API version lifecycle.
4. Machine-to-machine authentication flow, token scopes, rotation, secret storage, least-privilege roles, and revocation.
5. MCP server transport, tool list, schema versioning, authorization scopes, and operator confirmation controls.
6. Webhook signing/authentication, retry policy, delivery ordering, replay protection, and endpoint allowlisting.
7. Hardware/workcell compatibility, instrument driver catalog, simulation fidelity, supported deployment models, and offline behavior.
8. Workflow export, source portability, data export, and exit/migration process.
9. Product security documentation and current independent assurance evidence.
10. Fit with existing Research Astute private data governance and CELL's science-integrity, safety, and rights contracts.

## Decision

Proceed with an architecture and deterministic simulation-only proof-of-concept plan. Advance to live tenant validation only after vendor access, security diligence, commercial fit, and explicit operator approval. Advance to hardware execution only through a separate facility-approved protocol and qualified operator authorization.
