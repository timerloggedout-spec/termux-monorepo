# Competitor Reverse Engineering and Learnings

Snapshot basis: LTCB leaderboard observed 2026-11-29; leaderboard's displayed update date is 2026-11-19. Source code is pinned separately through `refTemplates/smods/`.

## 1. Ex-Girlfriend 2.0 — current LTCB leader

- Result: 88,983,124 bytes, self-extracting archive.
- Source: <https://github.com/rlanday/ex-girlfriend> · GPL-3.0 · commit `37485763c299f4c376a5a1cf332faf1ea0f5a407`.
- Immediate base: cmix-neif 2.0. The reported improvement is 363,268 bytes (0.407%) against that base.
- Changes: wider SEMCACHE search, two additional caches with independent keys, online fast-weight updates across transformer blocks 4–15, and longer BITLSTM state retention.
- Reported resources: 24.29 GiB peak RSS and approximately 94.6 hours for compression and 95.1 hours for fresh decompression.
- Hutter profile: outside the memory and time envelope.
- Research target: isolate cache geometry, layer-key selection, fast-weight span, and recurrent-state retention as separate factors.

## 2. cmix-neif 2.0 — strongest near-envelope reference

- Result: 89,346,392 bytes, self-extracting archive.
- Source: <https://github.com/marwoelk/cmix-neif-2.0> · GPL-3.0 · commit `35d1957a5074db802fc134126afc77b76d931761`.
- Architecture: transformer-derived byte prediction, PPMd prior, classical context models, BITLSTM correction, SEMCACHE retrieval, context mixers, arithmetic coding, census metadata transform, dictionary and reversible text rules.
- Reported resources: 9.77 GiB peak memory and 49.18 hours compression / 49.30 hours decompression on the source's stated machine.
- Hutter profile: promising by reported resource measurements; official contest verification remains a separate status.
- Research target: reproduce the baseline before changing any model or cache setting.

## 3. cmix-views 1.0

- Result: 90,515,901 bytes, self-extracting archive.
- Source: <https://github.com/kzwrx/cmix-views> · GPL-3.0 · commit `efdda252d92756f7c2b767d746884f7466ded80e`.
- Lineage: cmix-neif-beehive with additional online prediction, calibration, and recurrent word-history learning; it also credits Ex-Girlfriend 1.0 lineage.
- Reported resources: approximately 14.0 GiB and 58 hours encode / 55 hours decode.
- Hutter profile: outside the reported memory and time envelope.
- Research target: compare online prediction and word-history state against a fixed-transformer baseline.

## 4. cmix-wolf P14

- Result: 90,735,088 bytes, self-extracting archive.
- Source: <https://github.com/m-philipp-gd/cmix-wolf-2> · GPL-3.0 · commit `b2caccdf52cd62bdd6de0b632a20d7e8a5e6b132`.
- Lineage: preserves Beehive's transformer, weights, compiled context-mixing settings, and engine; adds four context-mixing levers from the cmix-wolf line.
- Reported Hutter accounting: compressor 3,942,114 B + archive 90,735,088 B + options 19 B = 94,677,221 B.
- Research target: isolate the four context-mixing changes against the pinned Beehive base.

## 5. cmix-neif-beehive

- Result: 90,763,792 bytes, self-extracting archive.
- Source: <https://github.com/galqiwi/cmix-neif-beehive> · GPL-3.0 · commit `92c07c0bed731bca610ca997892d1a10c6c7edd5`.
- Architecture: AttnRes transformer, shared key/value head, value embeddings, PPMd-prior logit-mixing head, mixed-width quantized weights, compiled context-mixing settings, and dense-weight prefetch tuning.
- Reported resources: 9.75 GiB peak RSS; 52.14 hours compression and 50.96 hours decompression on the documented machine.
- Research target: reproduce the model/engine baseline and preserve the training recipe and weight provenance.

## 6. Makimono

