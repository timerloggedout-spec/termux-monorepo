# Hy-MT3 Controlled Translation, Accessibility, and Notation Pilot

**Proposal:** HYMT3-001 through HYMT3-006  
**Repository:** timerloggedout-spec/termux-monorepo  
**Status:** Executing proposal; pilot runtime pending  
**Decision owner:** Repository operator  
**Author/executor:** ChatGPT

## 1. Executive decision

Build a reproducible experiment that compares the existing documentation workflow with two Hy-MT3 treatments. Make notation preservation and accessibility/comprehension the primary outcomes. Measure semantic fidelity, terminology consistency, structural integrity, correction effort, and operational provenance as supporting dimensions.

The experiment treats translation as a controlled transformation. Each source item, model condition, run, artifact, evaluation, evidence record, and decision receives a stable typed reference.

**Recommended first increment:** establish the proposal, registry contract, schema, deterministic validator, and smoke-test integration. Follow with a versioned corpus and the three-condition pilot. Keep model adoption behind measured outcomes and review.

## 2. Why this experiment

The official Hy-MT3 project describes multilingual translation with controls for terminology, style, contextual guidance, and structured content. Its usage material covers preservation of delimiters, placeholders, keys, identifiers, and formatting. The project also publishes TransRubric, a rubric-based translation-evaluation approach.

These capabilities align with the repository's Linguist and Notation Matrix work. The pilot tests the practical value of those controls against the repository's own technical documentation, rather than assuming general fluency establishes quality.

Source references:
- Hy-MT3: https://github.com/Tencent-Hunyuan/Hy-MT3
- TransRubric: https://github.com/Tencent-Hunyuan/TransRubric

## 3. Goals and boundaries

### Goals

1. Establish a representative, versioned source corpus.
2. Compare three controlled translation conditions.
3. Preserve notation, technical identifiers, formatting, and structured data.
4. Evaluate accessibility independently from translation fluency.
5. Record model, prompt, source, output, evaluator, and workflow provenance.
6. Create a reusable refTemplates registry for future DoE/MVT and 3L0/SHE experiments.
7. Publish a decision supported by raw observations and review evidence.

### Scope exclusions for this increment

- Production adoption of Hy-MT3.
- Automatic publication of translated documentation.
- Unattended changes to canonical Siglary definitions.
- A new graph database or parallel orchestration system.
- Claims of accessibility compliance based solely on automated readability scores.
- Provider/model attribution inferred from a GitHub actor.

## 4. Experimental conditions

| Condition | Treatment | Purpose |
|---|---|---|
| COND-BASE | Existing documentation and translation workflow | Establish the current baseline |
| COND-HY-DEFAULT | Hy-MT3 with standard settings | Measure default model capability |
| COND-HY-CONTROLLED | Hy-MT3 with approved glossary, audience style, documentation context, and notation-preservation rules | Measure value added by controls |

Keep source items, language directions, output format, and evaluation rubric fixed within each comparison.

### Later DoE expansion

Use five binary factors after the pilot identifies useful variation:

| Factor | Level A | Level B |
|---|---|---|
| Translation engine | Existing workflow | Hy-MT3 |
| Terminology | Default | Controlled glossary |
| Style | Default | Audience-specific |
| Notation | Standard | Preservation-constrained |
| Context | Isolated | Documentation-aware |

The full factorial contains 32 combinations. Start with the pilot, inspect main effects and failure patterns, then select a justified fractional-factorial or sequential design before expanding.

## 5. Benchmark corpus

Include representative examples from:

- Narrative documentation.
- Technical instructions.
- Accessibility and teammate onboarding.
- Notation-heavy prose.
- Markdown tables and structured data.
- Code-adjacent content containing commands, paths, identifiers, and placeholders.
- Cross-reference content containing links, IDs, and citations.

Each source record binds:
- stable SRC reference;
- source path and revision;
- SHA-256 source hash;
- source and target language;
- content format and corpus class;
- notation inventory reference;
- terminology-set reference;
- collection scope.

Select target languages from actual project demand. Hold language direction constant within each cohort. Record locale and script where they materially affect evaluation.

## 6. Output integrity

Retain the original model output as an immutable artifact. Generate normalized copies as separate artifacts with explicit lineage.

Run deterministic checks for:
- Markdown headings and hierarchy;
- table shape and cell relationships;
- code fences and inline code;
- placeholders, variable names, and identifiers;
- URLs and reference IDs;
- delimiter balance;
- structured-data keys and parseability;
- Siglary operator and notation inventories.

Literal symbol preservation and semantic preservation are separate checks. A matching Unicode token alone leaves semantic integrity unproven.

## 7. Evaluation protocol

### Primary outcomes

**Notation preservation**
- exact token inventory;
- operator and delimiter sequence;
- mathematical/formal expression integrity;
- identifier and reference integrity;
- semantic review of notation in context.

**Accessibility and comprehension**
- task comprehension;
- terminology familiarity;
- reading clarity;
- instruction sequence;
- navigation and reference usability;
- screen-reader behavior where applicable;
- audience-specific task completion.

Evaluate accessibility separately from translation fluency. A fluent output can still confuse the intended audience or change a technical instruction.

### Secondary outcomes

- semantic fidelity;
- terminology consistency;
- structural integrity;
- human correction effort;
- reviewer agreement;
- execution latency and retries;
- provider/model availability and attribution confidence.

Use TransRubric as one translation-quality signal. Combine it with deterministic notation/structure checks and human review. Preserve the raw scores and individual failure classifications.

