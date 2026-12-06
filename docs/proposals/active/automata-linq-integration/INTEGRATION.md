# Automata LINQ Integration Contract

**Status:** proposed / draft  
**Contract ID:** `research.laboratory-workflow-adapter/v1`  
**Provider:** `automata_linq`  
**Project:** `project:cell-the-living-machine`

## 1. Ownership

| Concern | Canonical owner |
|---|---|
| Research questions, hypotheses, source records and evidence | Research & Intelligence / Research Astute |
| Search queries, normalized discovery records and snapshots | Search Astutely |
| Project profiles, lane routing, adapter contract, CI and QA | Termux MonoRepo |
| LINQ-specific workflow, plan, task, instrument and run mapping | Optional Automata LINQ adapter |
| Physical workcell configuration and operational safety | LINQ tenant + facility/operator authority |
| CELL runtime, game assets, simulation and release | Dedicated CELL product repository |

The hub consumes normalized evidence and provenance. Vendor dashboards remain operational surfaces rather than canonical project records.

## 2. Normalized workflow envelope

The project-owned envelope should contain:

- `schema_version`, `project_id`, `experiment_id`, `workflow_ref`, `provider`, `provider_version`.
- Immutable source revision, workflow definition digest, parameter-set digest, and adapter version.
- Task graph with stable task IDs, dependencies, resource requirements, duration estimates, and constraints.
- Simulation mode, planning objective, and explicit execution authorization state.
- Source accessions, protocol references, evidence class, retrieval time, and rights/safety review references.
- Provider workflow ID, plan ID, run ID, workcell/device ID, and task/instrument IDs as external correlation fields.
- Validation receipt, plan receipt, deployment receipt, run events, and terminal outcome as separate records.

Provider-specific fields remain namespaced under `provider_metadata.automata_linq`. Raw sample data, credentials, prompts, arbitrary tool payloads, and personal data stay outside the shared telemetry plane.

## 3. State model

```text
DRAFT
  -> VALIDATED
  -> PLANNED
  -> PUBLISHED
  -> DEPLOYED
  -> RUNNING
  -> COMPLETED | FAILED | PAUSED | STOPPED
```

Each transition requires its own timestamped receipt and source reference. The project state model records provider-reported state separately from independently verified state.

LINQ documentation describes validation, planning, publishing, deployment and starting as distinct lifecycle operations. The adapter preserves those distinctions.

## 4. Safety and authorization boundary

- Default mode is offline fixture or vendor simulation.
- Live API validation and planning require a configured test tenant and approved credentials.
- Workflow publication and workcell deployment require an approved change record and operator authorization.
- Physical start, resume, reset, and error-response operations require explicit qualified-operator authority.
- Biosafety, ethics, facility, instrument, and professional review gates apply to biological or physical work as relevant.
- The integration adapter provides planning and evidence alongside vendor safety interlocks, facility procedures, and operator judgment.
- Emergency-stop and safety-state signals receive priority handling and independent alerting.

## 5. Security and privacy

- Keep secrets in approved secret storage; use least-privilege machine identities and documented rotation.
- Verify webhook authenticity before accepting state changes. Require replay protection, bounded payloads, schema validation, idempotent event handling, and delivery-failure monitoring.
- Treat webhook URLs and payload content as controlled interfaces; vendor documentation lists event fields, while authentication/signature behavior remains a diligence question.
- Store source data in its owning research system; transmit only required identifiers and approved derived results.
- Record data classification, retention, access scope, and deletion/export requirements before live use.
- Pin SDK and driver versions; record package hashes and scheduler/API versions in receipts.

## 6. Event mapping to SHE / ATES

| LINQ observation | Normalized event | Candidate measurement |
|---|---|---|
| Workflow validation | `workflow.validated` | validation latency, failure class |
| Plan created/status/result | `workflow.plan_created` / `workflow.plan_observed` | plan duration, estimated worktime, objective |
| Run state webhook | `workflow.run_state_changed` | start/pause/resume/stop transitions |
| Task state webhook | `workflow.task_state_changed` | task duration, success/failure, retry |
| Safety state webhook | `workcell.safety_state_changed` | safety state transitions and response latency |
| Labware movement webhook | `workcell.labware_moved` | transport timing and movement count |
| Provider/API call | `integration.provider_call` | latency, status class, provider availability |

ATES and Moneyball consumers receive sanitized events with stable correlation IDs, adapter version, provider identity, and confidence. They retain quality, safety, provenance, and attribution as separate dimensions. Schedule speed is one metric; scientific and engineering outcome quality requires independent evidence.

## 7. CELL mapping

| CELL artifact/system | LINQ concept | CELL representation |
|---|---|---|
| Factory graph | Workflow/task graph | Editable production process |
| Machine/component | Instrument/driver | Machine capability profile |
| Inventory and material | Labware | Resource and inventory model |
| Transport network | Transport matrix/path | Logistics graph |
| Production schedule | Workflow plan | Timeline and bottleneck visualization |
| Run/task state | Run/task webhook | Live simulation event feed |
| Safety state | Safety adapter event | Safety and incident scenario |
| Simulation | Simulated workcell/driver | Deterministic digital-twin exercise |

CELL gameplay uses synthetic, educational, or independently reviewed datasets. Vendor execution records may inform a separately reviewed learning artifact; promotion into scientific claims or gameplay truth requires independent review.

## 8. Acceptance criteria

1. Offline fixture validates the normalized workflow envelope and schema version.
2. Provider mapping round-trips stable task IDs and external identifiers.
3. Deterministic fixtures cover validation failure, infeasible plan, successful plan, run state transitions, task failure, safety event, duplicate webhook, and out-of-order event.
4. Each state transition preserves provider event time, receipt time, source revision, and correlation IDs.
5. Simulation and physical execution records remain distinct.
6. Telemetry excludes credentials, sample payloads, prompts, and raw personal data.
7. CI validates schema, fixtures, provenance completeness, and documentation links.
8. A live test-tenant experiment requires separate approval and produces an independently inspectable receipt.
9. Physical execution requires a separate facility-approved protocol and qualified operator authorization.

## 9. Rollout

- Phase 0 — research and diligence.
- Phase 1 — vendor-neutral contract and offline fixtures.
- Phase 2 — SDK installation and sandbox validation/planning, gated by tenant access and approval.
- Phase 3 — CELL virtual workcell prototype using synthetic deterministic fixtures.
- Phase 4 — live test-tenant integration and webhook verification.
- Phase 5 — facility-approved physical pilot, if justified by research and commercial results.

Promotion remains evidence-led and reversible. The adapter stays optional until a like-for-like evaluation demonstrates value against the existing simulation and orchestration baseline.
