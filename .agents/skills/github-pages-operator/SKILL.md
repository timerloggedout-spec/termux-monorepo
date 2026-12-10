---
name: github-pages-operator
description: Enable and publish GitHub Pages for termux-monorepo help-wanted dashboard and other static ops surfaces. Site map: marketing ≠ ops ≠ project hub. Triggers on GitHub Pages, github.io, dashboard deploy, enable pages, gh-pages.
---

# Skill: github-pages-operator

**Canonical:** `.agents/skills/github-pages-operator/SKILL.md` on master  
**Load with:** `evidence-led-monorepo-ops` · `tribute-lane`  
**Map:** `docs/ops/SITE-MAP.md`

## Site map (navigation goal)

| URL | Role |
|-----|------|
| `https://timerloggedout-spec.github.io/` | **Marketing / referrals** (CellCog invitation) |
| `https://timerloggedout-spec.github.io/llms.txt` | **Machine index** (source: `apps/project-pages-hub/llms.txt`) |
| `https://timerloggedout-spec.github.io/tribute/` | **Ops dashboard** (canonical KPI UI) |
| `https://timerloggedout-spec.github.io/help-wanted/` | **Compatibility route** (duplicate content; canonical pointer to `/tribute/`; redirect evidence PENDING) |
| `https://timerloggedout-spec.github.io/termux-monorepo/` | **Project hub** (thin links — never dashboard twin) |
| `https://termux-monorepo.vercel.app` | Preview portal WIP |

Cross-nav: Marketing ↔ Ops dashboard ↔ Monorepo ↔ Preview.

**Never** publish the full dashboard as both project Pages root and `/help-wanted/`.

## Deploy

Workflow `tribute-dashboard-deploy.yml`:
- `gh-pages` ← `apps/project-pages-hub/` only
- project Pages root `/llms.txt` ← `apps/project-pages-hub/llms.txt`
- user-site root `/llms.txt` ← `apps/project-pages-hub/llms.txt`
- user-site `/tribute/` ← `apps/tribute-dashboard/` (canonical)
- user-site `/help-wanted/` ← duplicate Tribute content (compatibility route)
- orphan pruning owns `/tribute/`, `/help-wanted/`, `/matrix/`, and the exact root file `/llms.txt`

Record `/help-wanted/` as a duplicate-content compatibility route that points to `/tribute/`; claim an HTTP redirect only after response evidence proves it.

Agent-Identity: Grok (Administrator)
