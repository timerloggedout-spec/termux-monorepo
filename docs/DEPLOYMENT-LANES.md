# Deployment Lanes

> **Scope note:** this file is the SSOT for Vercel deployment lanes. The
> similarly named [docs/ops/DEPLOYMENT-LANES.md](ops/DEPLOYMENT-LANES.md) is a
> distinct record (n8n / SHE deployment + visual-composition architecture and
> admission rule) — not a copy of this file.

Single source of truth for every Vercel project deployed from this org's
repos. Provider alternatives and the staged failover policy are documented in
[docs/ops/VERCEL-ALTERNATIVES-AND-FAILOVER.md](ops/VERCEL-ALTERNATIVES-AND-FAILOVER.md). A "lane" is one Vercel project — each has exactly one Root Directory,
so a monorepo with independent deployables needs one lane per deployable,
not one project reused for everything. Add a row here whenever a new lane
is created; update it whenever a lane's purpose or Root Directory changes.

## Vercel lanes

| Vercel project | Source repo | Root Directory | Purpose | Owning proposal/PR | Status |
|---|---|---|---|---|---|
| mcp-hub | termux-monorepo | `mcp-hub` | Public, bearer-token-gated MCP router serving `termux-mcp` and `android-mcp` as submodules via dynamic `/mcp/:server` routes | PR #442, docs/proposals/active/vercel-lane-topology | live, production branch `master` |
| termux-monorepo | termux-monorepo | `demo-portal/public` | Public showcase lane (Operator concept): sandboxed Termux emulator running `archwiz.py` / `deepcli-tui` examples and more, alongside the persistent MCP endpoints hosted on the `mcp-hub` lane. Currently a placeholder page. | docs/proposals/active/vercel-lane-topology (VLT-001, closed), docs/proposals/active/demo-portal (build plan) | live, production branch `master`; repointed 2026-09-07 from `deepseek-cli` |

## Publication and evidence surface matrix

Vercel is the only currently documented **live application-hosting lane** in
this repository. The other surfaces below are deliberately tracked here so
future publication work does not silently create a second, conflicting
source of truth.

