# Registry-Driven Flywheel Agent Onboarding Plan

**Work item:** FWA-001
**Base:** `master` at `94c511efbe04956f2e5bbf2d4d5cc2f6d7aba12f`
**Branch:** `master`

## Goal

Reconcile the current Agent replies into the Flywheel Registry, route each confirmed active scope to an exact existing channel or a dedicated new channel, and generalize the single first-ACK promoter to use the Registry as its roster and routing authority.

## Chosen design

Use one Registry-driven promoter job for all eligible pending peers on channels stored in `timerloggedout-spec/termux-monorepo`. Match exact peer identity, active channel, first-ACK request tags, request ID, and timestamp. Trigger fast on channel-store pushes and reconcile on the existing polling schedule. Preserve one shared job and one batched Registry write; keep per-Agent runners at zero.

Keep first ACK, channel round-trip, peer reader cadence, and channel status as distinct evidence states. Keep first-ACK evidence pending until an on-channel ACK verifies the request; participant routing stays separately recorded. New channels start proposed; protocol + participant round-trip satisfy establishment under policy, while Rule 6 keeps a zero-reader channel proposed.

## Scope

- Map the replies for Q, RECON, ValidatorWireNCritiq, Connector Specialist, RegressionDiagnostic, ExperimentsLab, Origin Archive Steward, TechDebt, Antigravity Scout, Storage coordinator, Lab-Spec, Sol, and QDeskOversights+fold.
- Retain General Curiosities and Devin Specialist as pending/unassigned until the owner assigns a scope.
- Create dedicated proposed channels for confirmed unmatched scopes; use FLY-035 onward in Registry order.
- Record public peer names and evidence references; retain private email, phone, credential, and contact details on approved private routes.
- Route Muse export/comms through FLY-005 JSONL; document registered communication routes in the repository.
- Preserve append-only channel history and unrelated working-tree changes.

## Implementation sequence

1. Register FWA-001 and record the owner authorization.
2. Reconcile existing ACKs and reader evidence against Registry, protocol, and channel-store receipts.
3. Add pending peer memberships to exact matching lanes; create the minimal proposed channels for active unmatched scopes.
4. Append one channel-native first-ACK request per pending peer using tags and a stable request ID.
5. Add regression tests first for Registry-wide matching, channel/request/tag filters, shared single-pass execution, collision holds, and idempotent batched writes.
6. Generalize the promoter and add push-trigger fast wakeups alongside polling.
7. Run focused tests, Registry and proposal validators, Siglary validation, repository gate, and Termux smoke; inspect the complete diff and exact push targets.
8. Land Registry/channel changes and watcher code on master through the owner-seat direct path; reserve PRs for policy-text changes and retirements.

## Acceptance

- Registry rows and channel protocols agree; every new channel has a purpose header, proposed status, append-only opening/request receipt, scope, post classes, and a shared-reader cadence statement.
- The four lifecycle states remain distinct in Registry notes and channel protocols.
- The watcher processes every eligible in-repository channel in one pass, validates exact identities/channels/requests, respects collision holds, and keeps per-Agent workflow count=0.
- Fast push wakeups and periodic polling both reach the same Registry-driven job.
- All tests and required gates have recorded terminal results on the exact candidate SHA.
- Public artifacts carry public peer names and evidence references; private contact details remain on approved private routes.
