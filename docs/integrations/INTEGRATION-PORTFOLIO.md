---
title: "Integration portfolio and readiness"
description: "Current connector, skill, repository adapter, and documentation readiness for the Termux Monorepo integration ecosystem."
sidebarTitle: "Portfolio"
keywords: ["integrations", "connectors", "MCP", "documentation", "readiness", "provisioning"]
---

# Integration portfolio and readiness

This portfolio records the current evidence for the tools and services named in the integration stewardship request. It separates what is visible in this assistant session from what is implemented in the repository, what is authenticated, and what has passed an end-to-end runtime check.

**Audit performed:** 2026-11-06. **Registry update date:** 2026-12-05. Connector, account, and scan observations are a dated snapshot, not a claim of current live readiness.

## Executive status

The existing Integration Intelligence foundation is established by merged PR #4009. The current registry contains 40 separately tracked integrations. It retains the original portfolio expansion and subsequent capability additions; this update adds Opik as a distinct P1 FOSS candidate alongside the three CoreWeave Forge product surfaces.

The repository remains the source of truth. Session connectors and installed skills are capabilities of this assistant environment, not automatic capabilities of GitHub Actions, Termux, other collaborators, or production.

## Verified documentation surfaces

| Surface | Observation | Consequence |
|---|---|---|
| GitHub | Repository access is available; default branch is `master` | Use repository PRs as the change record |
| Mintlify | Deployment `diasporic3lee7` points to this repository and `master`; no unpublished changes were reported | Add new documentation through Git, then wait for deployment |
| Agent Ready | Scan `m2cu05sDfw` completed: Vercel score 73, llms.txt score 87, accessibility score 88 | Use the scan as a diagnostic baseline, not a release gate |
| DeepWiki.com | Page last indexed 2026-08-20 at commit `ed3db046` | Public wiki is stale relative to current repository history |
| Mermaid Chart | Account authenticated; no saved diagrams | No external diagram has been provisioned by this audit |

## Integration status

| Integration | What was observed | Next action |
|---|---|---|
| Context7 | Documentation resolver/query tools exposed | Pin lookups to installed package versions |
| Mintlify | Connected deployment and navigation inspected | Keep Git as source; expose this portfolio in navigation |
| Devin AI / DEVINdeepWiki | Repository indexing controller exists; operator reports `DEVIN_API_KEY` provisioned | Verify a successful redacted Actions indexing run; do not inspect or copy secret values |
| DeepWiki.com | Public wiki accessible, indexed commit stale; public MCP remains read-only | Continue the existing issue #3346 refresh campaign; do not bypass its Jules builder / Gemini evaluator separation |
| Mermaid Chart | Authenticated, empty diagram list | Save a source-linked diagram only when a dedicated diagram deliverable is accepted |
| Ahrefs | Connector exposed, but usage call returned `Insufficient plan` | Keep blocked; no paid upgrade was attempted |
| Engram | Connector available and status checked | Define opt-in, minimal project memory before writing durable project facts |
| Soracom Knowledge | Documentation tools exposed | Use only for an identified IoT/edge research task |
| Context.dev | Search, scrape, and usage tools available | Record source URL and retrieval time for external research |
| Consensus | Academic search/fetch tools exposed | Fetch papers before citing them |
| Opscotch | Public root guidance retrieved | Load system, architect, and engineer guidance before designing a workflow |
| Agent Ready | Live scan completed | Convert source-level findings into a reviewed remediation work item |
| Inductive Bio | Public LogD, acidic pKa, and basic pKa model catalog retrieved | Preserve model IDs and versions if a scientific prediction lane is built |
| Superpowers | Skill installed; repository-local skill already exists | Continue using the repository policy bridge |
| Temporal | Developer skill installed; no Temporal server connector exposed | Reconcile with existing `temporal-langsmith-adapter` proposal |
| SiteTriage | Diagnostic tools exposed | Keep diagnostics read-only by default |
| AI Task Brief Builder | Task brief extraction tool exposed | Use for evidence-separated requirements and acceptance criteria |
| Google Calendar | Calendar tools exposed; no personal calendar data accessed | Use only for a specific scheduling request |
| Product Design | Router skill installed; full browser/Sites workflow requires Work Mode | Use its context gate and focused skills when invoked |
| Precise Special Functions | High-precision Bessel, zeta, hypergeometric, elliptic-integral, and Gamma tools exposed | Require reproducible inputs and precision metadata |
| Flow AI Collaboration | Project, task, calendar, post, and wiki tools exposed | Map records to proposal IDs before any sync |
| TinyFish | Search, fetch, and browser automation tools exposed | Use only for bounded user-directed browser tasks |
| Manus | Research and task tools exposed | Dispatch only bounded briefs; independently validate outputs |
| Sixtyfour Intelligence | Company/person research tools exposed; not exercised | Require an explicit legitimate research purpose and privacy review |
| WorkOS | Login authenticated, but no dashboard account backs it | Provisioning is blocked until a supported account setup path exists |
| Weights & Biases Models | Official CoreWeave documentation reviewed for experiment tracking, sweeps, artifact/model lineage | Map canonical EXPERIMENT and artifact metadata through synthetic fixtures; verify export, scopes, retention and cost |
| Weights & Biases Weave | Official W&B documentation and source repository reviewed for agent tracing, evaluations and OpenTelemetry GenAI | Map canonical JSONL/OTel to trace/session/turn/step metadata and validate evaluation lineage |
| CoreWeave Agent Lens | Official documentation reviewed for production trace analysis, failure clusters, monitors, custom judges and evaluation cases; page advertises zero-incremental-cost use with Weave | Validate successor/compatibility relationship, account entitlement, deployment, redaction, export, retention and cost with sanitized fixtures |
| Opik | Official source repository reviewed at v2.4.8 / commit `316de6f5b3a04e883048a944ba6e1d31b1401e50`; Apache-2.0 license files and SECURITY.md inspected | Create customized fork and Smods pin; validate supported-host deployment, auth boundary, export, OpenTelemetry/JSONL mapping, redaction, resource profile and runtime behavior with synthetic fixtures |

