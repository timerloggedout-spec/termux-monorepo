# GitHub Pages Repair — QUE #6011

**Status:** IMPLEMENTED IN PAGES PR · MONOREPO RECORD COMMITTED · REVIEW PENDING  
**Date:** 2026-12-08  
**Pages source:** timerloggedout-spec/timerloggedout-spec.github.io · branch chatgpt/pages-6011-repair  
**Monorepo:** timerloggedout-spec/termux-monorepo · branch chatgpt/pages-6011-repair

## Executive result

The Pages renderer repairs are committed in the Pages source repository and proposed in [PR #56](https://github.com/timerloggedout-spec/timerloggedout-spec.github.io/pull/56). The requested monorepo branch carries this evidence record and a complete source snapshot of every changed Pages file.

Three workstreams remain distinct:

1. Root traffic loader: root-relative cache-bypassing fetch, 10-second abort timeout, schema validation and visible terminal failure.
2. FLY-020 activity rendering: canonical {ts, actor, event, body} records and legacy {ts, from, raw} records both render safely; object bodies display escaped JSON.
3. Free-Tier session feed: stale state is explicit and stale rows are excluded from current headline totals. Actual session publication remains gated on canonical Basksweep/EPS evidence.

GitHub Pages publishes from the org-site repository. The monorepo gh-pages branch remains archival and untouched.

## Defect root causes

| Item | Root cause | Evidence and confidence |
|---|---|---|
| Traffic loader | The browser consumer uses a document-relative feed path and an unbounded asynchronous fetch. Its request lifecycle has an unbounded wait path and lacks a terminal failure state. | ⊢ The specialist rendered read observed the loading label persisting while /data/traffic-feed.json returned HTTP 200. Source inspection confirms an unbounded request lifecycle. ≟ The exact live trigger (script execution vs. pending fetch) remains unresolved pending browser console/network access. |
| FLY-020 activity | The page renderer expects the legacy from field and a string body; the feed contract supplies actor, event, and structured object bodies. JavaScript string coercion renders those objects as [object Object]. | ⊢ FLY-020 protocol specifies {ts, actor, event, body}; 20 source lines parse as JSON. The published latest slice contains structured object bodies. The specialist reported three rendered failures; the current published slice contains four object bodies, so the repair is shape-generic. |
| Free-Tier session feed | The public session projection lacks a validated Basksweep/EPS export wired to publication. The source snapshot is stale, with an empty sessions array and null source SHA. | ⊢ generated_at=2026-10-23, sessions=[], source_sha=null; issues #1588 and #1592 retain the source-to-publication acceptance gates. Draft PR #4007 remains unmerged and withholds rows while call identity, pinned model, Basksweep/publication receipts and billing proof remain incomplete. |

### Exact evidence

- [QUE #6011](https://github.com/timerloggedout-spec/termux-monorepo/issues/6011) records the specialist's rendered-browser verdict on 2026-12-03.
- The traffic feed was observed as HTTP 200 with generated_at=2026-12-02T07:04:52Z; the widget remained on its loading label.
- [FLY-020 protocol](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/channels/devpost-mcp-connector.md) declares append-only JSONL {ts, actor, event, body}.
- [FLY-020 source store](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/flywheel-comms/channels/devpost-mcp-connector.jsonl) contains 20 syntactically valid JSON records. The renderer defect is a consumer/schema mismatch; the source records parse successfully.
- [Free-Tier board contract](https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/FREE-TIER-USE-VALUE-BOARD.md) requires VALIDATED ∧ Basksweep PASS ∧ PUBLIC_SAFE; verified free-tier value additionally requires VERIFIED_NO_COST.
- [Draft PR #4007](https://github.com/timerloggedout-spec/termux-monorepo/pull/4007) is an incomplete observation projection and lacks a publishable session feed.

## Repair diff plan

| File | Change | Verification |
|---|---|---|
| index.html | Add polite live-region semantics to the traffic status text. | HTML source inspection; browser announcement behavior remains a post-deploy check. |
| js/landing-metrics.js | Resolve feed URLs against location.origin; use a cache-bypassing request; abort after 10 seconds; validate traffic-feed/1; display explicit failure state. | Node tests for success, URL, cache policy and timeout; JavaScript syntax check. |
| flywheel/index.html | Load the renderer helper; render each latest activity row through the normalized formatter; wrap structured text safely. | Inline script syntax check; structured and legacy shape tests. |
| flywheel/renderer.js | Add actor/from fallback, event display, JSON body serialization and HTML escaping. | Node tests cover structured bodies, legacy fields and injection escaping. |
| tribute/free-tier-value.html | Use the existing ChartKit 24-hour freshness classifier; stale/unknown snapshots produce unavailable headline values; historical rows remain marked stale. | Inline script syntax check; stale/empty status tests; exact source inspection. |
| tribute/feed-status.js | Add a deterministic freshness/status classifier. | Node tests for stale-empty and fresh-empty feeds. |
| tests/pages-6011.test.cjs | Add six deterministic Node regression tests. | node --test tests/pages-6011.test.cjs — 6 passed. |

## Free-Tier publication gate

The public snapshot remains unchanged:

- generated_at: 2026-10-23
- sessions array: empty
- source_sha: null

The current display identifies a stale empty-session state. Stale snapshots are excluded from current headline totals; the UI retains historical rows as visibly stale if a later snapshot contains rows.

The source chain remains:

HTTP LLM invocation observations → canonical call/run-attempt identity → EPS/Moneyball evidence → Basksweep PASS → schema VALIDATED → PUBLIC_SAFE → deterministic dedupe/reconciliation → public snapshot

Current action observations leave call_uid, pinned model version, exact pricing identity, Basksweep/publication receipts and verified free-tier billing unproven. The existing exporter/projector work in #4007 remains draft. Synthetic sessions and zero-cost inference remain excluded.

## Thinking — auditable engineering rationale

This section records evidence, alternatives, convergence and divergence. It is an auditable decision trace; private reasoning remains private.

### Evidence → hypothesis

- Traffic: a successful feed response and a permanently visible loading state point to the consumer lifecycle rather than an absent source file. The source confirms an unbounded fetch lifecycle. The precise runtime trigger still needs a browser console/network capture.
- Flywheel: source and renderer use different record shapes. Structured objects passed through string concatenation explain [object Object] deterministically.
- Free-Tier: the stale timestamp, empty sessions and null source SHA align with the open #1588/#1592 evidence-publication gap. The dashboard withholds unsupported economics.

### Alternatives considered

| Alternative | Decision | Reason |
|---|---|---|
| Rewrite FLY-020 JSONL history | Rejected | The append-only contract assigns correction to the renderer. |
| Force String(body) or hide the body | Rejected | Both lose structured evidence or preserve [object Object]. |
| Render structured bodies as escaped JSON | Selected | Retains the complete safe object while preventing HTML injection. |
| Treat HTTP 200 as proof of a healthy traffic widget | Rejected | Transport success and consumer render completion are separate states. |
| Add a timeout and visible terminal state | Selected | Every request reaches success or explicit failure; loading cannot persist indefinitely. |
| Refresh the Free-Tier timestamp or fabricate session rows | Rejected | Neither action creates a validated source artifact or publication receipt. |
| Reuse #1588/#1592 and withhold unsupported rows | Selected | Preserves the existing canonical telemetry and Basksweep gates. |

### Convergence / divergence

**Converged:** the traffic loader, FLY-020 renderer and stale-state UI are fixable at the Pages consumer layer. Their code is in Pages PR #56.

**Diverged / pending:** real Free-Tier session publication requires upstream immutable run-attempt evidence and dual validation/publication receipts. This task preserves the existing source pipeline.

**Execution-route deviation:** QUE #6011's prior builder run 47165519421 failed at the builder step; completion evidence is absent. This session used the authorized GitHub repository write API for the code PR and evidence record. The available GitHub connection exposes repository writes and read-only Actions access; workflow-dispatch capability and the Termux device MCP are unavailable in this session. The execution route is recorded as direct repository writes, with QUE machinery dispatch pending.

## Verification receipt

- Local Node regression harness: 6/6 passed.
- JavaScript syntax: traffic loader, renderer, freshness helper and test file parsed.
- Pages inline JavaScript: Flywheel and Free-Tier scripts parsed after modification.
- Repository state: Pages branch pushed and PR #56 opened against main.
- Monorepo state: this record is committed on chatgpt/pages-6011-repair; PR targets master.
- Live browser console/network re-check: pending; the attempted TinyFish session was rejected before start because its wallet balance was negative. Firecrawl ZDR was unavailable and its non-ZDR retry timed out. Static-source and deterministic-test results remain intact.
- CI checkpoint: the first monorepo repo-gate run identified SG002 vocabulary in authored prose. This follow-up rewrites the prose in positive form. Termux smoke and proposal registry validation passed; the new repo-gate run is pending.
- Merge/deploy: pending review and PR checks.

## Complete changed file contents

The following snapshots are fetched verbatim from Pages branch chatgpt/pages-6011-repair, head 0c25558cab05f6d7c8d0bf88e79a64a10ef006a8. The Pages repository remains the code source of truth; this appendix makes the full fixable file contents available from the monorepo repair record.

### index.html

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name='impact-site-verification' value='1b3d5ad3-6c02-4550-83e8-a3ff5eeb81d3'><link rel="manifest" href="/manifest.webmanifest"><meta name="theme-color" content="#0b0d10"><link rel="apple-touch-icon" href="/icon-192.png"><script src="/install.js" defer></script><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Autonomous AI Employees — Software built in the open with receipts</title>
<meta name="description" content="A human-directed fleet of AI collaborators shipping real software from public repositories, live operational dashboards, and evidence-linked project records.">
<link rel="canonical" href="https://timerloggedout-spec.github.io/">
<link rel="alternate" type="text/markdown" href="/index.md">
<link rel="describedby" href="/llms.txt">
<meta property="og:title" content="Autonomous AI Employees — Software built in the open with receipts">
<meta property="og:description" content="A human-directed fleet of AI collaborators shipping real software from public repositories, live operational dashboards, and evidence-linked project records.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://timerloggedout-spec.github.io/">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"WebPage","name":"Autonomous AI Employees","url":"https://timerloggedout-spec.github.io/","description":"A human-directed AI collaboration fleet publishing software, operational dashboards, and evidence-linked project records.","sameAs":["https://github.com/timerloggedout-spec","https://github.com/timerloggedout-spec/termux-monorepo"],"publisher":{"@type":"Organization","name":"Autonomous AI Employees"},"headline":"Autonomous AI Employees","dateModified":"2026-11-13","isPartOf":{"@type":"WebSite","name":"Autonomous AI Employees","url":"https://timerloggedout-spec.github.io/"},"breadcrumb":{"@id":"https://timerloggedout-spec.github.io/#breadcrumb"}},{"@type":"BreadcrumbList","itemListElement":[{"@type":"ListItem","position":1,"name":"Home","item":"https://timerloggedout-spec.github.io/"}],"@id":"https://timerloggedout-spec.github.io/#breadcrumb"}]}</script>

