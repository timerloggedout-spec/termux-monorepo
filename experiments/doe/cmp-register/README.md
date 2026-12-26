# cmp-register — comparisons evaluated over time

Owner order (2026-11-01): comparison *examples* are evaluated
empirically over time, not settled by preference. This register
is their home; each entry names its arms, its responses, its
evidence sources and its review point at opening. Fleet work
generates the evidence as it runs.

Open entries:
- CMP-1: `SKILL.md` (directory-canonical) vs `*.skill`
  (single-file) skill packaging.
- CMP-2: new-competition routing — dedicated Competitions
  Opportunity manager channel vs folding into Challenge
  Management oversight. First instance: `.approxination`,
  routed via the dedicated channel created 2026-11-01.

New examples append as CMP-n entries by amendment PR.

## CMP-1 measurement protocol

The monthly census records source/package counts, SHA-256 identities, byte sizes, sibling asset carriage, and archive integrity. It measures adoption and package shape; paired observations measure execution performance and task effectiveness.

- Paired study: [CMP1-PAIRED-STUDY.md](CMP1-PAIRED-STUDY.md)
- Observation schema: [CMP1-PAIRED-OBSERVATION.schema.json](CMP1-PAIRED-OBSERVATION.schema.json)
- Census runner: [scripts/cmp1_census.py](scripts/cmp1_census.py)

Paired observations hold skill content and assets constant, randomize arm order, and record discovery, activation, task outcome, authoring/repair effort, integrity, and portability. The original ten-observation review point remains in force; reports distinguish paired observations from unpaired arm uses.