## CoreWeave Forge product surfaces

CoreWeave acquired Weights & Biases on May 5, 2025. Weights & Biases remains a named product within CoreWeave Forge. The current Forge portfolio features W&B Models and CoreWeave Agent Lens; W&B Weave remains documented as an existing tracing/evaluation surface. Current Weave docs call Agent Lens its successor and state both services receive trace data in parallel, preserving continuity for existing integrations. The Agent Lens page describes the relationship as complementary and advertises zero-incremental-cost use alongside Weave. Record this official-source relationship as disputed (≟) pending a definitive migration and entitlement contract.

- **W&B Models:** experiment tracking, sweeps, artifact/model lineage, and model management. Candidate use: join canonical EXPERIMENT records to model, dataset, and artifact versions.
- **W&B Weave:** agent tracing, evaluations, datasets, and framework instrumentation. Candidate use: inspect trace/session/turn/step lineage and reproducible evaluator runs.
- **CoreWeave Agent Lens:** production trace analysis, failure clustering, monitors, custom judges, and evaluation-case generation. Candidate use: convert recurring agent failures into sanitized regression cases.

W&B Models and Agent Lens remain `discovered` with `repo_adapter_planned`; W&B Weave remains `discovered` with `repo_adapter_compatibility_only`. Account access, deployment, export, retention, cost, trace continuity, and runtime validation remain pending. Canonical JSONL receipts and OpenTelemetry remain the repository's evidence and interoperability boundaries.

