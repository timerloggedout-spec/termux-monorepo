# Compression Evidence Feed

Store compact, immutable JSON receipts conforming to `../COMPRESSION-EVIDENCE.schema.json`.

Each receipt binds one candidate, one dataset hash, one source commit, one command configuration, one environment, and one decode result. Keep the original dataset, model weights, executables, and large archives in external artifact storage; record their sizes and SHA-256 values here.

Use stable names: `<campaign-id>/<candidate-id>/<run-id>.json`. Preserve every observation, including failures and timeouts. Corrections produce a superseding receipt with a new identifier.
