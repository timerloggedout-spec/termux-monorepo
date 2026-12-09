# QUE #5646 — Sensitivity appendix (nine-method ARM)

**Scope:** Tab A continuation for PR #6067. Baseline source: `SCORING-5646-NINE-METHOD-COMPARISON.md`.  
**Baseline:** 33-channel cohort FLY-001–FLY-033; complete-case M1/M4 comparison n=10.  
**Purpose:** one-factor-at-a-time sensitivity; ordinal agreement is measured against the published T4–T0 ground-truth tier, with higher tier treated as better and lower method rank as better. The published M4 lead is `ρ=0.644; τᵦ=0.540` versus M1 `ρ=0.529; τᵦ=0.386`.

## 1. Sensitivity table

All coefficients below use tie-aware average ranks and Kendall `τᵦ`. Values are rounded to three decimals. “M4 vs M1” is the direct rank-order association between the two methods; “M1 / M4 vs truth” reproduces the comparison basis of the published lead.

| One-factor perturbation | Complete-case n | M1 vs truth ρ / τᵦ | M4 vs truth ρ / τᵦ | M4 vs M1 ρ / τᵦ | M4 lead survives? |
|---|---:|---:|---:|---:|---|
| Baseline | 10 | 0.529 / 0.386 | **0.644 / 0.540** | 0.815 / 0.714 | YES |
| (a) Drop retired FLY-006 | 10 | 0.529 / 0.386 | **0.644 / 0.540** | 0.815 / 0.714 | YES — unchanged |
| (b) Drop partial-linkage FLY-002, FLY-018, FLY-033 | 7 | 0.715 / 0.615 | **0.906 / 0.839** | 0.709 / 0.600 | YES — stronger vs truth |
| (c) Add FLY-034 as counterfactual channel | 11* | 0.561 / 0.397 | **0.646 / 0.523** | 0.862 / 0.769 | YES — under stated counterfactual |
| (d) Reweight M6 five-channel subset to full-cohort weight | 5 (M6) | — | — | M6 vs M1: 1.000 / 1.000 | YES — M4 baseline lead unchanged |
| (e) Flip FLY-033 census membership out of direct-work cohort | 9 | 0.731 / 0.583 | **0.890 / 0.778** | 0.746 / 0.647 | YES — stronger vs truth |

* **FLY-034 counterfactual convention:** assign provisional ground-truth T1 (protocol/design artifact; status remains proposed), then place it last in both M1 and M4 as a conservative rank-floor stress assumption. This is a sensitivity assumption, not an observed M1/M4 score. FLY-034 has no linked QUE item; the Registry says QDesk linkage is pending, live watcher application/two ticks are pending, and second-party round-trip ACK is pending. Under strict complete-case scoring, FLY-034 remains unranked and the baseline n=10 coefficients remain exactly unchanged.

### Per-perturbation readout

**(a) Retired FLY-006 removed.** FLY-006 is T4 but QUE-unlinked and unranked by M1–M9. Removing it changes the cohort accounting denominator from 33 to 32; it leaves the ten-channel complete-case set, rank vectors, and all reported correlations unchanged.

**(b) Three partial-linkage rows removed.** The three rows are FLY-002 (1/3 refs ranked), FLY-018 (1/2), and FLY-033 (101/175 group-member refs). Removing them leaves seven comparable channels. M4 rises to ρ=0.906 / τᵦ=0.839 versus M1 at ρ=0.715 / τᵦ=0.615. M4's advantage survives and widens against the ground-truth tiers. This is a conditional result on the seven remaining channels, not evidence that linkage coverage has improved.

**(c) FLY-034 added as a 34th channel.** The source supports a provisional T1 interpretation because a protocol/design artifact and research/coordination record exist; its status is proposed and execution receipts, QDesk linkage, live watcher ticks, and second-party ACK remain pending. For a numeric stress test only, the channel is assigned the bottom rank in both methods. M1 becomes ρ=0.561 / τᵦ=0.397; M4 becomes ρ=0.646 / τᵦ=0.523. M4 remains ahead. The strict evidence-only result is unchanged n=10 because neither method can rank an unlinked channel. The rank-floor imputation must remain visibly counterfactual.

