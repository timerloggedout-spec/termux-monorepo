# Source and adaptation record

## Primary source

- Repository: https://github.com/slee-persis/GVS5H
- Immutable source revision: `40ec3d29a809e0c0a64a4f360fae3085d8f2464f`
- README: https://github.com/slee-persis/GVS5H/blob/40ec3d29a809e0c0a64a4f360fae3085d8f2464f/README.md
- Method paper: https://github.com/slee-persis/GVS5H/blob/40ec3d29a809e0c0a64a4f360fae3085d8f2464f/paper/paper_latest.tex
- License notice: https://github.com/slee-persis/GVS5H/blob/40ec3d29a809e0c0a64a4f360fae3085d8f2464f/NOTICE.md

## Source-derived observations

The paper describes fresh-context calls coordinating through shared workspace files for the task, manager plan, task list, notes, and current solution. Workers receive the ledger plus one assigned task. The manager updates the task list between worker calls, and a verifier checks candidate artifacts and feeds deterministic results back into the loop.

## Adaptation decisions

- Keep the orchestration policy as a DoE treatment; compare policies on a frozen cohort.
- Keep arm selection under Scout and the live DoE pool feed.
- Use specialty as the team-composition key and retain team-level n independently.
- Preserve configured-instance identity for each manager and worker invocation.
- Store allowlisted metadata and artifact hashes/references in canonical evidence.
- Keep execution on Mesh and the existing dispatch/admission machinery.
- Treat GVS5H reported scores as source-specific research results, separate from repository DoE outcomes.

## License boundary

The source NOTICE assigns MIT to `codebase/v2-current/` and `codebase/v1-be9dfa2/`, and CC BY 4.0 to paper, assets, runs, and agent workspaces. The LiveCodeBench fork, benchmark problem statements, and paper template dependencies retain their own terms. This increment uses method-level analysis and repository-native specification, with source attribution; the benchmark dataset, paper figures, run workspaces, and third-party files remain in their original source scope.

## Repository contracts consulted

- `docs/research/MANAGER-TOURNAMENT-CONTRACT.md`
- `docs/research/AGENT-EVIDENCE-CONTRACT.md`
- `docs/ops/DOE-FAMILY.md`
- `docs/ops/DOE-TAXONOMY.md`
- `docs/ops/corpus/EXPERIMENT.schema.json`
- `docs/ops/MVT-ATES-SCORING-INTAKE.md`
- `ops/compute/diagnostic/LEDGER.md`
- `ops/que/feeds/pool-cadence.json`
- `docs/ops/LEDGER-SNAPSHOT-CONTRACT.md`
