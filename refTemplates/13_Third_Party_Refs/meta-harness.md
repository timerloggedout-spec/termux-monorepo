# Meta-Harness — refTemplates entry (harness evolution around a frozen model)

- **What:** An automated loop that evolves the **harness only** — code, tool definitions, prompts — around a **frozen** model, instead of training the model. Presented by Joel Niklaus in the Hugging Face video "Don't Train the Model, Evolve the Harness" (2026-12-07, 958s): https://www.youtube.com/watch?v=yZS9o1nhwBw
- **Sources (verified live 2026-12-08, HTTP 200):**
  - Paper: arXiv 2603.28052 — https://arxiv.org/abs/2603.28052 (citation: `refTemplates/17_Papers/citations/arxiv-2603-28052.json`)
  - HF Space (harness optimization demo): https://huggingface.co/spaces/joelniklaus/harness-optimization
  - Project page: https://yoonholee.com/meta-harness/
  - Framing essay — The Mismanaged Geniuses Hypothesis: https://alexzhang13.github.io/blog/2026/mgh/
  - Benchmark: Harvey's Legal Agent Benchmark — https://harvey.ai/blog/introducing-harveys-legal-agent-benchmark · LAB-AA leaderboard: https://artificialanalysis.ai/evaluations/harvey-lab-aa
- **Claim of record (research claim, NOT fleet-verified):** with the model frozen (DeepSeek V4 Pro), harness evolution alone lifts Harvey LAB all-pass from 0% to closed-frontier level. The Mismanaged Geniuses Hypothesis frames the mechanism: model capability is under-realized when the surrounding harness mismanages it.
- **Transcript:** extracted locally (765 lines, deduped) — video export package held seat-side; this entry is the in-repo record.
- **Status (QUE #5591 standing mandate):** INTAKE ONLY — reference + inspection, never a dependency. Adoption, if any, is a separate DoE-scored leg.

## Fit with the fleet

- **Harness = tournament surface:** under the fleet doctrine everything is in the tournament — endpoints, arms, templates, cadences — and the harness (prompts, tool definitions, dispatch code) is one of those surfaces. Meta-Harness is an automated way to run that surface's evolution instead of hand-tuning it.
- **Candidate DoE generation:** the Meta-Harness loop is filed as a candidate harness-evolution arm/generation — it enters only via the scored path (DoE countersign), same gate as scoring generations on QUE #5646. Intake adopts nothing.
- **Verification theme:** pairs with the FantasticML intake (`fantastic-ml-benchmark.md`, this directory) — both turn on trustworthy verification as the bottleneck: FantasticML measures agents against expert-verified tasks; a harness-evolution loop is only as good as the benchmark harness it optimizes against (Harvey LAB here). An evolution loop pointed at a weak verifier optimizes the proxy, not the work.
