# SDD ledger — plan: docs/superpowers/plans/2026-11-30-predictive-fit-evidence.md

## Pre-flight interface map

- Task 1 → Task 2: the strict Model Fit event contract defines metric names, units, null semantics, and comparability metadata consumed by the pure reducers.
- Task 1 + Task 3 → Task 4: PFE evidence IDs, configured-instance keys, cohorts, and EXPERIMENT records feed the read-only 3L0 diagnostic view.
- Task 3 → Task 5: the eight-arm factorial design and assignment helper receive deterministic CI contract tests.
- Task 4 → Task 5: the diagnostic projection and score-plane boundaries receive isolation tests.

## Rulings

- **Ruling:** Use the GitHub feature branch and GitHub Actions as the execution workspace. The current tool environment exposes GitHub repository operations and Actions evidence; local worktree/task-start/task-done scripts are unavailable. Cost if wrong: local test output and a locally observed TDD red phase remain unavailable; remote same-SHA checks provide the verification record.
- **Ruling:** Keep the PFE event as a 3L0-owned measurement input. The first consumer is a read-only 3L0 diagnostic view; MoneyBall consumes 3L0 score artifacts through its existing seam. Cost if wrong: an incorrect cross-plane dependency would require a schema and consumer migration.
- **Ruling:** Treat model fit as an observational model attribute. Randomized factors are model route, prompt policy, and manager policy. Cost if wrong: causal attribution could be overstated; reports retain the model-route package interpretation and out-of-sample validation gate.

## Task status

| Task | State | Evidence |
|---|---|---|
| 1 — evidence schema | implemented; CI pending | `docs/ops/corpus/MODEL-FIT-EVIDENCE.schema.json`, schema tests |
| 2 — pure reducers | implemented; CI pending | `she/metrics/model_fit.py`, hand-calculated metric tests |
| 3 — DoE/MVT campaign | design and assignment helper implemented; CI pending | `experiments/doe/model-fit-x-manager/DESIGN.json`, `randomized_block_order`, factorial tests |
| 4 — 3L0 diagnostic view | implemented; CI pending | `she/metrics/model_fit_projection.py`, join and Wilson interval tests |
| 5 — CI/evidence validation | wired; CI pending | Agent Quality Lane, repo gate, Siglary, proposal lifecycle, Termux smoke |

## Verification record

- Test files were authored before their corresponding production modules and reducers.
- Wolfram symbolic/numeric checks: exponential/geometric-mean identity; derivative identities; Wilson interval algebra and 95% example; Brier and ECE hand fixtures; paired-binary variance identity; seven-contrast power constants.
- Latest PR head: `577fb08f103a818680b1ec3fece67fb3fda62cf8`.
- Latest Actions state at ledger update: Agent Quality Lane, DO Statement Style, repo gate, proposal lifecycle, and Termux smoke queued/pending.
- Vercel status previously reported a build-rate-limit failure; this is external to the repository checks.
- PR: #5969, draft, base `master`.
- Merge and production routing changes remain outside this execution.

## Review

- Fresh review status: Devin Review check observed success on an earlier PR head; latest-head review and GitHub review comments remain pending.
- Author self-review: pending final CI output and latest diff.