Sources: [CoreWeave / W&B](https://www.coreweave.com/companies/weights-and-biases), [CoreWeave Forge](https://www.coreweave.com/products/coreweave-forge), [W&B Weave](https://weave-docs.wandb.ai/), [CoreWeave Agent Lens](https://coreweave.com/products/coreweave-forge/agent-lens), [W&B Models](https://www.coreweave.com/products/coreweave-forge/weights-and-biases-models).

## Opik open-source observability and evaluation

Opik is a full Apache-2.0 platform spanning the server and SDK surfaces: the reviewed source includes its Java backend, React/TypeScript frontend, Python and TypeScript SDKs, deployment assets, extensions and tests. The official README documents agent/LLM tracing, datasets, experiments, LLM-as-a-judge metrics, PyTest integration, prompt/agent optimization, production monitoring and OpenTelemetry support.

The upstream security policy documents `AUTH_ENABLED=false` for open-source self-hosted deployments; SAML, OIDC and JWT are Enterprise features. Require an independently authenticated reverse proxy, VPN or trusted network boundary. The full platform uses a multi-service Docker/Kubernetes deployment; Android/Termux compatibility remains unverified. The repository entry remains discovered and observational until the customized fork, submodule pin and bounded runtime proof land.

Sources: [Opik README at reviewed commit](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/README.md), [Apache-2.0 LICENSE](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/LICENSE), [SECURITY.md](https://github.com/comet-ml/opik/blob/316de6f5b3a04e883048a944ba6e1d31b1401e50/SECURITY.md).

## DeepWiki and Devin are separate systems

- **DeepWiki.com** is a public generated wiki. Its MCP surface is read-only. The merged import workflow from PR #3335 harvests structure into the repository's ICM import record.
- **DEVINdeepWiki** is the private Devin organization indexing surface. The repository has a v3 indexing controller and a provisioning gate. The user reports the secret is provisioned, but this audit did not read Actions secrets or variables and did not observe a successful indexing run.
- **deepwiki-rs** and the `DEEPWIKI_LLM_API_KEY` family are separate again. Do not merge these credential scopes.

The current public DeepWiki page reports its last indexed commit as `ed3db046` from 2026-08-20. The existing refresh campaign is issue [#3346](https://github.com/timerloggedout-spec/termux-monorepo/issues/3346). Its assigned builder/evaluator separation remains in force.

## Agent Ready findings

The scan passed important basics: HTTPS, robots access for AI crawlers, llms.txt availability, sitemap XML, Markdown content negotiation, and content parity. It also identified these items for source-level remediation:

1. Add a human-readable `sitemap.md` at a supported static-file location.
2. Add `name` and `description` to the published MCP Server Card.
3. Add `description` to the published A2A Agent Card.
4. Improve `llms.txt` with a blockquote summary and grouped documentation links.
5. Review the accessible-name and hidden-focusable-element findings against the actual authored source.
6. Add frontmatter and language tags to authored Markdown/code blocks where missing.

The scan's HTML-level findings may originate in generated Mintlify markup. Do not patch framework output directly; identify the repository-owned source or supported Mintlify configuration first. No generated card or HTML changes are claimed by this audit.

## Provisioning boundaries

The following actions were deliberately not taken:

- No paid-plan upgrade or billing mutation for Ahrefs.
- No WorkOS account creation, SSO change, or identity mutation.
- No Google Calendar data access or event creation.
- No provider credential values read, copied, or stored.
- No Devin/DeepWiki browser refresh outside issue #3346's assigned campaign.
- No external model spend, research task dispatch, or production deployment.

## Phased adoption

1. **Foundation:** maintain the registry, adapter contract, event schema, and Mintlify navigation.
2. **Documentation quality:** remediate Agent Ready findings from supported source files; re-scan after CI and deployment.
3. **High-value engineering:** integrate Context7 and AI Task Brief Builder with version-pinned evidence and proposal IDs.
4. **Research and orchestration:** add Consensus, Context.dev, Temporal, Opscotch, and Manus through bounded adapters.
5. **Collaboration and visual surfaces:** map Mermaid Chart, Flow, Product Design, and Engram to source-linked artifacts.
6. **Specialist lanes:** activate Soracom, Inductive Bio, Precise Special Functions, Sixtyfour, SiteTriage, and WorkOS only when a concrete consumer exists.
7. **Economics and operations:** revisit Ahrefs when the account plan permits access; measure value before expanding usage.

## Validation contract

Every adapter must pass the existing [adapter contract](ADAPTER-CONTRACT.md): least privilege, read-only default, redaction, idempotency, cost bounds, source provenance, schema validation, bounded retries, and evidence-backed promotion.

The normalized [integration event schema](schemas/integration-event.schema.json) remains unchanged. No provider-specific payload becomes canonical repository state.


## Follow-up verification — 2026-11-06

A fresh Agent Ready scan of the published documentation site completed (scan `3f-mIivo8j`): Vercel agent-readability **73/100**, `llms.txt` **87/100**, and accessibility **88/100**. This scan describes the published site, not the current pull-request branch.

- `sitemap.md` was absent from the published site. This PR now adds a root-level, frontmatter-equipped `sitemap.md` and includes it in Mintlify navigation. The fix is **not yet verified live**.
- The generated `llms.txt` lacked a blockquote summary and grouped H2 link sections. This PR adds the Mintlify site description and stable `markdown.instructions` metadata with a sitemap link. Re-scan after publication; do not hand-edit generated output.
- The published MCP Server Card at `/.well-known/mcp.json` lacked `name` and `description`; the A2A Agent Card lacked `description`. No corresponding `.well-known` source files were found in the repository tree, so no generated/provider-owned card was fabricated. Identify the authoritative serving configuration before changing these fields.
- Accessibility findings remain: 13 controls have accessible names that omit visible labels, and one focusable element is inside `aria-hidden="true"`. Locate repository-owned source or supported platform configuration before attempting a fix.
- The scanner reported no root OpenAPI specification. Treat this as conditional until the site is confirmed to be an API-first surface; do not publish an invented or empty specification.

SiteTriage reported HTTP 200 and a hostname-matching TLS certificate for the published Mintlify URL, expiring 2026-12-30. It also observed resolver disagreement for the Mintlify subdomain (Cloudflare and Google returned different A records while Quad9 returned none); recheck after DNS TTL propagation before treating this as persistent. The shared `mintlify.app` email-auth result is provider-domain context, not repository-owned DNS remediation.

The latest Mintlify deployment observed during this pass was live at commit `0cdc0a906380722a2dcebbb9a016ecdfa22d4dd3`. The current PR's Mintlify deployment check was skipped, so this branch has **not** been published or verified live.
