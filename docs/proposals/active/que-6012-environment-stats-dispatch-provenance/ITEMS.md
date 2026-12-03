# ITEMS — QUE #6012 Environment Stats + Dispatch Provenance

## Scope

Build the Environment Stats page and dispatch-time provenance union contract in `timerloggedout-spec/termux-monorepo`. Keep source observations on the Muse VM; publish a sanitized static projection through the existing GitHub Pages publisher.

## Work items

### QUE6012-01 — Dispatch provenance union schema and generator

- [x] Define the v2 union schema for provider/model, DoE arm, Actions run IDs/attempts, routing, context refs, prompt/tool fingerprints, and pre-flight headroom.
- [x] Generate the stamp after arm selection and before the dispatch receipt/provider execution.
- [x] Merge the immutable dispatch fields into the canonical completion stamp before scoring-plane fan-out.
- [x] Preserve outcome and usage fields from the completed builder execution.
- [x] Add regression tests for required fields, run identity, and dispatch-time preservation.

**Acceptance:** every build-dispatch run emits a schema-valid v2 stamp with populated provider/model, DoE arm, run ID/attempt, routing, context, prompt/tool fingerprints, and pre-flight resource snapshot.

### QUE6012-02 — Environment Stats generator and Page

- [x] Read the Muse VM `availability.jsonl` source through the existing Tailscale SSH transport.
- [x] Read replacement/restoration events from `availability.jsonl` and optional `vm-state.jsonl`.
- [ ] Validate the 537-reading baseline and current source records.
- [x] Render RAM available/used, one-minute load, and replacement-cycle charts.
- [x] Publish only sanitized numeric observations, timestamps, and replacement markers.
- [x] Integrate the page subtree into the existing `gh-pages` publisher.
- [x] Show the pending QUE #5584 fleet rename as a neutral page-footer status.

**Acceptance:** the Page builds from at least 537 source readings, displays all three requested series, and regenerates after source changes. Raw tailnet peer names and machine identifiers stay on the source host.

### QUE6012-03 — Validation and evidence

- [x] Add focused generator and workflow-contract tests.
- [ ] Run repository gate, Termux smoke, and Siglary validation on the exact candidate SHA.
- [ ] Observe one build-dispatch run and read back its emitted stamp.
- [ ] Observe one Environment Stats refresh and verify the published Page route.
- [ ] Record source hashes, run IDs, commit SHA, and Pages URL.

**Acceptance:** code, runtime dispatch stamp, source-backed Page, and deployment each have independently inspectable evidence.