- Result: 95,793,872 bytes, self-extracting archive.
- Source: <https://github.com/krapuchino83/makimono> · GPL-3.0-or-later · commit `ebd3190133337b0749747bda196f280f2f086c72`.
- Lineage: modified zmix 1.0; changes transformer weights, inference kernels, and build options.
- Reported resources: 63 hours 29 minutes compression, 9.97 GB peak RSS, plus approximately 15 GB temporary files.
- Research target: separate model-weight improvements from kernel and build-configuration effects.

## 7. cmix-lex-transformer

- Result: 95,836,613 bytes, self-extracting archive.
- Source: <https://github.com/Neel49/cmix-lex-transformer> · GPL-3.0 · commit `653f64e5083e430503fbe3d885def946891e7ed0`.
- Reported resources: 9.77 GB peak RSS and approximately 55.4 hours compression.
- Research target: inspect the transformer/context-mixing integration and reproduce the independent clean-room decode.

## 8. zmix 1.0

- Result: 96,096,261 bytes, self-extracting archive; LTCB rank 8 on the 2026-11-28 snapshot.
- Source: <https://zmix.frostbyrne.io/v1.0/README.md> · write-up: <https://zmix.frostbyrne.io/v1.0/writeup.md> · GPL-3-or-later · versioned static source package in `refTemplates/smods/zmix_reference/`.
- Lineage: Zig implementation of the cmix / fx2-cmix / fx2-cmix-transformer stack, with retrained 6M Transformer weights, 4-bit weights, 8-bit activations, a 205-value byte alphabet, PPMD probability input, and arithmetic coding.
- Model-weight objective: the training objective adds compressed weight size because the weights contribute to both compressor and archive accounting. The weight container reduces tensor overhead and codes 4-bit planes more tightly.
- Build: pinned Zig 0.15.1 and UPX 5.2.0; `./install.sh`, then offline `./build.sh`. The source README reports a byte-identical `comp9` build at 3,216,163 bytes, SHA-256 `0fbc9cd2f4414785d21457d9e2cc2f844e2132f9e5693cbc0288039911eda9c3`.
- Portability gate: preserve `SHIP_RECIPE.env`; `tools/recip_gate.sh` checks reciprocal-approximation instructions whose results can diverge across CPU vendors.
- Hutter accounting: `comp9` 3,216,163 bytes plus self-extracting `archive9.exe` 96,096,261 bytes gives a candidate S of 99,312,424 bytes, below the published 100,424,672-byte record. Committee verification remains pending.
- Verification distinction: the source README marks decompression pending; the current LTCB table reports 131,184 ns/byte. Preserve both source observations until the committee result is published.
- Research target: reproduce the offline build, verify the submitted compressor hash, run cross-vendor decode tests, and compare weight-description cost against fx2-cmix-transformer.

## 9. RATA-CMIX

- Result: 96,849,689 bytes.
- Source: <https://github.com/Dharmesh2015/RATA-CMIX> · GPL-3.0 lineage · commit `0f336dc7fa5d0ac656c671be211879c8ad3eb4dd`.
- Architecture signals: fx4-cmix-transformer foundation, online LSTM expert, stationary-map context bank, disk-backed PPM, and lossless weight recompression.
- Research target: compare memory-management and model-weight packaging improvements independently.

## 10. fx2-cmix-T-ft8

- Result: 96,945,005 bytes in the LTCB table.
- Source: <https://github.com/mejutoco/fx2-cmix-T-ft8> · GPL-3.0 · commit `6799899710f83c6d9c62fdb742ddbf489443671f`.
- Lineage: fx2-cmix-transformer with eight additional quantization-aware training epochs for the transformer weights.
- Reported Hutter accounting: compressor 3,422,266 B + archive 96,945,005 B = 100,367,271 B; reported 36.1 hours and 8.15 GiB peak RSS. The size improvement over the current record is below the prize's 1% minimum claim threshold.
- Research target: reproduce the weight-only change with the same compiler and inference engine.

## 11. fx2-cmix-transformer

