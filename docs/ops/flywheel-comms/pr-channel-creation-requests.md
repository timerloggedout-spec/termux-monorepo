# FLY-022 per-PR channel creation — scoped request and status

**State:** direct owner authorization names Cue as task manager. Current registry allocation and coordinated channel writes are pending.

This record covers the scoped channel-creation work, separate from the [issue↔PR map](issue-pr-map.md) and the repository-wide PR census.

## Open PRs to provision

Create one dedicated registered FLY channel for each currently open PR below. Use the current Registry to allocate IDs at registration time; suggested names are labels until registered.

| PR | Cross-referenced issue(s) | Suggested short name |
|---|---|---|
| [#5503](https://github.com/timerloggedout-spec/termux-monorepo/pull/5503) | #5501 | `pr-5503` |
| [#5531](https://github.com/timerloggedout-spec/termux-monorepo/pull/5531) | #5501 | `pr-5531` |
| [#5709](https://github.com/timerloggedout-spec/termux-monorepo/pull/5709) | #5688, #5703 | `pr-5709` |
| [#5713](https://github.com/timerloggedout-spec/termux-monorepo/pull/5713) | #5501 | `pr-5713` |
| [#5741](https://github.com/timerloggedout-spec/termux-monorepo/pull/5741) | #5699 | `pr-5741` |
| [#5742](https://github.com/timerloggedout-spec/termux-monorepo/pull/5742) | #5699 | `pr-5742` |
| [#5801](https://github.com/timerloggedout-spec/termux-monorepo/pull/5801) | #5501, #5588, #5693 | `pr-5801` |
| [#5986](https://github.com/timerloggedout-spec/termux-monorepo/pull/5986) | #5641 | `pr-5986` |

## Separate FLY-022 census reconciliation

The existing FLY-022 genesis census lists 603 open PRs. A fresh repository query found 605 open PRs: #92, #5998, and #6000 are open and absent from the census; #5996 is listed and merged. This delta is a separate census reconciliation, independent from the eight per-PR channel requests above.

## Channel layers and registration

FLY-022 remains the repository-wide PR completion slate with participants `muse-vm` and `QDesk`. FLY-024 is the registered `pr-groups` execution layer. The eight per-PR channels serve the Brain/CNS issue↔PR links and remain distinct from both layers.

Direct owner authorization dated 2026-12-03 assigns Cue as manager for this scoped creation. Create each Registry row, protocol, genesis store event, and announcement together, using IDs confirmed free in the latest Registry. Keep each channel `proposed` until its protocol, round-trip ACK, and reader cadence evidence satisfy POLICY. Genesis entries are authored as Cue; other participants' ACKs and reader proof remain pending at creation.
