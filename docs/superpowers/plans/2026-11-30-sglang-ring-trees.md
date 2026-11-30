# SGLang Ring Trees Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Publish a provenance-aware SGLang observability dashboard with synchronized Radix Tree and Ring Topology lanes plus execution and performance context.

**Architecture:** A deterministic Python collector projects a versioned JSON observation into a static dashboard feed. A single dashboard page renders independent SVG views for cache radix structure and distributed ring topology, with execution/performance summaries sharing the same observation identity. The first committed fixture is explicitly illustrative; live runtime measurements enter through the documented observation JSON contract.

**Tech Stack:** Python 3, pytest, JSON, HTML, CSS, vanilla JavaScript, native SVG, existing `dashboard.css` and dashboard feed conventions.

**Spec:** `docs/ops/SGLANG-RING-TREES-FEED.md` (created by Task 1).

## Global Constraints

- Preserve the Evidence Projection Surface authority chain: source evidence → validated projection → visualization.
- Keep the dashboard read-only and keep credentials, prompts, completions, tool payloads, and arbitrary repository content outside the feed.
- Keep Radix Tree and Ring Topology as distinct graph models in separate feed blocks and separate SVG renderers.
- Preserve provenance, observation timestamps, source identity, and explicit fixture/live classification.
- Render unavailable measurements as unknown; represent unavailable numeric metrics as `null`, with units carried separately.
- Reuse the repository's dashboard design system, radial/tree/DAG visual language, shared navigation, and test conventions.
- Keep the collector deterministic and network-free; use the committed observation file as its input.
- Use test-first development: establish a failing test, verify the failure, implement the smallest passing change, then run the focused and repository-wide suites.

## Review Focus

- Empty or partially populated observations: emit valid feeds and explicit gaps while preserving unknowns.
- Mixed cache component types: retain Full, SWA, and Mamba identities independently.
- Disconnected, one-worker, and multi-ring topologies: render each topology without fabricated links.
- Missing timestamps, units, and measurements: preserve null/unknown states and source provenance.
- Malformed JSON or unsupported schema versions: fail collection with a clear validation error and leave the published feed unchanged.

---

## File Map

- Create `docs/ops/SGLANG-RING-TREES-FEED.md`: source contract, schema, provenance, metric semantics, and ingestion instructions.
- Create `scripts/dashboards/sglang_ring_trees_feed.py`: deterministic observation validator and feed builder.
- Create `scripts/dashboards/sglang_ring_trees_observation.json`: illustrative starter fixture.
- Create `apps/tribute-dashboard/data/sglang-ring-trees-feed.json`: generated versioned feed.
- Create `apps/tribute-dashboard/sglang-ring-trees.html`: dashboard page and two separate SVG renderers.
- Modify the unified dashboard navigation on the existing published dashboard pages and `apps/tribute-dashboard/sitemap.xml`.
- Create `tests/test_sglang_ring_trees_feed.py`: collector, schema, provenance, unknown-value, and malformed-input tests.
- Create `tests/test_sglang_ring_trees_page.py`: fetch contract, visual lane separation, SVG semantics, navigation, and JavaScript syntax tests.

## Feed Interfaces

Observation input schema: `sglang-observation/v1`.

Required top-level fields:
- `schema`: exact value `sglang-observation/v1`.
- `observation_kind`: `illustrative_fixture` or `runtime_observation`.
- `observed_at`: source observation timestamp.
- `source`: object containing `kind`, `label`, and optional `uri`.
- `radix_tree`: object containing `root_id`, `nodes`, and `edges`.
- `ring_topology`: object containing `workers` and `links`.
- `execution`: object containing request and scheduler observations.
- `performance`: object containing named metric records.
- `gaps`: array of explicit observation limitations.

Published feed envelope: `sglang-ring-trees-feed/v1`, with `schema`, `surface`, `generated_at`, `observation_kind`, `sources`, `honesty_rules`, `data`, and `gaps`.

Collector API:
- `validate_observation(observation: dict) -> None`: raise `ValueError` for unsupported or malformed input.
- `build_feed(observation: dict, generated_at: str | None = None) -> dict`: return the normalized feed without network access.
- `collect(input_path: Path = OBSERVATION, output_path: Path = OUTPUT) -> dict`: read, validate, build, and write the feed atomically.
- CLI: `python scripts/dashboards/sglang_ring_trees_feed.py --input PATH --output PATH`.

Feed graph separation:
- `data.radix_tree`: `root_id`, `nodes[]`, `edges[]`; nodes carry `id`, `label`, `component`, `token_count`, `kv_blocks`, `cache_state`, and source timestamp where available.
- `data.ring_topology`: `workers[]`, `links[]`; workers carry `id`, `rank`, `state`, and optional host/device; links carry `source`, `target`, `collective`, `direction`, `bytes`, `latency_ms`, and `status`.
- `data.execution`: request lifecycle and scheduler/batch summaries.
- `data.performance.metrics[]`: `name`, `value`, `unit`, `observed_at`, and `source`; unavailable values use `null`.

