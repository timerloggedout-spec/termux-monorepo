# yp-edu/research-project-template: documented architecture

Scope: source research on the upstream's documented workflow, not a recommendation to adopt it. The registered `kiss_agent_ready` role is treated only as a locator; findings below come from the opened upstream pages.

## Findings

1. **The repository describes itself as a KISS research template built for agents and organizes reusable code separately from experiment entrypoints and configs.** The README says `src/` holds reusable Python package code, `scripts/` independent experiment entrypoints, and `configs/` one config folder per script. **Implication:** this offers a concrete separation-of-concerns comparison point when evaluating Looper's project/task boundaries; it does not establish interoperability. [README — Research Project Template](https://github.com/yp-edu/research-project-template/)

2. **Its documented research workflow spans literature exploration, planning, status reporting, result recording, claim review, and paper promotion.** The README enumerates these as named workflows; result recording explicitly includes provenance, results, limitations, conclusions, and resulting claims or decisions. **Implication:** Looper evaluation can ask whether a proposed workflow needs to preserve evidence and research-state transitions across these stages, rather than treating execution alone as the workflow. This is an evaluation lens, not evidence Looper supports them. [README — Research Project Template](https://github.com/yp-edu/research-project-template/)

3. **The documentation is framed as project memory, with dashboard/index files linking dedicated notes and generated artifacts kept separately.** `docs/AGENTS.md` calls `docs/` project memory for questions, claims, decisions, reviews, literature, plans and conclusions; category READMEs act as dashboards, and detailed notes use dated filenames. It says generated artifacts, including logs/checkpoints/figures/exports, stay in `results/`. **Implication:** useful criteria for assessing Looper's traceability, discoverability, and artifact separation; no direct Looper integration is documented. [docs/AGENTS.md — Documentation Guidance](https://github.com/yp-edu/research-project-template/blob/main/docs/AGENTS.md)

4. **The repository documents command-line experiment and Slurm launch recipes, while its CI checks a limited Python/test matrix.** README examples use `uv run -m scripts.<experiment> --config-name <config>`, `just run`, and `just launch-all --dry-run` with customized Slurm templates. CI runs on GitHub-hosted `ubuntu-latest`, tests Python 3.11–3.13, and invokes `just checks`, `just test-assets`, and `just tests`. **Implication:** these are observable workflow and validation surfaces for comparison with Looper; they do not establish Termux/Android support or Looper production wiring. [README — Research Project Template](https://github.com/yp-edu/research-project-template/); [.github/workflows/ci.yml — CI](https://github.com/yp-edu/research-project-template/blob/main/.github/workflows/ci.yml)

## Meaningful unknowns

- The opened sources do not describe Looper, Termux MonoRepo, or a connector between them; compatibility and production wiring remain unestablished.
- No opened source documents Android or Termux support, mobile execution, or testing on those platforms.
- The README documents workflow names and commands, but these pages alone do not demonstrate runtime behavior or the completeness of every workflow implementation.
