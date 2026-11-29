# Source Record — Wikipedia Compression Challenge

## Primary competition sources

- LTCB: <https://www.mattmahoney.net/dc/text.html> — current enwik9 leaderboard and archive/decoder accounting.
- Hutter Prize: <https://www.hutter1.net/prize/> — official task, record, scoring, and resource envelope.
- Video: <https://youtube.com/shorts/7yritO_3isY?is=zoAaOwBlbRHFYSZZ> — Better Stack (@betterstack), “This AI Compressed 1GB of Wikipedia Into 105MB,” published 2026-11-26; 1:49; English auto-generated captions retrieved 2026-11-29.
- Video technical claims: 34M-parameter seed model quantized to 4.33 MB; two trained layers expanded into 12 independent layers / 163M parameters; online adaptation during compression; decoder repeats the same update sequence; expanded weights are reconstructed rather than stored in the archive. The video reports second place at initial submission; the observed LTCB table currently lists TufaZip v2 at rank 13.

## Pinned competitor sources

- TufaZip v2: <https://github.com/Tufalabs/tufazip>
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