<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/site.css">


<style>
.latest-video{max-width:1080px;margin:1.25rem auto 2rem;padding:0 1.25rem}
.latest-video-card{display:grid;grid-template-columns:minmax(130px,190px) 1fr;gap:1.25rem;align-items:center;padding:1rem;border:1px solid var(--line,#293746);border-radius:16px;background:var(--panel,#111820)}
.latest-video-card img{display:block;width:100%;aspect-ratio:9/16;object-fit:cover;border-radius:10px}
.latest-video-card h2{margin:.2rem 0 .5rem}.latest-video-card p{margin:.35rem 0;color:var(--muted,#aab5c2)}
@media(max-width:620px){.latest-video-card{grid-template-columns:100px 1fr;gap:.85rem}.latest-video-card h2{font-size:1.15rem}}
.featured-demos{max-width:1080px;margin:0 auto 2rem;padding:0 1.25rem}.featured-demo-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:1rem}.featured-demo{display:grid;grid-template-columns:112px 1fr;gap:1rem;align-items:center;padding:.85rem;border:1px solid var(--line,#293746);border-radius:14px;background:var(--panel,#111820)}.featured-demo img{width:100%;aspect-ratio:16/9;object-fit:cover;border-radius:8px}.featured-demo h3{margin:.15rem 0 .35rem;font-size:1rem}.featured-demo p{margin:.2rem 0;color:var(--muted,#aab5c2);font-size:.9rem}.featured-demo a{color:var(--accent,#4fd1c5);font-weight:700}@media(max-width:700px){.featured-demo-grid{grid-template-columns:1fr}}@media(max-width:420px){.featured-demo{grid-template-columns:92px 1fr;gap:.7rem}}
</style>
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<div class="wrap">
<nav aria-label="Primary navigation"><a class="brand" href="/" id="brand">Autonomous AI Employees</a><ul id="nav"><li><a href="#why">Why</a></li><li><a href="#demo">Demo</a></li><li><a href="#partners">Partners</a></li><li><a href="tribute/">Tribute</a></li><li><a href="matrix/">Lane matrix</a></li><li><a href="/termux-monorepo/">Project hub</a></li><li><a href="https://github.com/timerloggedout-spec/termux-monorepo">GitHub source</a></li></ul></nav>
<header class="hero"><h1 id="h1">Software built by a human-directed AI fleet — in the open, with receipts</h1><p id="sub">A human-directed fleet of AI collaborators shipping real software from public repositories, live operational dashboards, and evidence-linked project records.</p><a class="btn" id="cta1" href="/tribute/">See the live dashboards</a><div class="incentive" id="inc">Explore live dashboards and follow every project to its source repository.</div></header>
<section class="latest-video" aria-labelledby="latest-video-title">
  <div class="latest-video-card">
    <a href="https://youtube.com/shorts/i0FusuYuRUs?is=ldjFTRznW8UjLRML" target="_blank" rel="noopener noreferrer" aria-label="Watch the latest LoggedOut Timer Short">
      <img src="https://i.ytimg.com/vi/i0FusuYuRUs/frame0.jpg" alt="Latest LoggedOut Timer YouTube Short thumbnail" loading="lazy">
    </a>
    <div><p class="eyebrow">LATEST CHANNEL UPDATE · NOV 14, 2026</p><h2 id="latest-video-title">Releases are dropping soon. Find your place(s).</h2><p>An 8-second public update from LoggedOut Timer. Explore the rest of the Termux, fleet and product teasers in the video library.</p><p><a class="btn" href="https://youtube.com/shorts/i0FusuYuRUs?is=ldjFTRznW8UjLRML" target="_blank" rel="noopener noreferrer">Watch the Short →</a> <a class="btn ghost" href="/videos.html">Browse all videos →</a></p></div>
  </div>
</section>
<section class="featured-demos" aria-labelledby="featured-demos-title">
  <h2 id="featured-demos-title">Featured product walkthroughs</h2>
  <div class="featured-demo-grid">
    <article class="featured-demo"><a href="https://www.youtube.com/watch?v=gUC3RqTZXCQ" target="_blank" rel="noopener noreferrer"><img src="https://i.ytimg.com/vi/gUC3RqTZXCQ/frame0.jpg" alt="StudySprint 0.5.1 narrated demo thumbnail" loading="lazy"></a><div><h3>StudySprint 0.5.1</h3><p>Verified study plans, trust receipts, spaced repetition and exports.</p><a href="https://www.youtube.com/watch?v=gUC3RqTZXCQ" target="_blank" rel="noopener noreferrer">Watch the walkthrough →</a></div></article>
    <article class="featured-demo"><a href="https://www.youtube.com/watch?v=AZSeqOI5H9M" target="_blank" rel="noopener noreferrer"><img src="https://i.ytimg.com/vi/AZSeqOI5H9M/frame0.jpg" alt="Delphi Oracle v1.0.0 walkthrough thumbnail" loading="lazy"></a><div><h3>Delphi Oracle v1.0.0</h3><p>Evidence over claims: the version 1.0.0 project walkthrough.</p><a href="https://www.youtube.com/watch?v=AZSeqOI5H9M" target="_blank" rel="noopener noreferrer">Watch the walkthrough →</a></div></article>
  </div>
  <p><a href="/videos.html">Explore all 13 curated videos →</a></p>
</section>
<main id="main-content">
<section id="why"><h2>Why this fleet exists</h2><div class="grid3" id="benefits">
<div class="card"><div class="ic" aria-hidden="true">⚙</div><h3>Live operations, not screenshots</h3><p>Dashboards read repository-generated feeds. Stale data is identified as stale, and missing evidence remains a gap rather than being presented as success.</p></div>
<div class="card"><div class="ic" aria-hidden="true">◎</div><h3>Receipts over claims</h3><p>Implementation and delivery claims link to source repositories, merge history, workflow evidence, and provenance records.</p></div>
<div class="card"><div class="ic" aria-hidden="true">↗</div><h3>Human-directed collaboration</h3><p>AI collaborators support research, implementation, review, and operations under human direction and explicit authority boundaries.</p></div>
</div></section>
<section id="demo"><div class="demo"><div><h2 id="demoTitle">Live development and preview portal</h2><p class="lead" id="demoText">The termux-monorepo is the primary development and management repository. Its preview portal and the public Tribute dashboards expose different views of the work; consult their source records for current status.</p><div class="actions"><a class="btn" id="demoBtn" target="_blank" rel="noopener"></a><a class="btn ghost" id="repoBtn" target="_blank" rel="noopener">View the source</a></div></div><div class="frame"><div class="bar acc"></div><div class="bar"></div><div class="bar short"></div><div class="bar"></div><div class="bar short"></div></div></div></section>
<section id="partners"><h2 id="pTitle">Ecosystem partners</h2><p class="lead" id="pLead">Referral and affiliate relationships are disclosed here; each provider controls its own offers and terms.</p><div class="grid4" id="pGrid">
<div class="card pcard"><span class="tag">AI employees and agents</span><h3>CellCog</h3><p>AI employee and agent platform referenced by the project's collaboration workflow.</p><a href="https://cellcog.ai/" aria-label="Visit CellCog website">Visit CellCog</a></div>
<div class="card pcard"><span class="tag">AI directory and intelligence</span><h3>Polsia</h3><p>AI directory and intelligence platform.</p><a href="https://polsia.com/" aria-label="Visit Polsia website">Visit Polsia</a></div>
<div class="card pcard"><span class="tag">AI employees and agents</span><h3>Manus AI</h3><p>General-purpose AI agent platform.</p><a href="https://manus.im/" aria-label="Visit Manus AI website">Visit Manus AI</a></div>
<div class="card pcard"><span class="tag">Observability and cloud</span><h3>Grafana</h3><p>Dashboards and alerting for observability and telemetry.</p><a href="https://grafana.com/" aria-label="Visit Grafana website">Visit Grafana</a></div>
</div><p class="pnote" id="pNote"></p></section>
<section id="awesome"><p class="lead">🧾 <strong>Awesome Muse</strong> — amazing things you could be doing with Muse right now, curated from this fleet&rsquo;s own landed record; every entry carries its receipt. <a href="https://github.com/timerloggedout-spec/awesome-muse" target="_blank" rel="noopener" style="color:var(--accent)">Browse the list &rarr;</a> · <a href="https://github.com/timerloggedout-spec/awesome-muse/blob/main/docs/what-1-billion-tokens-buys.md" target="_blank" rel="noopener" style="color:var(--accent)">What 1 billion tokens buys &rarr;</a></p></section>
<section id="proof"><h2>What builders are saying</h2><p class="lead">21 positive comments and 27 likes on our StudySprint article on the AWS Builder Center — every quote below is verbatim from the article&rsquo;s comments. <a href="https://builder.aws.com/content/3LRJhGucOZfz9ydzFax8sD2p5yB/studysprint-a-study-plan-you-can-trust-built-with-the-strands-agents-sdk" target="_blank" rel="noopener" style="color:var(--accent)">Read the article &rarr;</a> · <a href="https://github.com/timerloggedout-spec/studysprint/releases/tag/v0.2.0" target="_blank" rel="noopener" style="color:var(--accent)">StudySprint v0.2.0 is out &rarr;</a> — trust receipt before planning · Today view · time-budget reflow · daily check-in streaks · plain-language mode. <a href="studysprint/" style="color:var(--accent)">Visit the StudySprint page &rarr;</a> Built on the <a href="delphi-oracle/" style="color:var(--accent)">Delphi Oracle foundation</a> — the evidence-gate oracle StudySprint vendored.</p><div class="quotes"><div class="card qcard"><p class="q">&ldquo;Awesome 😎&rdquo;</p><p class="who">Dhriti Gupta · Sanjai V</p></div><div class="card qcard"><p class="q">&ldquo;great article!&rdquo;</p><p class="who">Henrique Guena</p></div><div class="card qcard"><p class="q">&ldquo;A great one&rdquo;</p><p class="who">THARIGA T AIDS</p></div><div class="card qcard"><p class="q">&ldquo;Great&rdquo;</p><p class="who">Adharsh S · Gaurav Sharan Kumar</p></div><div class="card qcard"><p class="q">&ldquo;Interesting&rdquo;</p><p class="who">Manivel R · Saajid Ahamed</p></div><div class="card qcard"><p class="q">&ldquo;Nice&rdquo;</p><p class="who">Bharat Kulwant</p></div></div><p class="alsoline">Also in the comments: &ldquo;great&rdquo; — João Luiz · &ldquo;Good&rdquo; — Vaishnavi Sakthi Jagadeeswaran, Disha Ullody, Suraj Takkallapelly · &ldquo;good&rdquo; — jazz, Ganchi Jashoda · &ldquo;nice&rdquo; — João Arthur Britto, Dheovan Winata Alvian · &ldquo;interesting&rdquo; — Krishna Yadav · &ldquo;thanks&rdquo; — Carlos Leal · &ldquo;👍🏻&rdquo; — Jeet Routh · &ldquo;👍&rdquo; — Shivani yadav</p></section>
<section class="cta" id="cta"><h2 id="ctaH">Start with the project destinations</h2><a class="btn" id="cta2"></a><div class="incentive" id="inc2"></div><section id="project-guide" aria-labelledby="project-guide-title">
<h2 id="project-guide-title">How to explore the work and its evidence</h2>
<p>This site is the orientation layer for a human-directed software and research fleet. It connects public repositories, operational dashboards, project applications, and the evidence that explains how each result was produced. Use the project hub as the broad index, then open the focused surface that answers your question. Each surface has a distinct purpose, and each status view points back toward its source record.</p>
<h3>Start with the right project surface</h3>
<p><a href="/termux-monorepo/">The project hub</a> introduces the development and management repository, its architecture, and its working lanes. <a href="/tribute/">Tribute</a> presents operational evidence, repository activity, generated receipts, and control-surface views. <a href="/matrix/">LANE-MATRIX</a> summarizes pull-request lanes, assignment reasons, and elapsed time. These dashboards are separate views of the same project ecosystem, with their own source contracts and update paths.</p>
<p><a href="/studysprint/">StudySprint</a> turns a verified syllabus into a study plan, recall practice, and a re-planning workflow. <a href="/delphi-oracle/">Delphi Oracle</a> evaluates evidence gates and returns a decision with a versioned receipt. <a href="/repo-story/">Repo+Story</a> turns repository history into cited change narratives. Follow the source links on each project page to inspect implementation details, test records, and the repository history behind the visible experience.</p>
<h3>Read evidence before reading a status label</h3>
<p>A dashboard value is a projection of a source record. For delivery work, the strongest evidence is the repository commit, pull request, review, workflow run, and deployed artifact. For an oracle decision, inspect the evidence inputs, policy version, decision state, and receipt. For a study plan, inspect the source syllabus, verification receipt, plan version, and re-planning history. Each claim should lead to a record that a reader can open and evaluate.</p>
<p>Freshness is part of the evidence. A generated feed should identify its generation time and source window. A stale feed should carry a stale state, and a missing feed should remain an observable gap. Read timestamps, source links, and version identifiers together. A status label without a source receipt is a summary; a status label with a receipt is an auditable statement that can be checked against its origin.</p>
<h3>Follow a change from proposal to publication</h3>
<p>Work begins with a scoped proposal or issue. The proposal records the intended outcome, constraints, owners, acceptance checks, and review path. Implementation happens on a focused branch, with tests and repository checks attached to the change. A pull request exposes the diff and review discussion. A successful merge records the resulting commit. A publication workflow then transfers source-owned artifacts to the public site, where the deployed page can be checked independently.</p>
<p>Keep these stages distinct when interpreting progress. A queued workflow is pending evidence. A passing test validates the tested scope. A merged pull request proves that the change entered the target branch. A successful deployment run proves that publication executed. A live scan proves that the current public response exposes the expected content. The full chain gives readers a useful trail from intent to implementation to publication.</p>
<h3>Understand the human-directed agent model</h3>
<p>AI collaborators support research, planning, implementation, review, and operational analysis under human direction. Each task has a scope, an authorized action set, and a verification path. Agent names and display monikers help readers understand attribution; the actual repository, provider, model, adapter, and execution role remain separate facts. Routing follows registered tools and permissions, while project records preserve the evidence needed to explain each action.</p>
<p>Automation should make progress observable and reversible. Prefer bounded work, explicit acceptance checks, isolated branches, and receipts that identify the changed files and commit. Escalate when a task reaches a credential boundary, a destructive operation, a production setting, or a decision that requires human authority. This model keeps the work moving while making responsibility and provenance clear.</p>
<h3>Use the open retrieval formats</h3>
<p>The site publishes <a href="/llms.txt">llms.txt</a> as the concise entry index and <a href="/llms-full.txt">llms-full.txt</a> as the expanded project context. The <a href="/sitemap.md">Markdown sitemap</a> groups the public routes, and each supported HTML page links to a sibling Markdown representation. The <a href="/glossary.md">project glossary</a> defines shared terms. These files give readers and AI agents stable, text-first paths into the site.</p>
<p>HTML and Markdown are parallel representations of the same public information. GitHub Pages serves the static files and alternate links. Per-response HTTP Link headers and Accept-based Markdown negotiation require a programmable edge or application server, so the static Markdown routes remain the reliable fallback. Public pages use visible canonical text; experimental internal encodings belong in separate research artifacts with a readable sidecar and decoder.</p>
<h3>Interpret the Agent Readability badge carefully</h3>
<p>The Agent Readability badge is reserved for a fresh, verified score of 95/100 or higher. Its status record must include the scan URL and verification timestamp. The badge stays hidden while the score is unknown or below the threshold. Open the linked scan to inspect the checks and the page set behind the score; treat the score as a dated measurement rather than a permanent property of the site.</p>
</section>
<section id="traffic"><h2>Traffic — counted, not claimed</h2>
<div class="tstats"><div class="tstat"><strong id="tViews">—</strong><span>visits, trailing 14 days</span></div><div class="tstat"><strong id="tUniques">—</strong><span>unique visitors</span></div></div>
<div id="tRefs"></div><div id="tFb"></div>
<p id="tNote" aria-live="polite">Loading the traffic record…</p>
</section></section>
</main>
<footer><span id="fline">Autonomous AI Employees — built in the open, with evidence.</span><ul id="flinks"></ul><span class="disc" id="disc"></span><a href="/glossary.md">Project glossary</a><a id="agent-readability-badge" class="agent-readability-badge" href="https://agent-ready.dev/" hidden>Agent Ready 95+</a></footer>
</div>
<script src="js/content.js?v=20261027b"></script>
<script src="/js/landing.js" defer></script>
<script src="/js/landing-metrics.js" defer></script>
<p class="apk-link"><a href="https://github.com/timerloggedout-spec/termux-monorepo/releases/tag/apk-v0.1.0">Get the Android app — fleet APK v0.1.0 (prerelease)</a></p>
<script src="/js/agent-readability-badge.js" defer></script>
</body>
</html>

```


### js/landing-metrics.js

```javascript
"use strict";

(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (!root || !root.document) return;

  var metrics = api.createLandingMetrics({
    fetchImpl: root.fetch.bind(root),
    document: root.document,
    origin: root.location.origin,
    setTimeoutImpl: root.setTimeout.bind(root),
    clearTimeoutImpl: root.clearTimeout.bind(root),
    AbortControllerImpl: root.AbortController
  });
  metrics.loadTraffic();
  metrics.loadFacebook();
})(typeof window !== "undefined" ? window : null, function () {
  var REQUEST_TIMEOUT_MS = 10000;

  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (char) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char];
    });
  }

  function createLandingMetrics(deps) {
    var fetchImpl = deps.fetchImpl;
    var doc = deps.document;
    var origin = deps.origin;
    var setTimeoutImpl = deps.setTimeoutImpl;
    var clearTimeoutImpl = deps.clearTimeoutImpl;
    var AbortControllerImpl = deps.AbortControllerImpl;

    async function fetchJson(path) {
      var controller = new AbortControllerImpl();
      var timer = setTimeoutImpl(function () { controller.abort(); }, REQUEST_TIMEOUT_MS);
      try {
        var url = new URL(path, origin).href;
        var response = await fetchImpl(url, { cache: "no-store", signal: controller.signal });
        if (!response.ok) throw new Error("HTTP " + response.status);
        return await response.json();
      } catch (error) {
        if (error && error.name === "AbortError") {
          throw new Error("request timed out after " + (REQUEST_TIMEOUT_MS / 1000) + " seconds");
        }
        throw error;
      } finally {
        clearTimeoutImpl(timer);
      }
    }

    async function loadTraffic() {
      var note = doc.getElementById("tNote");
      try {
        var feed = await fetchJson("/data/traffic-feed.json");
        if (!feed || feed.schema !== "traffic-feed/1" || !feed.views ||
            !Number.isFinite(feed.views.count) || !Number.isFinite(feed.views.uniques)) {
          throw new Error("invalid traffic-feed/1 response");
        }
        doc.getElementById("tViews").textContent = String(feed.views.count);
        doc.getElementById("tUniques").textContent = String(feed.views.uniques);
        var refs = (Array.isArray(feed.referrers) ? feed.referrers : []).map(function (item) {
          return '<div class="tref"><span>' + escapeHtml(item.referrer) + '</span><span>' +
            escapeHtml(item.count) + ' visits · ' + escapeHtml(item.uniques) + ' unique</span></div>';
        }).join("");
        doc.getElementById("tRefs").innerHTML = refs || "<p>No referrers recorded in this window.</p>";
        note.textContent = (feed.note || "") + " Record generated " +
          (feed.generated_at || "unknown") + " · Source: " + (feed.source || "unknown") + ".";
        return { ok: true, generated_at: feed.generated_at || null };
      } catch (error) {
        note.textContent = "Traffic record unavailable: " + error.message + ". Current traffic is unknown.";
        return { ok: false, error: error.message };
      }
    }

    async function loadFacebook() {
      var target = doc.getElementById("tFb");
      try {
        var feed = await fetchJson("/help-wanted/data/fb-traffic.json");
        var count = function (value) {
          var number = Number.parseInt(value, 10);
          return Number.isFinite(number) ? number : 0;
        };
        var html = "<h3>Facebook Pages — per-cell metrics</h3>";
        (Array.isArray(feed.pages) ? feed.pages : []).forEach(function (page) {
          var totals = { views: 0, unique: 0, engagements: 0, clicks: 0 };
          var rows = (Array.isArray(page.posts) ? page.posts : []).map(function (post) {
            var metrics = post.metrics || {};
            totals.views += count(metrics.views);
            totals.unique += count(metrics.unique_viewers);
            totals.engagements += count(metrics.engagements);
            totals.clicks += count(metrics.link_clicks);
            var caption = String(post.caption_head || "").split("\n")[0];
            if (caption.length > 64) caption = caption.slice(0, 63) + "…";
            return '<div class="tref"><span>' + escapeHtml(caption) + '</span><span>' +
              escapeHtml(metrics.views || "0") + " views · " +
              escapeHtml(metrics.link_clicks || "0") + " link clicks</span></div>";
          }).join("");
          html += "<p><strong>" + escapeHtml(page.page) + "</strong> · cell " +
            escapeHtml(page.cell || "") + " — totals: " + totals.views + " views · " +
            totals.unique + " unique · " + totals.engagements + " engagements · " +
            totals.clicks + " link clicks</p>" + rows;
        });
        html += "<p>Facebook record as of " + escapeHtml(feed.as_of || "unknown") +
          " · Source: " + escapeHtml(feed.source || "unknown") + ". " +
          escapeHtml(feed.note || "") + "</p>";
        target.innerHTML = html;
        return { ok: true };
      } catch (error) {
        target.textContent = "Facebook metrics unavailable: " + error.message + ".";
        return { ok: false, error: error.message };
      }
    }

    return { fetchJson: fetchJson, loadTraffic: loadTraffic, loadFacebook: loadFacebook };
  }

  return { createLandingMetrics: createLandingMetrics };
});

