# Per-PR FLY channel creation — Registry record

**State:** eight channels registered in this task branch as proposed, each with a protocol and Cue-authored genesis store entry. QDesk round-trip ACKs and reader cadence proofs remain pending.

This record covers the scoped channel-creation work, separate from the [issue↔PR map](issue-pr-map.md) and the repository-wide PR census.

## Created channels

| PR | Related issue(s) | FLY channel | Status |
|---|---|---|---|
| [#5503](https://github.com/timerloggedout-spec/termux-monorepo/pull/5503) | #5501 | [FLY-025 `pr-5503`](channels/pr-5503.md) | proposed |
| [#5531](https://github.com/timerloggedout-spec/termux-monorepo/pull/5531) | #5501 | [FLY-026 `pr-5531`](channels/pr-5531.md) | proposed |
| [#5709](https://github.com/timerloggedout-spec/termux-monorepo/pull/5709) | #5688, #5703 | [FLY-027 `pr-5709`](channels/pr-5709.md) | proposed |
| [#5713](https://github.com/timerloggedout-spec/termux-monorepo/pull/5713) | #5501 | [FLY-028 `pr-5713`](channels/pr-5713.md) | proposed |
| [#5741](https://github.com/timerloggedout-spec/termux-monorepo/pull/5741) | #5699 | [FLY-029 `pr-5741`](channels/pr-5741.md) | proposed |
| [#5742](https://github.com/timerloggedout-spec/termux-monorepo/pull/5742) | #5699 | [FLY-030 `pr-5742`](channels/pr-5742.md) | proposed |
| [#5801](https://github.com/timerloggedout-spec/termux-monorepo/pull/5801) | #5501, #5588, #5693 | [FLY-031 `pr-5801`](channels/pr-5801.md) | proposed |
| [#5986](https://github.com/timerloggedout-spec/termux-monorepo/pull/5986) | #5641 | [FLY-032 `pr-5986`](channels/pr-5986.md) | proposed |

## Separate FLY-022 census reconciliation

The FLY-022 genesis census lists 603 open PRs. A fresh repository query found 605 open PRs: #92, #5998, and #6000 are open and absent from the census; #5996 is listed and merged. This census delta is separate from the eight per-PR channels above.

## Channel layers and authorization

FLY-022 remains the repository-wide PR completion slate. FLY-024 is the registered `pr-groups` execution layer. The eight per-PR channels support the Brain/CNS issue↔PR links and remain distinct from both layers.

Direct owner authorization dated 2026-12-03 assigns Cue as manager for this scoped creation. Each channel has a Registry row, protocol, and Cue-authored genesis event. Proposed status remains in effect pending participant ACK and reader cadence proof under POLICY. The channel evidence contains public repository and Registry facts only.