---

### Task 1: Define the evidence contract and collector tests

**Files:**
- Create: `docs/ops/SGLANG-RING-TREES-FEED.md`
- Create: `tests/test_sglang_ring_trees_feed.py`

**Interfaces:**
- Tests import `scripts/dashboards/sglang_ring_trees_feed.py` through the same importlib pattern used by `tests/test_dispatch_tree_feed.py`.
- The collector exposes the three functions defined in Feed Interfaces.

- [ ] **Step 1: Write failing schema tests**
  - `test_rejects_unsupported_observation_schema`: assert `ValueError` for schema `sglang-observation/v0`.
  - `test_requires_separate_radix_and_ring_blocks`: assert `ValueError` when either graph block is absent.
  - `test_preserves_unknown_metrics_as_null`: assert a missing measurement remains `None` and its unit remains explicit.
  - `test_preserves_fixture_classification_and_provenance`: assert observation kind, source label, and observed timestamp survive projection.
  - `test_empty_graphs_emit_explicit_gaps`: assert empty node/worker collections remain empty and gaps remain visible.

- [ ] **Step 2: Run the focused tests and verify expected missing-module failures**
  - Run: `pytest tests/test_sglang_ring_trees_feed.py -q`
  - Expected: collection fails because the collector module is absent.

- [ ] **Step 3: Write the feed contract**
  - Document exact input and output schemas, source classification, graph separation, metric units, unknown-value semantics, and the runtime JSON ingestion procedure.
  - Mark the starter fixture as illustrative rather than a measured SGLang run.

- [ ] **Step 4: Implement the minimal validator and builder**
  - Add `validate_observation`, `build_feed`, and `collect` with the exact interfaces above.
  - Use JSON parsing, deterministic normalization, and atomic output replacement.
  - Preserve supplied graph identifiers, source metadata, timestamps, and gaps.

- [ ] **Step 5: Verify collector tests**
  - Run: `pytest tests/test_sglang_ring_trees_feed.py -q`
  - Expected: all focused collector tests pass.

- [ ] **Step 6: Commit**
  - Commit message: `feat: define SGLang ring trees evidence feed`.

### Task 2: Add the illustrative fixture and generated feed

**Files:**
- Create: `scripts/dashboards/sglang_ring_trees_observation.json`
- Create: `apps/tribute-dashboard/data/sglang-ring-trees-feed.json`
- Modify: `tests/test_sglang_ring_trees_feed.py`

**Interfaces:**
- Fixture conforms to `sglang-observation/v1`.
- Feed is generated by Task 1's `collect` CLI.

- [ ] **Step 1: Add failing fixture tests**
  - `test_fixture_is_explicitly_illustrative`: assert `observation_kind == "illustrative_fixture"`.
  - `test_fixture_contains_distinct_cache_components`: assert component identities include Full, SWA, and Mamba.
  - `test_fixture_ring_links_reference_known_workers`: assert each link endpoint resolves to a worker ID.
  - `test_generated_feed_matches_collector_output`: rebuild to a temporary path and compare parsed JSON.
  - `test_fixture_metrics_carry_units_and_observation_time`: assert each metric has unit and timestamp fields.

- [ ] **Step 2: Run focused tests and verify fixture failures**
  - Run: `pytest tests/test_sglang_ring_trees_feed.py -q`
  - Expected: fixture-specific assertions fail until fixture and generated feed exist.

- [ ] **Step 3: Add a small illustrative fixture**
  - Include multiple radix branches, Full/SWA/Mamba component labels, and a small ring of worker ranks.
  - Include request lifecycle samples and a small metric set with units.
  - Label all sample values as illustrative and include a gap explaining that live runtime telemetry awaits a connected export.

- [ ] **Step 4: Generate the published feed**
  - Run: `python scripts/dashboards/sglang_ring_trees_feed.py --input scripts/dashboards/sglang_ring_trees_observation.json --output apps/tribute-dashboard/data/sglang-ring-trees-feed.json`.

- [ ] **Step 5: Verify focused tests**
  - Run: `pytest tests/test_sglang_ring_trees_feed.py -q`
  - Expected: all collector and fixture tests pass.

- [ ] **Step 6: Commit**
  - Commit message: `feat: add SGLang ring trees starter observation`.

### Task 3: Build the synchronized dashboard renderers

**Files:**
- Create: `apps/tribute-dashboard/sglang-ring-trees.html`
- Create: `tests/test_sglang_ring_trees_page.py`

