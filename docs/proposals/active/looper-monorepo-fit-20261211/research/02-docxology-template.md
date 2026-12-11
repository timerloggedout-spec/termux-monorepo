# docxology/template — workflow architecture research

**Scope:** Source research for evaluating Looper's fit with Termux MonoRepo. The registered role (`reproducible_monorepo_pipeline`) is only a locator, not evidence. This note reports upstream-documented facts and bounded evaluation implications; it is not an adoption recommendation.

## Findings

1. **The README documents a two-layer layout: generic infrastructure and project-specific exemplars.** It places reusable build/validation/rendering/publishing code in root `infrastructure/` with generic `scripts/` and infra tests; research code, its tests/scripts, manuscript Markdown and `config.yaml` live under `projects/<name>/`. The README also summarizes source/manuscript/config flowing through a pipeline to project outputs. **Bounded implication:** this is a useful comparison point for asking whether Looper cleanly separates shared tooling from repo-specific work, but it says nothing about compatibility with Looper or Termux. Source: [README.md](https://github.com/docxology/template/blob/main/README.md).

2. **The architecture guide specifies dependency direction and thin project orchestrators.** It permits Layer 2 project code to import Layer 1 infrastructure and forbids Layer 1 importing project-specific code; it describes project scripts as orchestrators and identifies infrastructure as build/validation/document-management. **Bounded implication:** MonoRepo evaluation can check for similarly explicit dependency boundaries and whether orchestration is kept separate from reusable logic; this pattern alone does not establish that Looper supports the same structure. Source: [Two-Layer Architecture Guide](https://github.com/docxology/template/blob/main/docs/architecture/two-layer-architecture.md).

3. **The README describes a declared staged pipeline, with optional stages beyond its core path.** The core path is Setup → Tests → Analysis → Render → Validate → Copy, with optional LLM Review and LLM Translations; it also names numbered stage scripts and an `execute_pipeline.py` entry point. **Bounded implication:** this offers a concrete reference for evaluating Looper's stage sequencing, optionality, and output flow, but does not document Looper integration or any actual Looper execution. Source: [README.md](https://github.com/docxology/template/blob/main/README.md).

4. **The workflow guide distinguishes fast functional CI from manual hardening and coverage workflows.** It says `ci.yml` runs on main pushes, PRs and manual dispatch with lint/types, guards, pipeline smoke, wheel build, focused tests and a CI Gate; it explicitly says these checks are not a full-suite coverage or native acceptance claim. More exhaustive hardening is manual-only, and coverage has a separate workflow. **Bounded implication:** evaluation could compare Looper's evidence/verification expectations with these separate CI lanes and their stated limits rather than treating a green functional gate as comprehensive acceptance. This is upstream documentation, not proof of Looper's CI capabilities. Source: [`.github/workflows/AGENTS.md`](https://github.com/docxology/template/blob/main/.github/workflows/AGENTS.md).

## Meaningful unknowns

- These pages do not establish direct Looper compatibility, production wiring into Looper, Android or Termux support, or whether any documented workflows have been run in a Looper environment.
- This research did not inspect runtime behavior or source implementation, and does not validate that the documentation matches current behavior. The CI guide itself cautions that fast functional checks do not constitute full-suite coverage or native acceptance.
- No claim is made that any specific upstream mechanism is suitable for MonoRepo without a separate requirements and implementation review.

## Sources opened/read

- [README.md — docxology/template](https://github.com/docxology/template/blob/main/README.md)
- [Two-Layer Architecture Guide — docxology/template](https://github.com/docxology/template/blob/main/docs/architecture/two-layer-architecture.md)
- [`.github/workflows/AGENTS.md` — docxology/template](https://github.com/docxology/template/blob/main/.github/workflows/AGENTS.md)