| Surface | Role | Current repository evidence | Status / rule |
|---|---|---|---|
| **Vercel** | Application hosting and persistent MCP/demo deployment | `mcp-hub` and `demo-portal/public` are live lanes above; provider currently reports `build-rate-limit` on some Git-connected project checks. PR #1310 merged the path selector and the connected Vercel project settings for `mcp-hub`, `tribute-dash`, `tribute-oversight`, and `termux-monorepo` were updated to invoke it. | **LIVE, CAPACITY CONSTRAINED / SELECTOR CONFIGURED, EFFECT NOT YET VERIFIED** — keep one Vercel project per independently deployable root; next provider-eligible Git event must prove unrelated changes are skipped and relevant changes build. |
| **GitHub Pages** | Static publication for the project hub, matrix, Tribute dashboard, compatibility route, and machine index | `.github/workflows/tribute-dashboard-deploy.yml`; [run #26049](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/48614388189) succeeded at source SHA `7809ba0dacc965a83c2c9d55d5d73979523a7c05`; user-site branch tip [`d75e530ff75605133ca992c49970314a73bcedab`](https://github.com/timerloggedout-spec/timerloggedout-spec.github.io/commit/d75e530ff75605133ca992c49970314a73bcedab) binds that SHA; [Agent Ready scan](https://agent-ready.dev/docs/api) `Ib7Jqo6_bG` completed `2026-12-10T18:40:31.747Z` with Vercel 87, llms.txt 100, accessibility 94 | **LIVE ROUTE CONTENT / DEPLOYMENT IDENTITY PENDING** — public route content and a successful publisher run establish publication activity; exact deployed artifact SHA remains PENDING. Keep source, feed, mirror-branch, and deployed-artifact identities distinct. Static-only fallback; separate from MCP/application services. |
| **Render** | Candidate application/service hosting surface | The current deployment-lane SSOT has no Render project or production lane recorded | **AVAILABLE/CANDIDATE, UNPROVEN HERE** — do not describe a Render deployment as live until its project, root, branch, URL, and verification evidence are recorded |
| **Cloudflare / Cloudflare Pages** | Candidate static/edge publication and front-door/WAF surface | No live Cloudflare project is recorded in the deployment-lane SSOT | **AVAILABLE/CANDIDATE, UNPROVEN HERE** — record the exact product (Pages, Workers, etc.), project, source/root, branch, domain, and verification evidence before promotion |
| **Netlify** | Static/Jamstack alternative | Current Free plan is credit-based (300 credits/month with hard pause); no repo production lane is recorded. | **CANDIDATE / NOT ENABLED** — not an automatic cure for provider quota exhaustion; see the failover plan |
| **Hex** | Analytics / Moneyball evidence layer, not primary application hosting | `docs/ops/HEX-MONEYBALL-INTEGRATION.md` and `hex-moneyball-evidence.yml` define the evidence contract | **INTEGRATED EVIDENCE SURFACE** — GitHub Actions remains execution/orchestration; durable audit retention remains outside Hex where required |
| **GitHub Wiki / DeepWiki / Devin Wiki** | Documentation and discovery surfaces | Root README and `wiki/` publisher define their distinct trust boundaries | **DOCUMENTATION SURFACES** — generated/discovery content never becomes implementation authority without repository evidence |

### Hosting status vocabulary

Use these states consistently:

- **LIVE** — a concrete deployment is currently documented and independently
  verifiable from repository/provider evidence.
- **CANDIDATE / NOT ENABLED** — the platform is an approved option, but no
  production lane has been established in this repository.
- **AVAILABLE/CANDIDATE, UNPROVEN HERE** — the operator may have access to the
  platform, but this repository does not yet contain enough evidence to call
  a deployment live.
- **INTEGRATED EVIDENCE SURFACE** — the platform participates in analytics,
  evaluation, or evidence handling rather than serving the application.
- **DOCUMENTATION SURFACE** — publishing/discovery only; never an authorization
  boundary for source changes.

### GitHub Pages evidence snapshot — 2026-12-10

- Public user-site branch `main-landing-studysprint-link` points to [commit `d75e530ff75605133ca992c49970314a73bcedab`](https://github.com/timerloggedout-spec/timerloggedout-spec.github.io/commit/d75e530ff75605133ca992c49970314a73bcedab), committed at `2026-12-10T18:40:20Z`; its message binds dashboard source SHA `7809ba0dacc965a83c2c9d55d5d73979523a7c05`.
- Public API read at `2026-12-10T18:43Z`: [publisher run #26049](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/48614388189) returned `completed` / `success`, source SHA `7809ba0dacc965a83c2c9d55d5d73979523a7c05`, `updated_at=2026-12-10T18:40:27Z`.
- Route content was readable at all six reviewed URLs; public page output carries feed/source fields, while exact deploy identifier and deployed artifact SHA remain PENDING.
- [Agent Ready API docs](https://agent-ready.dev/docs/api) scan `Ib7Jqo6_bG` completed `2026-12-10T18:40:31.747Z` over eight discovered pages: Vercel 87, llms.txt 100, accessibility 94; `/help-wanted/` remains outside scanner coverage. Apply `d3rp=ON` for this critical evaluation; retain source default `d3rp=OFF`. At scan time, the new root index source remained unpublished; route-quality checks leave deployed artifact identity PENDING.
- Public Pages source-configuration evidence: PENDING; the public API extraction yielded an empty configuration result.

## Deployment identity requirements

For every future hosting lane record, at minimum:

1. Provider and exact product (for example Vercel project, Cloudflare Pages
   project, Render service, or GitHub Pages site).
2. Source repository and exact root/directory boundary.
3. Production branch or immutable deployment source.
4. Public URL/domain, when applicable.
5. Owning proposal/PR and the validation evidence proving the deployment.
6. Environment/secrets names only — never secret values.
7. Whether the lane is authoritative production, preview, fallback, or
   experimental.

A provider being connected or available is **not** evidence that a deployment
exists. A deployment being reachable is not, by itself, evidence that the
intended SHA was deployed. Promotion requires source/commit provenance and a
successful verification trail.

## Why lanes, not one project

Vercel's Root Directory is a single value per project. A repo hosting more
than one independently-deployable thing (an MCP router, a docs site, a demo
app, ...) needs one Vercel project per thing, each pointed at its own
subfolder, all against the same GitHub repo. Reusing one project for a new
purpose silently stops serving whatever it served before — that mistake is
exactly what created the ambiguity this file exists to prevent (see
`docs/proposals/active/vercel-lane-topology/DEBATE.md` for the incident).

The same identity rule applies to Render, Cloudflare, Netlify, GitHub Pages, or any
future hosting provider: one independently deployable artifact gets one
explicitly named lane and one recorded source boundary.

## Adding a new lane

1. Create a new hosting project/site against this repo, set its source/root
   boundary and production branch explicitly.
2. Add or update the corresponding row in this file in the same PR/change that
   establishes the deployment.
3. Record the public URL/domain and immutable source/deployment evidence when
   the lane becomes live.
4. If the lane needs its own environment variables/secrets, document what
   they are (not their values) in the folder's own README.
5. If the lane duplicates an existing surface, document why it is a fallback,
   preview, experiment, or deliberate multi-provider redundancy rather than
   silently becoming another production source.