**Interfaces:**
- Page fetches exactly `./data/sglang-ring-trees-feed.json`.
- Radix renderer consumes only `feed.data.radix_tree`.
- Ring renderer consumes only `feed.data.ring_topology`.
- Execution and performance summaries consume their corresponding feed blocks.

- [ ] **Step 1: Write failing page-contract tests**
  - `test_page_fetches_only_versioned_feed`: assert exactly one fetch URL.
  - `test_radix_and_ring_renderers_are_independent`: assert distinct SVG roots and renderer functions.
  - `test_page_labels_illustrative_data`: assert fixture classification is visible in the page.
  - `test_unknown_metrics_render_as_unknown`: assert null values use an explicit unknown rendering path.
  - `test_dashboard_navigation_and_sitemap_include_page`: assert new nav entry and sitemap URL.
  - `test_inline_javascript_parses`: run each inline script through `node --check`.

- [ ] **Step 2: Run page tests and verify expected missing-page failures**
  - Run: `pytest tests/test_sglang_ring_trees_page.py -q`
  - Expected: tests fail because the page is absent.

- [ ] **Step 3: Implement the page shell**
  - Reuse `dashboard.css`, manifest, versioning script, and existing primary navigation.
  - Add separate Radix Tree, Ring Topology, Execution, Performance, and Evidence sections.
  - Show observation kind, timestamp, source, freshness, and gaps near the top.

- [ ] **Step 4: Implement independent SVG renderers**
  - Add `renderRadixTree(radixTree, svg)` for parent-child cache hierarchy and component labels.
  - Add `renderRingTopology(topology, svg)` for worker/rank nodes and directional communication links.
  - Use native SVG, semantic labels, keyboard-accessible controls, and the repository's direct/passive tether convention.
  - Keep graph-specific node IDs and layout calculations local to each renderer.

- [ ] **Step 5: Add execution and performance projections**
  - Render request lifecycle and scheduler summaries from feed data.
  - Render metric values with units and timestamps; render null as `Unknown`.
  - Keep illustrative classification visible while the starter fixture is active.

- [ ] **Step 6: Verify page tests**
  - Run: `pytest tests/test_sglang_ring_trees_page.py -q`
  - Expected: all page contract and JavaScript syntax tests pass.

- [ ] **Step 7: Commit**
  - Commit message: `feat: render SGLang radix and ring topology lanes`.

### Task 4: Integrate navigation and run repository verification

**Files:**
- Modify: existing published dashboard HTML pages with the shared primary navigation.
- Modify: `apps/tribute-dashboard/sitemap.xml`.
- Modify: `tests/test_sglang_ring_trees_page.py` if the actual navigation page inventory differs from the initial inspection.

- [ ] **Step 1: Pin the complete navigation inventory**
  - Derive the page inventory from the existing dispatch-tree page integration test and current published dashboard pages.
  - Add a test asserting the SGLang page link appears once per page and carries `aria-current="page"` on its own page.

- [ ] **Step 2: Add the SGLang navigation link**
  - Add the same absolute GitHub Pages URL to every page in the inventory.
  - Add the SGLang page URL to the sitemap.

- [ ] **Step 3: Run focused integration tests**
  - Run: `pytest tests/test_sglang_ring_trees_page.py tests/test_sglang_ring_trees_feed.py -q`.
  - Expected: all focused tests pass.

- [ ] **Step 4: Run the repository test suite**
  - Run: `pytest -q`.
  - Expected: all repository tests pass; record any pre-existing failures by test name.

- [ ] **Step 5: Run static checks**
  - Run: `python -m compileall -q scripts/dashboards/sglang_ring_trees_feed.py`.
  - Run: `node --check` for extracted inline scripts through the page test.
  - Validate both JSON files with `python -m json.tool`.

- [ ] **Step 6: Commit**
  - Commit message: `feat: publish SGLang ring trees dashboard`.

### Task 5: Review, publish, and verify delivery

**Files:** all files from Tasks 1–4.

- [ ] **Step 1: Review the complete diff**
  - Check source provenance, fixture labels, unknown values, graph separation, accessibility, responsive layout, navigation consistency, and scope boundaries.
- [ ] **Step 2: Inspect the rendered page**
  - Verify both SVG views render independently, labels remain legible, and feed gaps remain visible.
- [ ] **Step 3: Verify the branch history**
  - Confirm each task has a focused commit and the branch contains only SGLang Ring Trees work.
- [ ] **Step 4: Open a pull request**
  - Title: `feat: add SGLang Ring Trees visualization lanes`.
  - Include architecture, feed schema, fixture classification, tests, and live-ingestion follow-up.
- [ ] **Step 5: Verify CI and report**
  - Report PR URL, commit SHAs, test commands/results, and any remaining live telemetry integration gap.
