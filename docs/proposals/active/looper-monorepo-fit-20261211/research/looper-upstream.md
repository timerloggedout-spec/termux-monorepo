# Looper upstream source notes

Observed: 2026-12-11 from the requested `timerloggedout-spec/looper_fork` `main` pages.

## Documented architecture

The README describes Looper as a local AI development team for GitHub and Forgejo repositories. It separates two binaries: `looperd` is the background daemon that polls the forge, runs loops, and manages worktrees; `looper` is the CLI for setup, control, inspection, and manual starts. The four documented roles are planner, reviewer, fixer, and worker. Label-gated handoffs move work from planning through reviewer/fixer to worker, and each role uses its own Git worktree. The forge’s issues, pull requests, labels, reviews, and assignees are documented as the workflow source of truth. The README calls operation local and states there is no hosted control plane.

The README says Looper is poll-driven by default; native tunnel webhooks can trigger GitHub/Forgejo discovery immediately, with polling as fallback. These are upstream descriptions, not proof of operation inside Termux MonoRepo.

## Documented platform and daemon limits

The installation guide lists the default supported install targets as macOS `darwin-arm64` and Linux `linux-amd64` / `linux-arm64`, plus Git and, for GitHub projects, `gh`. Source development requires Go 1.22. It says standalone Go binaries for `looper` and `looperd` are published for those three targets.

On Linux, `looper daemon start` defaults to detached mode and prints that it is not supervised; the guide says it does not restart after crashes, logout, or reboot. The guide says Linux/systemd supervision is not implemented. Supervised daemon lifecycle is documented for macOS LaunchAgent only.

These pages name Linux arm64 but do not name Android or Termux. Therefore they do not establish Android/Termux support; Linux arm64 must remain distinct from Android/Termux.

## Sources

- [Requested Looper fork README](https://github.com/timerloggedout-spec/looper_fork/blob/main/README.md)
- [Requested Looper fork installation guide](https://github.com/timerloggedout-spec/looper_fork/blob/main/docs/installation.md)
