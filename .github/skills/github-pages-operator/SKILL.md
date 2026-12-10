---
name: github-pages-operator
description: Enable and publish GitHub Pages for termux-monorepo help-wanted dashboard and other static ops surfaces. Prefer API enable + gh-pages branch + user-site mirror. Triggers on GitHub Pages, github.io, dashboard deploy, enable pages, gh-pages.
---

# Skill: github-pages-operator

**Canonical:** `.agents/skills/github-pages-operator/SKILL.md` on master (this path is CI/collaborator mirror).

See full skill body under `.agents/skills/github-pages-operator/SKILL.md`.

**Quick:**
1. Workflow `tribute-dashboard-deploy.yml` target=`all`
2. Enable Pages API → `gh-pages`
3. Publish canonical dashboard → `https://timerloggedout-spec.github.io/tribute/`
4. Publish compatibility route → `https://timerloggedout-spec.github.io/help-wanted/`; preserve duplicate-content and canonical-pointer evidence.
5. Publish root machine index from `apps/project-pages-hub/llms.txt` to both Pages roots; prune only its exact user-site root path plus owned route subtrees.
6. Fallback CDN → raw.githack (jsDelivr serves HTML as `text/plain`)

Agent-Identity: Grok (Administrator)
