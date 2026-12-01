# Provider Catalog Competition: Full Provider/Model Pool

**Date:** 2026-11-22  
**Proposal item:** MSM-025  
**DoE:** DOE-VULTR-CATALOG-001 v3.0.0
**Current full-pool design:** Incumbent v6.0.0 vs VultrInspired v2.0.0; v2.0.0 design below is retained as prototype history.  
**Disposition:** native adaptation prototype + pinned upstream design references  
**Runtime state:** Incumbent remains authoritative; VultrInspired is offline evaluation-only.

## Decision

Compare two repository-owned catalogue versions:

| Catalogue | Version | Code | Execution |
|---|---:|---|---|
| Incumbent | 5.0.0 | `scripts/provider_model_catalog.py` | Existing multi-provider collector; live polling remains in its separately configured workflow/runtime |
| VultrInspired | 1.0.0 | `scripts/provider_model_catalog_vultr_inspired.py` | Pure local projection over an incumbent v5 document; offline, standard library only |

The Vultr Python and TypeScript repositories are equivalent upstream references for schema, parser, cache, capability and fixture design. Our competing implementations are Incumbent and VultrInspired; upstream revisions remain in DoE source-reference metadata.

## Incumbent contract

The incumbent is `provider-model-catalog/v5`. Provider-specific wire normalization lives in `scripts/provider_catalog_protocols.py` and `scripts/provider_extension_catalogs.py`. The collector separates catalog observations, price classification, access claims, documented entitlements, credential presence, quota evidence and inference outcomes.

Current v5 records include provider/model identity, pricing, pricing/access classification, access provenance, entitlement verification, cadence, free suffix, context/output limits, selected capabilities, active state and raw-source label. The collector writes normalized output atomically.

Known incumbent limitations include binary-float pricing classification, numeric conversion in some extension adapters, provider-specific modality/capability fragments, absence of a complete raw-payload snapshot and limited model-level issue diagnostics.

## VultrInspired v1.0.0

The local implementation accepts an incumbent v5 document and emits `provider-model-catalog/vultr-inspired/v1`. The paired runner `scripts/provider_catalog_competition.py` writes the incumbent input unchanged, the VultrInspired projection and a SHA-256 manifest. Invoke it with `python3 -m scripts.provider_catalog_competition --input <incumbent-v5.json> --output-dir <catalogue-output-dir>`. It adds structured limits, input/output modalities, capability groups, exact decimal strings for string/integer price inputs, explicit unknown catalog-active state, separate access/entitlement evidence, top-level provider observations, cadence classes, source errors, provenance, unknown-field preservation and indexed diagnostics for malformed rows.

Float-origin prices carry precision-limited diagnostics. Original decimal text is preserved when provider adapters capture it before binary-float conversion. Source-native exact-price capture is a later adapter increment.

VultrInspired is additive and evaluation-only; incumbent collection, routing, model admission, quota policy, credential handling and inference retain their current behavior.

## Upstream references

