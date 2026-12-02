# zmix 1.0 — static upstream source reference

| Field | Value |
|---|---|
| Source type | Versioned static source package |
| Upstream | https://zmix.frostbyrne.io/v1.0/README.md |
| Write-up | https://zmix.frostbyrne.io/v1.0/writeup.md |
| Version | 1.0 (submitted build) |
| Author | James Byrne |
| License | GPL-3-or-later |
| LTCB snapshot | Rank 8, 96,096,261 bytes total |
| Hutter status | Pending committee verification |

This folder records a stable source pointer and published artifact facts. The upstream materials are hosted as a versioned static package; the published source page does not expose a Git commit in the inspected materials. Pinning therefore uses the versioned URL plus the published binary and dataset hashes recorded in SOURCE.json.

## Architecture

zmix is a Zig implementation of the cmix / fx2-cmix / fx2-cmix-transformer model stack. It retains the 6-million-parameter Transformer architecture, 205-value byte alphabet, sliding-attention pattern, PPMD byte distribution, and arithmetic coding. The Transformer weights are retrained on enwik9; the objective adds a term for compressed weight size because the weights contribute to both the compressor and archive score. The quantized weights use a tighter tensor container and 4-bit weight planes.

The cmix/fx2 model bank, PPMD byte model, preprocessing chain, and arithmetic coder are reimplemented in Zig. The upstream AVX2 Transformer inference kernels remain C++. The dictionary is derived from enwik9 during compression rather than shipped.

## Reproduction

The published source README specifies:

1. Run `./install.sh` as root to install the pinned Zig 0.15.1 and UPX 5.2.0 toolchains.
2. Run `./build.sh`; the build runs offline and produces `comp9`.
3. Preserve `SHIP_RECIPE.env` build flags. The source README explains that reciprocal approximation instructions `RCPPS` / `RSQRTPS` can produce cross-vendor decode divergence; `tools/recip_gate.sh` checks the compiled binary.
4. Place `enwik9` and `comp9` in an empty directory and run `./comp9`. It produces the self-extracting `archive9.exe`.
5. Run `./archive9.exe` in an empty directory to produce `data9`; verify SHA-256 against the enwik9 source hash.

The submitted `comp9` is reported as 3,216,163 bytes with SHA-256 `0fbc9cd2f4414785d21457d9e2cc2f844e2132f9e5693cbc0288039911eda9c3`. The submitted archive is 96,096,261 bytes. The source README reports 36.49 hours compression and decompression pending; the LTCB table reports 131,364 / 131,184 ns per byte and 9,370 MB. Preserve both observations with their source labels.

## Provenance and license

- Full license: https://zmix.frostbyrne.io/v1.0/LICENSES/GPL-3.0.txt
- Notices: https://zmix.frostbyrne.io/v1.0/NOTICE.md
- Third-party licenses: https://zmix.frostbyrne.io/v1.0/THIRD_PARTY_LICENSES.md
- Third-party notices: https://zmix.frostbyrne.io/v1.0/THIRD-PARTY-NOTICES.md
- Build recipe: https://zmix.frostbyrne.io/v1.0/SHIP_RECIPE.env
- Build script: https://zmix.frostbyrne.io/v1.0/build.sh

The LTCB page lists zmix 1.0 as a Hutter Prize entry pending committee testing. Its current LTCB rank and its Hutter eligibility remain separate observations.
