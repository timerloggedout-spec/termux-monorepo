# Cactus Needle (research.cactus-needle)

**Scope:** Source research on documented upstream architecture/workflows; not a recommendation to adopt. Registered upstream: https://github.com/cactus-compute/needle

## Findings

1. **The registered upstream now acts as a migration pointer.** Its entire `main` README states “Cactus Needle has moved” and directs readers to `cactus-compute/cactus` for code, docs, releases, and issues. **Source:** [README.md](https://github.com/cactus-compute/needle/blob/main/README.md). **Bounded Looper implication:** Treat the repository’s present README as evidence of project relocation, not as proof of current source behavior or integration; current project documentation is the next place to inspect.

2. **Current documented API separates proposal from execution, with an optional managed tool loop.** The official Python reference describes `complete()` as a one-turn interface where the caller executes calls and submits results on the next turn, while `run()` executes decorated functions, feeds JSON results back, and stops on a response or step limit. It says arguments are constrained by tool schemas and no free-text fallback is generated. **Source:** [Needle Python Docs](https://cactuscompute.com/blog/needle-python-docs), sections “API,” “The loop,” and “The contract.” **Bounded implication:** These are useful comparison dimensions for evaluating Looper’s control boundaries, tool-result handoff, and refusal behavior; they do not establish that Looper can call or host this API.

3. **The documented local customization path is a model-training/export workflow, not a general workflow orchestrator.** The official fine-tuning guide documents JSONL examples, local LoRA fine-tuning, then `cactus build` to merge/export a `.cact` model; it contrasts this with a hosted platform fine-tuning path. Local training leaves the confidence head untouched, while the platform path trains it. **Source:** [Fine-tune Needle](https://cactuscompute.com/blog/finetuning-needle), sections “Two ways to fine-tune,” “Data,” and “Train, build, run.” **Bounded implication:** Looper evaluation could distinguish model preparation/customization workflows from runtime orchestration; these pages do not show Looper-compatible interfaces or production wiring.

4. **Current project docs describe local inference and separately bounded platform targets, but do not document Termux support.** The official destination README says the package downloads/caches its engine and weights on first use, inference runs locally, and the package supports Python 3.9+; it separately names Apple Silicon/macOS requirements for the MLX path. **Source:** [cactus-compute/cactus repository README](https://github.com/cactus-compute/cactus). **Bounded implication:** These deployment/runtime statements may inform an evaluation checklist (bootstrap, local execution, platform-specific paths), but cannot be extrapolated to Android/Termux or Looper compatibility.

## Meaningful unknowns

- The registered Needle README contains no architecture/workflow details beyond the move notice; source-file fetch did not yield readable content in this research session.
- The official pages read describe Cactus/Needle 3, the successor project; they do not establish that every detail applies to historical commits of `cactus-compute/needle`.
- No reviewed source documents Looper integration, Termux/Android support, or production wiring into Termux MonoRepo.
