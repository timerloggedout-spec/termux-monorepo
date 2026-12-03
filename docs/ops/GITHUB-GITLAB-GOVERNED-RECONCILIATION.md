# GitHub ↔ GitLab governed reconciliation

## Authority and scope

GitHub `master` is the canonical promotion spine. GitLab is an external change source to inspect, not an implicitly trusted mirror or a second autonomous writer. This workflow compares **GitHub master SHA ↔ the selected GitLab branch SHA**. A GitHub feature-PR head is not a synchronization baseline.

Workflow: `.github/workflows/gitlab-governed-reconciliation.yml`

## Runtime behavior

- Exposes `workflow_dispatch` for an operator-selected GitLab ref. The Quota Dispatch Tree owns its admission-gated six-hour cadence and dispatches this writer lane.
- Requires the GitHub Actions secret `GITLAB_TOKEN`; if absent, it fails closed rather than silently switching to unauthenticated fetch.
- Validates the requested Git ref and fetches only that branch.
- Classifies the pair as `aligned`, `gitlab-behind`, `gitlab-ahead`, or `diverged`.
- Does nothing when aligned or when GitLab is behind GitHub.
- When GitLab is ahead or histories diverge, attempts an ordinary merge on a uniquely named review branch and opens a normal PR against `master`.
- Stops on merge conflicts. It never force-pushes, resets the canonical branch, writes to GitLab, or auto-merges.
- Reuses an existing reconciliation branch only when ancestry proves it contains both exact source SHAs.
- Records the observed source pair and decision in the Actions summary.

## Credentials

- `GITLAB_TOKEN`: GitHub Actions secret used only for the legacy governed-reconciliation fetch. Keep its value in Actions secret storage; logs, repository files, summaries, artifacts, and comments carry secret names and source-SHA evidence only.
- `OPERATOR_GITLAB_TOKEN`: operator-only credential; never substitute it into routine workflow jobs.
- `GITHUB_ALLOW_GITLAB`: do not assume this name is a token or authorization primitive. If a separate feature-flag is intended, define its boolean semantics and test it independently; it does not replace authentication.
- The workflow uses the default `GITHUB_TOKEN` for branch/PR writes intentionally. GitHub suppresses most recursively triggered workflow runs from this token, which prevents unreviewed GitLab-origin code from immediately fanning out into secret-bearing CI. Consequently, automated PR checks are **not promised**; a trusted operator must inspect the diff and explicitly initiate safe validation before promotion.

The GitHub token is supplied by Actions and is limited by the workflow's declared `contents: write` and `pull-requests: write` permissions. These permissions exist to publish a review branch and PR; no automatic merge is performed.

## Explicit non-goals

This is not bidirectional mirroring, a GitLab push workflow, a CodeRabbit enforcement mechanism, or proof that the GitLab pipeline validates GitHub changes. Review-ownership labels/comments alone do not prevent external agents from writing. Enforced single-writer behavior requires an actual provider-side control or an enforced write gate; until then coordination metadata must be described as advisory.

## Evidence and promotion

Treat every run as an observation bound to the GitHub SHA, GitLab SHA, ref, run ID, and attempt. A successful workflow conclusion is not sufficient by itself: verify the PR/branch or no-op classification in the run summary. Promotion remains a separate human/repository-policy decision.


## RECON INTEL relationship

`RECON INTEL discovery` is a separate read-only, metadata-only path. It produces a SHA-bound lease check and uses the credential order recorded in `.github/agentic/recon-intel-policy.json`:

- Discovery: `RECON_INTEL_GITLAB_READ_TOKEN` → `GITLAB_TOKEN` → `OPERATOR_GITLAB_TOKEN`.
- Manual reconciliation apply: `RECON_INTEL_GITLAB_READ_TOKEN` → `OPERATOR_GITLAB_TOKEN` → `GITLAB_TOKEN`.
- GitHub manual writer: `RECON_INTEL_GITHUB_WRITE_TOKEN` → `github.token`.

The operator token therefore remains a permitted final discovery fallback in the current policy. If the intended security posture reserves it exclusively for operator-initiated writes, revise the discovery precedence and its policy tests after confirming dedicated read-token availability. This is a policy decision; the present code follows the checked-in precedence.

`GITHUB_ALLOW_GITLAB` is absent from the current workflows and policy. The current contract treats it as a possible separately defined feature flag, rather than a credential or authorization mechanism. GitHub reserves the `GITHUB_` prefix for built-in variables and secret/variable names; see [GitHub Actions secrets reference](https://docs.github.com/en/actions/reference/security/secrets). Use a purpose-specific name such as `RECON_INTEL_ENABLED` if a repository variable is ever required.

CodeRabbit branch-changing provider commands are separately gated by `confirm_branch_write=true`, the current PR head SHA, a GitLab SHA, the current policy version, and a matching `RECON INTEL lease` check with the `github-primary` lane. The provider-command workflow and its regression test enforce this boundary.
