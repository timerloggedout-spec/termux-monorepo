# Provider Catalogue Competition: Full Provider/Model Pool

**Proposal item:** MSM-025  
**DoE:** DOE-VULTR-CATALOG-001 v3.0.0  
**Current variants:** Incumbent v6.0.0 vs VultrInspired v2.0.0  
**Disposition:** repository-native, offline population and projection; review in progress  
**Execution fabric:** existing Mesh, unchanged

## Decision

Compare two repository-owned catalogue representations over one source-hash-bound full-pool population.

| Catalogue | Version | Implementation | Role |
|---|---:|---|---|
| Incumbent | 6.0.0 | `scripts/provider_catalog_population.py` + `scripts/provider_catalog_competition.py` | Source-preserving full-pool baseline |
| VultrInspired | 2.0.0 | `scripts/provider_model_catalog_vultr_inspired.py` | Loss-aware full-pool projection |

The incumbent v5 collector remains one live-observation source layer. The older Incumbent v5.0.0 / VultrInspired v1.0.0 pair remains available for focused v5-input regression comparisons.

## Population contract

The compiler reconciles distinct evidence populations:

| Source | Population |
|---|---:|
| Quota/service registry | 172 service records / 118 distinct provider keys |
| Dispatch model-lane bench | 91 model records / 89 distinct providers |
| g4f working catalog | 60 providers / 4,241 distinct pairs from 4,242 raw rows |
| g4f endpoint universe | 160 providers / 9,588 enumerated pairs |
| Historical Actions endpoint census | 7,341 verified endpoints, dated 2026-11-01 |

The g4f universe comprises 5,347 upstream-only, 1,156 fork-only and 3,085 overlapping pairs. The 7,341 historical Actions-verified floor and 9,588 enumerated pairs remain separate denominators.

Source-scoped provider identity, exact model identifiers, deduplication and evidence provenance carry through both variants. Candidate enumeration, reported working entries, catalog observations, runtime eligibility, admission, entitlement, quota and inference outcomes remain separate evidence states.

## Incumbent contract

Incumbent v6.0.0 preserves the canonical population and source evidence as the full-pool baseline. The existing v5 collector supplies one observation layer inside the population. Provider-specific wire normalization and live observation remain in their existing adapters and authorized workflows.

## VultrInspired v2.0.0

VultrInspired accepts the canonical `provider-model-population/v1` document and emits a repository-native loss-aware catalogue projection. It preserves source identity and evidence classes while exposing structured limits, modalities, capabilities, lifecycle, access evidence, extensions and diagnostics. Malformed candidate rows with unusable identities are reported and skipped; invalid population structure, duplicate provider IDs, unresolved provider references or provider/source identity mismatches reject the full projection. The projection retains unknown source fields.

Both variants consume the same source-hash-bound population manifest. The paired runner emits both snapshots and a SHA-256 manifest. Publication stages output files, invalidates the prior manifest before replacing data, and publishes the new manifest last.

## Upstream design references

| Repository | Pinned revision | Role |
|---|---|---|
| [vultr/model-catalog-python](https://github.com/vultr/model-catalog-python) | `4a414ab26e1f596cb98b3974a7d12182bf62dab3` | Python schema, normalization and cache design reference |
| [vultr/model-catalog-typescript](https://github.com/vultr/model-catalog-typescript) | `6e55057cb718213937c4c118271f5a2ca1779d0d` | Equivalent TypeScript design reference |

These upstream repositories supply research patterns and provenance pins. Repository-owned Python code supplies implementation. Mesh remains the existing compute/inference execution fabric; Vultr references describe catalogue design only.

## Reproduction

```bash
python3 scripts/provider_catalog_population.py --output-dir /tmp/provider-population
python3 -m scripts.provider_catalog_competition \
  --population-input /tmp/provider-population/population-v1.json \
  --output-dir /tmp/provider-tournament
```

Population compilation and projection use local source files, deterministic transforms and standard-library file I/O. Their execution contract records zero network requests, credential reads and inference calls.

## DoE v3.0.0

The registered experiment compares Incumbent v6.0.0 and VultrInspired v2.0.0 over the same source-hash-bound full-pool population. Factors cover variant, source population, evidence class, record quality, source precision and task family. Responses measure identity coverage, semantic preservation, pricing precision, modality/capability coverage, provenance, diagnostics, deduplication, stratum coverage and resource footprint.

Status remains `planned` pending reproducible paired artifacts and task-level receipts through the existing manager/router/admission/evaluator path. Candidate population supplies candidate identities; execution admission requires separate evidence.

## Promotion

Promotion requires focused regression success, reproducible paired artifacts, exact-head repository gates, Termux smoke, independent review, source/fixture/implementation hashes and explicit operator approval. Runtime adoption remains a separate reviewed change.
