# Adaptive Thinking-Style Orchestration — Design

## Intent

Add a governed reasoning-strategy layer to Termux MonoRepo so reasoning styles can be composed into versioned profiles, assigned by a declared adaptive policy, and compared through the existing DoE/MVT/ATES evidence path. The audience is Brain, DoE, Routing, QUE/QDesk, SHE, and collaborator/skill maintainers.

## Why

The repository already has a provider-neutral Brain kernel with a Strategy stage and Adaptive/Fast/Standard/Deep depth modes. It also has an established DoE family, canonical EXPERIMENT records, ATES execution invariants, and a manager-version arena. A versioned strategy treatment allows reasoning-method effects to be studied separately from provider, model, manager, route, and environment effects.

## Goals

- Establish ten versioned style identifiers and clear operational definitions.
- Compose profiles with one primary and up to two secondary styles.
- Define adaptive routing as a preregistered policy over task classes.
- Specify three rounds, per-arm receipts, blind ballots, weighted scoring, uncertainty, and promotion.
- Add a metadata-only JSON Schema companion to canonical EXPERIMENT records.
- Link Brain Strategy-stage integration and register the work through proposal governance and FLY-021.

## Non-goals

- Runtime provider/route changes in this increment.
- New orchestration, queue, memory, or policy authority.
- Raw prompts, completions, hidden reasoning traces, or tool payload collection.
- Automatic promotion from a score.
- Replacement or duplication of EXPERIMENT, ATES, MVT, DoE, QUE, SHE, or Moneyball/3L0 contracts.

## Approaches considered

1. **Provider/model tournament:** easy to execute with current routing machinery, but confounds reasoning style with provider and configured-instance effects. Rejected as the primary design.
2. **Free-form agent prompt variants:** flexible, but weakly reproducible, hard to version, and difficult to separate from tool/prompt changes. Rejected.
3. **Versioned style profiles + controlled DoE/MVT:** defines style as a treatment, freezes or blocks execution factors, and uses canonical EXPERIMENT records with a companion tournament envelope. Chosen because it preserves existing authorities and yields attributable comparisons.

## Design

- Ten styles are registered as stable IDs: first_principles, analytical, systems, lateral, critical, divergent, convergent, probabilistic, analogical, metacognitive.
- A profile has one primary style and up to two ordered secondary styles.
- An adaptive profile maps predeclared task classes to approved profile versions. The mapping remains frozen for a cohort.
- The Strategy stage is the Brain integration seam. Brain remains a reasoning kernel; StageBackend supplies reasoning, PolicyGate retains existing policy delegation, and QUE owns admission/lifecycle.
- DoE defines randomized blocked design; MVT assigns arms and records per-run canonical EXPERIMENT entries; ATES executes under existing hard invariants.
- The companion schema records round, arm, receipt, ballot, outcome, confidence, and promotion state by reference. Raw reasoning content is excluded.
- Three rounds are required: screening, paired challenge, confirmation. Every arm receives a per-run receipt.
- Weighted score prioritizes correctness and integrated quality; efficiency is capped at 5%. Hard safety/privacy/policy gates remain non-compensable.
- Promotion requires a completed three-round cohort, complete receipts/exclusions, hard-gate success, preregistered practical effect, positive lower uncertainty bound, holdout confirmation, and an explicit owner decision.

## Constraints

- Existing Brain stage order and policy/execution ownership remain unchanged.
- Existing EXPERIMENT schema remains canonical for per-run records.
- MVT/DoE/ATES nesting and counting rules remain unchanged.
- FLY-021 is the coordination channel; its existing participant, cadence, owner, and post-class boundaries remain authoritative.
- QUE #5584 remains a separate DOE-NAME tournament; its three-round and explicit-decision pattern is precedent, while its scoring rubric remains name-specific.
- Privacy boundary is metadata-only.
- Repo gates and Siglary validation run on the exact candidate SHA.

## Implementation boundary

This increment publishes the report, companion schema, Brain reference, proposal manifest/items, CLAUDE route, and FLY-021 design-proposal event. Runtime Strategy-stage adapter and tournament dispatch remain follow-on items requiring owner review, tests, and fresh cohort evidence.

## Success criteria

- Proposal and item IDs are registered and cross-linked.
- JSON Schema parses and rejects unknown fields by default.
- Brain kernel documentation points to the strategy-profile contract.
- FLY-021 contains a design-proposal event with evidence refs and unresolved owner decisions.
- Exact-head CI validates proposal registry, JSON, Siglary, repo gate, and Termux smoke.
- Preserve live route, queue, provider admission, and runtime strategy behavior throughout this increment.
