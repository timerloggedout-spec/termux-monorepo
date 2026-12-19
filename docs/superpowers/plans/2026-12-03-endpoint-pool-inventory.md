# Endpoint Pool Inventory Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [x]`) syntax for tracking.

**Goal:** Add an offline inventory that independently counts declared logical endpoints, unique HTTP origins, G4F model pairs, and explicitly observed runtime transports/sockets.

**Architecture:** A standard-library Python module reads the current provider YAML, imports the composed static endpoint maps, and parses the dated G4F snapshot. A strict optional runtime snapshot contributes observed transport/socket counts; absent evidence stays null and unobserved.

**Tech Stack:** Python 3.10+, unittest, argparse, json, pathlib, urllib.parse, importlib.

**Spec:** `docs/superpowers/specs/2026-12-03-endpoint-pool-inventory-design.md`

## Global Constraints

- Keep provider routing, dispatch, quota admission, and transport lifecycle unchanged.
- Perform offline reads only; invoke no network or provider polling functions.
- Keep provider-operation endpoints, catalog endpoints, native-admission endpoints, and G4F provider/model pairs as separate source classes.
- Exclude credentials, secret environment names, URL paths, model IDs, and account-specific data from output.
- Runtime transport/socket counts require an explicit `runtime-transport-observation/v1` input; absent values remain null.

## Review Focus

- YAML indentation or scalar drift → parser rejects unsupported endpoint blocks instead of silently undercounting.
- Invalid or credential-bearing URLs → origin validation rejects the declaration before emitting output.
- Catalog endpoint values represented as strings versus tuples → URL extraction handles both and tests both forms.
- Duplicate origins across registries → source counts retain declarations while aggregate origin counts deduplicate.
- Missing or malformed runtime evidence → absent data is unobserved; malformed data fails with a precise validation error.

---

### Task 1: Offline endpoint inventory

**Files:**
- Create: `scripts/ops/endpoint_pool_inventory.py`
- Create: `tests/test_endpoint_pool_inventory.py`
- Create: `docs/ops/ENDPOINT-POOL-INVENTORY.md`
- Modify: `docs/ops/ENDPOINT-POOL-VIRTUALIZATION.md`
- Modify: `docs/ops/VIDEO-16M-INTERPRETATION.md`

**Interfaces:**
- `parse_provider_config(text: str) -> list[dict]`
- `normalize_origin(url: str) -> str`
- `build_inventory(root: Path, *, catalog_endpoints=None, admission_endpoints=None, runtime_snapshot=None) -> dict`
- CLI: `python scripts/ops/endpoint_pool_inventory.py [--runtime-snapshot PATH] [--output PATH]`

- [x] **Step 1: Write failing tests** for YAML operation extraction, origin normalization/default ports, invalid URL rejection, string/tuple endpoint maps, source overlap and deduplicated origins, separate G4F pair counts, optional runtime observation, malformed runtime evidence, and path/secret omission.
- [x] **Step 2: Run the focused tests** with `python -m unittest tests.test_endpoint_pool_inventory -v`; confirm failures identify missing inventory functions.
- [x] **Step 3: Implement the inventory module** with standard-library-only parsing, import-safe endpoint-map loading, strict runtime snapshot validation, and atomic JSON output.
- [x] **Step 4: Run focused tests** and confirm all pass.
- [x] **Step 5: Run repository-adjacent tests**: `python -m unittest tests.test_endpoint_pool_inventory tests.test_logical_endpoint_pool -v`.
- [x] **Step 6: Add operator documentation** with exact source coverage, schema, CLI examples, data-safety boundary, and the runtime observer contract.
- [x] **Step 7: Update parent docs** to identify the inventory as the measurement gate before router/dispatch integration.
- [x] **Step 8: Commit** as `feat(ops): add offline endpoint pool inventory`.

## Acceptance

- Declared endpoint count counts provider-operation, catalog, and native-admission declarations only.
- Unique origin count deduplicates normalized scheme/host/non-default-port values across those declarations.
- G4F provider/model-pair counts remain a separate source metric.
- Runtime transport/socket values are null and marked `unobserved` without a supplied observer snapshot.
- Inventory generation performs zero network calls and leaves runtime routing unchanged.
