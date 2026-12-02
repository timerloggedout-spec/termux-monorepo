# Compression Benchmark Runner

The runner is Python standard-library only and runs one candidate per invocation.

## Plan a DoE campaign

```bash
python3 scripts/compression/bench.py plan \
  --design experiments/doe/wikipedia-compression-mvt/DESIGN.json \
  --output experiments/doe/wikipedia-compression-mvt/PLAN.json
```

## Run one candidate

Create a `compression-candidate/v1` JSON file with `compress_argv` and `decompress_argv` arrays. Use `{input}`, `{archive}`, `{output}`, and `{workdir}` path placeholders. The runner passes argv directly to the process, records stdout/stderr hashes, and writes a JSON evidence receipt.

```bash
python3 scripts/compression/bench.py run \
  --config path/to/candidate.json \
  --input /data/enwik9 \
  --workdir /data/compression-runs/candidate-001 \
  --receipt /data/compression-evidence/candidate-001.json
```

The work directory is created fresh for every run. The receipt records the input/output hashes, exact byte counts, command hashes, compression/decompression durations, environment, child-process resource observation, LTCB total, and Hutter `S` where executable and options files are supplied.

The runner consumes staged datasets, uses the Python standard library, and runs synchronously. Dataset staging, hardware admission, and official submissions remain explicit operator decisions.

## TufaZip v2 decoder reproduction

The pinned TufaZip source includes the deterministic decoder and weights.bin; the published archive and original decoder ZIP are staged externally. The candidate file experiments/candidates/tufazip-v2-decoder-reproduction.json records the exact dataset, archive, decoder-package sizes/hashes, source commit, and B200 resource profile.

Stage these files on the reproduction runner:

- /data/enwik9 — 1,000,000,000-byte source dataset, SHA-256 159b85351e5f76e60cbe32e04c677847a9ecba3adc79addab6f4c6c7aa3744bc
- /data/tufazip/enwik9-v2.bin — 100,958,324-byte published archive, SHA-256 198451a21f64386b487b8ea97e141562db355eec9cc9af34e7bbb6a022bcce77
- /data/tufazip/tufazip-decoder.zip — 4,430,029-byte original decoder package

Initialize the pinned reference and run from the repository root on the documented two-B200 environment:

```bash
git submodule update --init --depth 1 -- refTemplates/smods/tufazip_upstream
python3 scripts/compression/bench.py run \
  --config experiments/candidates/tufazip-v2-decoder-reproduction.json \
  --input /data/enwik9 \
  --workdir experiments/runs/tufazip-v2 \
  --receipt docs/research/wikipedia-compression/evidence/tufazip-v2/run.json
```

This profile validates the published archive and decoder. Its compression command stages the prebuilt archive; the receipt marks that duration as archive_staging_only. The profile therefore supplies decoder and artifact verification, while original compression-time claims remain source-reported until an encoder implementation and run are independently reproduced.
