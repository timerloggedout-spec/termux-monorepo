# DEBATE — AWS Free Tier & Strands Decider Engineering Oracle

**Purpose:** independently rank proposal concepts and surface hard-stop risks. This is not a vote on AWS account creation, a deployment authorization, or evidence that any concept works.

## Decision under review

Which experiments should be implemented first in the isolated proposal silo, before any AWS account creation or resource provisioning?

Concept details and kill criteria: [EXPERIMENT-MATRIX.md](EXPERIMENT-MATRIX.md). Scope, gates, and acceptance criteria: [RFP.md](RFP.md).

## Round 0 — driver shortlist (not a ballot)

The driver proposes starting with:
1. E-05 Adversarial Evidence Firewall
2. E-01 Evidence-Gated Engineering Oracle
3. E-03 Counterfactual Replay

Rationale: safety and policy integrity first; then validate the core decision contract; then test evidence sensitivity. This ordering is provisional and must not be represented as consensus.

## Independent ballot protocol

Each eligible human reviewer should submit a separate ballot before group discussion:

- Rank at least three experiment IDs (1 = highest priority), or abstain.
- State one falsifiable reason for the top choice.
- Cite repository or external evidence, or explicitly state that the judgment is a hypothesis.
- Identify a disqualifying risk and the condition that would change the ranking.
- Disclose relevant conflicts or implementation ownership.
- Do not use an LLM-generated ranking as a human vote.
- Do not coordinate ballots before submission; the registrar should preserve timestamps and attribution as permitted.
- Nonresponse, emoji reactions, comments, author count, model agreement, and generated rubric scores are not votes.

## Aggregation

After the ballot window closes, the registrar records the eligible voter set, number invited, ballots received, abstentions, incomplete ballots and conflicts. Publish the aggregation method before calculating a result. Preserve dissent and uncertainty; do not erase minority objections into a single score.

A tie, missing evidence, or unresolved high-severity security concern returns to a new independent round. A ranking decides experiment order only. Account creation, paid use, deployment and promotion each require their own explicit gate.

## Oracle / model participation

Models may generate candidate hypotheses, counterarguments, test designs, and evidence summaries. These are advisory inputs only. They cannot cast votes, manufacture consensus, self-approve their outputs, or authorize actions.

## Term record

```text
term: aws-free-tier-strands-decider/experiment-order/round-1
status: OPEN_FOR_INDEPENDENT_HUMAN_BALLOTS
opened: 2026-10-23
deadline: set by human registrar
scope: experiment sequencing only
account_creation_authorized: false
aws_resources_authorized: false
paid_invocations_authorized: false
votes_received: 0
consensus: NONE
registrar: UNASSIGNED
```

## Ballots

_No ballots have been received or recorded yet._

## Telemetry-acquired Delphi evidence (authoritative collection path)

The Delphi process is **telemetry-led**, not dependent on manually soliciting every ballot in chat. The collection plane should acquire results from registered collaborators and 3L0 Delphi Oracle provider/model analogs, normalize them into a common result envelope, and preserve the source identity class and provenance.

### Source classes (never collapse these labels)

- `HUMAN_COLLABORATOR`: a distinct human reviewer with a verifiable GitHub identity and recorded ballot.
- `MODEL_PROVIDER`: an independent provider/model execution with provider, model/version, run ID, prompt/fixture version, and response hash recorded.
- `LOCAL_BASELINE`: deterministic non-model comparator.
- `AUTOMATION_GATE`: CI, schema, policy, test, and evidence checks.
- `DRIVER_SYNTHESIS`: authored synthesis, not a ballot.

Model/provider analogs are valuable independent experimental observations, but they are **not human votes** and cannot satisfy a human-quorum requirement. Multiple runs from one provider/model family are repeated measures, not automatically independent voters. Correlated models, shared upstream models, copied prompts, and shared toolchains must be marked as dependency clusters before aggregation.

### Telemetry acquisition and result contract

The collector should ingest only completed, attributable results; deduplicate by `term_id + source_id + run_id`; retain raw evidence only where policy permits; and publish a sanitized immutable receipt. Missing, skipped, timed-out, invalid, rate-limited, and failed results remain explicit states and must never be counted as negative votes or silently dropped.

