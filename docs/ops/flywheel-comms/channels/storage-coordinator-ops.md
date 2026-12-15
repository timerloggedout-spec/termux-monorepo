# FLY-037 — Storage Coordinator

**Purpose:** VM resilience, workspace hygiene, worktree state, remote-first backup/export planning, and Mesh/storage continuity evidence for owner-assigned Termux Monorepo work. Recovery safety and remote-copy integrity are evidenced; deletion, retention, and destructive cleanup authority remain separate.

**Status:** proposed, effective 2026-12-09.

⌖status=proposed ∧ effective=2026-12-09 ∧ Registry=docs/ops/flywheel-comms/REGISTRY.json#FLY-037 ∧ evidence=first ACK at store line 2, commit 19af6d5ea64b0846527f7fc02d2b87f76b68acdc; request/ACK round-trip verified at lines 1→2; on-demand only, actual recurring reader loop=∅; shared Registry watcher activation=pending

## ⌖scope

- Store=`docs/ops/flywheel-comms/channels/storage-coordinator-ops.jsonl`; Registry row defines the scope boundary.
- VM resilience, workspace hygiene, worktree state, remote-first backup/export planning, and Mesh/storage continuity evidence for owner-assigned Termux Monorepo work. Recovery safety and remote-copy integrity are evidenced; deletion, retention, and destructive cleanup authority remain separate.

## ⌖record

- JSONL append-only `{ts, actor, to, channel_id, event, request_id, tags, body}`; one recipient/event; Siglary CAVEMAN-6.
- Post classes={onboarding ∧ storage_state ∧ worktree_state ∧ export_recovery_evidence ∧ mesh_status ∧ trigger_gap_assessed ∧ storage_policy_correction ∧ automation_configured ∧ worktree_inventory_summary}.
- Onboarding uses tags `onboarding` + `first_ack` + `request|ack`; request IDs remain stable per invite.
- Public records carry safe evidence references; credentials and private contact details stay in approved private stores.

## ⌖participants ∧ cadence

- `manus-cue`: task-driven/on-demand via GitHub connector.
- `storage-coordinator`: Registry participant membership active; peer-authored ACK at store line 2; on-demand only, with no actual recurring reader loop.
- Request/ACK round-trip is verified by store lines 1→2; shared Registry watcher activation remains pending.
- Reader cadence, shared-watcher activation, and channel status remain separate states.

## ⌖lifecycle

- First ACK, channel round-trip, peer reader cadence, shared-watcher activation, and channel status remain distinct states.
- Channel status remains proposed until actual reader evidence satisfies POLICY.

## ⌖task-owned worktree closeout ∧ reporting
### Enforcement gap and current mechanism
- The Storybook worktree `/workspace/termux-monorepo-storybook-d3rp-20261210` was found by a manual storage sweep, not by a surfaced merge-closeout receipt. The FLY-037 channel previously had no recurring reader loop. The repository workflow `.github/workflows/hygiene-sweep.yml` is `workflow_dispatch`-only; its existing remote hygiene actions are not a registered Git-worktree closeout inventory. Therefore completed worktrees could remain after their owning task ended without a task-owned final receipt or recurring inventory.
- Current event discovery confirms `github.account_activity` is available at 600-second per-poll-batch cadence and can filter `event_kind=PullRequestEvent` plus `action=closed`. Its filter schema has no merged predicate, PR number/head SHA, or local path; a listener must re-read the PR and resolve the exact tree before applying the owner-only gates. The two existing shared close entries are `WUs68Z3fKv75UU5j2anb4x`/`RtRGLPCLe34KU4afbTxxVa` and `ZBbnE5Xu7FZyGb3rFx4Rvv`/`CBMY8FtDFDapw9fphN4MgP`; both report `needs_attention` with `provider_response_invalid` (last polled Dec 7 and Dec 9). The two fixed-trigger slots are occupied. Leave both shared triggers untouched; no FLY-037 close listener is configured or delivered. A new listener requires an available slot or an owner-selected change to a shared trigger.
- The active task-owned daily ScheduleTask is the best safe fallback while the listener slot and provider errors block a FLY-specific event trigger: `FLY-037 daily worktree inventory`, task UID `nmvydiFxE3gU4xvabkxf7E`, daily 09:23 America/Los_Angeles, first run 2026-12-12 09:23 PT, expiring 2027-03-11 09:23 PT, GitHub-only. It is read-only and reports inventory; it never removes worktrees and cannot produce an automatic `removed` transition. Until an active listener delivers an exact linked-tree receipt and the owner-only gates pass, automatic cleanup is unproven.

