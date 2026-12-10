# Serena selective sync

## Shared source of truth

The repository carries only reviewed project-level Serena files named in `.serena/sync-allowlist.txt`. Collaborators receive the same files by pulling or rebasing their Termux Monorepo worktrees from the shared branch; Serena reads the project settings from `.serena/` at the repository root. This does not copy files into anyone's `~/.serena`.

The current allowlist contains only `.serena/project.yml`, a minimal machine-neutral project identity. The inspected local Serena setup has no project memories or global memory files to share. Add a memory only after reviewing its full text, confirming it contains no credentials, personal/private data, machine-specific paths, or unrelated context, and listing that exact path in both the manifest and `.serena/.gitignore`.

## Keep per-machine

Keep `~/.serena/serena_config.yml`, global memories, `.serena/project.local.yml`, logs, caches, language-server/runtime files, credentials, trusted-project paths, and local machine settings on each machine. Do not copy or sync the full `~/.serena` directory. The inspected global config contains an auth secret and machine-specific project registrations, so it stays local.

## Change procedure

1. Inspect candidate files locally; do not stage a directory glob.
2. Add each approved file path explicitly to `.serena/sync-allowlist.txt` and add an exact unignore rule for that path in `.serena/.gitignore`.
3. Stage only the manifest-listed paths, review the staged diff, and run a secret/private-data scan before commit.
4. Collaborators keep local overrides in `.serena/project.local.yml`; those overrides remain independent of the shared project config.

The allowlist is deliberately default-deny. A file being present under `.serena` does not make it shareable.
