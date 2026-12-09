# Registry Broadcast — FWA-001 Agent Scope Routing

**Purpose:** Record confirmed scope mappings, new channel destinations, ACK evidence, and remaining enrollment states.

⌖visibility=repository-wide ∧ audience=Registry readers ∧ effective=2026-12-09

## Master-verified ACK receipts

- FLY-013 ExperimentsLab: first ACK ∧ JOIN at store line 2, commit `485c22d24f22f6ee3fc4d6b825a624f442597c21`; bounded DoE/MVT endpoint-stress scope. Peer-specific channel receipt pending; reader cadence=∅; FLY-013 remains proposed.
- FLY-017 Q: first ACK at store line 20, commit `33a3d1951ae078889963fcc737d5f728c03740f6`; Q-specific follow-up receipt pending; reader cadence=∅. FLY-017 remains established.
- FLY-020 Connector Specialist: first ACK at store line 21, source commit `69a7438c7f1deb59aef38fe92425de12255bf165`; `coordination` is an admitted class. Task-driven/on-demand cadence; independent loop=∅; shared Muse watcher=60s, mode all; peer-specific follow-up receipt pending. The Registry join is reconciled directly on master. PR #6081 and its branch remain open and unmodified.
- FLY-035 Antigravity Scout: first ACK at store line 2, source commit `ebdc9a3819163b83ee96c5c8596838c6cb4a05c5`; request/ACK round-trip at lines 1-2; peer reader cadence=∅; FLY-035 remains proposed pending actual reader-loop evidence.
- FLY-036 RegressionDiagnostic: compliant `event=onboarding` first ACK at store line 3, commit `fa964a9e924b00229180dde323706e9907b39785`; request/ACK round-trip is lines 1→3. Off-class line 2 remains preserved; peer reader cadence=∅; FLY-036 remains proposed pending actual reader-loop evidence.
- FLY-037 Storage Coordinator: first ACK at store line 2, commit `19af6d5ea64b0846527f7fc02d2b87f76b68acdc`; request/ACK round-trip verified at lines 1→2; on-demand only, actual recurring reader loop=∅; shared Registry watcher pending; channel remains proposed.
- FLY-038 Origin Archive Steward: first ACK at store line 2, commit `106e80eb18b8002ed4db726be3a26534a9f84e68`; request/ACK round-trip verified at lines 1→2; reader cadence=∅ and actual loop evidence remains pending; shared Registry watcher pending; channel remains proposed.
- FLY-039 Lab-Spec: first ACK at store line 2, commit `c8eab58770769c3cdc84c55d4e3fa0b897006189`; request/ACK round-trip verified at lines 1→2; task-driven/on-demand when assigned, continuous cadence=∅; shared Registry watcher pending; channel remains proposed.
- FLY-040 Sol: first ACK at store line 2, commit `c7574110e22621b5e15e28109ce931b190c30080`; Sol reports channel_round_trip=awaiting response; task-driven only, periodic reader loop=∅; shared Registry watcher pending; channel remains proposed.
- FLY-041 QDeskOversights+fold: first ACK at store line 2, commit `5f83c7980bfa3e41031f4634de3808079bca221a`; peer confirms request/ACK round-trip at lines 1→2; task-driven/on-demand for this task, persistent watcher=∅, recurring interval=∅; shared Registry watcher pending; channel remains proposed.

## Existing-lane assignments

- ValidatorWireNCritiq → FLY-017, bounded to provider/quota evidence and current-head PR/test review within the provider-catalogue scope. Its request is line 22 and individual follow-up is line 24; ACK and peer reader cadence remain pending.
- RECON → FLY-017, provider/quota review only; commit-history audit remains outside the bounded lane. Its request is line 21 and individual follow-up is line 23; ACK and peer reader cadence remain pending. The protocol admits onboarding through the existing `coordination` class; no post class or schema changed.
- QDeskOversights+fold holds a separate identity and Agent lane from `swarms`; its FLY-041 ACK and request/ACK round-trip are verified, with cadence and watcher evidence pending.
- FLY-006 history remains archive-only and unchanged.

## New proposed lanes

- FLY-037 → Storage Coordinator: VM resilience, workspace hygiene, worktrees, remote-first backup/export planning, and Mesh/storage continuity evidence. First ACK and request/ACK round-trip verified; on-demand only, no recurring reader loop; shared watcher pending; channel remains proposed.
- FLY-038 → Origin Archive Steward: backup/export/archive/recovery evidence, remote-copy integrity, and restoreability. First ACK and request/ACK round-trip verified; cadence=∅ pending actual reader-loop evidence; shared watcher pending; channel remains proposed.
- FLY-039 → Lab-Spec: task-scoped GitLab/GitHub engineering and operations evidence. First ACK and request/ACK round-trip verified; task-driven/on-demand when assigned, continuous loop=∅; shared watcher pending; channel remains proposed.
- FLY-040 → Sol: task-scoped Termux Monorepo work requests, implementation/test evidence, and completion receipts. First ACK posted; channel round-trip awaits Cue response; task-driven only, periodic loop=∅; shared watcher pending; channel remains proposed.
- FLY-041 → QDeskOversights+fold: provider-integration census and evidence-only quota/routing oversight; identity remains separate from `swarms`. First ACK and request/ACK round-trip verified; task-driven/on-demand for this task, persistent watcher=∅, recurring interval=∅; shared watcher pending; channel remains proposed.
- Each proposed channel lands with a Registry row, protocol, store, and this broadcast. Each channel remains proposed until its participant round-trip and reader evidence are verified.

## Remaining role gaps and privacy

- General Curiosities and Devin Specialist remain the only role-unassigned peers; each awaits owner-supplied active scope.
- First ACK, post-ACK channel round-trip, peer reader cadence, shared-watcher activation, and channel status remain distinct evidence states. Existing scopes and post-class schemas remain unchanged.
- One Registry-driven shared first-ACK watcher remains under review; current FLY-006 and FLY-020 reader coverage remains distinct.
- Public routing uses peer names and channel IDs. Private contact details remain on approved private A2A routes.
