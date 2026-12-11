# opencode-research-papers — Looper fit research

## Findings

1. **It exposes an AI-callable OpenCode plugin tool, not a user-invoked slash command.** README says it adds `research_papers`, which the AI calls in response to natural-language requests, and documents registration via the `plugin` list in `opencode.json` followed by restart. **Source:** [saim-x/opencode-research-papers — GitHub repository README](https://github.com/saim-x/opencode-research-papers/). **Bounded implication:** Looper/MonoRepo evaluation could compare a tool-registration + AI-invocation pattern against its own extension and interaction model; this does not establish compatibility or production wiring.

2. **The search workflow is multi-source with filter-dependent routing and source fallback.** README documents arXiv and OpenAlex, auto routing, merged results, and fallback on source failure/rate limiting. `src/tools/research_papers.ts` implements parallel requests when both sources are selected, then date filtering, optional strict filtering, merge/deduplication, result limiting, and warnings. **Sources:** [README](https://github.com/saim-x/opencode-research-papers/); [src/tools/research_papers.ts](https://github.com/saim-x/opencode-research-papers/blob/main/src/tools/research_papers.ts). **Bounded implication:** These are useful evaluation dimensions for Looper workflows that aggregate independent providers: routing policy, graceful partial results, and observable source-specific failures. No claim is made that Looper has equivalent provider abstractions.

3. **The tool’s inputs and outputs are explicitly structured around search constraints and readable result metadata.** The source declares query, source, filter (`latest`, `trending`, `top_cited`), result count, date range, and strict-mode arguments; the README describes Markdown results with paper title, authors, date, PDF link, abstract, and citation count where available. **Sources:** [src/tools/research_papers.ts](https://github.com/saim-x/opencode-research-papers/blob/main/src/tools/research_papers.ts); [README](https://github.com/saim-x/opencode-research-papers/). **Bounded implication:** MonoRepo evaluation may consider typed input contracts and human-readable, provenance-aware outputs as comparison criteria; this is not evidence of Looper API compatibility.

4. **OpenCode 2.0 plugin API compatibility is an acknowledged open question in the upstream repository.** Its open issue is titled “V2 Plugin API compatibility (OpenCode 2.0).” **Source:** [Issues · saim-x/opencode-research-papers](https://github.com/saim-x/opencode-research-papers/issues). **Bounded implication:** Even within its target host, compatibility should be independently checked before treating the plugin architecture as a stable precedent; the issue does not establish whether the concern was resolved elsewhere.

## Meaningful unknowns

- The reviewed upstream pages do not document Android or Termux support, nor any direct integration with Looper or Termux MonoRepo.
- The README and inspected tool source describe plugin behavior, but do not establish how Looper production wiring, deployment, or runtime supervision would work.
- The issues index identifies an OpenCode 2.0 compatibility concern; its present resolution/status and the exact affected API behavior are not established by the inspected page.
