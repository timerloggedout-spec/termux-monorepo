# Source Record — Wikipedia Compression Challenge

## Primary competition sources

- LTCB: <https://www.mattmahoney.net/dc/text.html> — current enwik9 leaderboard and archive/decoder accounting.
- Hutter Prize: <https://www.hutter1.net/prize/> — official task, record, scoring, and resource envelope.
- Video: <https://youtube.com/shorts/7yritO_3isY?is=zoAaOwBlbRHFYSZZ> — Better Stack (@betterstack), “This AI Compressed 1GB of Wikipedia Into 105MB,” published 2026-11-26; 1:49; English auto-generated captions retrieved 2026-11-29.
- Video technical claims: 34M-parameter seed model quantized to 4.33 MB; two trained layers expanded into 12 independent layers / 163M parameters; online adaptation during compression; decoder repeats the same update sequence; expanded weights are reconstructed rather than stored in the archive. The video reports second place at initial submission; the observed LTCB table currently lists TufaZip v2 at rank 13.

## Pinned competitor sources

- zmix 1.0: <https://zmix.frostbyrne.io/v1.0/README.md> — write-up <https://zmix.frostbyrne.io/v1.0/writeup.md>; GPL-3-or-later; versioned static source package; comp9 3,216,163 bytes / SHA-256 `0fbc9cd2f4414785d21457d9e2cc2f844e2132f9e5693cbc0288039911eda9c3`; archive9.exe 96,096,261 bytes; Hutter committee verification pending.
- TufaZip v2: <https://github.com/Tufalabs/tufazip> — pinned commit `51e3f68b2df4977fdb61d08af129899f49f1153e`; archive 100,958,324 bytes / SHA-256 `198451a21f64386b487b8ea97e141562db355eec9cc9af34e7bbb6a022bcce77`; decoder ZIP 4,430,029 bytes; `weights.bin` 4,334,741 bytes / SHA-256 `e94c089f8eb985a87307dca3a7702385fcaccd14d95743811f8788f7da24448d`; enwik9 SHA-256 `159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc`.
- Ex-Girlfriend 2.0: <https://github.com/rlanday/ex-girlfriend>
- cmix-neif 2.0: <https://github.com/marwoelk/cmix-neif-2.0>
- cmix-neif-beehive: <https://github.com/galqiwi/cmix-neif-beehive>
- cmix-views: <https://github.com/kzwrx/cmix-views>
- cmix-wolf P14: <https://github.com/m-philipp-gd/cmix-wolf-2>
- Makimono: <https://github.com/krapuchino83/makimono>
- cmix-lex-transformer: <https://github.com/Neel49/cmix-lex-transformer>
- RATA-CMIX: <https://github.com/Dharmesh2015/RATA-CMIX>
- fx2-cmix-T-ft8: <https://github.com/mejutoco/fx2-cmix-T-ft8>
- fx2-cmix-transformer: <https://github.com/astOwOlfo/fx2-cmix-transformer-v1>
- FractalZip: <https://github.com/AGaevskiy/FractalZip>

## Internal source records

- Siglary standard and token-cost experiment: `docs/proposals/active/notation-sets/`.
- MaxC micro-bytecode source: `workspace/maxc/src/emitter_micro.rs` and `appliedSxi/maxc/CHANGELOG.md`.
- CedrLang phase codec and prior DoE: `workspace/compression_sandbox/cedrlang/` and `experiments/doe/pilot-1-context-routing-x-compression/`.