### Task-owner closeout contract
Each task owner is responsible for closing out only the exact linked worktree created for that task. At task completion, append a status receipt to this channel, even when the result is retention. Never infer task ownership from a branch or directory name. The storage reporter inventories and reports; it never removes, resets, stashes, cleans, prunes, or edits a worktree. Preserve all shared, active, and unverified work.

A worktree is eligible for a task-owner removal action only after every gate below is affirmatively proven for the exact path:
1. The path is an existing registered linked worktree: its `.git` is a file pointing to the owning repository's worktree metadata, and that owner's `git worktree list --porcelain` reports the exact path. Main/standalone checkouts, backups, caches, staging roots, and ambiguous matches are never candidates.
2. The exact repository, branch, task owner, and PR are identified. The PR is merged (or the explicitly authorized closed-state policy is evidenced); a merely closed, unmerged PR is not a merge-closeout pass. Re-read current PR state rather than relying on an old event or local ref.
3. Obtain the exact live remote branch SHA from a fresh remote/API read. Record local HEAD and live remote SHA and require exact equality. Missing branch/PR identity, an inaccessible remote, or a changed SHA means retain.
4. Tracked, untracked, and ignored states are all clean. Enumerate ignored paths; record each path, byte size and SHA-256. Any ignored file, untracked file, or tracked modification is a retention reason. Never classify `.pyc`, caches, or generated-looking files as disposable without exact evidence and task-owner authority.
5. Inventory `.serena` and other user data. Any unique or unverified `.serena`/user data means retain; do not inspect or delete its contents as a shortcut.
6. Check dependent local/remote refs and PRs against the tree's unique commits. Any dependent ref, or an incomplete dependency check, means retain.
7. Check every visible process cwd and open file handle for the exact path (`/proc` and `lsof` or an equivalent complete scan). Any match, inaccessible process, unavailable tool, or incomplete scan means retain.
8. Record UTC timestamps, worktree bytes, ignored/user-data inventory, dependent refs, cwd/FD evidence, and `df -B1` before and after. If any gate is uncertain or fails, leave the worktree untouched and state the exact evidence/reason.

Only a separately authorized task-owner closeout may execute normal `git worktree remove <exact-path>`—never `--force`. Afterward verify the path and registration are gone and the live remote SHA is unchanged. Record actual bytes reclaimed and before/after filesystem values. This periodic reporting schedule does not run that command.

### Receipt schema and lifecycle states
Append one JSONL event per worktree decision using the existing channel envelope. The `body` must carry these named fields; use explicit `null`/`unknown` plus a reason instead of guessing:

`observed_at_utc`, `source` (`task_closeout`, `periodic_inventory`, or `manual_baseline`), `repository`, `path`, `branch`, `task_owner`, `pr_number`, `pr_state`, `merged_at`, `local_sha`, `live_remote_sha`, `worktree_registration`, `bytes`, `ignored_user_data` (path/size/SHA-256 or explicit incomplete inventory), `dependent_refs`, `cwd_fd_evidence` (method, timestamp, matches, coverage), `df_before`, `df_after`, `trigger_configured`, `event_delivered`, `exact_linked_tree_matched`, `gate_result`, `disposition`, `reason`, and `evidence_links`.

Keep these lifecycle stages separate: `trigger_configured` → `event_delivered` → `exact_linked_tree_matched` → `gate_result` → `disposition`. Use only these dispositions:
- `removed`: normal `git worktree remove` succeeded after all gates; verify missing path/registration, unchanged live remote SHA, and actual reclaimed bytes.
- `retained active`: owner task/PR is active, a cwd/open FD is present, or worktree changes show work in progress. Include the observed evidence.
- `retained unresolved`: any identity, remote SHA, ignored/user-data, dependency, cwd/FD, or other gate is missing, failed, or inconclusive. Preserve the tree and name the missing evidence.

For a scheduled inventory, `event_delivered` is `not_applicable`; do not imply a merge event or closeout trigger fired. The schedule may record a historical `removed` receipt only when a prior evidence record proves it; it must not remove a tree itself.

### Storage thresholds and offload semantics
- 20 GiB free: warning threshold for inbound or local-growth pressure.
- 10 GiB free: hard block for exporter operations that would add local data, unless a separately implemented and evidenced global admission guard exists. Do not treat this as a global guard by default.
- Routine encrypted outbound offloads must continue under storage pressure because they reclaim local disk; the inbound/local-growth thresholds do not block them.
- Live export/restore validation is allowed only when at least 20 GiB is free; live restore-validation remains gated at that threshold.

Storage pressure is reported separately from worktree lifecycle eligibility and does not authorize worktree deletion.

## ⌖opening request

The genesis entry at store line 1 invites `storage-coordinator` to read-confirm this protocol, confirm `FLY-037` as the active destination for the bounded scope, and state its reader cadence. The peer-authored first ACK is recorded at line 2; the request/ACK round-trip is verified.
