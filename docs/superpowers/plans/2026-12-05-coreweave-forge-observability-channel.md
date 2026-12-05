# CoreWeave Forge Observability — Implementation Plan

**Spec:** [2026-12-05-wandb-weave-observability-channel-design.md](../specs/2026-12-05-wandb-weave-observability-channel-design.md)  
**Proposal:** `continuous-capability-evolution-lab`  
**Work item:** `CCEL-008`  
**Target:** `master`  
**Execution:** Native Superpowers, inline execution, GitHub connector commits; one pushed commit per changed file.

## Context and rulings

- **Ruling:** Expand the initial W&B Weave scope to the CoreWeave Forge product family: W&B Models, W&B Weave, and CoreWeave Agent Lens. Official CoreWeave product pages identify these as distinct surfaces and describe Agent Lens as complementary to Weave. Cost if wrong: broader review surface and maintenance overhead.
- **Ruling:** Flywheel POLICY assigns the channel owner seat to `muse-vm`, and the 60-second reader is a hardcoded watcher leg. Register `muse-vm` as owner, add FLY-034 to the watcher script and reader prompt in `muse-vm-workspace-backup`, and retain proposed status until live deployment plus two ticks and a participant round trip. Cost if wrong: watcher snapshot and live VM state can diverge.
- **Ruling:** Current W&B Weave docs call Agent Lens its successor and state both services receive traces in parallel, preserving continuity; the Agent Lens page calls the relationship complementary and advertises zero-incremental-cost use alongside Weave. Record the relationship as disputed (≟), treat Agent Lens as the successor candidate and Weave as the compatibility/transition surface, and keep a combined arm outside the experiment until clarified. Cost if wrong: one additional product-transition validation pass.
- **Ruling:** Preserve the existing four-factor CEEL 2^4 cohort. Evaluate CoreWeave Forge in a separately preregistered comparison to preserve the original cohort's treatment identity. Cost if wrong: an additional comparison cohort and analysis pass.
- **Ruling:** Execute through the GitHub connector against `master`. Execution uses the GitHub connector; local checkout, native worktree, and Termux MCP capabilities are outside this session's execution surface; the user explicitly authorized commit-and-push, and Flywheel POLICY assigns new-channel registration to owner-authorized direct commits. Cost if wrong: less local test coverage before GitHub Actions; same-SHA CI and remote re-fetch remain mandatory.

## Global constraints

- Canonical JSONL receipts remain the evidence authority; OpenTelemetry remains the interoperability boundary.
- Keep all three product identities distinct and observational.
- Preserve metadata-first telemetry, hashes, source SHAs, versioned cohorts, scorer identity, and privacy review.
- Keep raw prompts, completions, credentials, private traces, and customer data outside committed artifacts.
- FLY-034 begins `proposed`; round-trip ACK and reader-cadence evidence govern establishment.
- Every commit message includes `Implements: CCEL-008`.
- Each file mutation creates a commit on `master`; re-fetch the file, commit state, push workflows, and combined status after each material commit.
- Apply adaptive-wait states ACTIVE / QUIET / STALLED / TERMINAL / BLOCKED; use disjoint work during active checks and stop blind retries.

## Task 1 — Register CoreWeave Forge product candidates

**Files:** `docs/integrations/registry.json`, `INTEGRATION-REGISTRY.md`, `INTEGRATION-PORTFOLIO.md`, `capability-opportunity-graph.json`.

1. Add distinct P1 entries for W&B Models, W&B Weave, and CoreWeave Agent Lens.
2. Record `discovered` and `repo_adapter_planned`; keep account, runtime, and deployment states explicit.
3. Add matching human catalog rows and align the registry update date in the portfolio.
4. Add three candidate nodes and evidence-backed / hypothesis-labeled relationships to the capability graph.

**Expected:** 39 unique integration IDs and names; catalog names equal registry names; graph schema, unique IDs, and edge endpoints validate; capability claims carry official-source provenance and retain candidate status.

