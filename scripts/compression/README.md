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
