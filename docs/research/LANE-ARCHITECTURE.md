# Research Lane Architecture

Status: IMPLEMENTED design contract
Owner: termux-monorepo management hub
Integration model: lanes may live in sibling organizations (for example Research-Astute) and publish normalized evidence to the hub.

## Principles
1. Research lanes are independent workspaces, not required to live inside the monorepo.
2. The hub consumes evidence, not vendor dashboards.
3. Every resource keeps canonical provenance, observed date, version/commit, evidence status, confidence, and unresolved questions.
4. H0-H3 is a horizon signal, not a truth score.
5. FOSS procurement decisions are explicit and reversible.
6. Malware/reverse-engineering research is authorized defensive/research work only; samples stay isolated from production paths.

## Lane families
- foresight-radar
- ai-technology
- science-research
- foss-developer-tools
- emerging-technology
- agent-observability
- multi-agent-evaluation
- reproducible-environments
- local-edge-arm-android
- agentic-security
- malware-reverse-engineering
- provenance-supply-chain
- accelerators-materials-energy
- procurement-opportunities

## Org separation
Each lane may be hosted by a separate GitHub organization/repository. The hub registry records:
- org/repository
- lane id
- maintainer
- evidence feed
- schema version
- synchronization timestamp
- integration status

The hub must never require write access to a research organization merely to ingest its public evidence.

## Evidence flow
source -> resource registry -> lane evidence -> radar classification -> procurement assessment -> hub digest -> management cockpit

## Required identifiers
Every evidence record has a stable `resource_id`; every digest item has `item_id`; every lane has a stable `lane_id`.

## Termux portability
Lane tooling should prefer Python/std-lib, POSIX shell, JSON/YAML, SQLite, Git, and HTTP interfaces. Heavy services are optional adapters.


## Wikipedia compression lane

The wikipedia-compression lane connects Linguist, Matrices, Reverse Engineering, and Research Astute around lossless Wikipedia compression research.

- **Linguist** owns language-model, tokenization, Siglary, CedrLang, MaxC, and reversible-structure questions.
- **Matrices** owns DoE/MVT design, candidate scorecards, resource profiles, and controlled comparison.
- **Reverse Engineering** owns pinned upstream source, license review, build provenance, architecture lineage, and clean-room decoder analysis.
- **Research Astute** owns competitor intelligence, normalized evidence publication, and research synthesis.

The hub evidence feed is docs/research/wikipedia-compression/evidence/ and uses compression-evidence/v1. BYTE, STRUCTURE, LANGUAGE, and NOTATION results retain separate measurement contracts. The Research Astute organization repository remains a publication target pending organization-side repository scope.