## Task 2 — Update evaluator and observability comparisons

**Files:** `AGENT-EVALUATION-LANE-REGISTRY.md`, `AGENT-OBSERVABILITY-RESEARCH-MATRIX.md`, `AGENT-EVIDENCE-SUBSTRATE.md`, `PLATFORM-COMPARISON.md`, `DOE-FAMILY.md`.

1. Add Agent Lens as the primary successor candidate and Weave as the compatibility/transition surface; record the disputed official relationship.
2. Add W&B Models as the experiment-tracking and lineage companion.
3. Map Weave to existing trace/session/turn/step and evaluation compatibility; map Agent Lens to production trace analysis, failure clustering, monitors, and evaluation-case creation; map Models to experiment/artifact lineage.
4. Define a separate native/Agent Lens/Weave-compatibility/Langfuse/Phoenix comparison cohort with a trace-continuity check; preserve the existing four-factor 2^4 design.

**Expected:** each product has a distinct role, source, evidence state, privacy boundary, and validation question; Agent Lens is successor candidate, Weave compatibility, their relationship is explicitly disputed, and canonical evidence/promotion authorities remain unchanged.

## Task 3 — Create FLY-034

**Files:** `docs/ops/flywheel-comms/channels/coreweave-forge.md`, `coreweave-forge.jsonl`, `REGISTRY.json`; `muse-vm-workspace-backup:t0/hooks/scripts/flywheel-comms-watch.sh`, `t0/hooks/definitions/flywheel-comms-watch.json`.

1. Create the channel protocol with purpose, owner, participants, cadence, authority boundaries, record format, and post-class response expectations.
2. Append opening announcements for QDesk and Manus Cue to the JSONL store.
3. Add the FLY-034 watcher leg to the backup snapshot and update its reader prompt with the new channel purpose and path.
4. Add FLY-034 to the Registry as `proposed`, with exact store/protocol paths, participants, cadence, scope, evidence, and post classes.

**Expected:** unique FLY-034; valid JSON Registry; valid JSONL records; proposed status; Registry, protocol, store, and announcements form one registration pass. Watcher snapshot includes FLY-034; live VM apply, two read ticks, and second-party round trip remain establishment gates.

## Task 4 — Route the channel and Loopy cadence

**Files:** `CLAUDE.hum.md`, `CLAUDE.md`, `LOOPS.md`.

1. Add the FLY-034 route to the human root source and render the matching Siglary machine alias.
2. Create a bounded CoreWeave Forge Loopy cycle: Observe → Choose → Act → Verify → Record → Repeat.
3. Link asynchronous execution to `.agents/skills/adaptive-wait/SKILL.md`.

**Expected:** root Linguist pair passes; LOOPS.md contains one reusable bounded prompt and explicit terminal states; CLAUDE.md routes the channel and its authority boundaries.

## Task 5 — Validation and closeout

Run or observe these exact checks on the final SHA:

```bash
python3 scripts/integrations/validate_capability_graph.py
python3 -m unittest discover -s tests -p 'test_capability_opportunity_graph.py' -v
python3 scripts/integrations/validate_portfolio.py
python3 scripts/ops/validate_flywheel_comms_registry.py
python3 scripts/linguist/agent_document_pairs.py --check
python3 scripts/proposals/validate_registry.py
python3 scripts/ci/validate_siglary_mandate.py --base origin/master
python3 scripts/ci/repo_gate.py
python3 scripts/ci/termux_smoke.py
```

**Expected:** focused validators pass; repo gate and Termux smoke reach terminal success on the same immutable SHA; current-base relationship and resulting master tip are re-fetched. Vercel rate-limit remains a non-gate per adaptive-wait policy.

## Review focus

- Integration IDs/names, update dates, catalog parity, graph references, and evidence states.
- CoreWeave product identity; Models lineage role; Weave compatibility; Agent Lens successor claim; disputed complement wording and account-specific zero-incremental-cost entitlement.
- FLY-034 ID allocation, exact paths, proposed status, append-only records, and response classes.
- Privacy, source provenance, current-SHA checks, and authority boundaries.
- CLAUDE.hum.md → CLAUDE.md projection parity and positive-form Siglary language.

