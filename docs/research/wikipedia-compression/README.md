---
type: research-index
lane_id: wikipedia-compression
status: active
keywords: [Wikipedia, enwik9, enwik8, lossless compression, LTCB, Hutter Prize, TufaZip, zmix, ex-girlfriend, cmix-neif, cmix-views, cmix-wolf, makimono, RATA-CMIX, FractalZip, Transformer, context mixing, DoE, MVT, Siglary, MaxC]
---

# Wikipedia Compression Research

**Lane:** `wikipedia-compression`  
**Owners:** Linguist · Matrices · Reverse Engineering · Research Astute  
**Hub:** `timerloggedout-spec/termux-monorepo`  
**Evidence schema:** `compression-evidence/v1`

## Start here

| Need | Canonical source |
|---|---|
| Current competitor standings | [`COMPETITORS.json`](COMPETITORS.json) |
| Architecture and reverse-engineering findings | [`COMPETITOR-ANALYSES.md`](COMPETITOR-ANALYSES.md) |
| Experiment design and qualification gates | [`DOE-MVT.md`](DOE-MVT.md) |
| Lane and organization publication contract | [`RESEARCH-ASTUTE-CONTRACT.yaml`](RESEARCH-ASTUTE-CONTRACT.yaml) |
| Evidence receipt format | [`COMPRESSION-EVIDENCE.schema.json`](COMPRESSION-EVIDENCE.schema.json) |
| Run the benchmark harness | [`scripts/compression/bench.py`](../../../scripts/compression/bench.py) |
| Reproduce TufaZip v2 decoder | [`tufazip-v2-decoder-reproduction.json`](../../../experiments/candidates/tufazip-v2-decoder-reproduction.json) |
| Inspect zmix 1.0 source and build contract | [`refTemplates/smods/zmix_reference/README.md`](../../../refTemplates/smods/zmix_reference/README.md) |
| Pre-registered campaign | [`experiments/doe/wikipedia-compression-mvt/`](../../../experiments/doe/wikipedia-compression-mvt/README.md) |
| Architecture lineage | [`../../ops/diagrams/wikipedia-compression-lineage.mmd`](../../ops/diagrams/wikipedia-compression-lineage.mmd) |

## Competition targets

1. **LTCB:** open enwik9 benchmark. Rank by compressed archive plus separately packaged decoder bytes. Report resource use and exact reconstruction.
2. **Hutter Prize:** separate eligibility profile. The official score is compressor executable bytes plus self-extracting archive bytes and any required options bytes. External decoder packages remain an LTCB measurement; Hutter S is recorded as null for those profiles. The current published record is 100,424,672 bytes; the official envelope is one CPU core, under 10 GB RAM, under 100 GB disk, and approximately 50 hours.

The video introduces TufaZip v2 and describes its initial placement as second. The current LTCB snapshot lists TufaZip v2 at rank 13. The registry preserves the live snapshot and the video claim as separate time-bound observations.

## Research lanes

- **Linguist:** language models, tokenization, Siglary, CedrLang, MaxC, reversible structure transforms, semantic fidelity.
- **Matrices:** benchmark scorecards, DoE, MVT, resource profiles, controlled comparisons, reproducibility.
- **Reverse Engineering:** pinned source repositories, architecture lineage, build recipes, decoder behavior, verified deltas.
- **Research Astute:** competitor intelligence, external source registry, normalized evidence feed, publication and synthesis.

## Qualification rule

MUST verify byte-exact reconstruction before a candidate receives a lossless-compression score. Keep token efficiency, markup representation, and byte-compression results in separate measurement classes. Preserve source data, command configuration, source commit, environment fingerprint, archive accounting, decoder accounting, and independent decode receipts.

## Existing internal evidence

- Siglary token-cost findings: [`notation-sets/SIGLARY-TOKEN-COST.md`](../../proposals/active/notation-sets/SIGLARY-TOKEN-COST.md).
- Siglary standard: [`notation-sets/SIGLARY-STANDARD.md`](../../../proposals/active/notation-sets/SIGLARY-STANDARD.md).
- MaxC micro-bytecode emitter: [`workspace/maxc/src/emitter_micro.rs`](../../../workspace/maxc/src/emitter_micro.rs).
- MaxC release notes: [`appliedSxi/maxc/CHANGELOG.md`](../../../appliedSxi/maxc/CHANGELOG.md).
- CedrLang phase codec: [`workspace/compression_sandbox/cedrlang/phase_codec.py`](../../../workspace/compression_sandbox/cedrlang/phase_codec.py).
- Prior context-compression pilot: [`experiments/doe/pilot-1-context-routing-x-compression/`](../../../experiments/doe/pilot-1-context-routing-x-compression/README.md).

## Evidence storage

Keep enwik8/enwik9 datasets and large binaries outside Git. Commit compact JSON receipts, hashes, experiment definitions, and provenance. See [`evidence/README.md`](evidence/README.md).
