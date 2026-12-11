# seunghyukoh/research-template — Looper fit research

Upstream: [seunghyukoh/research-template](https://github.com/seunghyukoh/research-template)

## Findings

1. **Documented architecture is a Python research workspace with explicit packages.** The README describes a UV workspace monorepo: root research code/shared dependencies, `packages/lm-eval` as a local submodule package, and `packages/sft` for training; it says new packages can be added via workspace membership and `uv sync`. [README — seunghyukoh/research-template](https://github.com/seunghyukoh/research-template). **Bounded implication:** useful comparison evidence for Looper evaluation of package/workspace boundaries and how research-specific modules are composed; does not establish that Looper can integrate with or run this layout.

2. **Setup is designed as a guided, agent-mediated project customization flow.** `SETUP.md` prescribes gathering/confirming project details, editing project context/env/metadata/README, initializing submodules, installing dependencies, and reporting completion; it explicitly warns not to guess and preserves API-key placeholders. [SETUP.md — Setup Guide](https://raw.githubusercontent.com/seunghyukoh/research-template/main/SETUP.md). **Bounded implication:** can inform evaluation of Looper’s setup guidance, human confirmation points, and safe handling of secrets, without implying Looper’s workflow implements these steps.

3. **Evaluation and training are represented as separate packages/workflows.** README lists an SFT training package (LoRA/full fine-tuning) and documents `lm_eval` commands including a GPT-2/HellaSwag demo and configurable task/model/output arguments. [README — seunghyukoh/research-template](https://github.com/seunghyukoh/research-template). **Bounded implication:** offers concrete categories to test when assessing Looper’s fit for research workflows (training vs. benchmark evaluation); source does not document Looper hooks or interoperability.

4. **The root configuration makes runtime and test assumptions explicit.** `pyproject.toml` sets Python `>=3.12`, declares `lm-eval` from `packages/lm-eval` and editable workspace `sft`, and configures pytest markers for slow and integration tests. [pyproject.toml — research-template](https://raw.githubusercontent.com/seunghyukoh/research-template/main/pyproject.toml). **Bounded implication:** these are potential constraints/checkpoints for a Looper fit assessment; they are not evidence of Android/Termux support or compatibility.

## Meaningful unknowns

- The reviewed pages do not document Looper integration, production wiring, or direct compatibility.
- They do not establish Android or Termux support; the Python/container/GPU instructions should not be read as such.
- The pages describe intended setup and architecture, not independently verified execution or operational outcomes.
- This review does not establish the completeness or current behavior of every workflow, package, or agent configuration in the repository.
