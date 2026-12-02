# Hy-MT3 Translation, Accessibility, and Notation Design

## Intent

Create a reproducible pilot that compares the existing documentation workflow, Hy-MT3 default translation, and Hy-MT3 with controlled terminology, audience style, documentation context, and notation-preservation rules. The program serves Linguist, Accessibility, Notation Matrix, and DoE/MVT work.

## Success

- A versioned source corpus and experiment manifest exist.
- Every output binds to its exact source, condition, model, and run.
- Notation preservation and accessibility/comprehension are primary, independently evaluated outcomes.
- Semantic fidelity, terminology consistency, structural integrity, and correction effort remain visible.
- The registry resolves references and preserves evidence provenance.
- Adoption decisions cite measurements and critical failures.

## Approaches considered

1. **Model-only comparison:** baseline vs. Hy-MT3 default. Lowest setup cost; weak isolation of terminology, style, context, and notation controls.
2. **Three-condition controlled pilot:** baseline, Hy-MT3 default, and Hy-MT3 constrained. Recommended because it separates default model capability from control value while retaining a small cohort.
3. **Immediate full factorial:** 32 conditions across five binary factors. Highest interaction coverage; premature before corpus and rubric calibration.

**Selected:** three-condition pilot, followed by a justified reduced or sequential DoE.

## Architecture

Use repository-native proposal governance, a typed refTemplates catalogue, JSON Schema envelope, standard-library validator, immutable source/output artifacts, and versioned evaluations. Keep the root refTemplates/ directory as the external research-reference lane. Put operational records in config/ref_templates/.

The data chain is Source → Condition → Run → Artifact → Evaluation → Evidence → Decision. Use the existing Context Relationship Index as a metadata-only evidence substrate and the existing Agent Evaluation Framework / 3L0 measurement surfaces for outcome comparison.

## Evaluation

Primary:
- notation preservation;
- accessibility and comprehension.

Secondary:
- semantic fidelity;
- terminology consistency;
- structural integrity;
- human correction effort.

TransRubric is one translation-quality signal. Deterministic structural/notation checks and human review remain independent.

Proposed initial weights: notation 30%, accessibility 30%, semantic fidelity 20%, terminology 10%, structural integrity 5%, correction efficiency 5%. Critical failures trigger review regardless of composite score. Calibrate weights with reviewers before adoption.

## Constraints

- Python standard library for the validator and Termux path.
- JSON Schema draft 2020-12 for the shared record envelope.
- Keep provider keys and raw prompt/completion bodies in approved secret storage or execution systems outside registry records.
- Preserve source and artifact hashes and immutable lineage.
- Keep verified and candidate graph relationships distinct.
- Require proposal lifecycle, repo-gate, Siglary, and Termux smoke evidence on the same candidate SHA.
- Human review governs production publication and canonical notation changes.

## Out of scope

- Production model deployment.
- Automatic documentation publication.
- Provider credential provisioning.
- Full 32-cell factorial execution before pilot calibration.
- New graph datastore or parallel orchestration framework.

## Open builder choices

- Select target languages from actual project demand.
- Select the representative corpus after source inventory.
- Calibrate score thresholds and reviewer protocol before the first scored cohort.
- Select a model-serving environment only after account/runtime access and cost are verified.