### Proposed scorecard

| Dimension | Initial weight |
|---|---:|
| Notation preservation | 30% |
| Accessibility and comprehension | 30% |
| Semantic fidelity | 20% |
| Terminology consistency | 10% |
| Structural integrity | 5% |
| Correction efficiency | 5% |

Composite = sum(weight × dimension score). The weights are proposed and require reviewer calibration. Keep every dimension visible. A critical notation, meaning, structural, or accessibility failure triggers a review gate regardless of the composite.

### Severity classes

- critical: materially changes meaning, breaks a required structure, or blocks task completion;
- major: significant quality degradation requiring correction;
- minor: localized issue with limited impact;
- informational: observation without a demonstrated quality defect.

Where practical, blind reviewers to treatment identity. Record original assessments and adjudication separately.

## 8. 3L0 / Agent Evaluation Framework integration

Measure the integrated outcome rather than model popularity or nominal API price.

Capture:
- accepted and rejected outputs;
- critical failure count;
- review and correction minutes;
- execution duration;
- retry count;
- provider and model failures;
- integration failures;
- context and token consumption where available;
- attribution confidence;
- reviewer intervention.

Keep model performance separate from manager/orchestration performance. A model experiment compares outputs under fixed conditions. A manager experiment compares orchestration policies against the same task cohort.

Use the existing Agent Evaluation Framework and Agent Team Orchestration as measurement authorities. The graph supplies provenance and relationships; treatment selection remains with the evidence-backed decision process.

## 9. refTemplates registry

The canonical operational registry lives under config/ref_templates/. It remains separate from the root refTemplates/ external reference-input lane, whose policy is metadata-first and whose submodule pins remain selective.

The shared envelope records:
- schema version;
- stable typed reference ID;
- reference type and title;
- lifecycle status;
- origin URI, repository, revision, content hash, and capture time;
- typed relationships with confidence and evidence state;
- classification and collection scope;
- template and record versions;
- type-specific metadata.

The registry defines 21 types: source, requirement, claim, evidence, condition, experiment, run, artifact, evaluation, rubric, terminology, notation, relationship, decision, pull request, issue, commit, workflow, agent, model, and scope.

The validator enforces unique template IDs and prefixes, ID/type alignment, required metadata, provenance shape, internal relationship resolution, evidence records for verified relationships, and sensitive-field-key exclusion. It uses the Python standard library.

## 10. Provenance and privacy

Record source revisions, hashes, model/version, prompt/configuration hashes, run IDs, workflow/job references, output hashes, evaluator identity, and result state.

Store raw prompts, completions, session context, cookies, credentials, and private key material outside the registry. Record approved references and hashes instead.

Distinguish provider, model, agent, GitHub actor, workflow actor, and commit author. Attribute a model only from invocation evidence.

Keep generated context-relationship artifacts under their existing trusted publisher and schema. Treat stale graph manifests as stale evidence and preserve verified/candidate distinctions.

### Bounded execution loop

Use the six-stage feedback cycle from the supplied Loopy skill:

1. Observe fresh source and workflow state.
2. Choose the highest-value in-scope action.
3. Act through one bounded, reversible change or candidate output.
4. Verify with the recorded acceptance check.
5. Record action, evidence, outcome, and remaining work.
6. Repeat while progress is measurable, then enter a named terminal state.

Terminal states: success, clean_noop, blocked, approval_required, exhausted, and stagnated. Require explicit approval for destructive, irreversible, production, privacy-sensitive, and external-message actions. Re-read current state before consequential operations.

### GitLab synchronization boundary

Treat GitLab synchronization as a separate integration lane. Record canonical GitHub/GitLab branch-pair identity, keep credential names distinct from platform roles, verify authentication at the invocation point, and enforce one active writer per repository/PR/revision key. Use idempotent reconciliation and provenance-aware conflict classification. Keep credential values in approved secret storage and outside registry records.

### Jules and remote execution boundary

Use Jules through the repository's established issue and GitHub Actions workflow paths. Record the task, environment, source SHA, action result, artifact, and review state. Treat a remote agent run as a bounded specialist execution; retain manager ownership of scope, admission, review, and promotion.

## 11. Delivery and gates

1. Repository reconnaissance and proposal registration.
2. refTemplates registry, schema, validator, and focused tests.
3. Versioned corpus, glossary, and notation inventory.
4. Baseline and two Hy-MT3 conditions.
5. Automated checks and human evaluations.
6. Comparison report and decision record.
7. DoE/MVT expansion after pilot evidence.

Required repository gates: proposal lifecycle, repo-gate, Siglary validation, and Termux smoke on the same candidate SHA. Execution, validation, and promotion remain separate states.

## 12. Acceptance criteria

- Every source item has a stable reference and hash.
- Every condition has a versioned configuration.
- Every run identifies source, condition, model, and workflow.
- Every output has an immutable artifact reference.
- Every evaluation identifies artifact and rubric versions.
- Notation and accessibility have independent evaluation paths.
- Critical failures remain visible in reports.
- Verified and candidate relationships remain distinct.
- Decisions cite supporting evidence and limitations.
- A future executor can reconstruct the experiment from its manifest and recorded artifacts.

## 13. Decision rule

Adopt, refine, or reject each configuration from the measured evidence. Require primary-outcome thresholds and critical-failure review before considering the composite score. Publish raw observations, reviewer disagreement, missing data, and corpus limitations alongside the decision.

**Core evidence chain:**

Source → Condition → Run → Artifact → Evaluation → Evidence → Decision