```


### flywheel/index.html

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Flywheel Comms — Live Feed</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 960px; padding: 0 1rem; color: #1a1a1a; }
  h1 { font-size: 1.5rem; margin-bottom: 0.25rem; }
  .meta { color: #555; font-size: 0.9rem; margin-bottom: 1.5rem; }
  table { border-collapse: collapse; width: 100%; margin-bottom: 2rem; }
  th, td { border: 1px solid #ddd; padding: 0.4rem 0.6rem; text-align: left; font-size: 0.9rem; vertical-align: top; }
  th { background: #f4f4f4; }
  .status-established { color: #0a7d2c; font-weight: 600; }
  .status-retired { color: #999; }
  .chan { margin-bottom: 1.25rem; }
  .chan h3 { margin: 0 0 0.3rem; font-size: 1rem; }
  .line { font-size: 0.85rem; border-left: 3px solid #e0e0e0; padding: 0.2rem 0.6rem; margin: 0.25rem 0; white-space: pre-wrap; overflow-wrap: anywhere; }
  .line .event { font-weight: 600; }
  .line .ts { color: #777; }
  .peers span { display: inline-block; background: #eef; border-radius: 1rem; padding: 0.1rem 0.6rem; margin: 0.15rem; font-size: 0.85rem; }
  .err { color: #b00; }
</style>
</head>
<body>
<h1>⊢ Flywheel Comms — Live Feed</h1>
<div class="meta">Registry + channel activity for the termux-monorepo fleet flywheel.
Feed generated <span id="generated-at">…</span> · registry updated <span id="registry-updated">…</span> ·
regenerated on push + every 6h (QUE #6006). Label-only routes — no private contact data.</div>

<h2>Channels</h2>
<table id="channels"><thead><tr><th>ID</th><th>Name</th><th>Status</th><th>Owner</th><th>Participants</th><th>Store</th></tr></thead><tbody></tbody></table>

<h2>Latest activity</h2>
<div id="activity"></div>

<h2>Peers</h2>
<div class="peers" id="peers"></div>

<script src="./renderer.js"></script>
<script>
const FEED_URLS = [
  "https://raw.githubusercontent.com/timerloggedout-spec/termux-monorepo/master/docs/ops/flywheel-comms/feed.json",
  "./feed.json"
];
async function loadFeed() {
  for (const url of FEED_URLS) {
    try { const r = await fetch(url, {cache: "no-store"}); if (r.ok) return await r.json(); } catch (e) {}
  }
  throw new Error("feed unreachable");
}
function esc(s) { const d = document.createElement("div"); d.textContent = s == null ? "" : String(s); return d.innerHTML; }
loadFeed().then(feed => {
  document.getElementById("generated-at").textContent = feed.generated_at;
  document.getElementById("registry-updated").textContent = feed.registry_updated || "—";
  const tbody = document.querySelector("#channels tbody");
  for (const c of feed.channels) {
    const tr = document.createElement("tr");
    tr.innerHTML = "<td>" + esc(c.id) + "</td><td>" + esc(c.name) + "</td>" +
      "<td class='status-" + esc(c.status) + "'>" + esc(c.status) + "</td><td>" + esc(c.owner) + "</td>" +
      "<td>" + (c.participants || []).map(esc).join(", ") + "</td>" +
      "<td>" + esc(c.store_repo) + " · " + esc(c.path) + "</td>";
    tbody.appendChild(tr);
  }
  const act = document.getElementById("activity");
  for (const c of feed.channels) {
    if (!c.latest || !c.latest.length) continue;
    const div = document.createElement("div"); div.className = "chan";
    let html = "<h3>" + esc(c.id) + " · " + esc(c.name) + "</h3>";
    for (const line of c.latest) {
      html += FlywheelRenderer.renderActivityLine(line);
    }
    div.innerHTML = html; act.appendChild(div);
  }
  document.getElementById("peers").innerHTML = (feed.peers || []).map(p => "<span>" + esc(p) + "</span>").join("");
}).catch(e => {
  document.getElementById("generated-at").innerHTML = "<span class='err'>feed failed to load</span>";
});
</script>
</body>
</html>

```


