# CMP-1 paired packaging study

**Status:** protocol amendment · registered 2026-12-03 · observations pending

## Purpose

Extend the longitudinal adoption census with paired observations that distinguish packaging overhead from skill-content quality. The arms remain:

- `skill_md`: directory-canonical `SKILL.md` with sibling assets.
- `dot_skill`: ZIP package containing identical `SKILL.md` bytes and the same sibling assets.

The canonical source remains editable `SKILL.md`. The challenger is a distribution package; the experiment tests its operational value.

## Unit and controls

One observation is a paired execution of the same task using both packaging arms.

1. Pin identical `SKILL.md` SHA-256 and identical asset-set identity across arms.
2. Hold task class, host surface/version, permissions, model, and environment constant within a pair.
3. Randomize arm order and record it.
4. Blind outcome review to packaging arm where practical.
5. Record task class and measurements; omit raw prompts, credentials, private payloads, and personal data.
6. Retain failed, blocked, and repaired observations.

## Measurements

| Signal | Definition |
|---|---|
| Discovery success | Host discovers the skill through the intended path |
| Task success | Paired task meets predeclared acceptance criteria |
| Discovery latency | Time from discovery request to skill availability |
| Activation latency | Time to load required instructions/assets |
| Authoring effort | Active minutes to create or revise the skill |
| Repair effort | Active minutes to recover from packaging or load failure |
| Integrity | Archive paths, CRC, UTF-8, exactly one `SKILL.md` |
| Asset carriage | Asset count and total bytes required by the skill |
| Portability | Same skill and assets load across declared host surfaces |

The census measures inventory/adoption and archive structure. Paired observations measure operating performance and task outcomes. Keep evidence classes separate.

## Record contract

Each paired observation conforms to `CMP1-PAIRED-OBSERVATION.schema.json`. The record binds both arms to one skill digest and one task class. Keep a record for every attempted pair, including incomplete pairs with a named confounder or failure classification.

## Analysis

Report paired deltas for discovery/activation latency, authoring/repair effort, integrity, portability, and task success. Stratify by host surface and asset profile. Report sample counts, missingness, and confounders beside every aggregate.

A packaging winner requires repeated paired evidence across the declared review point, with task success and integrity preserved. A faster package that degrades task outcomes or asset integrity does not win. `no_selection` remains valid when evidence is mixed, underpowered, or host-specific.

## Review point

Preserve CMP-1's original review point: first 10 scored observations across arms, or a `.skill` adoption proposal, whichever occurs first. Distinguish ten paired observations from ten unpaired arm uses in reporting.

## Automation boundary

`scripts/cmp1_census.py` emits a monthly inventory snapshot. The census emits inventory snapshots; paired performance observations are recorded through the schema and reviewed by the CMP register owner. Paired observations are recorded through the schema and reviewed by the CMP register owner.
