# What the Swarms code actually does

The existing optional integration is aimed at the correct project: **Kye Gomez’s `kyegomez/swarms`**, pinned to `8ec7948ce6e8ab28c4454d6c2c3187a735672067`. Selected source paths support keeping the current bounded sequential adapter. Selected-path review: definite adapter defect UNESTABLISHED. Test broader framework adoption separately before expanding scope.

## Confirmed execution path

[`SequentialWorkflow` constructs an `AgentRearrange`](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/swarms/structs/sequential_workflow.py#L172-L185), then [delegates `run()` to it](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/swarms/structs/sequential_workflow.py#L316-L374). This path uses genuine upstream orchestration rather than a locally imitated workflow. The monorepo’s [`_HubLLM`](../../src/swarms_adapter.py) forwards the SDK’s structured messages rather than discarding them when `task=None`.

The adapter configures one or two agents, each with one loop and one SDK attempt, and one to three workflow passes. These limits bound orchestration only; provider/hub HTTP and token budgets remain separate. Upstream additionally supports [optional drift detection and pipeline retries](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/swarms/structs/sequential_workflow.py#L256-L301). The current adapter leaves them DISABLED. Provider/hub retries remain a separate concern.

## The most important default: outbound telemetry

[`telemetry_on()` returns true when its environment variable is absent](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/swarms/telemetry/otel.py#L46-L69). A custom model client alone leaves direct upstream use subject to telemetry. The current adapter sets `SWARMS_TELEMETRY_ON=false` **before** its lazy import. Keep this explicit opt-out, including in any new service wrapper. An already-imported SDK may already have initialized process state; the standalone CLI is the supported use here.

## Workspace and memory are distinct from tools

The upstream agent defaults to [`context_compression=True` and `persistent_memory=False`](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/swarms/structs/agent.py#L380-L384), and [constructs an MCP manager](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/swarms/structs/agent.py#L513-L527). Treat these defaults as separate from authorization; authorize every tool or server explicitly. The adapter supplies `tools=[]` and leaves MCP URLs/configuration unset.

Filesystem-side-effect status: UNVERIFIED for the entire imported framework; autosave flags alone cannot establish safety. The adapter uses a temporary cwd/workspace and restores its environment/cwd even after exceptions. Its module-local lock protects its own calls, while unrelated threads in the same process remain outside its protection. The containment boundary covers the chosen CLI path; OS sandboxing for untrusted SDK code is OUT OF SCOPE.

## Packaging and architecture choices

The [pinned manifest](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/pyproject.toml#L49-L83) declares Beta status and includes native/platform-sensitive dependencies. Optional `fast` extras add RouteHub and rustworkx; their presence establishes neither a speedup nor Android compatibility.

The [package exports](https://github.com/kyegomez/swarms/blob/8ec7948ce6e8ab28c4454d6c2c3187a735672067/swarms/structs/__init__.py) expose concurrent, graph, and hierarchical architectures alongside the sequential one. Current-adapter implementation and comparative-performance status for those architectures remain UNVERIFIED. Rust and remote-service alternatives remain valid; see [Swarms Rust](SWARMS-RUST.md).

## What has actually run

The [genuine SDK test](../../tests/test_swarms_sdk.py), using the genuine SDK rather than mocked constructors, passed in the dedicated Linux environment. It ran the real agents/workflow with deterministic hub responses and socket connections forbidden. The [adapter tests](../../tests/test_swarms_adapter.py) separately exercise constructor settings, opt-in validation, message forwarding, JSON stdout, cleanup, and restoration after exceptions. See [validation evidence](../../integrations/swarms/VALIDATION.md) for current test results and limitations.

Review scope: selected source paths only. Security certification, dependency-vulnerability audit, review of all 455 personal repositories, and examination of all historical commits remain OUT OF SCOPE. Review coverage requires direct source-path evidence; see the [ecosystem summary](SWARMS-ECOSYSTEM.md) for source-size measurements. Provider calls, native Android builds, model-quality comparisons, and remote deployment remain UNVERIFIED.