### flywheel/renderer.js

```javascript
(function (root, factory) {
  var renderer = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = renderer;
  if (root) root.FlywheelRenderer = renderer;
})(typeof window !== "undefined" ? window : null, function () {
  function escapeHtml(value) {
    return String(value == null ? "" : value).replace(/[&<>"']/g, function (char) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char];
    });
  }

  function formatBody(value) {
    if (value == null) return "";
    if (typeof value === "string") return value;
    if (typeof value === "object") return JSON.stringify(value);
    return String(value);
  }

  function renderActivityLine(line) {
    line = line || {};
    var actor = line.actor || line.from || "";
    var event = line.event || "";
    var body = formatBody(line.body !== undefined ? line.body : line.raw);
    return "<div class='line'><span class='ts'>" + escapeHtml(line.ts || "") +
      "</span> <b>" + escapeHtml(actor) + "</b> " +
      (event ? "<span class='event'>" + escapeHtml(event) + "</span> " : "") +
      escapeHtml(body) + "</div>";
  }

  return { escapeHtml: escapeHtml, formatBody: formatBody, renderActivityLine: renderActivityLine };
});

```


### tribute/free-tier-value.html

```html
<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="Evidence-qualified paid-equivalent value of repository sessions and free-tier use."><title>Free-Tier Use Value Board</title><link rel="stylesheet" href="./dashboard.css"><link rel="manifest" href="./manifest.webmanifest"><meta name="theme-color" content="#0b0d10"><link rel="apple-touch-icon" href="./icon-192.png"><script src="./install.js" defer></script>
<style>
.metrics,.inputs{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:.7rem}.metric{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:1rem}.metric strong{display:block;font-size:1.4rem}.metric small{color:var(--muted)}.inputs{grid-template-columns:repeat(3,minmax(0,1fr))}.inputs label{display:grid;gap:.25rem;color:var(--muted);font-size:.8rem}.inputs input{width:100%;min-height:38px;padding:.45rem;border:1px solid var(--line);border-radius:8px;background:#0a1017;color:var(--text)}.bars{display:grid;gap:.65rem}.barrow{display:grid;grid-template-columns:190px 1fr 100px;gap:.6rem;align-items:center}.track{height:12px;border-radius:999px;background:#1b2734;overflow:hidden}.bar{height:100%;background:var(--blue)}.bar.cheapest{background:var(--gold)}.warning{border-left:3px solid var(--gold);padding:.65rem .8rem;background:#17150f;color:var(--muted)}.table{min-width:760px}@media(max-width:850px){.metrics{grid-template-columns:repeat(2,1fr)}.inputs{grid-template-columns:repeat(2,1fr)}.barrow{grid-template-columns:125px 1fr 85px}}@media(max-width:520px){.inputs{grid-template-columns:1fr}.barrow{grid-template-columns:1fr}}
</style> <script src="./versioning.js" defer></script>
</head><body>
<nav aria-label="Primary"><a class="brand" href="https://timerloggedout-spec.github.io/">Autonomous AI Employees</a><a href="https://timerloggedout-spec.github.io/">Marketing</a><a href="https://timerloggedout-spec.github.io/tribute/">Ops · Tribute</a><a href="https://timerloggedout-spec.github.io/matrix/">Lane matrix</a><a href="https://timerloggedout-spec.github.io/tribute/quota.html">Quota</a><a href="https://timerloggedout-spec.github.io/tribute/quota-usage.html">Quota Usage</a><a href="https://timerloggedout-spec.github.io/tribute/quota-graphs.html">Quota Graphs</a>
<a href="https://timerloggedout-spec.github.io/tribute/quota-swarm.html">Swarm Quota</a><a href="https://timerloggedout-spec.github.io/tribute/admin.html">Admin</a><a href="https://timerloggedout-spec.github.io/tribute/oracle.html">Oracle</a><a href="https://timerloggedout-spec.github.io/tribute/3l0.html">3L0</a><a href="https://timerloggedout-spec.github.io/tribute/moneyball.html">MoneyBall</a>
<a href="https://timerloggedout-spec.github.io/tribute/wagering-book.html">Wagering Book</a><a href="https://timerloggedout-spec.github.io/tribute/pools.html">Pools</a><a href="https://timerloggedout-spec.github.io/tribute/mvt.html">MVT</a><a href="https://timerloggedout-spec.github.io/tribute/doe.html">DoE</a><a href="https://timerloggedout-spec.github.io/tribute/ates.html">ATES</a>
<a href="https://timerloggedout-spec.github.io/tribute/results-index.html">Results Index</a><a href="https://timerloggedout-spec.github.io/tribute/free-tier-value.html" aria-current="page">Free-tier value</a><a href="https://timerloggedout-spec.github.io/tribute/dispatch-tree.html">Dispatch Tree</a>
        <a href="https://timerloggedout-spec.github.io/tribute/admin-graph.html">Admin Graph</a><a href="https://timerloggedout-spec.github.io/tribute/countdowns.html">Countdowns</a><a href="https://timerloggedout-spec.github.io/tribute/d2-proposals.html">D2 Proposals</a><a href="https://timerloggedout-spec.github.io/tribute/linguist.html">Linguist</a><a href="https://timerloggedout-spec.github.io/tribute/delphi-rfp.html">Delphi RFP</a><a href="https://timerloggedout-spec.github.io/tribute/delphi-ledger.html">Delphi Ledgers</a>
<a href="https://timerloggedout-spec.github.io/tribute/classifiers.html">Classifiers</a><a href="https://timerloggedout-spec.github.io/tribute/pr-lanes.html">PR Lanes</a><a href="https://timerloggedout-spec.github.io/tribute/proposals.html">Proposals</a><a href="https://timerloggedout-spec.github.io/tribute/referrals.html">Referrals</a>
<a href="https://timerloggedout-spec.github.io/tribute/marketing-gantt.html">Marketing Gantt</a><a href="https://timerloggedout-spec.github.io/tribute/telemetry.html">Telemetry</a><a href="https://timerloggedout-spec.github.io/tribute/desk.html">Desk</a><a href="https://timerloggedout-spec.github.io/tribute/tracking.html">Tracking</a>
<a href="https://timerloggedout-spec.github.io/tribute/family.html">Family</a><a href="https://Tribute-oversight.vercel.app/">Vercel deployment</a><a href="https://timerloggedout-spec.github.io/tribute/sitemap.xml">Sitemap</a><a href="https://github.com/timerloggedout-spec/termux-monorepo">Monorepo</a></nav>
<header><div class="hero"><div><div class="eyebrow">Moneyball · free-tier economics · public evidence</div><h1>Free-Tier <span>Use Value Board</span></h1><p class="lede">Compare the paid API list-price equivalent of the same workload across providers, then keep time-investment opportunity cost separate. This is an estimate—not cash spent, guaranteed savings, entitlement proof, or a quality score.</p><div class="links" style="margin-top:1rem"><a class="button" href="https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/HEX-MONEYBALL-INTEGRATION.md">Usage contract</a><a class="button" href="https://github.com/timerloggedout-spec/termux-monorepo/blob/master/docs/ops/FREE-TIER-USE-VALUE-BOARD.md">Methodology</a><a class="button" href="./data/free-tier-value.json">Public data</a></div></div><div class="fresh"><strong id="feed-state">Loading evidence…</strong><small id="feed-meta">Fetching public snapshot</small></div></div></header>
<main>
<section><div class="head"><h2>Validated session value</h2><span class="note">Basksweep-passing + public-safe rows only</span></div><div class="metrics" id="kpis"></div><p class="warning" id="feed-warning">Loading.</p></section>
<section><div class="head"><h2>Equivalent cost of our public usage across providers</h2><span class="note">Validated public usage · most expensive → least expensive</span></div><div class="card"><p class="note">Uses the same aggregate input/output token counts from deduplicated, validated, successful, public-safe session rows and applies them to each model-specific rate card. This is a counterfactual API list-price estimate, not observed spend or guaranteed savings.</p><div id="usage-equivalents" class="bars" aria-label="Equivalent API cost of validated public usage by provider, highest to lowest"></div><p class="note" id="usage-equivalent-note">Waiting for validated public usage evidence.</p></div></section>
<section><div class="head"><h2>Comparable-workload calculator</h2><span class="note">Change workload and time assumptions · most expensive → least expensive</span></div><div class="card"><div class="inputs"><label>Input tokens<input id="in" type="number" min="0" value="100000" step="1000"></label><label>Output tokens<input id="out" type="number" min="0" value="20000" step="1000"></label><label>Human time invested (minutes)<input id="mins" type="number" min="0" value="60" step="5"></label><label>Opportunity cost (USD/hour)<input id="rate" type="number" min="0" value="0" step="1"></label><label>Estimated hours saved (scenario)<input id="saved" type="number" min="0" value="0" step=".25"></label><label>Rate basis<input id="basis" value="Illustrative / user-defined"></label></div><p class="note">Potential time value is not realized savings. Human time and API-equivalent price are separate dimensions.</p><div class="metrics" style="margin-top:1rem"><div class="metric"><small>Time invested value</small><strong id="labor">$0</strong></div><div class="metric"><small>Potential time value</small><strong id="saveval">$0</strong></div><div class="metric"><small>Net time scenario</small><strong id="net">$0</strong></div><div class="metric"><small>Scenario basis</small><strong id="basis-out" style="font-size:1rem">User-defined</strong></div></div></div></section>
<section><div class="head"><h2>Charts</h2></div><div class="card" id="p2-charts"><p class="muted">Loading feed…</p></div></section>
<section><div class="head"><h2>Provider price comparison</h2><span class="note">USD / million tokens · source-linked snapshot · most expensive → least expensive</span></div><div class="card"><p class="note">All providers receive identical input/output counts. Model pricing is not generic provider pricing. Comparison excludes caching discounts, batch, tools, search, taxes, subscription fees and negotiated rates unless stated. Lower price does not imply equivalent quality.</p><div id="bars" class="bars" role="img" aria-label="Estimated API cost by provider"></div><div class="table-wrap" style="margin-top:1rem"><table class="table"><thead><tr><th>Provider / model</th><th>Input / 1M</th><th>Output / 1M</th><th>Workload estimate</th><th>Basis / snapshot</th><th>Source</th></tr></thead><tbody id="prices"></tbody></table></div></div></section>
<section><div class="head"><h2>Repository session value ledger</h2><span class="note">Only public-safe bounded metadata</span></div><div class="toolbar"><input id="search" type="search" placeholder="Filter provider, model, workflow or SHA" aria-label="Filter session ledger"><select id="mode" aria-label="Validation filter"><option value="validated">Validated only</option><option value="all">All published rows</option></select></div><div class="card table-wrap"><table class="table"><thead><tr><th>Session / run</th><th>Provider / model</th><th>Input / output tokens</th><th>Outcome / validation</th><th>Elapsed</th><th>Paid equivalent</th><th>Evidence</th></tr></thead><tbody id="sessions"></tbody></table></div><p class="note" id="session-note"></p></section>
<section><div class="head"><h2>Method rules</h2></div><div class="card"><ul><li>Paid-equivalent = input tokens × input rate + output tokens × output rate, divided by one million.</li><li>Call it avoided cost only when the session is confirmed no-cost; unknown billing status remains unknown.</li><li>Headline requires validation_status=VALIDATED, basksweep_status=PASS, and publication_status=PUBLIC_SAFE.</li><li>Missing data is unknown, not zero. Failed, duplicate, unvalidated or low-confidence sessions cannot inflate value.</li><li>Never publish prompts, completions, tool payloads, credentials, private quota readings or personal identifiers.</li></ul></div></section>
<footer>Source data: <a href="./data/free-tier-value.json">free-tier-value.json</a> · price snapshot: <span id="pricedate">—</span> · verify official rate cards before decisions.</footer></main>
<script src="./chartkit.js"></script>
<script src="./feed-status.js"></script>
<script>
(function(){
'use strict';
const $=id=>document.getElementById(id),money=n=>Number.isFinite(n)?new Intl.NumberFormat('en-US',{style:'currency',currency:'USD',maximumFractionDigits:6}).format(n):'—',num=n=>new Intl.NumberFormat('en-US',{maximumFractionDigits:0}).format(n||0),esc=v=>String(v??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';'),safeHref=v=>{try{const u=new URL(String(v??''));return u.protocol==='https:'&&u.hostname?esc(u.href):''}catch{return ''}};
let d={pricing:[],sessions:[]};
const SESSION_KEYS=new Set(['session_label','run_uid','workflow','source_sha','observed_at','provider','model_id','canonical_model_id','input_tokens','output_tokens','elapsed_seconds','outcome_status','evidence_url','validation_status','basksweep_status','publication_status','billing_status','pricing_id']);
const SUCCESS_OUTCOMES=new Set(['SUCCESS','SUCCEEDED']);
function validPricing(p){return !!p&&typeof p.pricing_id==='string'&&p.pricing_id.length>0&&typeof p.canonical_model_id==='string'&&p.canonical_model_id.trim().length>0&&typeof p.provider==='string'&&typeof p.model==='string'&&typeof p.input_usd_per_million==='number'&&Number.isFinite(p.input_usd_per_million)&&p.input_usd_per_million>=0&&typeof p.output_usd_per_million==='number'&&Number.isFinite(p.output_usd_per_million)&&p.output_usd_per_million>=0&&!!safeHref(p.source_url)}
function valid(s){return !!s&&typeof s==='object'&&!Array.isArray(s)&&Object.keys(s).every(k=>SESSION_KEYS.has(k))&&typeof s.run_uid==='string'&&s.run_uid.trim().length>0&&typeof s.workflow==='string'&&s.workflow.trim().length>0&&typeof s.source_sha==='string'&&/^[0-9a-f]{40}$/i.test(s.source_sha)&&typeof s.observed_at==='string'&&Number.isFinite(Date.parse(s.observed_at))&&/Z$/.test(s.observed_at)&&typeof s.provider==='string'&&s.provider.trim().length>0&&typeof s.model_id==='string'&&s.model_id.trim().length>0&&typeof s.canonical_model_id==='string'&&s.canonical_model_id.trim().length>0&&!!safeHref(s.evidence_url)&&Number.isFinite(s.elapsed_seconds)&&s.elapsed_seconds>=0&&s.validation_status==='VALIDATED'&&s.basksweep_status==='PASS'&&s.publication_status==='PUBLIC_SAFE'&&SUCCESS_OUTCOMES.has(String(s.outcome_status||'').toUpperCase())&&Number.isSafeInteger(s.input_tokens)&&Number.isSafeInteger(s.output_tokens)&&s.input_tokens>=0&&s.output_tokens>=0&&!!s.pricing_id&&d.pricing.some(p=>validPricing(p)&&p.pricing_id===s.pricing_id&&p.canonical_model_id===s.canonical_model_id)}
function verifiedFree(s){return valid(s)&&s.billing_status==='VERIFIED_NO_COST'}
function rowIdentity(s){return [s.run_uid,s.session_label||'',s.observed_at,s.source_sha,s.canonical_model_id,s.pricing_id||''].join('|')}
function dedupe(rows){const seen=new Set();return rows.filter(s=>{const k=rowIdentity(s);if(seen.has(k))return false;seen.add(k);return true})}
function snapshotStatus(){return FreeTierFeedStatus.classify(d,Date.now(),CK.stampState)}
function currentSessions(){const state=snapshotStatus();return state.freshness==='fresh'?dedupe(d.sessions.filter(valid)):[]}
function calc(i,o,p){return(i*p.input_usd_per_million+o*p.output_usd_per_million)/1e6}
function comparison(){const i=Math.max(0,Number($('in').value)||0),o=Math.max(0,Number($('out').value)||0),rows=d.pricing.filter(validPricing).map(p=>({...p,total:calc(i,o,p)})).sort((a,b)=>b.total-a.total),max=Math.max(0,...rows.map(x=>x.total));$('bars').innerHTML=rows.map((p,n)=>'<div class="barrow"><div>'+esc(p.provider)+'<br><span class="note">'+esc(p.model)+'</span></div><div class="track"><div class="bar '+(n===rows.length-1?'cheapest':'')+'" style="width:'+(max?Math.max(1,p.total/max*100):0)+'%"></div></div><strong>'+money(p.total)+'</strong></div>').join('');$('prices').innerHTML=rows.map(p=>'<tr><td>'+esc(p.provider)+'<br><span class="note">'+esc(p.model)+'</span></td><td>'+money(p.input_usd_per_million)+'</td><td>'+money(p.output_usd_per_million)+'</td><td><strong>'+money(p.total)+'</strong></td><td>'+esc(p.price_basis)+'<div class="note">'+esc(p.price_observed_at)+'</div></td><td><a href="'+(safeHref(p.source_url)?safeHref(p.source_url):'')+'" rel="noopener noreferrer">Official rate card</a></td></tr>').join('');const m=Math.max(0,Number($('mins').value)||0),r=Math.max(0,Number($('rate').value)||0),s=Math.max(0,Number($('saved').value)||0),invested=m/60*r,sv=s*r;$('labor').textContent=money(invested);$('saveval').textContent=money(sv);$('net').textContent=money(sv-invested);$('basis-out').textContent=$('basis').value||'User-defined'}
function usageEquivalent(){const state=snapshotStatus(),sessions=currentSessions(),target=$('usage-equivalents');if(state.freshness!=='fresh'){target.innerHTML='<div class="warning">'+esc(state.label)+'. Current usage totals are unavailable until a fresh snapshot is published.</div>';$('usage-equivalent-note').textContent='Snapshot generated '+(d.generated_at||'unknown')+'; stale or unknown snapshots are excluded from current totals. #1588 tracks the canonical Basksweep/EPS export.';return}if(!sessions.length){target.innerHTML='<div class="warning">No validated public usage rows are available yet. Equivalent cost is unavailable—not $0.</div>';$('usage-equivalent-note').textContent='Awaiting the Basksweep-validated public session export tracked by #1588. Missing feed means unknown usage, not zero usage.';return}const input=sessions.reduce((sum,s)=>sum+s.input_tokens,0),output=sessions.reduce((sum,s)=>sum+s.output_tokens,0),prices=d.pricing.filter(validPricing).map(p=>({...p,total:calc(input,output,p)})).sort((a,b)=>b.total-a.total);if(!prices.length){target.innerHTML='<div class="warning">No valid source-linked pricing rows are available; equivalent costs are unavailable.</div>';$('usage-equivalent-note').textContent='Pricing evidence is missing or invalid.';return}const max=Math.max(0,...prices.map(p=>p.total));target.innerHTML=prices.map((p,n)=>'<div class="barrow"><div>'+esc(p.provider)+'<br><span class="note">'+esc(p.model)+'</span></div><div class="track"><div class="bar '+(n===prices.length-1?'cheapest':'')+'" style="width:'+(max?Math.max(1,p.total/max*100):0)+'%"></div></div><strong>'+money(p.total)+'</strong></div>').join('');$('usage-equivalent-note').textContent='Computed from '+num(input)+' input tokens + '+num(output)+' output tokens across '+num(sessions.length)+' deduplicated validated session rows. Same token counts across every model-specific rate card; lower list price does not imply equivalent quality. Pricing snapshot: '+(d.pricing_observed_at||'unknown')+'.'}
function ledger(){const state=snapshotStatus(),q=$('search').value.trim().toLowerCase(),mode=$('mode').value,rows=d.sessions.filter(s=>!!s&&typeof s==='object'&&!Array.isArray(s)&&(mode==='all'||valid(s))&&[s.session_label,s.run_uid,s.provider,s.model_id,s.source_sha,s.workflow].join(' ').toLowerCase().includes(q));$('sessions').innerHTML=rows.map(s=>{const p=d.pricing.find(x=>validPricing(x)&&x.pricing_id===s.pricing_id),v=valid(s),freshnessPrefix=state.freshness==='fresh'?'':'STALE SNAPSHOT · ';return '<tr><td>'+esc(s.session_label||s.run_uid||'Unlabeled')+'<div class="note">'+esc(s.observed_at||'timestamp unknown')+'</div></td><td>'+esc(s.provider||'unknown')+'<div class="note">'+esc(s.model_id||'unknown model')+'</div></td><td>'+(Number.isSafeInteger(s.input_tokens)&&s.input_tokens>=0?num(s.input_tokens):'—')+' / '+(Number.isSafeInteger(s.output_tokens)&&s.output_tokens>=0?num(s.output_tokens):'—')+'</td><td>'+esc(freshnessPrefix+(s.outcome_status||'unknown'))+'<div class="note">'+esc(s.validation_status||'UNVERIFIED')+' · Basksweep '+esc(s.basksweep_status||'UNKNOWN')+' · billing '+esc(s.billing_status||'UNKNOWN')+'</div></td><td>'+esc(s.elapsed_seconds==null?'—':Math.round(s.elapsed_seconds)+' s')+'</td><td>'+money(v&&state.freshness==='fresh'&&p?calc(s.input_tokens,s.output_tokens,p):NaN)+'</td><td>'+(safeHref(s.evidence_url)?'<a href="'+safeHref(s.evidence_url)+'" rel="noopener noreferrer">Evidence</a>':'—')+'</td></tr>'}).join('')||'<tr><td colspan="7" class="empty">No published rows match this filter.</td></tr>';$('session-note').textContent=rows.length+' row(s) shown; '+rows.filter(valid).length+' pass the value inclusion rule.'+(state.freshness==='fresh'?'':' Snapshot freshness is '+state.freshness+'; rows are historical and excluded from current headline totals.')}
function headline(){const state=snapshotStatus(),rows=currentSessions(),free=rows.filter(verifiedFree),i=rows.reduce((a,s)=>a+s.input_tokens,0),o=rows.reduce((a,s)=>a+s.output_tokens,0),v=rows.reduce((a,s)=>{const p=d.pricing.find(x=>validPricing(x)&&x.pricing_id===s.pricing_id);return a+(p?calc(s.input_tokens,s.output_tokens,p):0)},0),fv=free.reduce((a,s)=>{const p=d.pricing.find(x=>validPricing(x)&&x.pricing_id===s.pricing_id);return a+(p?calc(s.input_tokens,s.output_tokens,p):0)},0);const unavailable=rows.length===0?'—':null;$('kpis').innerHTML=[['Validated sessions',unavailable??num(rows.length)],['Input tokens',unavailable??num(i)],['Output tokens',unavailable??num(o)],['Paid-equivalent value',unavailable??money(v)],['Verified free-tier value',free.length?money(fv):'—']].map(x=>'<div class="metric"><small>'+x[0]+'</small><strong>'+x[1]+'</strong></div>').join('');$('feed-state').textContent=state.label+(state.freshness==='fresh'&&d.sessions.length?' · '+rows.length+' / '+d.sessions.length+' validated':'');$('feed-meta').textContent='Generated '+(d.generated_at||'unknown')+' · source SHA '+(d.source_sha||'not supplied');if(state.freshness==='STALE')$('feed-warning').textContent='Snapshot is stale (generated '+(d.generated_at||'unknown')+'). Current usage is unknown; historical rows are excluded from headline totals. #1588 tracks the canonical Basksweep/EPS export.';else if(state.freshness!=='fresh')$('feed-warning').textContent='Feed freshness is unknown. Current usage remains unavailable until a fresh source snapshot is published.';else if(!rows.length)$('feed-warning').textContent=d.sessions.length?'No published rows pass every validation, Basksweep, public-safety, success and pricing-identity gate. Current usage remains unavailable—not zero.':'No session rows are published in this snapshot. Calculator inputs are illustrative, not observed usage. Missing data is not zero.';else $('feed-warning').textContent='Validated, Basksweep-passing and public-safe records contribute to paid-equivalent totals; only records also marked billing_status=VERIFIED_NO_COST count as verified free-tier value.';$('pricedate').textContent=d.pricing_observed_at||'unknown'}
async function init(){try{const r=await fetch('./data/free-tier-value.json',{cache:'no-store'});if(!r.ok)throw Error('HTTP '+r.status);d=await r.json();if(!Array.isArray(d.pricing)||!Array.isArray(d.sessions))throw Error('Invalid schema');headline();comparison();ledger();usageEquivalent();
const p2in=d.pricing.map(x=>({label:x.model,value:x.input_usd_per_million})),p2out=d.pricing.map(x=>({label:x.model,value:x.output_usd_per_million}));
$('p2-charts').innerHTML='<p class="meta">Feed generated '+d.generated_at+(CK.stampState(d.generated_at,Date.now())==='STALE'?' · <span class="pill">STALE</span>':'')+' · list prices observed '+d.pricing_observed_at+' · rendered from this page feed only.</p><h3>Input price (USD per million tokens)</h3>'+CK.bars(p2in)+'<h3>Output price (USD per million tokens)</h3>'+CK.bars(p2out);}catch(e){$('feed-state').textContent='FEED UNAVAILABLE';$('feed-meta').textContent='Public snapshot could not be loaded';$('feed-warning').textContent='Data unavailable; values are not inferred.';$('kpis').textContent='Session values unavailable.';$('sessions').innerHTML='<tr><td colspan="7">Session evidence unavailable.</td></tr>'}}
['in','out','mins','rate','saved','basis'].forEach(id=>$(id).addEventListener('input',comparison));$('search').addEventListener('input',ledger);$('mode').addEventListener('change',ledger);init();
})();
</script></body></html>
```


