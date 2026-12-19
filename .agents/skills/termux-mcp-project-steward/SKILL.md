---
name: termux-mcp-project-steward
description: Operate a constrained Android Termux agentic hub alongside GitHub repository projects for health checks, PR/issue stewardship, lean worktrees, device resource triage, tunnel-aware MCP operations, and safe project status reporting.
---

# Termux MCP Project Steward

Use this skill to steward a GitHub project through a connected Android Termux MCP while preserving device capacity and repository integrity.

## Operating modes

- **Read-only default:** inspect device health, tunnel availability, Git state, branches, GitHub PRs/issues/checks, and project metadata.
- **Apply mode:** require an explicit request for each repository or device mutation; state intended writes before execution.
- **Human approval:** route merges, closures, deletions, force-pushes, credential rotation/revocation, swap changes, cache clearing, service restarts, and scheduled jobs through the applicable owner approval.
- **Report artifacts:** write a report only when the user requests the report.

## Preflight

1. Confirm the Termux MCP connection and call `get_device_info`.
2. Verify that the returned device identity describes Android Termux.
3. Inspect the MCP tunnel/SSH route when the task requires it. Treat reverse-tunnel endpoints as temporary operational state.
4. Locate the target repository root and run the tracked resource snapshot:

```sh
./scripts/termux-resource-snapshot.sh
```

5. Record the pressure level and relevant figures: available memory, free swap, storage use, and top-process summary.
6. At storage use of 95% or higher, hold nonessential cloning, package installation, cache creation, and artifact generation; prepare a concise report and request remediation approval.

Keep endpoint addresses, ports, host keys, private keys, and tokens in approved local/secret storage. Record secret names and provenance only.

## Lean repository discipline

- Treat the main Termux home checkout as potentially dirty.
- Create a separate Git worktree outside the home checkout for edits.
- Keep MCP source checkouts, virtual environments, caches, models, exported sessions, local tunnel state, and generated logs outside tracked worktrees.
- Add source, concise documentation, and small deterministic scripts to Git.
- Use a submodule only when the repository must pin and build a reviewed external source dependency.
- Before committing, run `git diff --check`, the smallest relevant test, and `git status --short` in the isolated worktree.

## Daily stewardship workflow

In read-only mode, collect evidence in this order:

1. **Device health:** run the resource snapshot and classify `OK`, `PRESSURE`, or a critical blocker.
2. **Repository state:** identify the target base branch, active worktrees, tracked changes, and oversized/untracked artifacts.
3. **GitHub project state:** review open PRs, requested reviews, failed checks, relevant issues, and stale branches/worktrees.
4. **Prioritization:** propose at most five actions, ordered by risk and unblock value.
5. **Output:** use [the daily stewardship report template](templates/daily-stewardship-report.md).

Keep reporting scoped to the target repository. Summarize unrelated personal files only when directly relevant to the requested task.

## Local resource sentinel

Use [the local resource sentinel template](templates/local-resource-sentinel.sh) as an on-device scheduled payload. It invokes the tracked snapshot and sends a Termux notification only when the result is `PRESSURE`.

Invoke the template with `sh <template-path>` or set its executable permission when installing a direct job payload. Choose a conservative six-hour cadence when scheduling is explicitly requested and battery conditions permit. Inspect pending jobs before replacing one. Use the Android job scheduler for deterministic resource checks; keep AI recurring tasks for repository/project stewardship.

## Daily AI stewardship schedule

Create one daily recurring task only when the user requests scheduling. Choose the time with the user. Keep the schedule self-contained, read-only, and explicit about the evidence sources and report destination. Require a fresh explicit instruction for external writes.

## Apply workflow

When the user requests a repository change:

1. Create a clean worktree from the requested remote base branch.
2. Make the smallest bounded change.
3. Run relevant validation and inspect the diff.
4. Commit with the repository identity already configured on the device.
5. Push the feature branch.
6. Create a GitHub PR when requested.
7. Report the branch, commit, PR URL, changed files, validation, and remaining device pressure.

## WAIT and evidence

Use the repository's adaptive-wait cycle:

```text
OBSERVE → CHOOSE → ACT → VERIFY → RECORD → WAIT / WATCH → RE-FETCH → REPEAT
```

Bind every conclusion to the current branch and immutable SHA. Distinguish committed, executed, validated, and promoted states. Treat queued/in-progress work as pending evidence. Preserve failures as observations and retry only when an input, environment, or hypothesis changes.

## References

- [Root collaborator guidance](../../../CLAUDE.md)
- [Skills inventory](../../../docs/ops/SKILLS-INVENTORY.md)
- [Adaptive wait](../adaptive-wait/SKILL.md)
- [Adaptive feedback cycle](../adaptive-feedback-cycle/SKILL.md)
- [Remote Termux MCP template](../../../docs/ops/TERMUX_MCP_REMOTE_TEMPLATE.md)

## Repo-wide Linguist / Siglary mandate

Apply [the DO-first Linguist / Siglary mandate](../../../docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md) to repository chat, comments, commits, PRs, issues, workflow directives, and skills. Use `CHAT := STATE-CHANGE ∨ OVERSIGHT`, CAVEMAN-6, concrete DO verbs, and registered Siglary operators. Keep OPERATORS, GLYPHS, and CHORDS distinct; resolve chords in named domains; preserve exact technical literals. State scope, owner, condition, expected state, and evidence. Preserve read-only defaults and approval boundaries.
