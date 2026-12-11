# buoyancy99/research-template — Looper/MonoRepo fit research

**Registered locator:** `research.buoyancy99-research-template` / `buoyancy99/research-template`\
**Upstream:** https://github.com/buoyancy99/research-template\
**Scope:** Source-backed description of the upstream's documented research/workflow architecture. This is not a recommendation to adopt it.

## Findings

1. **The template separates algorithm, dataset, and experiment definitions, with corresponding YAML configuration groups.** Its README directs contributors to add code under `algorithms`, `datasets`, and `experiments`, add configs under `configurations/algorithm`, `configurations/dataset`, and `configurations/experiment`, and select these components through configuration. **Source:** [README.md](https://github.com/buoyancy99/research-template/blob/main/README.md), especially “Modify for your own project.” **Bounded implication:** This is a concrete example to compare against Looper/MonoRepo’s organization of research components and configuration boundaries; it does not establish that Looper can consume these artifacts.

2. **Algorithm code owns the model/training loop; experiment code generally registers algorithms and datasets and exposes task methods.** The README states a training step is defined in algorithms, not experiments, and describes experiments as usually short registrations; it also documents selecting experiment tasks such as training, validation, test, or custom methods. **Source:** [README.md](https://github.com/buoyancy99/research-template/blob/main/README.md), “Modify for your own project” and “Load a checkpoint to eval.” **Bounded implication:** Evaluation of Looper could ask whether its workflow model distinguishes reusable algorithm behavior from experiment orchestration and task selection. The docs do not describe Looper integration or a shared task protocol.

3. **Algorithms are configuration-driven components and are explicitly not intended as standalone execution entrypoints.** The algorithms guide says algorithm classes receive a `DictConfig`, can be configured through YAML or Hydra CLI overrides, and `.py` files in `algorithms` should not be run directly; tests/debug scripts and launches belong elsewhere. **Source:** [algorithms/README.md](https://github.com/buoyancy99/research-template/blob/main/algorithms/README.md), “algorithms.” **Bounded implication:** This suggests a useful evaluation dimension for Looper: whether it can orchestrate configured components through designated experiment entrypoints rather than treating each component as an executable. No Looper compatibility follows from this pattern.

4. **The documented launcher supports command-line composition/overrides and optional Slurm submission; experiment state/logging uses Weights & Biases.** The README documents `python -m main` with named algorithm/experiment/dataset configs, Hydra overrides, Slurm cluster YAMLs, and W&B logging/checkpoint resume; it lists distributed training and sweeps in its feature table. **Source:** [README.md](https://github.com/buoyancy99/research-template/blob/main/README.md), “Infra instructions,” “Pass in arguments,” “Resume a checkpoint & logging,” and “Add slurm clusters.” **Bounded implication:** These are workflow features to use as comparison questions when evaluating Looper’s orchestration surface and external-service assumptions. The README does not establish that the capabilities work in Termux/Android or that Looper can operate the launcher, Slurm, or W&B path.

## Meaningful unknowns

- The inspected documentation does not describe Looper, Termux, Android, or compatibility with MonoRepo.
- These pages do not verify the README’s feature claims against running infrastructure; no code was installed, cloned, or executed.
- The docs do not establish production wiring, portability beyond the stated Python/Conda setup and cluster examples, or the current maintenance/status of the listed workflow features.

## Sources opened/read

- [README.md — buoyancy99/research-template](https://github.com/buoyancy99/research-template/blob/main/README.md)
- [algorithms/README.md — buoyancy99/research-template](https://github.com/buoyancy99/research-template/blob/main/algorithms/README.md)
