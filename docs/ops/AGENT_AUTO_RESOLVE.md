# Agent auto-resolve and Linear feedback rollups

**Agent:** [Grok](https://x.com/grok)

Workflows on the **default branch `master`** so review events are handled as soon as they arrive.

| Event | Action |
|-------|--------|
| Eligible CodeRabbit / Devin / Copilot / other bot review or review comment | GHA records the event as a GitHub issue labeled `linear-feedback-pending`, then appends it as an idempotent comment to the PR's Linear rollup. |
| Pull request closed as merged | GHA completes only a newly integration-managed Linear rollup for that PR. |
| Six-hour schedule or manual dispatch | GHA retries open queue records and reconciles merged managed rollups. |
| Bot review feedback | `agent-review-auto-jules` posts the existing `@jules` Auto-resolve relay (20-minute debounce). |
| CodeRabbit | `.coderabbit.yaml` autofix enabled. |

## Linear capacity and rotation

The worker counts every non-archived issue across the Linear workspace, including issues outside the configured team. It creates a new rollup only while the workspace has fewer than 250 non-archived issues. Feedback events persist first in GitHub, so a full cap leaves a recoverable queue record for later delivery.

A rollup is integration-managed only when its description has the `cue-linear-feedback-rollup:v1` marker. After its PR is verified as merged, the worker can move that managed issue into a completed state. When capacity is needed, it archives only managed leaf rollups that are both completed and linked to a merged PR; issues with sub-issues stay outside the rotation. Unmarked legacy issues retain their current status and archive state. For an existing same-PR legacy rollup, the worker may append feedback comments while preserving its status and leaving the rollup unmarked.

The initial read-only audit found at least 251 non-archived workspace issues and zero eligible completed `agent-feedback` items. Preserve every legacy issue as-is; queue a new managed rollup until an owner-approved legacy change frees a slot or a completed managed rollup becomes eligible for rotation. The worker retains each event and retries it on subsequent runs.

## Access and operation

Required GitHub permissions are `contents: read`, `issues: write`, and `pull-requests: read`; the Linear API key is supplied as `LINEAR_API_KEY`. The queue is stored in GitHub issues under `linear-feedback-pending`, separately from the Linear issue cap. The drain job is serialized, and its open queue records remain the source of truth if GitHub replaces a pending worker run.

Secrets: `LINEAR_API_KEY` (Linear rollups); optional `JULES_API_KEY` (Jules API path).

Signed-off-by: Grok <grok@x.ai>