## Execution ledger

| Task | State | Evidence |
|---|---|---|
| Scope registration | complete | `CCEL-008` registered and refined for W&B Models lineage, W&B Weave compatibility, and Agent Lens successor evidence; commits `e19fa73d`, `1d69a889`, `2702dd78`. |
| Design | complete | CoreWeave Forge product roles and disputed Weave/Agent Lens transition recorded; commits `3ed5b7ed`, `8c493afe`. |
| Plan | complete | Native Superpowers plan records Muse VM owner ruling, watcher snapshot, successor/compatibility discrepancy, separate cohort, and final validation state; commits `17189741`, `f7fbd7b8`, `a8678b1f`, `69ec2eb3`. |
| Product registries | complete | 39 IDs; catalog parity; portfolio date aligned; graph 15 nodes / 30 edges / 0 unresolved endpoints. Transition states and both official relationship claims recorded. Commits: `6273880a`, `b2d34e81`, `c7eb3212`, `66058186`, `a92e2c43`, `b5f46f87`, `6be59019`, `4ee94d94`, `bfd3fe86`, `b2f023ab`, `10e2be66`, `d3088968`. Full CI validators pending. |
| Evaluator/observability maps | complete | Models supplies lineage; Weave remains compatibility; Agent Lens is successor candidate; successor/complement wording is disputed; separate cohort preserves original 2^4 design. Commits: `9787ede6`, `43d51322`, `9ef394ff`, `aa05b6e8`, `8240d43a`, `dc55f962`, `cf0e406f`, `36bfcdcb`, `b3c7bc60`, `c9c80cad`, `dd4a88d8`, `1f3bd1cd`, `d7d9831c`, `5a442a06`, `8f7848f2`, `a30921b0`, `aefdb998`, `9aad139c`, `e483253e`, `cb6ebb5c`, `6d80c6c0`. Remote file re-fetches pass; full CI validation pending. |
| FLY-034 | complete (proposed) | Registry row, protocol, opening JSONL event, peer channel-of-record references, watcher script leg, and reader prompt committed. Live VM apply, two ticks, QUE linkage, and second-party ACK pending. Commits: `bf309da5`, `4cc532fd`, `cfc86a70` (backup repo), `5221de66` (backup repo), `5c88cb0e`, `9b11a216`, `254c8963`, `c95a6378`, `98a09729`, `08dfae91`, `2fca7dff`, `0364e1ee`, `5fff5d8a`, `ceeea6e8` (backup repo). |
| CLAUDE + Loopy | complete | `LOOPS.md` saved with a 64-word transition-aware prompt and six-step cycle; CLAUDE.hum/CLAUDE pair routes FLY-034 and adaptive-wait; positive-form lint vocabulary applied. Root projection manually checked; full pair validator pending. Commits: `2230cbf1`, `2835bb1c`, `78fa85d6`, `9d0aabaa`, `82b59a24`, `4d146d80`, `29e37e7e`, `e8a274fe`, `2835bb1c`, `78fa85d6`, `f81d88a6`. |
| Final validation | STALLED | Manual structural checks pass: 39 registry IDs and catalog names match; portfolio date matches registry; graph has 15 nodes / 30 edges / 0 unresolved endpoints; FLY-034 Registry/protocol/store/post-class/peer parity passes; CLAUDE projection matches; Loopy prompt is 64 words. Proposal lifecycle passed on `2702dd78`. Current master checkpoint `d3088968` has Integration portfolio validation, DO Statement Style, graph-matrix-probe, repo gate, and Termux smoke queued/pending after three adaptive-wait polls; jobs remain queued or pending. Vercel status reports build-rate-limit. Live Muse VM apply, two 60-second ticks, QDesk QUE linkage, and second-party ACK remain pending. |
