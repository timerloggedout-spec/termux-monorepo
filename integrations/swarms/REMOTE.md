# Remote offline validation (THUB-016)

This workflow lets you use GitHub-hosted runners as a remote **offline contract-test** environment when controlling the repository from Termux. Scope: contract tests only. User tasks, model/provider calls, optional Swarms SDK installation, PR writes/merges, and deployments are EXCLUDED. The manual run uses fixed synthetic workflow and source-planning fixtures only.

## Before dispatching

The workflow must already exist on the repository's default branch for GitHub to offer its `workflow_dispatch` trigger. Make a PR containing this workflow and merge it through the repository's normal process first; the workflow leaves PR merging to the repository’s normal process. Once merged, dispatch it on the default branch:

```sh
gh workflow run swarms-validation.yml --ref master
gh run list --workflow swarms-validation.yml --limit 5
gh run watch
```

The repository default branch is `master`. Check run logs with `gh run view RUN_ID --log`. Termux needs the GitHub CLI authenticated with permission to dispatch workflows; keep credentials and task text out of command arguments.

## What runs automatically

Pull requests and pushes that change Swarms source, scripts, integration files, matching tests, or this workflow trigger path-filtered checks. PR runs validate the PR commit through GitHub Actions; manual dispatch runs on the default branch and has a separate trigger path. CI installs only pinned pytest, PyYAML and uvicorn for tests, runs `tests/test_swarms*.py`, and invokes the fixed offline CLI dry-run and research-plan fixture. The existing optional SDK test skips when the SDK is unavailable; this CI omits SDK installation; after a skip, SDK execution status is UNVERIFIED. A separate bounded Rust job runs `cargo test --locked` and may download Cargo dependencies; it makes zero model calls.

## WorkSpaces / Codespaces

In a GitHub Codespace, check out the repository branch containing the workflow and use the same `gh workflow run` / `gh run` commands in the terminal. GitHub Actions jobs run on GitHub-hosted runners outside the Workspace/Codespace. The workflow is an Actions remote runner option; Workspace CLI integration, scheduler, always-on process, and remote Swarms service: OUT OF SCOPE. Local validation from a checked-out repository is:

```sh
python3 -m pytest -q tests/test_swarms*.py
python3 scripts/swarms/run.py --task 'Synthetic offline validation fixture'
```

Actions and Codespaces availability depends on quotas, billing, organization policy, and repository settings; free access is UNVERIFIED. The workflow grants only `contents: read`, persists zero checkout credentials, has bounded timeouts, and has zero user-defined dispatch inputs. It validates contracts only; authorization, promotion, merging, and deployment remain OUT OF SCOPE.
