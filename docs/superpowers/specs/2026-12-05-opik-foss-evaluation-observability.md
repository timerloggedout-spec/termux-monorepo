# Opik FOSS Evaluation & Observability Integration

**Status:** operator-approved; metadata and candidate records committed in draft PR #6054; full customized fork and Smods pin pending  
**Reviewed:** 2026-12-05  
**Work item:** CCEL-009  
**Upstream:** https://github.com/comet-ml/opik  
**Reviewed upstream revision:** `316de6f5b3a04e883048a944ba6e1d31b1401e50`  
**Upstream version:** `2.4.8`

## 1. Decision

Admit Opik through two linked surfaces:

1. **Metadata:** `refTemplates/11_Evaluation_Quality/OPIK.md`, indexed from `refTemplates/00_Index/`.
2. **Full implementation reference:** a customized fork at `timerloggedout-spec/opik_fork`, pinned as `refTemplates/smods/opik_fork`.

Keep `refTemplates/` as the metadata and navigation layer. Keep `refTemplates/smods/` for full source repositories, customized forks, submodules, symlinks, and directly reusable implementation/template material. Keep the source register in `refTemplates/00_Index/`, outside the implementation lane.

Register Opik as a separate FOSS observability/evaluation candidate. Preserve the existing Langfuse/PromptLayer/PostHog/Braintrust 2^4 CEEL design unchanged; evaluate Opik in a separate preregistered lane against the repository-native baseline, Phoenix, and Langfuse.

## 2. Source review

The official README describes:

- LLM and agent trace trees, conversation logging, tool-call activity, and production monitoring.
- Datasets, experiments, LLM-as-a-judge metrics, and PyTest evaluation integration.
- Prompt/agent optimization through the Opik Agent Optimizer SDK.
- Python and TypeScript SDKs, REST APIs, and OpenTelemetry support.
- A full self-hostable platform, including backend and web application, with Docker Compose and Kubernetes/Helm deployment paths.

The inspected source is the complete multi-module repository, including Java backend, React/TypeScript frontend, documentation, Python/TypeScript SDKs, deployment assets, extensions, and end-to-end/load tests. The fork preserves the complete platform implementation and SDK surface.

## 3. License and provenance

The root `LICENSE` and inspected SDK/extension license files declare Apache License 2.0 with Comet ML, Inc. copyright. The reviewed tree contains license files at the repository root and under `sdks/python`, `sdks/typescript`, `sdks/opik_optimizer`, `sdks/genui/python`, `sdks/genui/js`, and `extensions/cursor`. Root-level notice inventory: LICENSE only at the reviewed revision.

Preserve the complete upstream license files and copyright notices in the fork. Preserve all component-level license files. Record the reviewed upstream commit and the customized fork commit separately. Review transitive dependency licenses and produce a dependency inventory before redistributing built artifacts.

## 4. Security boundary

The upstream `SECURITY.md` documents that open-source self-hosted Opik defaults to `AUTH_ENABLED=false`; SAML, OIDC, and JWT authentication are Enterprise features. A stock OSS Docker Compose or Helm deployment treats every reachable request as a fully authorized user of the default workspace.

Require a trusted network boundary, VPN, or independently authenticated reverse proxy for every self-hosted deployment. Treat network reachability as administrator access. The inspected Helm chart defaults basicAuth to false; Compose contains development credentials and mutable image tags. Override credentials and pin images before shared/reproducible deployment. Use synthetic or redacted traces for integration tests. Keep credentials, raw prompts, completions, private traces, and restricted customer data out of committed artifacts.

## 5. Repository integration boundary

- Canonical Git/JSONL receipts, repository SHA/run linkage, and OpenTelemetry remain the evidence and interoperability authorities.
- Opik remains an optional observational consumer/provider; merge, release, and promotion decisions remain repository-owned.
- Map source revision, configured instance, cohort, evaluator version, dataset version, trace/span identity, and redacted outcome references to existing experiment receipts.
- Use read-only or synthetic-fixture validation first. Any live account, API credential, trace upload, paid usage, deployment, or production routing requires separate scoped authorization.
- Keep the full upstream implementation in the fork/submodule. Copy only independently reviewed, license-compatible templates or adapters into native repository paths.

## 6. Runtime and platform fit

Opik is a multi-service platform with Java, React/TypeScript, Python, TypeScript, database/cache, Docker, and Kubernetes surfaces. The upstream repository documents Docker Compose for local development/testing and Kubernetes/Helm for scalable deployments. This review establishes source and documentation fit; a complete Android/Termux deployment and runtime compatibility remain validation targets.

Treat the submodule as a read-only reference input. Run the full platform on a supported host/container environment after resource, dependency, and security checks. Keep Termux smoke focused on the monorepo's metadata, link integrity, and lightweight adapters.

## 7. Fork customization

Create `timerloggedout-spec/opik_fork` from the reviewed upstream source. Preserve upstream history and the Apache-2.0 license. Add a repository-owned `TERMUX-MONOREPO-ADAPTATION.md` that records:

- upstream URL, reviewed source SHA, version, and update procedure;
- metadata and submodule locations in this monorepo;
- security defaults and the required network/authentication boundary;
- supported-host deployment expectations and the Termux compatibility boundary;
- source/license preservation and dependency-inventory expectations;
- the optional observational adapter contract and privacy-safe fixture policy.

Use a dedicated fork branch for the reviewed adaptation commit. Pin that exact customized commit in the monorepo Gitlink; runtime automation follows the reviewed SHA, with updates routed through explicit review.

## 8. Acceptance criteria

1. `refTemplates/00_Index/INSPIRATION-SOURCES.md` contains the Opik source record; metadata is outside `smods/`.
2. `refTemplates/11_Evaluation_Quality/OPIK.md` records capabilities, exact source revision, Apache-2.0 evidence, security posture, limits, and integration mapping.
3. `timerloggedout-spec/opik_fork` preserves upstream history and licenses and contains the reviewed adaptation note.
4. `.gitmodules` declares `refTemplates/smods/opik_fork`; the superproject contains a mode-160000 Gitlink to the customized fork commit.
5. `scripts/ci/submodule_integrity.py` enforces the exact fork URL and Gitlink.
6. The integration registry, human catalog, capability graph, evaluation lane registry, research matrix, and comparison design identify Opik as discovered/observational.
7. The graph and portfolio validators, focused tests, repo gate, Termux smoke, and submodule-integrity workflow pass on the same PR head SHA.
8. The PR records runtime items as pending until a bounded self-hosted/SDK/OTel proof exists.

## 9. Explicit exclusions

- Replacing Langfuse, Phoenix, CoreWeave Agent Lens, or repository-native evaluation.
- Expanding or mutating the existing four-factor CEEL factorial.
- Treating Opik output as a merge gate or canonical evidence store.
- Exposing the OSS default deployment directly to the internet.
- Running the full Opik stack on Android/Termux without a separate compatibility proof.
- Uploading private traces, customer data, raw prompts, completions, or credentials.
- Auto-advancing the submodule pin or deploying production services.
