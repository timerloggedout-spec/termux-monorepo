# GVS5H-ledger-pool-tournament

**Campaign state:** candidate design · review requested · dispatch held  
**Reference:** `slee-persis/GVS5H@40ec3d29a809e0c0a64a4f360fae3085d8f2464f`

This campaign adapts GVS5H's fresh-context manager/worker ledger pattern to the repository's existing DoE participant pool. The campaign compares manager policies and team composition while preserving the existing Scout selection authority, configured-instance identity, Mesh execution fabric, and DoE evidence contracts.

## Files

- `DESIGN.json` — candidate 2×2 blocked design, matched single-call control, evidence axes, and admission prerequisites.
- `../../../docs/ops/GVS5H-DOE-POOL-TOURNAMENT-INTEGRATION.md` — full architecture mapping and execution contract.
- `../../../refTemplates/smods/INSPIRATION-SOURCES.md` — source, immutable pin, method summary, and license boundary.

## Adapted method

1. Manager receives a task and requests the required capability class plus the cell-allocated `team_composition` level.
2. Scout selects an eligible arm or composed team from the live pool feed and validates the returned roster against the requested composition.
3. Manager writes the plan and a bounded task list to the shared workspace.
4. Fresh-context workers receive the ledger and one assigned task.
5. Manager integrates results and updates task state.
6. Deterministic verifier evaluates each candidate artifact and supplies feedback.
7. Manager continues or finalizes under the fixed task/worker budget.
8. The campaign records per-invocation and team-level outcomes in their correct DoE strata.

The worker sequence is serial. Team composition remains an explicit treatment factor, with roster mismatches retained as observations and excluded from valid factorial-cell estimates.

## Evidence and admission

Each invocation uses `docs/ops/corpus/EXPERIMENT.schema.json` and the configured-instance stamp from `scripts/doe/instance_key.py`. Team outcomes retain their own `team_key`, n, and posterior. Scout selection references the exact pool-feed snapshot used as its basis.

The last inspected pool feed reports zero eligible arms and an unavailable ledger snapshot, while its generation date is 2026-11-12. The campaign therefore remains a candidate design and dispatch stays held until the existing pool/quota owners publish fresh admission evidence.

## Offline adapter

The sibling manager-version arena now has a deterministic offline plan/record adapter at `scripts/doe/pool_tournament_adapter.py`. It validates the existing pool feed, quota snapshot, specialty evidence, and configured-instance stamps; it emits Scout requests and schema-valid EXPERIMENT records without provider dispatch. The factorial campaign retains its own team-composition request contract and separate result strata.
## Independent version competition

The sibling campaign `gvs5h-manager-version-arena` runs a paired competition between `incumbent-native` and `gvs5h-ledger-v1`, holding the exact Scout-selected roster and operating conditions constant within each pair. It estimates the manager-version effect independently of this campaign's manager-policy × team-composition factorial.

See [the manager version arena](../gvs5h-manager-version-arena/README.md) and its [pre-registered design](../gvs5h-manager-version-arena/DESIGN.json).

## Factorial selection contract

Each manager request carries the cell's allocated `team_composition` level. Scout validates the selected roster against source-recorded specialty assignments. A mismatch is recorded as an observation with the requested and observed composition and excluded from valid factorial-cell estimates.
