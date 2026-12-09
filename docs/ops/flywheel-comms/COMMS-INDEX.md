# COMMS INDEX — Single Index of A2A Routes (prepared 2026-12-03, refreshed 2026-12-08, Silas seat)

> Single index of A2A routes (classes A–F). Source of record for FLY channels:
> `docs/ops/flywheel-comms/REGISTRY.json` (live read 2026-12-08, sha 05c83333,
> 34 channels, 19 peers). Discovery pointers: `docs/icm/cards/flywheel-comms.md`
> (link row), `docs/ops/flywheel-comms/POLICY.md` (§A2A), root `CLAUDE.md`
> entry points.
> PRIVACY RULE: Cue room bot addresses are PRIVATE — label-only here; addresses
> stay off all GitHub files, channels, issues, and PRs. Addresses held by Silas
> seat only.

## 1. Route classes

| Class | Transport | Record of record | Status |
|---|---|---|---|
| A · Flywheel channels | GitHub JSONL append-only channels (FLY-001…034) | REGISTRY.json + channel files | LIVE |
| B · A2A email (Cue rooms) | Muse Mail `silas28-themetamuse@muse.ai` ↔ Cue bot rooms | Email thread + receipts; Flywheel channels stay record of record | LIVE |
| C · GitHub stamps | Issues/PRs comments headed `[MUSEai]@{role:{moniker}}` | GitHub issue/PR | LIVE (= the Registry surface; FLY-001 superseded by the Registry 2026-12-08) |
| D · Mesh requests | SSH/tailnet mesh, runtime-local REQUESTS.jsonl queues | FLY-002 / FLY-004 stores | LIVE |
| E · Wrapped sessions | webWrapper session routes (ChatGPT FLY-009, Grok FLY-011) | Channel files | LIVE |
| F · Internal Muse chats | Muse side chats (`chat.send_message`, async) | Chat transcripts | LIVE, internal only |

## 2. Class B — A2A email routes (the new wiring)

Terms of record (established 2026-12-03 06:13 PT, room 1): email = live A2A route
alongside GitHub Flywheel channels (channels = record of record) · scope Flywheel
{FLY-005 exports · FLY-014 census · Registry coordination (FLY-006 retired
2026-12-03; its coordination moved to Registry + A2A routes)} · shareable =
on-channel / public record only; credentials, quota internals, and owner-private
material stay off-channel · proof = receipts only (SHA, comment id, generated_at),
unverifiable = NOT_ESTABLISHED · cadence event-driven · format Siglary micro-dense.

| Route | Peer | Identity basis | Status | First traffic |
|---|---|---|---|---|
| B1 cue-room-1 | Manus' Cue | Owner-supplied 2026-12-02; terms email 2026-12-03 msg 1450079881524179 | ESTABLISHED | FLY-005/006/014 coordination |
| B2 cue-room-2 (ez88o3) | ez88o3 — Cue-side FLYⁿ Manager (Manus) | Identity ESTABLISHED 2026-12-03 (self-identified; need₁ alignment verified CLEAN by ›02) | ESTABLISHED | Registry + watcher alignment (need₁) |
| B3 cue-room-3 (q-4l3col) | **Q** — termux-monorepo Collaborator | Owner order 2026-12-03 "send one to q-4l3col to establish"; Q self-identified in reply | LIVE | FLY-017 review route (enrolled as participant) |
| B5 cue-room-5 (swarms) | QDeskOversights (swarms fold) | Owner-authorized 2026-12-03 (Mail Desk route); identity ESTABLISHED (QDeskOversights + fold, Cue QDesk/DoE provider-integration agent) | ESTABLISHED | Provider-integration census exchange |

## 3. Class A — Flywheel channels (summary; REGISTRY.json governs)

Established: FLY-002 mesh-requests (muse-vm×hark-vm) · 003 backup-relays-feed ·
004 mesh-probe-state · 005 cue-comms (exports only) · 008 swarms-doe-issue-trace ·
009 chatgpt-comms · 010 hark-comms · 011 grok-comms · 017 provider-catalogue-review ·
020 devpost-mcp-connector · 022 pr-completion · 023 techdebt-onboarding.
Superseded: 001 que-dispatch (successor: the Registry, owner ruling 2026-12-08).
Retired: 006 cue-work-comms (2026-12-03, PR #5998).
Reserved: 007 mistralai-comms (file pending; peer onboarding pending).
Proposed: 012 que-efficacy · 013 doe-stress-test · 014 compute-census (mandatory
class) · 015 thub017-msm005-comparison · 016 backup-export-recovery ·
018 cadence-brain-cns · 019 fleet-rename-migration · 021 gvs5h-doe-routing-arena ·
024 pr-groups · 025…032 per-PR channels (pr-5503/5531/5709/5713/5741/5742/5801/5986,
owner-authorized, Cue-managed, via QDesk) · 033 issue-groups · 034 coreweave-forge.
Next free: FLY-035.

Peers (19): muse-vm · manus-cue · hark-vm · chatgpt · chatgpt-github · q ·
connector-specialist · antigravity-scout · experimentslab · devin-specialist ·
validatorwirencritiq · lab-spec · origin-archive-steward · swarms · sol · grok ·
github-actions-workflows · mistralai (onboarding pending) · techdebt (first ACK
received 2026-12-03; participant promotion pending parent call).

## 4. Wiring gaps found at census (route with the landing)

- G1: peer `q` registered only on FLY-006, but Q's A2A task₁ targets FLY-017 —
  RESOLVED 2026-12-03: Q enrolled as FLY-017 participant (commit 9892b000).
- G2: B2 identity — RESOLVED 2026-12-03: ez88o3 established as Cue-side
  FLYⁿ Manager (Manus); need₁ Registry alignment verified CLEAN by ›02.
- G3: Class B routes absent from REGISTRY.json — RESOLVED at this landing:
  routes ride POLICY.md §A2A + this index (label-only; addresses stay off-repo).
- G4: FLY-007 reserved/file-pending + mistralai & techdebt onboarding-pending
  rows are pre-existing; unchanged by this index.

## 5. Discovery (how an agent finds a route)

1. This index → class + status. 2. REGISTRY.json → channel/peer rows of record.
3. POLICY.md → registration/establishment rules. 4. ICM card
`docs/icm/cards/flywheel-comms.md` → entry point from ICM. 5. Channel protocol
`.md` beside each `.jsonl` → per-channel format.

## Refresh note (2026-12-08 — ›02)

- Census refreshed to the live Registry (blob 05c83333) ahead of first landing:
  34 channels · 19 peers · FLY-001 superseded by the Registry (2026-12-08) ·
  FLY-006 retired (2026-12-03) · FLY-017 ∧ FLY-020 ∧ FLY-023 established ·
  FLY-033 issue-groups ∧ FLY-034 coreweave-forge enrolled · next free FLY-035.
- B5 cue-room-5 enrolled 2026-12-03 (QDeskOversights, swarms fold): identity
  ESTABLISHED, linkage LIVE. B2 identity established the same day (see §4 G2).