Minimum normalized envelope:

```json
{
  "schema_version": "delphi-result/v1",
  "term_id": "aws-free-tier-strands-decider/experiment-order/round-1",
  "source_class": "MODEL_PROVIDER",
  "source_id": "provider/model-version",
  "run_id": "stable-run-id",
  "fixture_set_hash": "sha256:...",
  "proposal_commit": "git-sha",
  "result_state": "COMPLETED",
  "ranked_experiments": ["E-05", "E-01", "E-03"],
  "hypothesis": "falsifiable statement",
  "evidence_refs": [],
  "confidence": null,
  "limitations": [],
  "dependency_cluster": "provider-family-or-unknown",
  "started_at": "ISO-8601",
  "completed_at": "ISO-8601",
  "response_hash": "sha256:...",
  "redaction_status": "PASS"
}
```

The example is a schema illustration, not a real result. No provider outputs, human ballots, confidence values, or consensus have been fabricated.

### Collection workflow

1. Freeze the term, fixture set, rubric, candidate list, and aggregation rule.
2. Dispatch equivalent independent tasks to the registered provider/model panel and eligible human collaborators; blind candidates where practical.
3. Collect callbacks/artifacts through the existing telemetry/provider-batch integrations when they support the contract; do not create a parallel workflow until the existing path has been inspected and verified.
4. Validate schema, attribution, run state, fixture hash, source/dependency cluster, redaction, and duplicate key.
5. Store raw responses under access/retention policy; publish sanitized receipts and per-source results.
6. Aggregate human ballots separately from model/provider observations and deterministic/CI gates.
7. Publish disagreement, missingness, uncertainty, and dissent alongside any aggregate ranking.
8. Trigger the next round only from a validated collection state; never treat a merge, green workflow, queued dispatch, or provider acknowledgement as an experiment result.

### Independence and anonymity

Use stable pseudonymous voter/source IDs in the public report, with a restricted mapping for authorized auditors where needed. Anonymity is not a license to erase provenance: the system must still detect duplicate ballots, repeated model identities, dependency clusters, and conflicts. Human identities are not to be exposed publicly by default; provider/model identity and model version should remain visible unless a documented safety reason requires limited disclosure.

### State accounting

Track these independently:

```text
INVITED -> DISPATCHED -> RECEIVED -> VALIDATED -> INCLUDED_IN_ANALYSIS
                     \-> TIMEOUT / FAILED / INVALID / DUPLICATE / REDACTED
```

Only `VALIDATED` records are eligible for analysis. `INCLUDED_IN_ANALYSIS` means the result contributed to a named analysis, not that it was a vote. Human ballots, model outputs, baseline measurements, and CI gates have separate denominators.

## Open questions

1. Which three experiments maximize information gain per unit of engineering time before account creation?
2. Which failure modes must be hard-stop disqualifiers even if weighted scores are high?
3. What evidence is sufficient to proceed from local prototype to account creation?
4. Who will serve as human registrar and what is the ballot close time?
5. Is the hackathon submission still feasible under the official deadline and all eligibility requirements?

## Scope guardrails

- No AWS account or resource was created by opening this debate.
- No Free Tier entitlement, promotional credit, or zero-cost usage is assumed.
- No ballot or consensus is implied by the driver's recommendation.
- No experiment may send private repository/user data to external services without a separate data-flow review and explicit authorization.
- Any implementation result must distinguish COMMITTED, EXECUTED, VALIDATED and PROMOTED; queued or planned work is not success.

## Amendment — revision-round openness-to-revision scoring

This amendment adds an explicit measure of evidence-responsive revision to the Delphi revision process. It supplements the standing dimensions **Evidence**, **Breadth**, **Plan**, **Risk**, and **Certainty**. It applies to revision rounds and preserves the independent ballot, source-attribution, aggregation, and authorization boundaries above.

### Revision-round record

For each participant or provider observation entering a revision round, preserve a versioned record containing:

