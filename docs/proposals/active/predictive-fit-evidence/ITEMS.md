# ITEMS — predictive-fit-evidence

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| PFE-001 | P1 | done | Reconcile OpenAI predictive-fit research with existing repository DoE/MVT/ATES/MoneyBall/3L0 contracts; settle names and boundaries. | Research basis and existing SSOTs cited; existing experiment framework reused; new identifiers remain distinct from the service brand. |
| PFE-002 | P1 | done | Define the metric family, equations, comparability rules, uncertainty, and calibration separation. | NLL, exponential transform, byte normalization, Brier, ECE, and treatment-effect definitions documented; missingness and protocol incompatibility remain explicit. |
| PFE-003 | P1 | done | Define the pre-registered 2×2×2 model-route × prompt-policy × manager-policy DoE/MVT campaign. | Eight arms; task blocking; randomized order; existing EXPERIMENT identity; primary/secondary outcomes; power/MDE and multiplicity rules fixed before execution. |
| PFE-004 | P1 | executing | Add strict `3l0.model_fit.v1` schema and privacy-safe contract tests. | Schema validates held-out/generation records, explicit null/status states, token/byte comparability, calibration, and block-bootstrap uncertainty; raw payload fields remain outside the contract. |
| PFE-005 | P1 | executing | Add pure predictive-fit and calibration reducers. | Hand-calculated fixtures validate NLL, byte normalization, exponential transform, document-block bootstrap uncertainty, Brier, ECE, finite-value handling, and null semantics. |
| PFE-006 | P1 | executing | Register and validate `model-fit-x-manager-v1` using the existing full-factorial generator, seeded block assignment helper, and ATES. | Full-factorial arms, assignment seed, factor hashes, block identity, and EXPERIMENT links validate; fit remains a measured covariate. |
| PFE-007 | P1 | executing | Add a read-only PFE diagnostic view for 3L0; preserve the existing MoneyBall consumer seam. | Existing 3L0 score records and MoneyBall weights remain unchanged; the diagnostic view carries sourced PFE values, comparability, uncertainty, calibration, and task-outcome intervals; incomparable/missing evidence stays NOT_ESTABLISHED. |
| PFE-008 | P1 | executing | Add deterministic CI validation and sanitized evidence artifacts. | Focused tests, repo-gate, Siglary validator, and Termux smoke pass on the same SHA; CI uses fixture-only calculations; artifacts contain metadata only. |
| PFE-009 | P1 | queued | Execute a bounded, pre-registered online cohort and assess out-of-sample decision value. | Cohort uses immutable tasks/configurations, sufficient powered sample, independent scoring, uncertainty, cost guardrails, and documented limitations; promotion requires independently verified online outcomes. |

## Validation

- `python3 -m unittest tests.test_model_fit tests.test_model_fit_doe_contract tests.test_model_fit_projection -v`
- `python3 deepcli/tests/test_observatory.py -v`
- `python3 -m json.tool docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json`
- `python3 scripts/proposals/validate_registry.py`
- `python3 scripts/ci/repo_gate.py`
- `python3 scripts/ci/validate_siglary_mandate.py --base origin/master`
- `python3 scripts/ci/termux_smoke.py`

The feature branch contains the design, schema, reducers, campaign assignment, and 3L0 diagnostic view. Same-SHA Actions evidence remains pending; treatment-level pins and the online cohort remain queued.
