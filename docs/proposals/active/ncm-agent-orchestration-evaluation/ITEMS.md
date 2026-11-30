# ITEMS — ncm-agent-orchestration-evaluation

## NCM-DOE-01 — Freeze evaluation contract and evidence ledger

- **State:** todo
- **Priority:** P1
- **Owner:** research/evaluation
- **Deliverable:** source-backed NCM claims ledger, pinned model/code/checkpoint identifiers, task contracts, scoring rules, and environment fingerprint definition.
- **Acceptance:** every reported result is tagged author-reported, independently reproduced, locally measured, or hypothesis; missing provenance remains unknown.

## NCM-DOE-02 — Define DoE cohort and treatment allocation

- **State:** todo
- **Priority:** P1
- **Owner:** DoE
- **Deliverable:** versioned cohort manifest with frozen task IDs, treatment arms, randomization/assignment seed, repetitions, blocking variables, and exclusion/abort rules.
- **Acceptance:** each canonical row is cohort × task × arm × repetition; task contract hash, environment fingerprint, benchmark version, and deterministic scorer remain fixed across compared arms.

## NCM-DOE-03 — Extend ATES evaluation and trace evidence

- **State:** todo
- **Priority:** P1
- **Owner:** ATES
- **Deliverable:** deterministic artifact validators and trace-compatible measurements for quality, boundary preservation, latency, throughput, retry/rejection, and cost/compute where available.
- **Acceptance:** deterministic failures short-circuit qualitative judging; judge weight remains ≤0.30 and cannot rescue deterministic failure; raw prompts, completions, secrets, private fixtures, and arbitrary tool payloads stay outside canonical telemetry.

## NCM-DOE-04 — Implement isolated bounded-artifact adapter

- **State:** todo
- **Priority:** P1
- **Owner:** adapter
- **Deliverable:** provider-neutral adapter contract for AR baseline and NCM experimental worker; output limited to schema-constrained text artifacts plus provenance/trace metadata.
- **Acceptance:** adapter exposes no tool execution, shell, filesystem mutation, Git mutation, production routing, or promotion authority; provider failure and abstention are explicit outcomes.

## NCM-DOE-05 — Run matched experiment and publish evidence

- **State:** todo
- **Priority:** P1
- **Owner:** evaluation
- **Deliverable:** reproducible report with matched AR/NCM cohorts, confidence intervals or uncertainty summaries, failure analysis, and adoption recommendation.
- **Acceptance:** compare at equal task contract, environment, concurrency, and task-success threshold; report p50/p95 latency, time-to-first-usable-artifact, throughput, retries, verifier rejection, and cost/compute when measurable.

## NCM-DOE-06 — Review adoption boundary

- **State:** todo
- **Priority:** P1
- **Owner:** operator + reviewers
- **Deliverable:** explicit decision record: reject, continue research, limited opt-in, or propose production integration.
- **Acceptance:** production integration requires a separate accepted item and existing dual-gate promotion; benchmark wins alone do not grant runtime authority.