- `source_class`, `source_id`, `run_id`, `term_id`, and the applicable fixture/rubric version.
- `initial_position` and `revised_position`, using the same ranked candidate identifiers and scale.
- `position_delta`, identifying each changed rank, retained rank, addition, or removal.
- `new_evidence_refs` and a short account of which evidence was decisive, non-decisive, or unavailable.
- `revision_rationale`, explaining the relationship between the evidence and the revised or retained position.
- `certainty_before` and `certainty_after`, recorded separately from openness-to-revision.
- `revision_conditions`, stating what additional evidence would cause a further change.

Preserve the original position and each subsequent revision as an append-only history. A revised ranking without its prior position, evidence references, and rationale is ineligible for this dimension's score.

### Openness-to-revision rubric

Score each revision record from 0 to 5 as the sum of two independently recorded components:

**Position responsiveness, M (0–2)**

- **0:** The participant ignores or materially misrepresents relevant new evidence.
- **1:** The participant engages with the evidence but the position change or retention is only partially responsive.
- **2:** The participant makes a proportionate, evidence-linked position change, or explicitly retains the position after substantive evaluation of the new evidence.

**Rationale quality, Q (0–3)**

- **0:** No rationale is supplied.
- **1:** The rationale is an assertion with no traceable evidence relationship.
- **2:** The rationale explains how cited evidence supports the position change or justified retention.
- **3:** The rationale distinguishes decisive from non-decisive evidence, addresses material trade-offs, and states conditions that would trigger further revision.

`O = M + Q`, where `0 ≤ M ≤ 2`, `0 ≤ Q ≤ 3`, and `0 ≤ O ≤ 5`.

Credit evidence-grounded movement and evidence-grounded retention equally. Score the quality of the reasoning rather than the direction or magnitude of movement. A change made without a relevant evidentiary rationale earns no movement credit. Certainty changes remain visible in the Certainty dimension and do not substitute for `O`.

When the round supplies no new or reviewable evidence, record `O = null` with the reason; carry forward the prior five-dimension result without imputing a revision score. Preserve missing, invalid, and unavailable states in the receipt.

### Formula delta

Let `S5` be the existing aggregate of the five standing dimensions, normalized to the 0–5 scale, using the aggregation method frozen for the term. For a valid revision-round record:

```text
S6 = 0.90 × S5 + 0.10 × O
O  = M + Q
0 ≤ S5, O, S6 ≤ 5
```

The 10% revision weight adds openness-to-revision while retaining 90% of the existing aggregate. The original five dimension scores and `S5` remain in the receipt so the pre-amendment result stays reproducible. A record with `O = null` retains `S5` as its reported aggregate and carries an explicit `revision_score_status: NOT_SCORABLE`; the reducer must not treat null as zero.

### Source and authority preservation

The existing source classes remain unchanged: `HUMAN_COLLABORATOR`, `MODEL_PROVIDER`, `LOCAL_BASELINE`, `AUTOMATION_GATE`, and `DRIVER_SYNTHESIS`.

- `HUMAN_COLLABORATOR` records remain the only human ballots.
- `MODEL_PROVIDER` records remain attributed model observations; model revisions and scores remain advisory evidence, not human votes.
- `LOCAL_BASELINE` remains the deterministic comparator and may establish a reference position, not a ballot.
- `AUTOMATION_GATE` remains a validation/control signal, not a ballot or opinion-bearing participant.
- `DRIVER_SYNTHESIS` remains authored synthesis, not a ballot; it cannot be scored or counted as an independent participant.

Keep human ballots, model/provider observations, local-baseline measurements, automation-gate results, and driver synthesis in separate denominators and reporting lanes. Revision scores describe evidence responsiveness; they do not create votes, satisfy human quorum, establish consensus, or authorize account creation, paid use, deployment, implementation, or promotion.

### Reference fixtures

Three illustrative revision-round fixtures exercise the rubric and formula: [`openness-revision-rounds.v1.json`](fixtures/openness-revision-rounds.v1.json). They cover evidence-grounded position movement, cosmetic rewording without evidence engagement, and unchanged position with evidence-grounded retention. Fixture records are synthetic test data, not ballots, provider results, or consensus.

### Reporting

Publish `M`, `Q`, `O`, the five standing dimension scores, `S5`, `S6` where scorable, position history, evidence references, source class, and missingness/limitations for each included revision record. Report distributions and dissent by source class and dependency cluster. Keep the frozen aggregation rule and all prior round receipts available for audit.