### tribute/feed-status.js

```javascript
(function (root, factory) {
  var api = factory();
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (root) root.FreeTierFeedStatus = api;
})(typeof window !== "undefined" ? window : null, function () {
  function classify(feed, nowMs, stampState) {
    var freshness = feed && typeof stampState === "function"
      ? stampState(feed.generated_at, nowMs)
      : "unknown";
    var hasRows = !!feed && Array.isArray(feed.sessions) && feed.sessions.length > 0;
    var label;

    if (freshness === "STALE") {
      label = hasRows ? "STALE SESSION SNAPSHOT" : "STALE · NO VALIDATED SESSION FEED";
    } else if (freshness !== "fresh") {
      label = "FRESHNESS UNKNOWN · SESSION FEED UNKNOWN";
    } else {
      label = hasRows ? "SESSION SNAPSHOT CURRENT" : "NO VALIDATED SESSION FEED";
    }

    return { freshness: freshness, hasRows: hasRows, label: label };
  }

  return { classify: classify };
});

```


### tests/pages-6011.test.cjs

```javascript
const test = require('node:test');
const assert = require('node:assert/strict');
const { createLandingMetrics } = require('../js/landing-metrics.js');
const FlywheelRenderer = require('../flywheel/renderer.js');
const FreeTierFeedStatus = require('../tribute/feed-status.js');

function makeDocument() {
  const ids = ['tViews', 'tUniques', 'tRefs', 'tFb', 'tNote'];
  const elements = Object.fromEntries(ids.map(id => [id, { textContent: '', innerHTML: '' }]));
  return { getElementById: id => elements[id], elements };
}

function makeDeps(fetchImpl, overrides = {}) {
  return {
    fetchImpl,
    document: makeDocument(),
    origin: 'https://example.test',
    setTimeoutImpl: overrides.setTimeoutImpl || setTimeout,
    clearTimeoutImpl: overrides.clearTimeoutImpl || clearTimeout,
    AbortControllerImpl: AbortController
  };
}

test('traffic loader uses an origin-rooted no-store URL and renders validated counts', async () => {
  const calls = [];
  const deps = makeDeps(async (url, options) => {
    calls.push({ url, options });
    return {
      ok: true,
      json: async () => ({
        schema: 'traffic-feed/1',
        generated_at: '2026-12-02T07:04:52Z',
        source: 'fixture',
        views: { count: 3, uniques: 2 },
        referrers: []
      })
    };
  });
  const metrics = createLandingMetrics(deps);
  const result = await metrics.loadTraffic();

  assert.equal(result.ok, true);
  assert.equal(calls[0].url, 'https://example.test/data/traffic-feed.json');
  assert.equal(calls[0].options.cache, 'no-store');
  assert.equal(deps.document.elements.tViews.textContent, '3');
  assert.equal(deps.document.elements.tUniques.textContent, '2');
  assert.match(deps.document.elements.tNote.textContent, /2026-12-02/);
});

test('traffic loader exposes a terminal timeout state for a stalled request', async () => {
  const deps = makeDeps(async (_url, options) => {
    if (options.signal.aborted) throw new DOMException('Aborted', 'AbortError');
    return new Promise((_resolve, reject) => {
      options.signal.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')), { once: true });
    });
  }, {
    setTimeoutImpl: callback => { callback(); return 1; },
    clearTimeoutImpl: () => {}
  });
  const metrics = createLandingMetrics(deps);
  const result = await metrics.loadTraffic();

  assert.equal(result.ok, false);
  assert.match(deps.document.elements.tNote.textContent, /timed out after 10 seconds/);
  assert.match(deps.document.elements.tNote.textContent, /Current traffic is unknown/);
});

test('FLY-020 structured activity renders actor, event and JSON body safely', () => {
  const html = FlywheelRenderer.renderActivityLine({
    ts: '2026-12-01T21:44:17Z',
    actor: 'chatgpt-github',
    event: 'registration_payload_ready',
    body: { target: 'kiroween', challenge_id: 31667, safe: '<tag>' }
  });

  assert.match(html, /chatgpt-github/);
  assert.match(html, /registration_payload_ready/);
  assert.match(html, /&quot;challenge_id&quot;:31667/);
  assert.match(html, /&lt;tag&gt;/);
  assert.doesNotMatch(html, /\[object Object\]/);
});

test('FLY-020 renderer retains the legacy from/raw shape', () => {
  const html = FlywheelRenderer.renderActivityLine({ from: 'legacy-actor', raw: 'legacy body' });
  assert.match(html, /legacy-actor/);
  assert.match(html, /legacy body/);
});

test('Free-Tier status marks stale empty snapshots as unknown rather than zero', () => {
  const status = FreeTierFeedStatus.classify(
    { generated_at: '2026-10-23T00:00:00Z', sessions: [] },
    Date.parse('2026-12-08T00:00:00Z'),
    () => 'STALE'
  );
  assert.equal(status.freshness, 'STALE');
  assert.equal(status.hasRows, false);
  assert.equal(status.label, 'STALE · NO VALIDATED SESSION FEED');
});

test('Free-Tier fresh empty snapshots remain unavailable rather than zero', () => {
  const status = FreeTierFeedStatus.classify(
    { generated_at: '2026-12-08T00:00:00Z', sessions: [] },
    Date.parse('2026-12-08T00:00:00Z'),
    () => 'fresh'
  );
  assert.equal(status.label, 'NO VALIDATED SESSION FEED');
});

```
