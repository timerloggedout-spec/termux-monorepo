# Compression Evidence Feed

This directory stores compact, immutable JSON receipts using the `compression-evidence/v1` schema. A receipt is one candidate execution against one dataset hash and one declared environment.

## Receipt contents

- Candidate identity, source commit, and configuration SHA-256.
- Input, archive, decoder-package, compressor-binary, and options byte counts and hashes where available.
- LTCB total and Hutter S accounting as separate fields.
- Compression and decompression command status, duration, log hashes, and timeout state.
- Byte-exact output size and SHA-256 verification.
- Resource observer, child-process RSS/CPU, final work-directory bytes, and declared GPU/energy metadata.
- Run role and measurement label, including decoder-only reproduction versus measured compression.

## Storage layout

Use `<campaign>/<candidate>/<run-id>.json`. Keep enwik8/enwik9 source data, compressed archives, decoder ZIPs, model weights, and large logs in external artifact storage. Link each external artifact by its content hash in the receipt or experiment record.

## Admission

- Preserve failed and timed-out receipts as evidence.
- Treat `verified` as byte-exact decode plus declared artifact-integrity checks.
- Treat `archive_staging_only` as decoder reproduction evidence; its copy duration is not a compression-time result.
- Compare LTCB and Hutter Prize scorecards independently.
