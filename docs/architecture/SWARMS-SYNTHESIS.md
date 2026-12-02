# Swarms in the Termux monorepo

Swarms supplies an optional multi-agent coordination layer. The monorepo keeps ownership of provider routing, device permissions, validation, and Git operations. The first applied slice adds a sequential analysis-and-review workflow alongside the existing development environment.

## Parity authority and remote-first operation

Kye Gomez’s pinned Python `kyegomez/swarms` is the intended behavioral parity origin. `The-Swarm-Corporation/swarms-rs` belongs to the same Swarms ecosystem and remains a distinct implementation; its pinned worker may serve as a primary or parallel test backend as evidence develops. Custom modules and other upstreams remain valid candidates. Re-run the same task fixtures before claiming parity or promoting a replacement.

Keep Termux as the control surface; run SDK compilation on remote Linux rather than requiring every SDK to compile on Android. Use remote Linux WorkSpaces/Codespaces or Actions for the orchestration and validation plane; see [remote execution](../../integrations/swarms/REMOTE.md). This PR adds remote validation; research-service deployment status: OUT OF SCOPE. Research/wallet lanes reuse the existing market authority; see [research and wallets](../research/SWARMS-RESEARCH-WALLETS.md).

## Keep the existing boundaries

The root [`src/orchestrator.py`](../../src/orchestrator.py) implements a code-change/test/retry loop. It already sends model requests through [`llm_api_hub/clients/openai_compat.py`](../../llm_api_hub/clients/openai_compat.py). The new [`src/swarms_adapter.py`](../../src/swarms_adapter.py) is a separate entry point. This separation keeps Swarms imports, package installation, and agent spawning outside the existing orchestrator path.

The intended flow is: explicit task → Swarms sequential agents → existing API hub → configured provider → workflow result. Adapter scope: task input and model responses; file inspection and independent evidence browsing are EXCLUDED. Treat supplied research as input until verified. Review output is a model response with zero executable permissions; report test status only from executed test results.

[`hub_mcp`](../../hub_mcp/) remains the policy boundary for structured device jobs. This slice grants Swarms agents zero shell, filesystem mutation, MCP server, or automatic Git capabilities. A future tool bridge must validate the same capability envelopes rather than pass arbitrary tool names or shell text through an agent.

[`multi-ai-cli`](../../multi-ai-cli/) owns provider backend and dispatcher concerns, while [`deepcli`](../../deepcli/) owns a conversational CLI surface. Adopt this optional workflow while retaining both components unchanged. [`termux-multi-agent`](../../termux-multi-agent/) has its own workspace and orchestration modules. This change preserves its existing wiring.

[`commingle-swarm`](../../commingle-swarm/README.md) is a different project: a distributed PWA and headless Termux application with P2P/accounting concerns. Classify it separately from Kye Gomez's Swarms stack despite the shared name.

## Organize references separately from executable integration

The [upstream Swarms reference](https://github.com/kyegomez/swarms) is pinned as a shallow gitlink at `refTemplates/smods/swarms`. The category `refTemplates/08_Swarm_References/` serves metadata/navigation; the runtime remains in its canonical location. The adapter, its install instructions, and its source hashes live under [`integrations/swarms/`](../../integrations/swarms/README.md).

The existing `/workspace/termux-monorepo` was already a shallow monorepo clone. Inspection found zero separate pre-existing Swarms checkouts within it. The existing monorepo remained in place; pull, reset, and recreation were excluded. A new upstream Swarms reference was materialized at the canonical location instead. This action organizes a new reference; relocation status: EXCLUDED because inspection found zero existing checkouts. Unrelated local changes remain untouched.

The gitlink and [`source-lock.json`](../../integrations/swarms/source-lock.json) identify revision `8ec7948ce6e8ab28c4454d6c2c3187a735672067` (manifest version `16.0.2`). Classify this as an upstream source pin; fork ownership, dependency locking, and Android support certification are OUT OF SCOPE. Upstream's manifest leaves most dependencies unconstrained, so an installation can resolve different transitive versions over time.

## Features held out of the initial slice

The broader ecosystem includes tool libraries, model wrappers, memory stores, Rust orchestration, and hosted API examples. Treat those as research candidates; installation-dependency status: EXCLUDED. In particular, the memory/model stacks introduce native and heavyweight dependencies. Keep those dependencies outside the requirements for a phone-oriented offline CLI.

The pinned Swarms manifest requires Python 3.10 or newer. The monorepo's core smoke contract supports older interpreters; the optional integration preserves that core minimum. Linux validation leaves native Android/Bionic builds UNVERIFIED; a Linux ARM64 container remains distinct from a native Termux environment.

Keep provider credentials outside the repository. Hosted Swarms account requirement: NONE. Initial validation scope excludes paid model requests, live device actions, persistent automation, and public deployment.

## How to evaluate the next slice

Use the same task and configured hub route for the existing single-agent baseline and the sequential treatment. Record testable task success separately from the reviewer agent's verdict. Compare actual hub requests, errors, wall time, and token usage when those are observable; report an improvement percentage only when evidence supports it. Only add concurrent or hierarchical execution after a concrete task shows a benefit and the existing provider quota and tool-permission boundaries remain intact.
