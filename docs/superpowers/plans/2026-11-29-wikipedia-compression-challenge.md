# Plan — Wikipedia Compression Challenge Integration

**Date:** 2026-11-29  
**Proposal:** wikipedia-compression-challenge  
**Branch:** feat/wikipedia-compression-challenge  
**Target:** master

## Outcome

Turn the TufaZip source video into a reproducible Wikipedia lossless-compression research lane with current competitor intelligence, pinned upstream references, a byte-exact benchmark runner, DoE/MVT registration, Linguist and Matrices ownership, Research Astute publication metadata, and ICM navigation.

## Design decisions

1. Track LTCB and Hutter Prize independently; their size accounting and resource envelopes differ.
2. Require exact byte reconstruction before a BYTE-class result enters a leaderboard scorecard.
3. Keep BYTE, STRUCTURE, LANGUAGE, and NOTATION measurement classes separate.
4. Pin competitor repositories as read-only upstream Gitlinks and preserve their licenses/notices.
5. Keep full enwik8/enwik9 datasets and large model artifacts outside Git.
6. Publish compact receipts and source provenance through the monorepo hub; Research Astute organization-side publication follows when organization repository scope is available.
7. Land ICM object-map updates through a separate documentation-only maintenance PR.

## Implementation tasks

### Task 1 — source and competitor reconnaissance

- Read the source video, current LTCB leaderboard, Hutter Prize rules, competitor READMEs, source licenses, and current upstream commits.
- Capture the LTCB top 13 in docs/research/wikipedia-compression/COMPETITORS.json.
- Record architecture findings in docs/research/wikipedia-compression/COMPETITOR-ANALYSES.md.
- Preserve the video-time claim and current leaderboard rank as separate dated observations.

### Task 2 — benchmark runner and tests

- Add scripts/compression/bench.py with deterministic factorial planning, argv-array execution, streaming SHA-256, exact byte verification, archive/decoder/executable accounting, timeout handling, and JSON receipts.
- Add tests/test_compression_bench.py.
- Run python -m unittest discover -s tests -v.
- Run python -m py_compile scripts/compression/bench.py tests/test_compression_bench.py.

### Task 3 — DoE/MVT registration

- Add experiments/doe/wikipedia-compression-mvt/DESIGN.json with a 2⁴ screening design.
- Generate PLAN.json through the production planner and verify 16 planned runs.
- Preserve SUMMARY.json as pre-registered/unobserved until actual candidate runs emit receipts.
- Keep Siglary, MaxC, and CedrLang in their own measurement classes.

### Task 4 — source reference enrollment

- Add shallow .gitmodules entries for verified public compressor sources.
- Add commit-pinned Gitlinks under refTemplates/smods/*_upstream.
- Record repository, commit, and license in the competitor registry.
- Keep source code read-only and preserve upstream notices.

### Task 5 — Research Astute and navigation

- Register wikipedia-compression in docs/research/RESEARCH-LANES.yaml.
- Add the lane contract at docs/research/wikipedia-compression/RESEARCH-ASTUTE-CONTRACT.yaml.
- Add docs/research/README.md and the lane's own README.
- Update root README fast-start routing and architecture.md directory/canonical-source maps.
- Keep organization repository publication explicitly pending current org-scope access.

### Task 6 — ICM map maintenance

- Inventory existing ICM routes and reference-input records.
- Design the new knowledge card and reference-input entries.
- Record operator approval from this request in the ICM 02_design artifact.
- Land ICM card/index/reference-input changes in a documentation-only PR after the implementation PR is promoted.

## Verification

- Focused tests: 10 unit tests covering factorial plan determinism, verified round-trip, corrupted decode, external decoder accounting, Hutter accounting, timeout, fresh workdir, and placeholder validation.
- JSON: parse competitor registry, evidence schema, MVT design, plan, and summary.
- Python: compile runner and tests.
- Git: inspect .gitmodules and all 12 Gitlink SHAs.
- CI: run repository dual gates on the immutable PR head SHA; inspect jobs, steps, logs, and artifacts.
- Promotion: merge only after required gates are terminal-success on the same SHA and the PR is mergeable.

## Current boundaries

- Full enwik9 reproduction awaits a dedicated CPU/GPU runner and dataset staging.
- TufaZip's documented B200 environment remains a hardware requirement for its reproduction profile.
- MaxC binary decoder qualification remains open.
- Research Astute organization-side repository publication awaits org-scope access.
- ICM map promotion is a separate docs-only change set.
