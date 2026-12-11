# jdingel/projecttemplate — research/workflow architecture

**ID:** `research.jdingel-projecttemplate`\
**Slot:** `jdingel-projecttemplate`\
**Project:** `jdingel/projecttemplate`\
**Registered role:** `task_based_research_logbook`\
**Upstream:** https://github.com/jdingel/projecttemplate/

This note records documented upstream facts and bounded evaluation lenses; it is not a recommendation to adopt the template or evidence of Looper integration.

## Findings

1. **Task-oriented project organization connects code, automation, version history, and collaboration.** The README describes code organization/execution/tracking, collaboration, and computing as research infrastructure; it says projects are organized as tasks, task execution automated via `make`, code tracked with Git, and collaboration handled through task assignments, pull requests, and logbook entries sharing designs/results. **Source:** [jdingel/projecttemplate — README](https://github.com/jdingel/projecttemplate/). **Looper/MonoRepo implication (inference):** This is a useful comparison lens for whether Looper can represent task boundaries, their execution, and associated collaboration/history; it does not establish Looper support for any of these.

2. **The template states explicit workflow evaluation criteria.** README lists replicability from raw data, portability to a fresh computer, modularity around task inputs, dependency ordering after data updates, and history of relevant code changes/authors. **Source:** [jdingel/projecttemplate — README](https://github.com/jdingel/projecttemplate/). **Looper/MonoRepo implication (inference):** These criteria can inform an evaluation checklist, especially dependency visibility and reproducibility; the README does not assess Looper or Termux MonoRepo against them.

3. **A documented task review process uses per-task branches and Makefiles, explanatory task readmes, pull-request discussion, and squash merges.** The code-review logbook entry further says reviewers generate a task-flow branch-diff graph, remove/rebuild relevant task inputs/outputs, compare regenerated reports/outputs, and compile paper/slides/logbook. **Source:** [jdingel/projecttemplate — `logbook/entries/codereview.tex`](https://github.com/jdingel/projecttemplate/blob/master/logbook/entries/codereview.tex). **Looper/MonoRepo implication (inference):** These practices suggest concrete reviewability dimensions to examine—task-level rebuildability, change-impact visibility, and output comparison—not evidence Looper already provides them.

4. **Makefile validation is automated in GitHub Actions on selected pull-request events, with manual dispatch also available.** The workflow runs on `ubuntu-latest`, checks out the repository, and invokes `bash check_makefiles.sh` from `tasks/actions_scripts/code`; manual dispatch accepts an optional tasks input. **Source:** [jdingel/projecttemplate — `check_makefiles.yml`](https://github.com/jdingel/projecttemplate/blob/main/.github/workflows/check_makefiles.yml). **Looper/MonoRepo implication (inference):** CI enforcement of task workflow conventions is a possible evaluation dimension; this is GitHub Actions configuration and says nothing about Looper wiring or Termux execution.

## Meaningful unknowns / limits

- These sources do not document Looper, Termux, Android compatibility, or production integration with Termux MonoRepo.
- The README explicitly assumes Unix/Linux/MacOSX; it does not explicitly name Android or Termux.
- The sources describe the upstream template’s intended/documented workflow, not independent validation of portability or reproducibility in another environment.
- No inference is made about Looper compatibility, adoption, or capabilities beyond the documented patterns above.

## Sources opened/read

- [jdingel/projecttemplate — GitHub repository / README](https://github.com/jdingel/projecttemplate/)
- [jdingel/projecttemplate — `logbook/entries/codereview.tex`](https://github.com/jdingel/projecttemplate/blob/master/logbook/entries/codereview.tex)
- [jdingel/projecttemplate — `.github/workflows/check_makefiles.yml`](https://github.com/jdingel/projecttemplate/blob/main/.github/workflows/check_makefiles.yml)
