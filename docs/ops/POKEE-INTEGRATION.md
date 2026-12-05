# Pokee integration placement and admission plan

**State:** CATALOG-ONLY · CREDIT-GATED · TOOL-CAPABLE API DOCUMENTED  
**Provider:** `pokee`  
**Credential name:** `POKEE_API_KEY`  
**Primary models:** `pokee-isaac`, `pokee-glm-5.3-flash`

## 1. Best fit in this system

| Pokee surface | Best-fit subsystem | Initial operating mode |
|---|---|---|
| Pokee-Isaac and Pokee-GLM API | Provider model catalog and future credit-funded inference lane | Authenticated catalog observation; runtime admission held for account and spend review |
| Pokee function calling | Existing model/tool orchestration contract | Synthetic tool round-trip qualification before any build-arm admission |
| PokeeClaw GitHub/GitLab/Vercel/Slack workflows | External workflow adapter and action/effect evidence intake | Read-oriented PR intelligence, issue triage and draft notifications with approval |
| PokeeClaw code workspace | Isolated development workspace | Disposable experiment workspace; GitHub remains canonical |

Pokee belongs in two independent integration lanes: a model-provider lane for the API and an external workflow lane for PokeeClaw. PokeeClaw's workflow actions and Pokee-Isaac inference calls have separate credentials, billing and execution evidence.

## 2. Verified API contract

Official production API reference: <https://console.pokee.ai/docs.md>

- Base URL: `https://api.pokee.ai/v1`
- Model catalog: `GET /models`, authenticated, OpenRouter model-schema response
- Chat completions: `POST /chat/completions`
- Exact model IDs: `pokee-isaac` and `pokee-glm-5.3-flash`
- Function calling: `tools` and `tool_choice`; both models return text and function tool calls
- Streaming: Server-Sent Events with usage events and terminal `[DONE]`
- Background generation: polling, replay/resume and cancellation; up to 20 minutes
- Idempotency: `Idempotency-Key` for logical operations, subject to documented body-size restrictions
- Long context: Isaac up to approximately 10M input tokens; GLM native 262,144-token window with compression-layer claims up to 10M input tokens
- Body limits: 45 MiB production ceiling; requests above 16 MiB require streaming and lose background/idempotency support

The browsable `/docs` field summary is narrower than the production Markdown reference. The Markdown reference explicitly documents `tools`, `tool_choice`, returned `tool_calls`, and the caller-executes-tools loop. Use the production Markdown reference as the capability source and retain a synthetic round-trip test as runtime proof.

### Published pricing and account credits

| Model | Input / 1M tokens | Output / 1M tokens | Published context |
|---|---:|---:|---:|
| `pokee-isaac` | $0.07 | $0.30 | approximately 10M |
| `pokee-glm-5.3-flash` | $0.055 | $0.20 | 262,144 native; compression-layer claims up to 10M input |

One credit equals $0.01. New developer accounts receive 300 introductory credits. Those credits are separate from PokeeClaw subscriptions and consumer balances. Actual account eligibility, settled balance, reservations and expiry require owner-side verification. The API documents 500 requests/minute and 20M input-plus-output tokens/minute; concurrency is 10 for free accounts and 25 for paid accounts.

The quota registry records the public credit contract while keeping the account balance unverified. The allocation planner excludes this service until an owner-approved credit budget exists.

## 3. Repo implementation in this change

- `scripts/provider_model_catalog.py` adds the authenticated `pokee` model catalog endpoint and `POKEE_API_KEY` name.
- Catalog normalization preserves model IDs, per-token prices, context metadata and the `supported_parameters` capability list.
- The trusted manual provider-batch workflow includes Pokee in its catalog observation command and passes the optional secret name to that job.
- `ops/quota/provider-managers.json` records public rate-limit and account-credit semantics as documentation-only evidence.
- `ops/quota/registry.json` records `pokee.api_credits`; `ops/quota/allocations.json` keeps that account-specific balance outside routine allocations.
- Tests cover exact endpoint pinning, secret-name resolution, model pricing and tool-capability metadata.

This change delivers catalog discovery and evidence plumbing. Runtime inference admission, build-arm admission and PokeeClaw OAuth remain future gated stages.

## 4. Runtime admission gates

