# Wikipedia Compression Challenge — Productionization Plan

**Goal:** Establish a reproducible, evidence-producing competition lane for LTCB enwik9 and the Hutter Prize, with competitor source enrollment, reverse-engineering dossiers, controlled DoE, and Research Astute publication.

**Architecture:** A versioned competitor registry points to twelve read-only Gitlinks and one versioned static source package. A Python benchmark runner produces hash-verified receipts under a closed JSON Schema. A pre-registered 2⁴ MVT plan controls TufaZip-inspired experiments. Linguist, Matrices, Reverse Engineering, and Research Astute lanes publish through the repository research index.

**Tech Stack:** Python 3.12 standard library; JSON and JSON Schema; YAML lane contracts; Git submodules and versioned static-source references; GitHub Actions; Mermaid; external B200 benchmark infrastructure.

**Spec:** `docs/proposals/active/wikipedia-compression-challenge/DEBATE.md`, `MANIFEST.md`, and `ITEMS.md`.

**Global Constraints:**
- Preserve upstream licenses, source versions, Git commit pins, and published artifact hashes.
- Keep enwik8/enwik9 datasets, model weights, archives, decoder packages, and large logs in external artifact storage.
- Keep LTCB archive-plus-decoder accounting separate from Hutter compressor-plus-self-extracting-archive accounting.
- Emit Hutter S only for self-extracting profiles; external decoder profiles carry a null Hutter S.
- Keep `COMMITTED`, `EXECUTED`, `VALIDATED`, and `PROMOTED` as independent evidence states.
- Preserve exact input/output byte counts and SHA-256 verification for every completed benchmark.
- Preserve Research Astute's approved, fail-closed provisioning boundary.

**Review Focus:**
- Dataset size or SHA mismatch → preflight failure before execution.
- Archive size or SHA mismatch → integrity failure in the receipt.
- External decoder package size or SHA mismatch → integrity failure in the receipt.
- Decoded output mismatch → round-trip failure with source and output hashes.
- Compressor or decoder timeout → explicit timed-out receipt and command logs.
- External decoder mode → `hutter_s_bytes = null`; self-extracting mode → compressor + archive + required options.
- Gitlink commit mismatch → CI registry failure.
- Static source package without a Git commit → versioned URL plus published artifact hashes.
- Research Astute provisioning → require approved request revision and successful workflow receipt.

## Tasks

### Task 1 — Competition reconnaissance and source corpus

**Status:** Complete.

**Interfaces:** Official LTCB/Hutter pages and the supplied TufaZip video feed the competitor registry and analysis dossiers.

- [x] Capture the current LTCB top-13 standings (page update 2026-11-28; observed 2026-11-29).
- [x] Capture the Hutter Prize record and keep its eligibility state separate from LTCB rank.
- [x] Retrieve TufaZip video captions and record claims separately from source-repository facts.
- [x] Identify Ex-Girlfriend, cmix-neif, cmix-views, cmix-wolf, cmix-neif-Beehive, Makimono, cmix-lex-transformer, zmix, RATA-CMIX, fx2-cmix-T-ft8, fx2-cmix-transformer, FractalZip, and TufaZip.
- [x] Record source URLs, licenses, artifact sizes, hashes, and unresolved verification states.

**Verification:** 13 registry entries; ranks 1–13; archive plus decoder totals reconcile for every entry.

### Task 2 — Reference enrollment and reverse engineering

**Status:** Complete.

**Interfaces:** Competitor registry source paths must resolve to a Gitlink SHA or a declared static-source record.

- [x] Add twelve shallow read-only Gitlinks under `refTemplates/smods/`.
- [x] Add the versioned GPL-3-or-later `zmix 1.0` static source reference with published artifact hashes.
- [x] Match all twelve Gitlink SHAs to registry `source_commit` values.
- [x] Preserve GPL, MIT, and Apache license boundaries in the analysis dossiers.
- [x] Record TufaZip decoder CLI, archive hash, decoder package size, dataset hash, and B200 resource envelope.

**Verification:** Git tree mode 160000 pins match the registry; zmix README and SOURCE.json exist; all source records parse.

