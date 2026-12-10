# ITEMS — linear-feedback-issue-rotation

| ID | State | Scope | Acceptance evidence |
|---|---|---|---|
| LFR-001 | done | Evaluate the current workflow and verify Linear Free-cap semantics and live workspace headroom. | Existing workflow source, official Linear docs, Linear MCP workspace and issue-list results captured in `source.md`. |
| LFR-002 | done | Rewrite intake as one reusable rollup per PR; append idempotent feedback comments; count the workspace-wide 250 non-archived issues; archive only integration-managed completed leaf rollups from merged PRs; preserve capacity-blocked events in a GitHub queue. | Focused integration and companion contract tests pass; actionlint, repository gate, and smoke gate pass; legacy issue states remain unchanged. |
| LFR-003 | done | Run focused tests, workflow YAML validation, proposal registry validation, and repository gates on the candidate branch. | 12 focused tests passed; actionlint and YAML parse passed; proposal registry validator passed; repo gate passed against `origin/master`; Termux smoke `--light` passed; `git diff --check` passed. |
| LFR-004 | owner-review | Review legacy Triage feedback items for any specific close/archive actions that could restore initial capacity. | Owner selects exact issue IDs and intended states before any Linear mutation. |
