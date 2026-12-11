# 3rdCore Research_Project_Template — documented architecture

**Scope:** Source research on the registered upstream only; not a recommendation to adopt it. The registered role `lightning_hydra_wandb` was treated as a locator, not evidence.

## Findings

1. **The README frames this as a Python deep-learning research starter with several cooperating quality/research tools.** It lists PyTorch Lightning, Hydra, pre-commit, unit testing, Weights & Biases experiment tracking, and GitHub Actions CI; additional utilities include a plotting notebook that pulls directly from a W&B project and a VS Code debugger config. **Evidence:** “Tools Overview” and introductory feature lists. [README — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/). **Bounded implication:** when assessing Looper/MonoRepo fit, compare whether Looper can represent/configure this kind of multi-tool research project and its artifacts; the page does not document Looper integration.

2. **The README assigns distinct responsibilities to Lightning modules and a training entry point.** It describes `src/model.py` as the `LightningModule` model/forward implementation; `src/dataset.py` as datasets and `LightningDataModule`; `src/task.py` as global forward/loss/train/evaluation/metrics and optional callbacks; and `src/train.py` as loading config, instantiating components, training, and saving logs/outputs. **Evidence:** “PyTorch Lightning” subsection. [README — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/). **Bounded implication:** this gives MonoRepo evaluation a concrete example of a research-code module boundary and orchestration entry point to compare against; it does not establish direct compatibility.

3. **Hydra config is presented as the experiment-configuration and launch interface, with optional multirun and Slurm launcher support.** The README identifies `configs/train.yaml`, parameter overrides on `python train.py`, Hydra `--multirun` for parallel jobs, and says the default Slurm launcher config uses Hydra’s Submitit plugin. **Evidence:** “Hydra Configuration” and “Usage” sections. [README — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/). **Bounded implication:** evaluation can check whether Looper’s workflow model handles parameterized/multi-run experiments and external schedulers; no Looper handoff or execution wiring is documented here.

4. **The checked-in training config specifies a W&B logger and basic trainer defaults while leaving key project components to be supplied.** `configs/train.yaml` targets `lightning.pytorch.loggers.WandbLogger`, leaves `entity` and `project` blank, derives a timestamped run name, sets `save_dir: logs/`, `offline: False`, and has `datamodule`, `task`, and `callbacks` null with a comment to overwrite with a class and attributes. Trainer defaults include 10 epochs and logging every step. **Evidence:** actual YAML contents. [configs/train.yaml — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/blob/main/configs/train.yaml). **Bounded implication:** this is an example of config-driven logger selection plus intentionally incomplete project-specific wiring; it is not evidence that a working W&B account or production pipeline is present.

5. **The repository includes push-triggered GitHub Actions for pytest and pre-commit, and the test workflow uses Ubuntu/Python 3.11.2.** `tests.yml` checks out code, sets up Python 3.11.2, installs `requirements.txt`, and runs `pytest`; the README also states pre-commit hooks run locally and in CI. **Evidence:** workflow file and README. [tests.yml — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/blob/main/.github/workflows/tests.yml); [README — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/). **Bounded implication:** this can inform comparison of repository-level quality gates and test execution in MonoRepo; it documents GitHub-hosted Ubuntu CI, not Android/Termux validation.

## Meaningful unknowns / limits

- The reviewed sources do not explicitly mention Looper, Termux, Android, MonoRepo integration, or deployment/production wiring.
- The README calls out a Slurm launcher configuration, but its content and actual runtime behavior were not inspected or validated; no jobs were run.
- The docs do not establish that the blank W&B fields are configured, that the plotting notebook is currently functional, or that every described component is end-to-end tested.
- No upstream code was installed, cloned, or executed; this note reports documented source details only.

## Sources opened/read

- [README — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/)
- [configs/train.yaml — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/blob/main/configs/train.yaml)
- [.github/workflows — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/tree/main/.github/workflows)
- [tests.yml — 3rdCore/Research_Project_Template](https://github.com/3rdCore/Research_Project_Template/blob/main/.github/workflows/tests.yml)
