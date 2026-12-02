# GVS5H Routing Comparison & Mixture Matrix

**State:** design candidate · FLY-021 workstream · live route admission held  
**Work item:** G5DPT-007 (routing MVT) + G5DPT-008 (mixture-method review)  
**Coordination:** [FLY-021 — GVS5H DoE Routing Arena](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/channels/gvs5h-doe-routing-arena.md)

## Experimental separation

| Study | Treatment factor | Held constant | Primary estimate |
|---|---|---|---|
| Manager-version arena | `manager_policy_version` | routing policy, task, Scout roster, environment, rubric, tools, resource ceilings | incumbent-native vs gvs5h-ledger-v1 manager effect |
| Routing MVT | `routing_policy_id` | manager policy/version, task cohort, Scout roster, environment, rubric, tools, resource ceilings | route-policy effect under matched workloads |
| Configured-instance MVT (optional follow-on) | `configured_instance_key` | routing policy, manager policy, task cohort, team design, resource ceilings | provider/model/configuration delivery effect |
| Route-mixture design | route-share vector `x = (x1, …, xk)` | total allocation, cohort, capability demand, quota epoch, response definition | response surface over feasible route proportions |

The manager-version arena estimates orchestration policy effects. Routing MVT estimates routing-policy effects. Configured-instance MVT estimates provider/model delivery effects. Mixture design estimates composition effects across route shares. Each study receives its own cohort, assignment record, and EXPERIMENT population.

## Routing MVT protocol

1. Pin the incumbent routing SSOT revision and each candidate routing-policy artifact by immutable ref and SHA-256.
2. Select treatment levels from the approved routing-policy inventory after the routing owner confirms eligibility.
3. Freeze one task cohort, manager version, Scout roster, tool inventory, environment fingerprint, rubric, and equal resource ceilings.
4. Use the existing `mvt_shuffle` assignment surface to randomize each matched task block across routing-policy levels; preserve seed, planned allocation, observed allocation, and sample-ratio audit. Keep the manager-version arena's paired version permutation separate from route-policy assignment.
5. Resolve the actual route through the existing router and live provider catalog. Record policy ID separately from the resolved route.
6. Stamp provider, model@version, configured instance key, route ID, catalog revision, quota epoch, execution adapter, and dispatch receipt after the route resolves.
7. Emit one canonical EXPERIMENT record per actual manager/worker invocation. Preserve skips, quota deferrals, provider failures, timeouts, blocked calls, and censored observations.
8. Evaluate deterministic correctness and integrated task acceptance first; report latency, cost, tokens, tool calls, availability, retry rate, route stability, and attribution confidence as secondary outcomes.

A routing-policy change starts a new cohort. Catalog membership is eligibility evidence; completed route resolution and invocation receipts establish execution evidence. Existing routing SSOT, Scout, Mesh, quota admission, and promotion gates retain authority.

## Route-mixture matrix

A mixture treatment is a vector of route shares:

\[
\sum_{i=1}^{k} x_i = 1, \qquad x_i \geq 0
\]

Each component represents a route-policy or configured route allocation selected by the approved design. The matrix records:

### Treatment identity

Each mixture campaign preregisters exactly one component class:

- **Policy-level mixture:** components are immutable `routing_policy_id` revisions; the estimand is the response surface over policy shares, with manager version and configured-instance eligibility held fixed.
- **Configured-instance mixture:** components are immutable `configured_instance_key` values; the routing policy is fixed, and the estimand is the response surface over provider/model/configuration shares.

Do not combine policy IDs and configured-instance keys in one share vector, or add manager-version/team-composition factors to a mixture campaign. Those change the treatment and require separate campaigns or a separately preregistered factorial design. A matrix records component identity and ref/hash, capability/task-family block, eligible capacity and quota epoch, target vector, assignment seed, planned slot allocation, observed route resolution, outcomes, uncertainty, feasibility, and attrition.

### Assignment and denominators