### Task 3 — Benchmark runner and evidence contract

**Status:** Complete.

**Interfaces:** Candidate config `compression-candidate/v1` produces receipt `compression-evidence/v1`; the JSON Schema defines every receipt field.

- [x] Implement deterministic full-factorial planning.
- [x] Implement direct argv execution, command hashes, timeout handling, resource observations, and structured logs.
- [x] Implement byte-exact output verification.
- [x] Record archive and decoder package SHA-256 values and expected-artifact integrity.
- [x] Keep LTCB totals and Hutter S accounting separate.
- [x] Restrict Hutter S to self-extracting profiles; keep external decoder profiles null.
- [x] Add regression tests for round-trip mismatch, timeout, archive hash mismatch, external decoder accounting, and Hutter eligibility.

**Verification commands and expected results:**

```bash
python -m unittest discover -s tests -p "test_compression_bench.py" -v
# Expected: 12 tests pass

python -m py_compile scripts/compression/bench.py tests/test_compression_bench.py
# Expected: exit 0
```

### Task 4 — DoE / MVT

**Status:** Complete.

**Interfaces:** The MVT design is consumed by the deterministic planner and its generated 16-row plan is checked in CI.

- [x] Pre-register the four-factor, two-level TufaZip-inspired design.
- [x] Generate the 16-cell factorial plan.
- [x] Define qualification, baseline, screening, and promotion gates.
- [x] Preserve execution status as unobserved until an actual run produces a receipt.

**Verification:**

```bash
python scripts/compression/bench.py plan \
  --design experiments/doe/wikipedia-compression-mvt/DESIGN.json \
  --output /tmp/PLAN.json
# Expected: 16 planned runs
```

### Task 5 — Research lanes and Research Astute organization

**Status:** Complete; provisioning receipt pending master promotion.

**Interfaces:** Research lane registry → approved repository request → existing fail-closed provisioner workflow.

- [x] Register Linguist, Matrices, Reverse Engineering, and Research Astute lanes.
- [x] Cross-link MaxC, Siglary, CedrLang, and the Wikipedia compression campaign.
- [x] Add the approved private-repository request at revision 4 for `Research-Astute/molecular-biology-research`.
- [x] Record organization/repository scope observations and provisioning prerequisites.

**Verification:** YAML contracts parse; request approval and revision are explicit; the provisioner remains master-triggered.

### Task 6 — Documentation, discovery, and ICM navigation

**Status:** Repository navigation complete; ICM map follow-up prepared.

**Interfaces:** Root README and architecture map route to the research index; ICM knowledge cards route users to the same canonical sources.

- [x] Update root README and architecture map.
- [x] Add research index, competitor analysis, source registry, evidence schema, and Mermaid lineage.
- [x] Add candidate and static-source reference links.
- [x] Prepare the Wikipedia Compression Research ICM card and 13-source reference-input update.
- [ ] Submit the ICM-only documentation PR after core promotion.

**Verification:** All repository links resolve against the final tree; ICM follow-up changes remain scoped to `docs/icm/`.

### Task 7 — Validation and promotion

**Status:** In progress.

**Interfaces:** Final PR #5962 carries the implementation; GitHub Actions and Devin Review provide independent validation surfaces.

- [x] Open final production-validation PR #5962.
- [x] Complete local 12-test focused suite, compile checks, JSON parsing, JSON Schema validation, and 16-row plan generation.
- [x] Complete a RED→GREEN regression proof for archive integrity and a separate RED→GREEN proof for Hutter accounting eligibility.
- [x] Complete author self-review of the full PR patch; Devin Review status reports SUCCESS.
- [ ] Observe all required Actions checks reach terminal states on the final head.
- [ ] Obtain an eligible review if repository policy requires one.
- [ ] Merge through the repository's normal promotion path after required checks pass.
- [ ] Observe Research Astute provisioning after the revision-4 request reaches master.
- [ ] Execute the TufaZip decoder-reproduction profile on the dedicated 2× B200 environment with staged enwik9, archive, and decoder package.

**Verification:** Required checks terminal and successful; merge receipt present; provisioning and benchmark receipts recorded independently.
