# Opik — FOSS LLM Observability & Evaluation

**Status:** discovered; full customized fork and Smods pin pending  
**Priority:** P1 · observational candidate  
**Upstream:** https://github.com/comet-ml/opik  
**Reviewed revision:** `316de6f5b3a04e883048a944ba6e1d31b1401e50`  
**Upstream version:** `2.4.8`  
**License:** Apache-2.0

## Source identity

Opik is Comet ML's open-source LLM observability, evaluation, and AI-agent tracing platform. The reviewed revision includes the complete server and web application, Python/TypeScript SDKs, deployment assets, extensions, and test suites. The root license and inspected SDK/extension license files declare Apache-2.0; preserve all license files and upstream copyright notices in the fork.

- [Upstream README at reviewed revision](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/README.md)
- [Root LICENSE](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/LICENSE)
- [SECURITY.md](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/SECURITY.md)
- [version.txt](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/version.txt)

## Documented capabilities

| Capability | Upstream evidence | Repository fit |
|---|---|---|
| LLM/agent tracing | Trace trees, conversation logs, tool-call activity | Optional OpenTelemetry/trace adapter |
| Datasets and experiments | Versioned datasets and evaluation experiments | Same-cohort DoE comparison |
| LLM-as-a-judge | Hallucination, moderation, RAG and custom metrics | Additional evaluator signal |
| CI evaluation | PyTest integration | Optional CI evaluation adapter |
| Prompt/agent optimization | Opik Agent Optimizer SDK | Research/reference input for optimization lanes |
| Production monitoring | Dashboards and online evaluation rules | Observational failure discovery |

These are official README claims at the reviewed revision. Repository compatibility and runtime behavior remain pending bounded tests.

## License and source handling

- Preserve root Apache-2.0 license and all component-level LICENSE files.
- The reviewed tree contains component licenses under Python, TypeScript, Opik Optimizer, GenUI Python/JS, and Cursor extension paths.
- A root NOTICE file was absent at the reviewed revision.
- Record the reviewed upstream SHA and customized fork SHA independently.
- Review transitive dependency licenses and generate a dependency inventory before redistributing built artifacts.

## Security boundary

The official security policy states that open-source self-hosted Opik ships with `AUTH_ENABLED=false`; SAML, OIDC, and JWT authentication are Enterprise features. A stock OSS Docker Compose or Helm deployment treats every reachable request as fully authorized in the default workspace.

**Deployment requirement:** place OSS Opik behind an independently authenticated reverse proxy, VPN, or trusted network boundary. Treat every network-reachable caller as an administrator. The reviewed Helm chart defaults `basicAuth: false`; the Compose file includes development passwords/sample MinIO keys. Override all credentials and image references before shared deployment. Use synthetic or redacted fixtures for integration tests.

## Deployment and platform fit

Upstream Docker Compose defines MySQL 8.4.2, Redis 7.2.4, ClickHouse 26.3.62.3, ZooKeeper 3.9.7, MinIO, Jaeger, and an OpenTelemetry Collector alongside the Java backend, Python backend, and React/TypeScript frontend. The Helm chart documents Kubernetes deployment. The source tree also includes Python/TypeScript SDKs, extensions, and end-to-end/load tests.

The full platform's Android/Termux compatibility remains unverified. Keep the submodule as a read-only source reference; use a supported host/container environment for full-stack execution. Termux smoke validates monorepo metadata and link integrity only. The stock Compose file includes development credentials and mutable image tags such as `latest`; override secrets and pin image versions/digests before any shared or reproducible deployment.

## Integration boundary

- Canonical repository JSON/JSONL receipts and OpenTelemetry remain authoritative.
- Opik remains an optional observational candidate; its scores and dashboards carry no merge or promotion authority.
- Map repository SHA, run/cohort identity, configured instance, evaluator/dataset version, trace/span identity, and redacted outcome references to existing experiment receipts.
- Keep credentials, raw prompts, completions, private traces, and restricted customer data out of committed artifacts.
- Any live account, API key, trace upload, paid usage, deployment, or production routing requires separate scoped authorization.

## Full implementation reference

**Target fork:** `timerloggedout-spec/opik_fork`  
**Target Smods path:** `refTemplates/smods/opik_fork`  
**Target fork branch:** `termux-monorepo`  
**Reviewed upstream base:** `316de6f5b3a04e883048a944ba6e1d31b1401e50`

The fork's `TERMUX-MONOREPO-ADAPTATION.md` records source provenance, security defaults, supported-host deployment expectations, license handling, and the observational adapter contract. The exact customized fork commit becomes the Gitlink pin after the fork is created and validated.

## Related records

- [Cited inspiration register](../00_Index/INSPIRATION-SOURCES.md#opik--comet-ml)
- [Agent evaluation lane registry](../../docs/ops/AGENT-EVALUATION-LANE-REGISTRY.md)
- [Platform comparison](../../docs/integrations/PLATFORM-COMPARISON.md)
- [Capability opportunity graph](../../docs/integrations/capability-opportunity-graph.json)
- [CCEL work ledger](../../docs/proposals/active/continuous-capability-evolution-lab/ITEMS.md)