| Repository | Pinned revision | Role |
|---|---|---|
| [vultr/model-catalog-python](https://github.com/vultr/model-catalog-python) | `4a414ab26e1f596cb98b3974a7d12182bf62dab3` | Python normalization/cache/schema reference |
| [vultr/model-catalog-typescript](https://github.com/vultr/model-catalog-typescript) | `6e55057cb718213937c4c118271f5a2ca1779d0d` | Equivalent TypeScript reference and parity evidence |

Both upstream projects describe equivalent libraries and normalized contracts. Transfer their shared patterns once into our native architecture. Keep upstream source pins as provenance; use repository-owned code and the existing runtime for execution.

## Compute and network boundary

| Activity | Required resources | Status |
|---|---|---|
| Incumbent vs VultrInspired fixture comparison | Existing local Python runtime; CPU/RAM proportional to fixture size | Offline local tests |
| Vultr reference inspection | GitHub source metadata and documentation | Research complete |
| Live catalogue refresh | Network access to an explicitly supported provider endpoint | Separate observation workflow |
| Model inference | Authorized provider endpoint, credentials and quota | Disabled; outside scope |
| Vultr compute provisioning | Vultr compute API/account access | Outside this integration boundary |

The local projection runs against supplied JSON with local CPU/RAM and standard-library file I/O. Vultr promotional compute capacity and hackathon promo-code status remain outside this offline comparison.

## DoE v2.0.0

The registry compares Incumbent v5.0.0 with VultrInspired v1.0.0. The two Vultr repositories remain in source-reference metadata, separately from the experiment variants. Factors include catalogue variant, fixture family, record quality and price representation. Controls use identical incumbent v5 input rows and timestamps.

Responses measure semantic preservation, exact price visibility, modality/capability coverage, unknown-field retention, diagnostics, provenance, evidence-boundary preservation and resource footprint. Execution is offline deterministic; network, credentials and inference are disabled. Results remain planned with an empty artifact list pending paired runs.

## Next implementation sequence

1. Expand fixtures across chat, embedding, rerank, image, audio, video, tools, structured output and reasoning.
2. Add source-native adapter stages that capture exact provider decimal strings before incumbent float classification.
3. Add modality and capability extraction to provider-specific adapters while retaining raw provider extensions.
4. Add deterministic replay and explicit cache freshness only where a supported local snapshot contract exists.
5. Run paired DoE fixtures and publish measurements bound to immutable implementation and fixture revisions.

Each increment receives its own DoE version and remains evaluation-only until separately reviewed and accepted.

## Invariants

- Catalog presence, credentials, entitlement, quota, readiness, health and inference success remain separate facts.
- Missing catalog-active state and entitlement remain unknown.
- Provider-specific wire contracts remain behind existing adapters.
- Catalog evaluation remains observational; provider activation, routing weights, paid retries and inference each follow separate authorization gates.
- Promotion requires separate review and same-commit validation.

## Related sources

- [Provider capability registry](../schemas/provider-capabilities.md)
- [Provider batch implementation](PROVIDER-BATCH-IMPLEMENTATION.md)
- [Provider routing governance](../icm/objects/knowledge/provider-routing.md)
- [Catalogue reference slot and DoE registry](../../refTemplates/19_Provider_Inference_Catalogs/README.md)


## V3 — complete provider/model pool and tournament population

The v2 prototype above compared one live adapter snapshot. That snapshot is one observation layer; the v3 population compiler defines the full incumbent pool from separate repository sources:

| Source | Current source count | Evidence class |
|---|---:|---|
| `ops/quota/registry.json` | 172 service records / 118 distinct provider keys | All-lane service registry |
| `ops/challenge/desk-feed.json` | 91 model records / 89 distinct model-lane providers | Registry model-provider bench |
| `data/g4f-working/providers.json` | 60 providers / 4,242 raw rows / 4,241 distinct pairs | Reference catalog; 100 reported working entries across 15 providers |
| `data/g4f-working/universe.json` | 160 providers / 9,588 pairs | Enumeration: 5,347 upstream-only, 1,156 fork-only, 3,085 overlap |
| Actions endpoint census | 7,341 provider×model endpoints | Historical verified floor dated 2026-11-01 |

The 7,341 Actions-based verified floor and 9,588 enumerated pairs remain separate. The compiler records both with source hashes, keeps provider identities source-scoped, and seeds every candidate with provenance. Enumeration and reported working entries remain candidate evidence; current availability, runtime eligibility, entitlement, quota and inference admission each require separate evidence.

Build the full pool and both catalogue variants:

```bash
python3 scripts/provider_catalog_population.py --output-dir /tmp/provider-population
python3 -m scripts.provider_catalog_competition \
  --population-input /tmp/provider-population/population-v1.json \
  --output-dir /tmp/provider-tournament
```

The incumbent representation preserves the complete population input. VultrInspired v2 projects every candidate into a structured, loss-aware representation while preserving the original candidate and evidence details. Both variants share one source-hash-bound population manifest. Task-specific tournament execution remains behind the existing manager, provider router, exact-model admission, entitlement/quota and evaluator controls. The current implementation seeds the tournament pool; live testing of all 9,588 candidates requires separate task receipts.

The 16-endpoint v5 collector is retained as a live-observation adapter. Its roster supplies one observation layer; the complete population build comes from the full-pool compiler.
