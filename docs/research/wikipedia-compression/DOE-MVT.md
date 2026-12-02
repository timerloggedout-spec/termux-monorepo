# DoE / MVT — Wikipedia Compression

## Objective

Build a repeatable path from small qualification fixtures to enwik8 screening and full enwik9 competition runs. Preserve algorithm provenance and exact reconstruction evidence at every stage.

## Separate measurement classes

| Class | Subject | Primary outcome | Integrity gate |
|---|---|---|---|
| BYTE | General-purpose compressor | LTCB bytes and Hutter `S` | Exact source/output SHA-256 match |
| STRUCTURE | MaxC / XML transforms | Encoded bytes, decoder bytes, parse fidelity | Exact round-trip and XML structure equivalence |
| LANGUAGE | CedrLang / linguistic transforms | Token cost and source-grounded accuracy | Canonical text recovery and fragment accuracy |
| NOTATION | Siglary | Tokens/message, characters/message, semantic accuracy | Operator scope and second-rater agreement |

A result from one class stays in its class. A token reduction contributes to the BYTE score only after a complete reversible codec exists and passes the byte gate.

## Minimum Viable Trial stages

### MVT-0 — instrument qualification

- Use deterministic fixtures from 1 KiB through 1 MiB.
- Exercise the benchmark runner with an identity/copy codec and a deliberately altered decoder output.
- Verify archive accounting, external decoder accounting, command hashes, receipt schema, and exact round-trip verdicts.
- Acceptance: focused unit tests pass; every successful run has identical input/output byte count and SHA-256.

### MVT-1 — baseline screening

- Dataset: official enwik8 (100,000,000-byte prefix) and a fixed 1 MiB/10 MiB development slice.
- Candidates: zstd, xz, zpaq/PAQ-family baseline where installed, and source-pinned research candidates with a runnable build.
- One candidate/version per run; fixed dataset hash; clean work directory; one compression and one independent decode.
- Record wall time, CPU time, child-process RSS observer, final work-directory bytes, declared GPU metadata, optional energy observations, archive bytes, decoder bytes, executable bytes, options bytes, and environment fingerprint.
- Treat enwik8 results as screening evidence. Full enwik9 decides competition standings.

### MVT-2 — internal DoE screening

Pre-register the TufaZip-inspired 2⁴ factorial in `DESIGN.json`. The video describes a 34M-parameter seed quantized to 4.33 MB, expanded from two trained layers into 12 independent layers (163M parameters), with decoder-side replay of the online updates:

| Factor | Low | High |
|---|---|---|
| Seed model layout | two trained layers shared | two-to-twelve independent-layer expansion |
| Predictor context | Transformer only | Transformer plus PPM prior |
| Online adaptation | off | deterministic update replay |
| Entropy coder | arithmetic | range coder |

- One observation per cell for the first screen; use fixed seeds and pinned code/weights.
- Screen on enwik8; retain raw features and per-cell receipts.
- Confirm the strongest two configurations on enwik9 with independent clean-room decode.
- Use repeated runs when model training or execution has stochastic variation; publish seed and variance.

### MVT-3 — competition reproduction

- Reproduce the current leading LTCB candidates from pinned source and documented toolchains.
- Run enwik9 only on a suitable dedicated machine; use the candidate's published resource profile as admission guidance.
- Run a second decode in a fresh directory and verify byte identity.
- Prepare a separate Hutter profile with single CPU core, under 10 GB RAM, under 100 GB disk, and approximately 50-hour execution envelope.
- Preserve official-submission evidence independently from the internal benchmark receipt.

## Scorecards

**LTCB:** `archive_bytes + decoder_package_bytes`. A self-extracting archive carries its decoder inside `archive_bytes`; a separate decoder ZIP is counted separately.

**Hutter:** `compressor_bytes + self_extracting_archive_bytes + options_bytes` where the official submission format counts the options artifact. Report the exact official rule interpretation and the test-machine resource profile with every candidate.

**Efficiency:** report compression time, decompression time, CPU time, child-process RSS, final work-directory bytes, GPU model/count, energy where observable, and reproducible build fingerprint. Treat getrusage RSS as a child-process observation; use an external process-tree observer for official resource validation.

## Reproducibility gates

1. Pin dataset size and SHA-256.
2. Pin candidate repository, commit, license, source notices, build toolchain, model/weight hashes, and command hashes.
3. Run the compressor in a fresh work directory.
4. Run the decoder in a separate fresh work directory.
5. Compare output size and SHA-256 to the original input.
6. Count decoder and executable artifacts under the correct competition's accounting rules.
7. Store the JSON receipt and concise human summary.
8. Keep the raw dataset and large binaries outside Git; publish immutable artifact references and checksums.

## Current admission state

- Benchmark runner: implemented in `scripts/compression/bench.py`; local unit tests cover planning, accounting, failure, and round-trip verification.
- Competitor sources: pinned in `refTemplates/smods/` as read-only upstream references.
- enwik9 full run: pending dedicated compute and dataset staging.
- Research Astute repository publication: hub lane registered; organization-side repository scope remains pending.
- MaxC binary decoder: qualification task.
- Siglary: separate A2A token/semantic experiment.
- CedrLang: prior pilot preserved as a negative source-fragment fidelity result.
