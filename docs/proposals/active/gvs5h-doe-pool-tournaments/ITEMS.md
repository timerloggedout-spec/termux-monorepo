# ITEMS — gvs5h-doe-pool-tournaments

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| G5DPT-001 | P1 | done | Register the immutable GVS5H source under `refTemplates/smods/` as a metadata-only inspiration reference. | Exact commit, README, method source, NOTICE, and split license boundary recorded; source-specific results excluded from local standings. |
| G5DPT-002 | P1 | done | Map GVS5H manager/worker/ledger mechanics onto the existing DoE pool, Scout, manager tournament, Mesh, and evidence contracts. | Managers request capability/task; Scout selects from live feed; worker calls use fresh contexts and one assigned task; team and member strata remain separate. |
| G5DPT-003 | P1 | done | Create the candidate campaign design and pre-register factors, control, blocks, outcomes, identity, and admission prerequisites. | `DESIGN.json` captures the 2×2 policy/composition design, matched single-call control, source pin, evidence contracts, and held dispatch state. |
| G5DPT-004 | P1 | done | Implement a deterministic offline plan/record adapter over the existing pool feed and campaign design. | `scripts/doe/pool_tournament_adapter.py` validates feed/census/snapshot freshness and source digests, eligible arms, record-stated specialty, frozen task/rubric/environment/budget/policy inputs, manager/worker instance keys, shared manager provider/model/inference settings, and repo-relative cohort artifact digests, and emits Scout requests without provider dispatch; record mode emits one schema-valid EXPERIMENT row per invocation with pair/order/SRM audit. Focused suite: 36 cases passed in a local harness using the repository EXPERIMENT schema; cohort template/schema validation, manager-configuration confound checks, and frozen artifact-digest checks included; repository CI pending. |
| G5DPT-005 | P1 | blocked | Run the first live tournament cohort through existing Scout → Mesh → dispatch machinery. | Fresh arm census, pool-cadence feed, published ledger snapshot, eligible pool, frozen task cohort/rubric/environment/budget, and per-stratum n/significance rules are evidenced before dispatch. |
| G5DPT-006 | P1 | done | Register a standalone paired competitive version arena for incumbent-native vs `gvs5h-ledger-v1`. | `experiments/doe/gvs5h-manager-version-arena/DESIGN.json` freezes manager version as the sole treatment; each pair shares task, Scout-selected roster, manager provider/model and non-policy inference settings, environment, rubric, policy artifacts, and equal budgets; randomized order, order audit, sample-ratio integrity, and independent evidence strata are specified. |

## Validation

- JSON parse: `experiments/doe/gvs5h-ledger-pool-tournament/DESIGN.json`
- Link/source check: campaign README ↔ integration contract ↔ inspiration register
- Repository gates: `scripts/ci/repo_gate.py`, `scripts/ci/termux_smoke.py`, and `scripts/ci/validate_siglary_mandate.py`
