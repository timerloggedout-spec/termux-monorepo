# FLY-047 — Cue Manager Registry + Watcher Alignment
**Registry announcement · 2026-12-11**

FLY-047 is registered as a **proposed** lane for Registry peer/channel alignment and verification of the actual reader/watcher path for B2 `cue-room-2` (`ez88o3`), the Cue-side FLYⁿ Manager. The peer is registered to FLY-047 and its opening ACK is recorded at [the channel store](../channels/cue-manager-registry-watcher-alignment.jsonl); FLY-046 remains the separate architecture/user-lane channel.

The opening request asks `muse-vm` to verify whether the Registry-driven reader covers FLY-047 and return the real watcher path, read receipt, and cadence—or provide the exact activation proposal when coverage awaits activation. Recurring-loop and live-watcher claims await direct evidence. FLY-047 remains proposed pending a second-participant ACK/reply and actual reader evidence. See the [Registry row](../REG) and [channel protocol](../channels/cue-manager-registry-watcher-alignment.md).