1. Owner creates or confirms the developer account, accepts current terms, and verifies the actual credit balance and expiry in the console.
2. Owner sets an explicit credit budget for the integration. The future adapter must estimate input/output exposure, enforce output and request-size ceilings, apply idempotency, and record settled usage.
3. Runtime policy uses a separate credit-funded admission class. The existing free-account admission policy requires verified zero-cost entitlement. Trial and paid account assertions use a dedicated credit-funded policy; introductory credits therefore stay outside the free-account policy.
4. Exact model tool-call round-trip passes with a synthetic local tool. The caller executes returned tools and appends the matching assistant/tool messages.
5. SSE parsing handles usage-only chunks, error events after HTTP 200, sequence IDs, cancellation and interrupted-stream state.
6. Public/synthetic repository fixtures qualify first. Private repository data requires a separate data-processing review and approved deployment boundary.

The existing model hub has a smaller request-body envelope and synchronous timeout profile than Pokee's long-context API. Standard-sized calls can be evaluated through the normal adapter after admission. Multi-megabyte context, background replay and cancellation require a dedicated transport implementation before those capabilities are exposed.

## 5. PokeeClaw workflow boundary

Official integrations: <https://pokee.ai/integrations>  
GitHub integration: <https://pokee.ai/integrations/github>  
Terms: <https://pokee.ai/legal/terms-of-service>

Strong first workflows:

- PR and issue summarization for engineering oversight
- Issue triage and proposed labels
- Release-note drafts from merged PRs
- Deployment status summaries
- Cross-system linking between GitHub, Jira, Notion and Slack

The initial pilot should be human-directed and read-oriented: selected PRs, diffs, issues and deployment evidence produce a review brief or draft comment. GitHub Actions and GitHub remain the source of truth for branch state, CI results, approvals and merge decisions. Every external action needs a workflow ID, actor, timestamp, idempotency key, target, approval state and result receipt before it joins the action/effect ledger. Pokee's Terms restrict using Isaac or its outputs to benchmark or improve a competing AI model/service; the repository's multi-provider tournament and model-improvement evaluations therefore require written permission before Pokee participates.

Pokee's published terms describe PokeeClaw code execution, shell commands, package installation and file modification. The terms characterize approval safeguards as best-effort and assign users responsibility for reviewing actions. Start with manually initiated read-oriented workflows and explicit approval for each write-capable action. The general terms also contain an automated/non-human access restriction alongside the developer API contract; obtain written clarification covering unattended API calls, scheduled workflows and agent integrations before enabling those modes.

## 6. Data handling and deployment review

Standard API documentation describes truncated message previews retained for one day and encrypted raw request payloads retained by the inference infrastructure provider for up to seven days. Prompt data is excluded from model training. Zero-data-retention requires an enterprise deployment and contract review. PokeeClaw's Privacy Policy and Terms advise customers to keep confidential, sensitive and mission-critical files out of the workspace and state that PokeeClaw is outside HIPAA, PCI DSS and ITAR compliance scope. Pilot inputs stay public/synthetic until a written DPA and exact enterprise deployment controls are verified.

Pokee's enterprise security page separately advertises region pinning, PrivateLink/PSC, offline mode and enterprise zero-data-retention routing. Treat those as enterprise product claims requiring contract, tenant and deployment verification before use with private repository material.

Sources:
- API reference: <https://console.pokee.ai/docs.md>
- Privacy policy: <https://pokee.ai/legal/privacy-policy>
- Security: <https://pokee.ai/security>
- Terms: <https://pokee.ai/legal/terms-of-service>
- Integrations: <https://pokee.ai/integrations>

## 7. Acceptance sequence

1. Trusted manual catalog observation returns both model IDs and pricing/capability metadata.
2. Owner verifies account status, terms, credits and explicit spend ceiling.
3. Credit-funded adapter passes bounded text and tool-call contract tests.
4. Tool round-trip passes in a trusted Actions run with synthetic data.
5. A read-only PokeeClaw PR-review pilot emits auditable action/effect receipts.
6. Human-approved write workflows follow only after evidence, idempotency and single-writer controls pass.

**Promotion rule:** catalog visibility → account verified → budget admitted → tool round-trip proven → runtime candidate → live workflow evidence. Each transition carries its own receipt.
