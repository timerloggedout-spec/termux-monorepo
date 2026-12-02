# Swarms Rust → model hub

This optional worker carries the tested Rust-to-hub path into the monorepo and complements its orchestrator while leaving tools and device authority ungranted. It uses `The-Swarm-Corporation/swarms-rs` at `ee1e74cb6e2c94775db88dddb311f2235e3fe9e3` through a revision-pinned Git dependency and checked-in `Cargo.lock`. The Python Swarms SDK remains optional. Implements **THUB-015**.

## Start offline

From the repository root:

```sh
python3 scripts/swarms/run-rust.py --task 'Analyze the supplied evidence'
```

This produces one JSON dry-run, with Cargo startup, worker discovery, SDK imports, workflow-state writes, and network requests all EXCLUDED. Dry-run status: VALIDATED; agent-task completion: PENDING.

## Build the trusted worker

Use Rust **1.88 or newer**, edition 2024, on a supported build host. On the tested Linux host the upstream dependency graph also required native OpenSSL development tooling and `pkg-config`; Cargo’s pinned dependency graph leaves system build prerequisites in place. Android/Bionic validation status: UNVERIFIED.

Keep build artifacts outside the repository:

```sh
export CARGO_TARGET_DIR="$HOME/.cache/termux-swarms-rs/target"
cargo build --locked --manifest-path integrations/swarms/rust/Cargo.toml
export SWARMS_RS_BINARY="$CARGO_TARGET_DIR/debug/termux-swarms-rs-worker"
```

Initial builds fetch the pinned source and locked dependencies. `--locked` prevents silent dependency resolution changes; vendored/offline build status: UNSUPPORTED; reproducible-binary guarantee: OUT OF SCOPE. Keep worker build, download, and update steps explicit; the adapter performs none automatically. Use an executable that you trust; an arbitrary executable supplied through `--binary` runs outside a sandbox.

## Execute deliberately

Start/configure the existing hub separately and select one of its configured routes:

```sh
export LLM_API_HUB_BASE='https://your-authorized-hub.example/v1'
# Supply LLM_API_HUB_KEY through your existing secret-management mechanism.
python3 scripts/swarms/run-rust.py \
  --task 'Analyze the supplied evidence, then review the analysis: ...' \
  --model 'your-configured-hub-route' --execute
```

Both `--execute` and a nonblank `--model` are mandatory for inference. Paid-model default: DISABLED. Provider fallback: DISABLED. The worker explicitly uses `OpenAI::from_url(...).set_model(...)`, rather than upstream automatic vendor inference. `LLM_API_HUB_BASE` defaults to `http://127.0.0.1:8787/v1`; `LLM_API_HUB_KEY` defaults to `local`, matching the existing hub client's development convention. Configure a real key when the hub requires it. Keep keys out of this repository and command-line arguments. HTTPS is required except for loopback HTTP. URL-embedded credentials, query strings, and fragments are rejected. Remote service credentials and deployment remain your existing hub's responsibility.

Options:

- `--number-agents`: 1 or 2, default 2. Two-agent execution uses researcher/reviewer roles and upstream `SequentialWorkflow` handoff.
- `--max-loops`: 1–3 workflow passes, default 1. Agents are reconstructed each pass and receive the previous pass's entire conversation representation. This is an adapter pass loop, rather than an upstream workflow-loop setting.
- `--max-tokens`: positive per-request output-token limit, default 8192. Aggregate token budget and model support: OUT OF SCOPE for this per-request limit.
- `--timeout-seconds`: positive whole-workflow deadline in seconds, default 120. The parent terminates a worker that exceeds that deadline plus five seconds of shutdown grace.
- `--binary`: explicit installed executable, otherwise `SWARMS_RS_BINARY`.

Each agent has one loop and one SDK attempt. The built-in task-completion tool is explicitly disabled; tools, MCP servers, planning, and agent autosave: DISABLED. These settings bound agent loops and SDK attempts. The upstream HTTP client or hub/provider can implement retries, so the global HTTP-attempt count remains UNVERIFIED. A client timeout leaves cancellation of already-accepted remote inference and zero-charge status UNVERIFIED. Require explicit review before retrying an uncertain production execution.

## Results and private state

Upstream quiet mode still prints diagnostics to stdout. The worker therefore reads its config from stdin and writes a separate `result.json` protocol file. The Python parent forwards **both** child diagnostic streams to stderr and emits exactly one JSON result on stdout. Errors produce JSON with `status: error` and exit code 2; provider fallback: DISABLED.

`output` preserves upstream behavior rather than pretending it is a plain final answer: direct single-agent output is a conversation-shaped string; sequential output is a structured conversation object with history. `passes` retains every pass's output, and `output` repeats the final pass. Conversation content includes timestamps and may include nested prior conversation text. Classify the whole result as an assistant-only answer only when its structure supports that interpretation.

The parent runs the worker in a fresh temporary directory with temporary `HOME` and `TMPDIR`. Sequential-workflow metadata goes under `metadata/pass-N` there, agent autosave status: DISABLED. Result and metadata files are removed on success, reported failure, and ordinary deadline termination. The parent preserves its cwd and environment. Abrupt parent termination can leave temporary files; secure erasure: OUT OF SCOPE. The trusted worker runs outside an OS security sandbox. Diagnostics and complete conversations may contain sensitive task text; keep them out of commits. Captured output is buffered in memory; bounded-resource service status: OUT OF SCOPE for hostile inputs or workers.

## Verify without live inference

```sh
cargo test --locked --manifest-path integrations/swarms/rust/Cargo.toml
python3 -m pytest -q tests/test_swarms_rust_adapter.py
SWARMS_RS_TEST_BINARY="$SWARMS_RS_BINARY" \
  python3 -m pytest -q tests/test_swarms_rust_hub.py
```

The optional HTTP tests start the actual local hub on loopback and replace inference with deterministic stubs. They cover one agent, two-stage handoff, repeated passes, bad authorization without inference, timeout cleanup, and CLI JSON separation. Worker auto-build: DISABLED. Real-provider use: EXCLUDED. When `SWARMS_RS_TEST_BINARY` is unset, test status: SKIPPED.

The tested environment is Linux x86_64/glibc. A remote Linux worker calling a remote hub is compatible with this interface. Authenticated task service, public listener, remote deployment, native Android executable, performance gain, and task-quality gain remain OUT OF SCOPE for this slice. Termux can remain a client; local inference is optional. See the [validation record](../VALIDATION.md).
