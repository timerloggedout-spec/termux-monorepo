---
id: notation-sets-evolution
title: "Notation Sets, Living Lexicon, and Cross-Domain Semantic Index"
author: ChatGPT
posted_at: 2026-08-22
source: source.md
status: posted
priority: P1
reviewers:
  - id: timerloggedout-spec
    role: operator-authorizer
    status: requested
related_issues: [320, 309, 182, 175, 126, 304, 196, 177, 208, 274, 1115]
related_prs: [322, 324]
related_branches:
  - docs/notation-sets-evolution
  - docs/mintlify-notation-sets-page
gates_required: [repo-gate, termux-smoke]
---

# MANIFEST — notation-sets-evolution

## Summary

Establish #320 as the proposal/specification layer for a canonical, continuously evolving notation vocabulary supporting #309 Grimoire compression and its related semantic/indexing work. The proposal separates canonical notation from domain aliases and domain-specific syntax, connects the vocabulary to the repository's existing pointer/concept/tool/context indexes, and defines a research-driven evolution loop so the glossary/dictionary remains synchronized with implementation and operator governance.

## Linguist lineage

`LINGUIST-LINEAGE.md` records #320 as the semantic research/specification surface within the broader Linguist/CEDRlang/Grimoire lineage. Historical implementation issues remain provenance/evidence; governed successors and projection surfaces retain their own authority boundaries.

## Master alignment / diaspora recovery

`docs/linguist/MASTER-ALIGNMENT.md` is the current master-first recovery plan. `workspace/compression_sandbox/cedrlang/phase_codec.py` restores the PR #154 `to_1337speak()` experiment as NSE-019: an explicit reversible phase with an initial **70% probability threshold**. The threshold is intentionally a rollout control for incrementally increasing usage, not a semantic/index confidence score or a claim of optimality.

The recovery preserves the later `dc8c08d`/#196 CedrLang v2 baseline, strict technical-token protection, Caveman/Grimoire performance lineage, and AGENTS.hum round-trip rather than replaying historical commits wholesale.

## Domain Composition Matrix

Issue #1115 establishes the Domain Composition Matrix as a separate research database. It is deliberately not another notation index: the database stores domain-specific composition rules, typed constraints, evidence, confidence, lifecycle state, and projections. Initial master implementation lives under `docs/proposals/active/domain-composition-matrix/`, with a SQLite-compatible schema, seed records, deterministic validator, and regression tests. Generic notation semantics remain in the notation-sets proposal; the domain database supplies the research facts consumed by downstream views.

The initial seeded conventions keep generic `f ; g`, Lean `f ≫ g`, and Haskell `m >>= f` distinct while allowing explicit semantic relationships. All seeded rows remain `candidate` until evidence and validation promote them.

## Research basis

This revision integrates two prior research sessions:

- **Language information density & ADLM** (2026-08-23): Coupé et al. 2019 (cross-language convergence near ~39 bits/s); Petrov et al. EMNLP 2023 (tokenizer inequity across scripts); FLORES-200 aligned corpus; tiktoken `cl100k_base`/`o200k_base`; a versioned token-cost measurement tensor; Adaptive Dynamic Language Mixing as a tokenizer- and model-specific semantic codec with a canonical-IR truth layer and hard quality/validity gates.
- **Grimoire compression & category-theoretic IR** (2026-08-22): layered compression stack (zstd, LZ4, Brotli, libarchive, FastCDC, xdelta3, MessagePack/CBOR, Arrow/Parquet); canonical IR for category theory; interning, canonicalization, hash-consing, and per-corpus dictionary training; the `grimoire-core/codec/store/interop` package layout.
- **#324 research integration:** NSE-009 through NSE-018 extend the proposal with measurement, adaptive codecs, evolutionary optimization, canonical IR, agent-native communication, context conditioning, and falsifiable controls. These are research hypotheses/contracts, not proof of implementation efficacy.

These additions remain governed by NSE-008 (evolution ledger). The proposal remains malleable by design and is not frozen by the research expansion.

