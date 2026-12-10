# Site map — timerloggedout-spec web surfaces

**Goal:** Clear roles. No silent twins. Marketing ≠ Tribute dashboard.

`/tribute/` is canonical. `/help-wanted/` serves duplicate content and points to the canonical route; technical redirect evidence remains PENDING.

```text
https://timerloggedout-spec.github.io/                 MARKETING / REFERRALS
https://timerloggedout-spec.github.io/llms.txt     MACHINE INDEX (source: apps/project-pages-hub/llms.txt)
https://timerloggedout-spec.github.io/tribute/     OPS DASHBOARD (canonical UI)
https://timerloggedout-spec.github.io/tribute/icm-cctv.html  ICM CCTV (static card board)
  sitemap → /help-wanted/sitemap.xml
  robots → /help-wanted/robots.txt
https://timerloggedout-spec.github.io/termux-monorepo/  PROJECT HUB (thin)
https://tribute-oversight-8w13bl125-timerloggedout-5184s-projects.vercel.app/
  VERIFIED VERCEL DEPLOYMENT (current observed production deployment)
  not canonical: Vercel deployment hostnames are ephemeral
  source SHA: 44626f77baa64d49f452f25f6cf23ef992160ce0
https://termux-monorepo.vercel.app                      PREVIEW PORTAL (WIP)
https://github.com/timerloggedout-spec/termux-monorepo SOURCE
```

## Dashboard URL policy

- **Canonical public dashboard:** `https://timerloggedout-spec.github.io/tribute/`.
- **Vercel:** the verified deployment URL above is deployment evidence/navigation only; it is not canonical because Vercel deployment hostnames are ephemeral.
- URL reachability establishes response availability; source SHA and deployment evidence establish freshness.
- The dashboard sitemap indexes public dashboard destinations only; internal GitHub/Actions/inspector URLs are excluded.

## Live route review — 2026-12-10

- Fetches of the [home page](https://timerloggedout-spec.github.io/), [Tribute](https://timerloggedout-spec.github.io/tribute/), [help-wanted](https://timerloggedout-spec.github.io/help-wanted/), [project hub](https://timerloggedout-spec.github.io/termux-monorepo/), [matrix](https://timerloggedout-spec.github.io/matrix/), and [root llms.txt](https://timerloggedout-spec.github.io/llms.txt) returned readable content. Agent Ready verified HTTP 200 and `text/html` for eight scanned pages plus HTTP 200 and `text/plain` for `/llms.txt`; `/help-wanted/` status and headers remain PENDING.
- Home presents project orientation, referrals, and source links; traffic fields displayed em dashes while loading.
- Tribute presents a projection-only operations dashboard. Visible source SHA `6f39c56dd55e790126db9ea605eeef32c228f27c` identifies repository provenance; deployed revision remains PENDING.
- Help-wanted returned duplicate Tribute content and a canonical pointer to `/tribute/`; technical redirect evidence remains PENDING.
- Project hub presents thin navigation distinct from the operations dashboard.
- Matrix displayed observation `2026-12-10T18:23:30Z`, short ID `f4c2a7b06090`, and 650 open PRs; these identify feed observations rather than deployed revision.
- The inspected live root `llms.txt` exposed a literal `d3rp` toggle: absent. The repository source now defines `d3rp=OFF` as default and `d3rp=ON` for critical evaluations; public routes reflect this source after the normal publisher workflow runs.
- [Agent Ready API docs](https://agent-ready.dev/docs/api) CLI scan `Ib7Jqo6_bG` completed at `2026-12-10T18:40:31.747Z`: 8/8 discovered pages scanned; Vercel score 87 (`good`), llms.txt 100, accessibility 94, percentile 90 of 3,098.
- Scanned URLs: `/`, `/tribute/`, `/matrix/`, `/termux-monorepo/`, `/studysprint/`, `/delphi-oracle/`, `/repo-story/`, and `/videos.html`; `/help-wanted/` was outside scanner coverage.
- Applied `d3rp=ON` during this critical evaluation; the repository source default remains `d3rp=OFF`. The new root index source remained unpublished at scan time; classify llms.txt 100 as a pre-change check result, separate from d3rp-instruction validation.
- Site checks: 14/15 pass; one warning flags an `.html` URL in `llms.txt`. All 10 llms.txt checks pass. All eight page results fail P18/P19: markdown mirrors lack a canonical `Link` header and `Accept: text/markdown` returns HTML. `videos.html` also lacks JSON-LD, a Sitemap section, and llms.txt discovery; Tribute text/HTML is 7.7%; the media check flags three elements lacking explicit dimensions.
- Repository scores dated 2026-11-06 remain historical; keep them labeled with their original date.
- User-site source branch `main-landing-studysprint-link` points to [commit `d75e530ff75605133ca992c49970314a73bcedab`](https://github.com/timerloggedout-spec/timerloggedout-spec.github.io/commit/d75e530ff75605133ca992c49970314a73bcedab), committed `2026-12-10T18:40:20Z`; its message binds dashboard source SHA `7809ba0dacc965a83c2c9d55d5d73979523a7c05`.
- Latest publisher API read at `2026-12-10T18:43Z`: [run #26049](https://github.com/timerloggedout-spec/termux-monorepo/actions/runs/48614388189) returned `completed` / `success`, source SHA `7809ba0dacc965a83c2c9d55d5d73979523a7c05`, `updated_at=2026-12-10T18:40:27Z`.
- Exact deployed SHA: PENDING. Keep workflow source SHA, user-site branch SHA, dashboard feed SHA, and deployed artifact identity as distinct fields.

## Navigation intent

| From | To | Why |
|------|----|-----|
| Marketing | `/tribute/` | Public ops transparency / operator entry |
| Marketing | Vercel portal | Product demo |
| `/termux-monorepo/` | `/tribute/` | Project Pages is hub, not product twin |
| Dashboard | `/tribute/icm-cctv.html` | Static ICM card review and human checkpoints |
| Dashboard | `/tribute/sitemap.xml` | Machine-readable public discovery |
| Dashboard | `/help-wanted/robots.txt` | Crawler policy |

## Anti-patterns

- Publishing the same dashboard HTML as both project Pages root and `/tribute/`.
- Treating a Vercel deployment hostname as a permanent canonical URL.
- Using jsDelivr as primary HTML host (`text/plain`).

Skill: `github-pages-operator` · Deploy: `tribute-dashboard-deploy.yml`