**(d) M6 subset reweighted.** M6 ranks five channels: FLY-001, FLY-033, FLY-002, FLY-019, and FLY-012. Its order is identical to M1 on those five shared channels. Giving each observed M6 row a uniform expansion weight of 33/5 = 6.6 leaves weighted ordinal correlation invariant: M6 vs M1 remains ρ=1.000 / τᵦ=1.000 on the shared subset. M6's ground-truth agreement remains ρ=0.000 / τᵦ=0.000. Reweighting changes representation weight, not missing channel observations or rank order; no 33-channel M6 composite is identifiable without an explicit missing-data rule.

**(e) FLY-033 census-membership flip.** Remove FLY-033 from the direct-work cohort while retaining FLY-001 as the execution channel. The resulting n=9 metrics reproduce the document's existing sensitivity result: M1 ρ=0.731 / τᵦ=0.583; M4 ρ=0.890 / τᵦ=0.778. M4's lead survives and strengthens. This is a relation-semantics sensitivity, not a Registry mutation.

## 2. Flip analysis

**Observed result:** none of the five one-factor perturbations flips M4's lead. In every computable case, M4 remains above M1 on both Spearman ρ and Kendall τᵦ.

**Highest flip-risk perturbation: (c), FLY-034 counterfactual inclusion.** It is the only tested perturbation whose method rank and outcome tier are not fully established by the scoring inputs. The stress result above uses a deliberately conservative T1 / last-rank convention and still preserves M4's lead. Alternative FLY-034 rank or tier assignments could move coefficients, but current evidence does not authorize a numeric M1/M4 rank. Treat the strict complete-case result as binding and the 34th-row result as a bounded illustration only.

**Why the other perturbations are less likely to flip the result:**
- (a) FLY-006 is outside the ranked complete-case set; removal is mathematically inert for these coefficients.
- (b) dropping the three partial rows increases both M1 and M4 agreement and leaves M4 ahead.
- (d) uniform M6 reweighting preserves ordinal ranks; M6 remains a separate five-row control and does not enter an aggregate ARM formula.
- (e) removing FLY-033 increases both methods' agreement and increases the M4-minus-M1 margin.

**Residual structural flip risks outside this one-factor set:** relation typing for FLY-014 / #5587, blocker/dependency evidence, lease-state reconciliation, and the absence of full-cohort ranks for M7–M9. FLY-014 currently rises with FLY-013 through a fix-spec reference. Correcting that relationship may change M4's required-upgrade cohort and deserves a separate pre-countersign test.

## 3. QDesk / DoE countersign confidence

**Confidence: MODERATE for M4's relative lead on the observed comparable cohort; LOW for full-cohort superiority or production binding.**

Evidence supporting the relative lead:
- M4 exceeds M1 on both ordinal metrics at baseline and under all five tested perturbations.
- Removing partial-linkage rows and flipping FLY-033 to census-only both strengthen M4's measured agreement.
- The FLY-034 conservative rank-floor counterfactual retains the lead.

Limits on the countersign claim:
- M1–M5 rank only 10/33 channels; three are partial-linkage rows. M6 ranks 5/33; M7–M9 have zero fully rankable channels.
- The baseline is n=10 and is selected by QUE linkage, not a random or full-outcome sample.
- FLY-014's #5587 reference is a fix-spec relation, while M4 currently promotes it with FLY-013.
- B/U/E evidence remains unproven; blocker flags and Gantt dependency edges remain unobserved.
- M6's five-row set is affected by claimed-state filtering while live claim census is empty.
- FLY-034 remains proposed and lacks QDesk linkage and execution/ACK completion.

