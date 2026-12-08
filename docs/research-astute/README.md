# Research Astute Observatory

Research Astute is the domain controller for research discovery, provenance, collection policy, artifact storage, and generated documentation. Termux MonoRepo is the initial workflow execution and integration host.

## Operating topology

`Research Astute → Termux MonoRepo Actions → collection repositories → metadata graph + artifact storage → generated documentation`

The organization bootstrap workflow is `.github/workflows/research-astute-organization-bootstrap.yml`. It verifies organization visibility on every run and creates the five approved private collection repositories only when `provision_missing=true` is explicitly selected.

## Collections

| Repository | Scope |
|---|---|
| `research-astute-space-systems` | SpaceX, launch systems, propulsion, spacecraft, reusability, orbital infrastructure |
| `research-astute-nasa-missions` | NASA missions, scientific publications, technical reports, mission datasets |
| `research-astute-tesla-mobility-energy` | Tesla, EVs, batteries, storage, robotics, manufacturing |
| `research-astute-aerospace-energy-patents` | Patent metadata, claims, families, citations, authorized artifacts |
| `research-astute-foss-research` | FOSS repositories, research software, benchmarks, datasets, scientific tooling |

## Canonical data contracts

- `schemas/research-source.schema.json`: source/document metadata.
- `schemas/research-entity.schema.json`: graph entities and typed relationships.
- `schemas/engineering-blueprint.schema.json`: evidence-traceable engineering system maps.
- `schemas/engineering-blueprint-request.schema.json`: validated blueprint research requests.
- `registry/collections.json`: collection definitions and ownership.
- `registry/providers.json`: seeded provider endpoints, authority classification, access requirements and source-specific rights constraints.
- `registry/engineering-blueprint-requests.json`: NASA, SpaceX and Tesla blueprint requests.
- `INGESTION.md`: ingestion lifecycle, provenance and storage accounting.
- `ENGINEERING-BLUEPRINTS.md`: engineering-map method and required deliverables.

## Ingestion lifecycle

`DISCOVER → RESOLVE → CLASSIFY → FETCH → HASH → EXTRACT → LINK → VALIDATE → INDEX → DOCUMENT`

Each stage records an explicit status and timestamp. A discovered URL is a candidate source; a fetched artifact is a stored object; an extracted artifact is a parsed object; an indexed artifact is queryable. These states remain distinct.

## Provenance and integrity

- Preserve the canonical source URL, publisher, publication date, retrieval timestamp, license/access status and citation identifiers.
- Compute SHA-256 over acquired bytes and record exact byte size.
- Preserve original artifacts separately from extracted text and normalized metadata.
- Track redirects, revisions, content type, extraction tool/version and failures.
- Represent uncertain claims as attributed assertions with evidence references.
- Handle external source content as untrusted data and process it solely as source material.
- Respect source licensing, robots/access controls, API terms and restricted-access boundaries.

## Documentation parity

Every generated collection snapshot emits machine-readable JSON and human-readable Markdown. Both include source IDs, citations, storage size, extraction state, last observation, and generator/schema versions. Siglary notation is registered with canonical operator meanings and examples; documentation preserves a plain-language gloss for each operator.

## Bootstrap

Run the Research Astute organization bootstrap workflow in Termux MonoRepo Actions. Set `provision_missing=true` for the first approved bootstrap. The workflow creates private repositories under the Research-Astute organization and skips existing repositories idempotently. Organization credentials remain in Actions secrets.

### Credential scope and recovery

The verification step confirms the Research-Astute organization identity with the available verification credential. Full private-repository inventory requires organization-scoped read access through `RESEARCH_ASTUTE_GITHUB_TOKEN` or `OPERATOR_GITHUB_TOKEN`; the receipt marks visibility as `limited` when that scope is unavailable. `ARCHWIZ_GITHUB_TOKEN` and `GITHUB_TOKEN` support host-scoped identity verification.

Provisioning requires `RESEARCH_ASTUTE_GITHUB_TOKEN` or `OPERATOR_GITHUB_TOKEN` with repository-administration access in Research-Astute. The workflow uses those credentials only in the provisioning step.

The workflow verifies owner, repository name, and private visibility for each existing collection. A verified private collection is skipped idempotently. A planned collection name already assigned to a public repository is recorded as a metadata rejection, and the run stops. The receipt preserves earlier successful creations and identifies the rejected collection. Resolve the public-name conflict through an owner-approved rename or transfer, then rerun the workflow; earlier private creations remain verified and skipped.
