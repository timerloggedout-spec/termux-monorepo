# Wikipedia Compression MVT-001

Pre-registered 2⁴ screening design for an TufaZip-inspired online Transformer byte-codec prototype. The design produces 16 deterministic factor cells. `PLAN.json` is a generated plan artifact; `SUMMARY.json` records the current execution state.

```bash
python3 scripts/compression/bench.py plan \
  --design experiments/doe/wikipedia-compression-mvt/DESIGN.json \
  --output experiments/doe/wikipedia-compression-mvt/PLAN.json
```

Run one candidate using a candidate configuration:

```bash
python3 scripts/compression/bench.py run \
  --config path/to/candidate.json \
  --input /data/enwik9 \
  --workdir /data/runs/wikipedia-compression-mvt-001/run-001 \
  --receipt docs/research/wikipedia-compression/evidence/wikipedia-compression-mvt-001/candidate/run-001.json
```

The run command uses argv arrays, creates a fresh work directory, writes command logs, hashes the source and output, and emits a receipt. It executes one candidate at a time; long-running enwik9 experiments remain an explicit compute admission decision.