- **Randomized unit:** one frozen capability/task-family block × repetition batch, containing a preregistered set of invocation slots. Assign the whole batch to one target share vector using a recorded seed and materialized slot-allocation rule; each slot is an observation. A per-invocation assignment design is a different estimand and must be preregistered separately.
- **Inference unit:** batch randomization is the assignment unit; slots are nested observations. Use batch-level randomization inference or uncertainty clustered at the batch, not a slot-independent treatment test.
- **Assigned denominator (`N_assigned_batches[v,b]`):** every batch randomized to vector `v` in preregistered block `b`, whether or not any slot reaches dispatch. Keep assigned-vector counts by block for the intention-to-treat (ITT) comparison and sample-ratio audit.
- **Planned-share denominator (`N_planned_slots[v,b]`):** all frozen invocation slots in batches assigned to vector `v` in block `b`. For component `i`, `planned_share_{i|v,b} = planned_slots_{i,v,b} / N_planned_slots[v,b]`; publish counts and the target vector by vector and block.
- **Observed-share denominator (`N_resolved_slots[v,b]`):** slots assigned to vector `v` in block `b` with a first-dispatch route-resolution receipt. `observed_share_{i|v,b} = resolved_first_dispatch_slots_{i,v,b} / N_resolved_slots[v,b]`. A resolved route counts even if the subsequent provider/model call fails. Quota deferrals and blocks before route resolution stay in the assigned denominator but not this observed-share denominator.
- Retries are retained as separate invocation evidence and do not add slots to the primary share denominator. Report retry route changes separately. Audit assigned-vector balance and realized component shares as distinct checks.
- **Outcome denominator (`N_outcome[v,b,metric]`):** slots assigned to vector `v` in block `b` with a valid measured value for that metric. Publish it beside the corresponding assigned-batch, planned-slot, and resolved-slot counts; never present a conditional denominator as the ITT denominator. Pool across blocks only with preregistered weights.

### Outcomes and attrition

Retain every assigned slot, including quota deferrals, route-unresolved blocks, skips, provider/model failures, timeouts, and censored or superseded observations. Record disposition, stage (pre-route, post-route, or post-dispatch), reason, and censor time where applicable; do not silently reallocate or drop an assigned slot.

Report ITT by assigned vector with all assigned batches/slots retained. Define availability outcomes before generation so pre-dispatch deferrals and blocks have an explicit disposition. For quality/performance metrics, report the observed-outcome denominator and conditional estimate alongside ITT; do not impute a missing quality score as success or failure unless that rule was preregistered. Censored outcomes remain censored with their reason and horizon, not silently excluded.

The quota owner supplies feasible share bounds from a fresh published ledger snapshot. The DoE owner reviews the mixture class, constraints, design region, and response model before generator admission. The existing taxonomy lists mixture as a candidate design class; a tested generator and tests remain admission requirements.

The first implementation increment should produce an offline design matrix and feasibility audit, including the seeded slot schedule and all denominator counts. The mixture remains a candidate pending that generator and its tests. This specification does not authorize live allocation or dispatch; any later live allocation follows the existing pool/quota and dispatch owners after a frozen cohort and explicit approval.

## Matrice / Siglary alignment

The Linguist Matrice lane reviews:

- factor names, levels, and units;
- assignment and response notation;
- route-share vector and sum constraint;
- block, stratum, and configured-instance identity;
- evidence-field names and three-valued outcome semantics;
- machine/human Agent document projection parity.

Use the canonical Notation Matrice and Siglary registry as the notation authority. The routing matrix remains an experimental design artifact; it does not become a routing authority.

## Admission and promotion

Admission requires fresh pool cadence, arm census, complete published quota/ledger snapshot, eligible route treatments, approved routing-policy refs, source-backed specialty evidence, frozen task cohort, configured-instance stamps, equal resource ceilings, and a pre-registered accumulation/significance rule.

Promotion requires exact-head repository gates, deterministic verification, completed paired evidence, per-class uncertainty/significance, attribution integrity, and owner review. A descriptive route mix or offline matrix alone earns no production-route or winner credit.

**Current disposition:** design coordination registered; route treatments and mixture generator await owner review; live dispatch held; winner and standings `NOT_ESTABLISHED`.