**Countersign recommendation:** approve M4 as the leading *draft comparison arm* only, conditional on explicit relation typing (especially FLY-014 and FLY-033), blocker/dependency evidence, lease-stamp reconciliation, and a fresh FLY-034 admission/scoring event. Retain M1 as binding until those gates close. Keep Registry priority objects at 0/34 and method promotions at zero pending QDesk / DoE approval.

## 4. Auditable calculation record

### Inputs and rank vectors

Ground-truth tiers for the baseline ten-channel cohort:
- T3: FLY-001, FLY-013
- T2: FLY-002, FLY-012, FLY-014, FLY-019
- T1: FLY-018, FLY-033
- T0: FLY-031, FLY-032

M1 average ranks:
- FLY-001=1.5; FLY-033=1.5; FLY-002=3; FLY-019=4; FLY-012=5
- FLY-013=6.5; FLY-014=6.5; FLY-031=8; FLY-018=9.5; FLY-032=9.5

M4 average ranks:
- FLY-001=1.5; FLY-033=1.5; FLY-013=3.5; FLY-014=3.5; FLY-002=5
- FLY-019=6; FLY-012=7; FLY-031=8; FLY-018=9.5; FLY-032=9.5

M6 average ranks on its eligible five-channel subset:
- FLY-001=1.5; FLY-033=1.5; FLY-002=3; FLY-019=4; FLY-012=5

### Reproducibility rules

1. Use complete-case rows for each named method; preserve tied positions with average ranks.
2. Encode ground-truth tier T0–T4 as ascending ordinal values 0–4.
3. Reverse method ranks so higher method value aligns with higher ground-truth tier.
4. Compute Spearman correlation on those ordinal vectors and Kendall tau-b to account for ties.
5. Apply each perturbation independently to the baseline; do not combine perturbations.
6. For (d), apply a constant 6.6 row weight to each M6 observation; a constant multiplier leaves rank correlation unchanged.
7. For (c), label the T1 / last-rank assignment as a counterfactual imputation. Report the strict evidence-only complete-case result separately.

### Alternatives and convergence / divergence

- **Alternative: delete every unranked channel from the cohort.** The comparison already uses complete-case rows per method; changing the scored-cohort denominator alone does not alter a rank statistic. Report cohort accounting separately from method rankability.
- **Alternative: impute FLY-034 as an observed numeric scorer result.** Use the provisional T1 / last-rank convention only as an explicitly counterfactual stress test. Preserve unranked status for the evidence-only result.
- **Alternative: treat M6 expansion weight as new observations.** Uniform replication changes nominal mass but supplies no new ordering information. The five-row control remains n=5 for inference.
- **Convergence:** M4 leads M1 on both metrics across every tested perturbation; the partial-row and FLY-033 exclusions strengthen the observed lead.
- **Divergence:** FLY-034's outcome/rank remains assumption-sensitive; FLY-014 relation typing may be more consequential than the tested cohort perturbations; M6's lease-state filter yields a narrow, nonrepresentative control set.
- **Decision:** M4 remains the leading draft arm for QDesk / DoE review. Evidence supports conditional countersign of the comparison design, while production binding remains with M1 until the listed gates close.

## 5. Source references

- Baseline comparison and method tables: [SCORING-5646-NINE-METHOD-COMPARISON.md](https://github.com/timerloggedout-spec/termux-monorepo/blob/chatgpt/scoring-5646/docs/ops/flywheel-comms/SCORING-5646-NINE-METHOD-COMPARISON.md)
- FLY-034 Registry row: [REGISTRY.json](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/REGISTRY.json)
- FLY-034 channel evidence: [coreweave-forge.jsonl](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/channels/coreweave-forge.jsonl)
- PR #6067: [GitHub pull request](https://github.com/timerloggedout-spec/termux-monorepo/pull/6067)

---
**Implements:** DLM-009 · QUE #5646  
**Review state:** sensitivity appendix committed; QDesk / DoE countersign pending  
**Execution state:** documentation-only; Registry priority objects unchanged.