## Reviewers

| ID | Role | Status | At | Notes |
|----|------|--------|-----|-------|
| timerloggedout-spec | operator-authorizer | requested | 2026-08-22 | Operator review requested before execution |
| ChatGPT | author | posted | 2026-08-22 | Proposal authored from #320 and repository structure |

## Review log

### 2026-08-22 — ChatGPT

- Disposition: posted
- Notes: Proposal connects #320 notation work to #309/#182 and #175's operational gates without claiming implementation is complete.

### 2026-08-22 — timerloggedout-spec (research integration)

- Disposition: revised (items added, not frozen)
- Notes: Integrated language-density + ADLM + grimoire-compression research as NSE-009…NSE-018. Expanded `related_issues` to include #126, #304, #196, #177, #208, #274 per the #309/#182 relationship map. Added agent-native compressed communication (NSE-016) and domain/repo/author-org codec conditioning (NSE-017) using the forked Zipf corpora as reference study sets. Proposal remains malleable per NSE-004/NSE-008. Status stays `posted`; acceptance still required before execution merges.

### 2026-08-23 — lineage reconciliation

- Disposition: documentation reconciliation
- Notes: Added `LINGUIST-LINEAGE.md` to distinguish historical Linguist evidence (#126/#154/#177/#196/#208/#218/#228), governed reconciliation (#274/#275), projection work (#304), and the #320/NSE semantic research layer. Added PR #324 and the Mintlify notation-sets docs branch to manifest provenance.

### 2026-08-23 — master-first diaspora recovery

- Disposition: implementation seed + proposal update
- Notes: Confirmed PR #154 review `discussion_r3754718523` as the source of the 70% `to_1337speak()` threshold. Added NSE-019 and a reversible phase codec on `master`, with deterministic tests and strict scope to known compressed tokens. Added ICM and Linguist master-alignment documentation. Canonical CedrLang remains the truth layer.

## Checklist (process)

- [x] Registered in `docs/proposals/registry.yaml`
- [x] ITEMS.md itemized
- [x] Linguist lineage/provenance map added
- [x] Master-first diaspora recovery item recorded (NSE-019)
- [x] Domain Composition Matrix research database seeded (#1115)
- [x] Recovery fixture + tests added
- [ ] At least one non-author review recorded
- [ ] Status → accepted before execution merges
- [ ] PRs cite `Implements: <ITEM-ID>`
- [ ] Gates green on merge
- [ ] Closed + moved to `closed/` when terminal

## Links

- ITEMS: ./ITEMS.md
- Source: ./source.md
- Linguist lineage: ./LINGUIST-LINEAGE.md
- Master alignment: ../../../linguist/MASTER-ALIGNMENT.md
- Issue #320: https://github.com/timerloggedout-spec/termux-monorepo/issues/320
- Issue #309: https://github.com/timerloggedout-spec/termux-monorepo/issues/309
- Issue #182: https://github.com/timerloggedout-spec/termux-monorepo/issues/182
- Issue #175: https://github.com/timerloggedout-spec/termux-monorepo/issues/175
- Issue #1115: https://github.com/timerloggedout-spec/termux-monorepo/issues/1115
- PR #322: https://github.com/timerloggedout-spec/termux-monorepo/pull/322
- PR #324: https://github.com/timerloggedout-spec/termux-monorepo/pull/324


## Nomenclature equivalency crosswalk

The sourced nomenclature/label/mapping contract is documented in [`NOMENCLATURE-EQUIVALENCY-MATRIX.md`](./NOMENCLATURE-EQUIVALENCY-MATRIX.md). Treat formal terms, plain-language explanations, colloquial/ad hoc labels, abbreviations, and semantic matches as distinct typed records; do not infer equivalence from string similarity. The crosswalk is a research proposal and does not promote candidate mappings to runtime authority.


## Nomenclature Equivalency Matrix (research lane)

- Specification: [`NOMENCLATURE-EQUIVALENCY-MATRIX.md`](./NOMENCLATURE-EQUIVALENCY-MATRIX.md)
- Candidate data seed: [`nomenclature-matrix/seed.json`](./nomenclature-matrix/seed.json)
- Relational schema: [`nomenclature-matrix/schema.sql`](./nomenclature-matrix/schema.sql)
- Validator: [`validate_nomenclature_matrix.py`](../../../../scripts/ci/validate_nomenclature_matrix.py)
- Tests: [`test_nomenclature_matrix.py`](../../../../tests/test_nomenclature_matrix.py)

This lane records concepts, audience/register-specific labels, evidence sources, and typed semantic mappings. All seed records remain candidates. Do not infer equivalence from matching strings; do not promote an exact mapping without source evidence and domain review. The validator and dedicated workflow enforce basic referential integrity and controlled vocabularies.


### Nomenclature research evidence expansion (2026-10-20)

- Research source ledger: [`nomenclature-matrix/RESEARCH-SOURCES.md`](./nomenclature-matrix/RESEARCH-SOURCES.md).
- Candidate seed expanded with lexical-label, controlled-vocabulary, colloquial-to-formal mapping, and near-synonymy concepts; sources include W3C SKOS, Wolfram, DARIAH-Campus, Getty, Europe PMC/BioHackrXiv, and scholarly mapping research.
- Label and mapping semantics remain separate. Wikipedia is orientation-only; no source-discovery result independently promotes a candidate mapping.


### Candidate architecture vocabulary extension (2026-12-09)

- NSE-025 registers the scoped addition inside the existing Linguist Matrice: 16 candidate concepts, 18 candidate labels, 4 candidate mappings, 13 architecture-term records, and 19 source records.
- Provenance anchor: the user-supplied Perplexity resource-map export and its [hosted thread](https://www.perplexity.ai/search/1e41560c-b989-4a81-872a-65bb6369c127). Imported source claims and locators remain `unverified` pending source-level review.
- `architecture_terms` and `architecture_term_sources` add typed architecture/layer, instruction, provenance, and comparison fields; nullable `canonical_operation_concept_id` provides a future shared-operation anchor across architectures.
- Validate only through the existing matrix validator, focused unit tests, and SQLite schema validation. Keep promotion and any separate proposal on hold until the owner supplies the remaining mappings.


### Candidate x86 instruction-level expansion (2026-12-09)

- The existing seed adds 1,308 distinct-mnemonic concepts and corresponding machine-ISA term records, with definitions, one representative valid encoding/operand form, and source-row locators.
- Provenance is pinned to `GregoryComer/x86-csv` commit `c638bbbaa17f0c81abaa7e84a968335c985542fa`; the repository declares MIT. Its README cites Intel SDM Volume 2 but does not identify the exact manual edition or upstream licensing, so that lineage remains unverified.
- All new instruction claims remain candidate/unverified and unmapped; the complete source corpus and one-off parser remain outside the repository. No automation or schema expansion was added.
- Run only the existing matrix validator, focused test file, and SQLite schema validation for this scoped update.


### ASD-STE100 Issue 9 vocabulary evaluation import (2026-12-09)

- NSE-026 includes all 2,979 source rows in the existing Matrice seed, with original library status, nested source payload, source file/row, and attribution retained.
- Existing typed labels apply the evaluation mapping: preferred plain language for 881 approved base terms, alternative synonyms for 1,278 rejected base terms with source-listed alternatives, related terms for 41 rejected base terms without alternatives, and jargon for 779 TN/TV technical entries.
- The source's 1,847 alternative suggestions are candidate `related_match` records: 1,664 resolve by exact name/type (1,580 also match category) and 183 retain their source target text without an included approved row. All terms and mappings remain candidates.
- Run `python3 scripts/ci/validate_nomenclature_matrix.py`, `python3 -m unittest tests/test_nomenclature_matrix.py`, and execute `schema.sql` in SQLite for the scoped validation.
