# Flywheel issue and PR-channel routing

## Scope and evidence

Work item: `QSR-BRR-006` in `docs/proposals/active/qdesk-self-repair/ITEMS.md`. Initial base: `origin/master` at `49ececac2ab4d15a169505254abfe5b56e80fd67`; the branch is being refreshed against the current master before channel registration. The user requested root `CLAUDE.md` as the entry point, an issue↔PR map separate from the PR census, and dedicated per-PR channels.

The deliverables remain distinct:

1. `docs/ops/flywheel-comms/issue-pr-map.md` maps Brain/CNS and Fleet-Swarm issues to GitHub PR timeline cross-references, with PR states and relationship caveats.
2. Root `CLAUDE.hum.md` and generated `CLAUDE.md` route Brain/CNS issue IDs to FLY-018 and Fleet-Swarm rename #5584 to FLY-019.
3. Eight currently open cross-referenced PRs receive dedicated channels through the FLY-022 completion workflow. This creation work remains separate from FLY-022's repository-wide census and completion slate.

GitHub returned empty `closingIssuesReferences` arrays for the 19 PRs listed in the map; the timeline relations are cross-references, rather than proof of implementation or closure. The existing FLY-022 genesis census lists 603 open PRs. A fresh query returned 605: #92, #5998, and #6000 are open and absent from that census; #5996 is listed and merged. Keep this census reconciliation separate from the issue↔PR map and dedicated-channel records.

A fresh fetch showed FLY-024 is now registered as `pr-groups`, with FLY-023 already assigned to techdebt onboarding. Preserve those channels. The latest owner authorization explicitly assigns Cue as manager for the requested per-PR channels and supersedes the earlier hold based on the checked-in owner-seat text. Allocate only IDs confirmed free in the latest Registry. New channels remain proposed until the protocol, round-trip ACK, and reader cadence evidence satisfy POLICY. Preserve FLY-006 retirement work and leave the SuperPowers skill unchanged.

## Implementation and verification

1. Preserve this plan and `QSR-BRR-006` in the proposal registry before implementation.
2. Build the issue↔PR map from current GitHub timeline relations and PR closing-issue fields; label each relation and state precisely.
3. Add the root Claude routes and render `CLAUDE.md` only through `scripts/linguist/agent_document_pairs.py`.
4. Create one registered channel per scoped open PR with a fresh free ID, protocol, genesis store entry, and matching issue/PR references. Keep FLY-022 census content separate and keep FLY-024 grouped execution distinct. Author genesis entries as Cue; await real participant ACKs and reader proofs for establishment.
5. Run `git diff --check`, `python3 scripts/linguist/agent_document_pairs.py --root . --check`, `python3 scripts/proposals/validate_registry.py`, `python3 scripts/ci/validate_siglary_mandate.py --base origin/master`, `python3 scripts/ci/repo_gate.py`, and `python3 scripts/ci/termux_smoke.py`. Distinguish repository-wide baseline failures from this documentation and channel-registration scope.
6. Review the full diff against this plan, commit with `QSR-BRR-006`, and push the task branch. Preserve it unmerged and unpromoted unless the authorized direct channel-registration path is used.
