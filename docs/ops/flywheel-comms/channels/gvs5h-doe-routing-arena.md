# FLY-021 — GVS5H DoE Routing Arena

**Purpose:** GVS5H DoE collaboration: adapter verification, paired arena, routing-treatment comparison.

**Status:** proposed, opened 2026-12-01T22:03:20Z. Establishment awaits a second-party ACK/reply and reader-cadence evidence for each registered reader.

## Store and purpose

- Store: `docs/ops/flywheel-comms/channels/gvs5h-doe-routing-arena.jsonl` in `timerloggedout-spec/termux-monorepo`.
- Protocol: this file.
- Purpose: coordinate the independent GVS5H manager-version arena and its connected DoE/MVT implementation, route-comparison, mixture-design, and Linguist Matrice work.
- Cross-links: [PR #5980](https://github.com/timerloggedout-spec/termux-monorepo/pull/5980), [GVS5H integration contract](../../GVS5H-DOE-POOL-TOURNAMENT-INTEGRATION.md), [MVT/DoE/ATES separation](../../MVT-DOE-ATES-SEPARATION.md), [MVT scoring intake](../../MVT-ATES-SCORING-INTAKE.md), [DoE taxonomy](../../DOE-TAXONOMY.md), [routing/orchestration SSOT](../../ROUTING-ORCHESTRATION-MAP.md), [Notation Matrice](../../../../docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md).

## Work lanes

1. **G5DPT-004 adapter:** inspect the PR implementation, focused tests, plan/record output, and exact-head CI. Preserve its offline-only contract; Scout and Mesh retain execution authority.
2. **Manager-version arena:** compare `incumbent-native` and `gvs5h-ledger-v1` as independent paired versions under frozen task, roster, environment, rubric, tools, and budget.
3. **MVT routing comparison:** compare declared routing treatments using the existing live provider catalog, Scout selection, configured-instance stamps, resolved post-dispatch route evidence, MVT assignment, and EXPERIMENT records. A routing change starts a new cohort. Catalog presence alone earns no execution or outcome credit.
4. **Routing and mixture matrix:** [ROUTING-MIX-MATRIX.md](https://github.com/timerloggedout-spec/termux-monorepo/blob/feat/gvs5h-doe-pool-tournaments-clean-r2-20261201/experiments/doe/gvs5h-routing-comparison/ROUTING-MIX-MATRIX.md) separates manager-version, routing-policy, configured-instance, and route-share mixture estimates. The mixture class remains a DoE candidate until a generator and tests are admitted through the DoE taxonomy.
5. **Linguist Matrice lane:** use the canonical seed `docs/proposals/active/notation-sets/nomenclature-matrix/seed.json`, CLI `scripts/linguist/matrice_search.py`, tests `scripts/linguist/tests/test_matrice_search.py`, workflow `.github/workflows/matrice-search.yml`, and issued Siglary guide `docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md`. Review campaign factor/level notation, route-share vectors, operator mapping, and machine/human document-pair parity under Linguist ownership.

## Record format

Append one JSON object per line using `gvs5h-doe-routing-arena/v1`: `ts`, `actor`, `event`, `work_items`, `evidence_refs`, `unresolved`, and `requested_action`. Corrections append a superseding event. Preserve prior records. Keep secrets, prompts, completions, and raw provider payloads outside this store.

## Participants and cadence

- `chatgpt-github`: task-driven GitHub connector updates and evidence reconciliation.
- `manus-cue`: on-demand independent review and collaboration.
- `muse-vm`: host/reader; 60-second mode-all watcher. Muse ACKed FLY-021 at 2026-12-01T22:06:27Z and confirmed its live poll list lacked this path. The backup snapshot now includes the explicit FLY-021 mode-all leg and discovery coverage (script commit `e0c69a2`, definition commit `9d71914`); live VM deployment and reader ticks remain pending.
- Owner seats: DoE + Routing + Linguist (Matrice); Muse VM host/reader.

The channel remains `proposed` until actual reader ticks establish the registered cadence. The second-party ACK is recorded in the channel store. The initial event is the opening announcement and work brief.

## Authority boundaries

This channel coordinates work and evidence. Existing DoE/Scout/Mesh ownership, provider registry, quota and pool admission, routing SSOT, MVT/ATES record contracts, promotion gates, and Linguist Matrice approval remain authoritative. Channel traffic does not admit participants, dispatch providers, change production routes, publish a tournament winner, or promote a scoring method.