- Current Hutter Prize record: 100,424,672 bytes, credited to Vladimir Ivanov on 2026-07-24.
- Source: <https://github.com/astOwOlfo/fx2-cmix-transformer-v1> · GPL-3.0 · commit `83f2603f3f7751da5f429fd32669807eb8510494`.\n- Official record: <https://www.hutter1.net/prize/>.
- Research target: use the official record as the Hutter score baseline and preserve its one-core resource profile.

## 12. FractalZip

- Result: 97,617,144 bytes.
- Source: <https://github.com/AGaevskiy/FractalZip> · Apache-2.0 · commit `338748b166a0c354c62dd003096e9cbe340d43d1`.
- Source activity is older than the 2026 leaderboard snapshot. Treat current build and reproduction status as a research question.
- Research target: inspect its transform/model family as a distinct comparator to the cmix/Transformer cluster.

## 13. TufaZip v2 — source video subject

- Result: archive 100,958,324 B + decoder ZIP 4,430,029 B = 105,388,353 B on the current LTCB table.
- Source: <https://github.com/Tufalabs/tufazip> · MIT · commit `51e3f68b2df4977fdb61d08af129899f49f1153e`.
- Architecture: online Transformer initialized from a compact offline-trained seed, with arithmetic coding and a deterministic decoder package. The source video describes a 34-million-parameter seed quantized to 4.33 MB; two trained layers expand into 12 independent layers (163 million parameters); the expanded model adapts while compressing, and the decoder deterministically replays the same updates so the expanded weights are reconstructed rather than serialized.
- Video claim: second place at initial submission; the observed LTCB snapshot currently lists rank 13.
- Reproduction CLI: `uv sync --frozen --python 3.12.3`, then `uv run --frozen --python 3.12.3 ./tufazip <archive> <output> <state>`. The pinned archive is 100,958,324 bytes with SHA-256 `198451a21f64386b487b8ea97e141562db355eec9cc9af34e7bbb6a022bcce77`; the decoder ZIP is 4,430,029 bytes; `weights.bin` is 4,334,741 bytes with SHA-256 `e94c089f8eb985a87307dca3a7702385fcaccd14d95743811f8788f7da24448d`; the expected enwik9 SHA-256 is `159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc`.
- Documented reproduction envelope: two NVIDIA B200 GPUs, Linux x86-64, CUDA 13.0, cuDNN 9.20, Python 3.12.3, and approximately 73.7 GB memory. Reported compression/decompression times are approximately 631,548 / 645,748 seconds. The benchmark candidate stages the published archive and validates the decoder; its copy duration is explicitly marked `archive_staging_only`.
- Research target: separate offline prior construction, online adaptation, decoder packaging, and the model-to-coder interface.

## Internal representation candidates

### Siglary

The existing token-cost experiment records 44 tokens for the chords/glyphs stamp, 32 for operators/words, and 31 for plain English under `o200k_base`. It records 42, 30, and 31 under `cl100k_base`. Siglary remains a distinct A2A notation and semantic-scope experiment. Its result belongs in tokens/message and semantic-accuracy scorecards.

### MaxC / MaxUp

The micro-bytecode emitter uses the `MAXC` header, a version byte, one-byte token IDs, LEB128 lengths, and ID/class flags. The current source tree exposes an emitter and HTML reverse-transpiler; a binary micro-bytecode decoder is a qualification task. Its initial benchmark domain is structured HTML/XML fixtures.

### CedrLang

The existing 32-run pilot measured 0.3125 mean source-fragment accuracy for compressed arms versus 0.9375 for ICM-guided explicit context. Preserve the result as a quality boundary. Semantic/context compression earns a separate outcome contract from byte-exact file compression.

## Lineage and source discipline

The pinned references are read-only research inputs. Record each source commit, license, upstream notices, build toolchain, weight hash, command hash, dataset hash, environment, archive bytes, decoder bytes, and independent decode result. Keep derivative experiments isolated by license family and preserve upstream attribution.
