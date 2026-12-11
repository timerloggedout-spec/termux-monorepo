# Nomenclature Equivalency Matrix — Research and Data Contract

**Status:** research proposal; labels and mappings are not runtime authority  
**Version:** 1.0  
**Parent work:** [Issue #320 — Notation Sets](https://github.com/timerloggedout-spec/termux-monorepo/issues/320), [Issue #1115 — Domain Composition Matrix](https://github.com/timerloggedout-spec/termux-monorepo/issues/1115)

## Purpose

Expand the notation matrices from lists of symbols into a governed crosswalk between a *concept* and the different names people and systems use for it: formal terminology, preferred labels, plain-language explanations, colloquial names, community jargon, abbreviations, historical names, ad hoc descriptions, misspellings, and names used by other domains.

The missing umbrella label is best expressed as **terminology / nomenclature equivalency mapping**. For a searchable structured resource, use **Nomenclature Equivalency Matrix** as the project name and **lexical label / semantic mapping** as the standards-aligned terms. “Equivalence” must be qualified: two strings can be alternative labels for one concept, or two concepts can be mapped as exact/close/broader/narrower/related. Those are different relationships.

## Design principles

1. **Concept first, labels second.** Assign a stable concept ID; do not make a string itself the canonical concept.
2. **Preferred does not mean universally best.** Preferred labels are scoped by language, audience, domain, and use case.
3. **Synonym is not a catch-all.** An abbreviation, colloquial phrase, analogy, related concept, translation, and deprecated term should not be silently promoted to exact synonym.
4. **Do not flatten semantic relationships.** A term may be related, broader, narrower, or only approximately equivalent.
5. **Evidence and provenance travel with each assertion.** Capture source URL/DOI, exact quote or locator where available, source type, retrieval date, reviewer, confidence, and status.
6. **Candidate first.** No researched label or cross-domain match becomes implementation/runtime authority merely because it is present in the matrix.
7. **Audience language is an access layer.** Plain-language labels explain concepts; they do not replace formal definitions or proof obligations.

## Proposed label-type vocabulary

| Label type | Meaning | Example pattern | Default equivalence interpretation |
|---|---|---|---|
| `preferred_formal` | Curated canonical term for a domain/context | “morphism” in category theory | Canonical label for one concept, not proof of cross-domain equivalence |
| `preferred_plain_language` | Reviewed explanation for non-specialists | “a structure-preserving arrow/map” | Explanatory paraphrase; not necessarily a synonym |
| `alternative_synonym` | Accepted alternate wording for the same sense | “identity map” / “identity function” where definitions align | Candidate synonym; record domain/sense |
| `colloquial` | Informal community or conversational wording | “glue these functions together” | Informal paraphrase, not automatically exact |
| `ad_hoc` | Locally coined, temporary, or author-specific label | “the pipe step” in a project note | Unverified until reviewed; preserve source context |
| `jargon` | Community-specific shorthand | team or subfield vocabulary | Scoped to community/domain |
| `abbreviation` | Initialism or shortened form | “CT” for category theory | Label variant, disambiguation required |
| `symbolic_notation` | Symbol or expression used to denote the concept/operation | `g ∘ f`, `f ; g`, `g . f` | Must record syntax, direction/order, and domain convention |
| `historical` | Earlier or obsolete term | source-era terminology | Preserve date and source; may be deprecated |
| `deprecated` | Term discouraged by an identified authority | deprecated API/term name | Search compatibility may be retained; do not recommend as preferred |
| `misspelling` | Common or observed spelling error | typo variant | Search-only/hidden label, never semantic equivalence evidence |
| `translation` | Label in another natural language | English/French label pair | Language mapping, not necessarily cross-cultural concept identity |
| `analogy` | Teaching comparison to a different familiar concept | “like a pipeline” | Related explanatory analogy, explicitly not identity |
| `near_synonym` | Overlapping but non-identical meaning | context-sensitive near-equivalent | `close_match` only when evidence supports it |
| `related_term` | Associated concept without equivalence | “functor” related to “morphism” | Related, not interchangeable |
| `external_identifier` | URI, ontology ID, API key, or code | concept URI | Identity is resolved by identifier/provenance, not label string alone |

These are project-level controlled values, not a claim that an external standard defines this exact enumeration. Map them to SKOS properties where appropriate (see sources).

## Semantic relationship vocabulary

| Relation | Use when | Do not use when |
|---|---|---|
| `same_concept_label` | Different labels denote the same concept in the same intended sense | The wording merely explains or resembles the concept |
| `exact_match` | Two concepts are sufficiently equivalent for broad interchange in retrieval/use | Definitions, scope, or operational behavior differ |
| `close_match` | Concepts are near-equivalent but interchangeability is limited/contextual | The concepts are simply associated |
| `broad_match` | Target concept is broader than source | They are exact synonyms |
| `narrow_match` | Target concept is narrower than source | They are exact synonyms |
| `related_match` | Concepts are associated but neither equivalence nor hierarchy is established | The user expects substitution |
| `explains` | Plain-language statement explains a formal concept | Explanation is itself a formal definition |
| `analogy_to` | Term is a pedagogical analogy | The compared concepts are identical |
| `translates_to` | Language-specific rendering | Translation is assumed to preserve every technical nuance |
| `supersedes` | A governed term/version replaces an earlier one | The older term must be erased from history |
| `ambiguous_with` | Same string has multiple senses or concepts | Disambiguation has been established |
| `contradicts` | Sources make incompatible claims about term meaning | Difference is only stylistic |

W3C SKOS distinguishes preferred, alternative, and hidden labels and distinguishes exact, close, broader, narrower, and related mappings. That is the core external design precedent. Use SKOS `prefLabel`, `altLabel`, and `hiddenLabel` for lexical labels where useful; use `exactMatch`, `closeMatch`, `broadMatch`, `narrowMatch`, and `relatedMatch` for concept mappings rather than treating all links as synonyms.

## Required record shape

Minimum conceptual JSON shape (illustrative, not yet a migration or executable schema):

```json
{
  "concept_id": "stable-namespace:concept-name",
  "concept_version": 1,
  "domain_id": "category_theory",
  "preferred_label": {
    "text": "morphism",
    "language": "en",
    "audience": "expert",
    "register": "formal",
    "source_id": "source-or-authority-id"
  },
  "labels": [
    {
      "text": "arrow",
      "label_type": "alternative_synonym",
      "language": "en",
      "audience": "learner",
      "register": "technical",
      "sense_scope": "category_theory",
      "relation_to_concept": "same_concept_label",
      "status": "candidate",
      "confidence": 0.65,
      "evidence_ids": ["evidence-001"]
    },
    {
      "text": "a structure-preserving arrow",
      "label_type": "preferred_plain_language",
      "language": "en",
      "audience": "general",
      "register": "plain_language",
      "relation_to_concept": "explains",
      "status": "candidate",
      "confidence": 0.7,
      "evidence_ids": ["evidence-002"]
    }
  ],
  "definition": "Definition sourced from an authoritative domain reference.",
  "status": "candidate",
  "version": 1,
  "review": {
    "reviewer": null,
    "reviewed_at": null,
    "decision_note": "Do not promote without source verification."
  }
}
```

### Evidence record

Every non-trivial equivalency claim should have a separate evidence record:

- `evidence_id`, `concept_id` and/or `mapping_id`
- source title, publisher/organization, URL, DOI or stable identifier
- source class: standard, primary technical documentation, scholarly publication, encyclopedia, community usage, repository discussion, or model-generated lead
- exact excerpt and locator (section, page, line, issue comment, commit)
- access/retrieval date and publication/update date if known
- evidence role: definition, supports, contrasts, example-of-usage, historical-attestation
- reviewer, confidence, status, and limitations

A search result or model-generated suggestion is a **discovery lead**, not sufficient evidence by itself. Prefer standards and primary sources for formal semantics, scholarly literature for research claims, domain documentation for implementation conventions, and repository comments/commits for project-local usage.

## Illustrative notation records from Issue #320

| Concept/operation | Formal/domain label | Plain-language rendering | Important guardrail |
|---|---|---|---|
| Category-theoretic composition | (g \circ f) | “apply (f), then (g)” | Mathematical convention composes right-to-left in the expression |
| Left-to-right composition convention | `f ; g` or `f >>> g` in some ecosystems | “do (f), then (g)” | Same conceptual operation only after confirming type/order conventions |
| Lean composition | `f ≫ g` | “compose (f) followed by (g)” | Preserve Lean's type and argument conventions; do not equate syntax blindly |
| Haskell monadic bind | `m >>= f` | “feed a computation's result into the next step” | **Not simply ordinary function composition**; monadic structure and types matter |
| Identity morphism/function | `id_A`, `1_A`, `id` | “leave the value/structure unchanged” | Scope and type matter; notation can collide across domains |
| Exponential object | (Y^X) | “an object of maps from (X) to (Y)” in a suitable closed category | Do not collapse categorical exponential objects with set cardinality ( |Y|^{|X|} ) |

These are seed examples, not promoted equivalences. Verify each against authoritative domain references and the exact repository discussions before changing any implementation or notation registry.

## Domain expansion: group_theory (candidate, 2026-11-01)

Owner-ordered domain addition. All records `candidate` per the candidate-first rule; sources primary = Dummit & Foote, *Abstract Algebra* (3rd ed.) and Fraleigh, *A First Course in Abstract Algebra*; Wikipedia tertiary/orientation only. Machine-readable records live in `nomenclature-matrix/seed.json` (domain_id `group_theory`: 13 concepts, labels in {preferred_formal, plain, synonym, symbolic_notation}, 4 mappings).

| Concept | Formal label | Symbolic notation (direction/order) | Plain rendering | Guardrail |
|---|---|---|---|---|
| group | group | `(G, ·)` | a set with a combining rule that can always be undone | Requires associativity + identity + inverses; a set with any operation is not yet a group |
| identity element | identity element | `e` (also `1` multiplicative, `0` additive) | the element that changes nothing | Unique per group; notation collides across domains — scope by group |
| inverse | inverse | `g⁻¹` (additive: `−g`) | the element that undoes another | Unique per element; `(ab)⁻¹ = b⁻¹a⁻¹` — order reverses |
| binary operation | binary operation / composition | `·`; `∘` composes right-to-left (`g ∘ f` = f, then g) | the rule for combining two elements | Convention varies (multiplicative vs additive vs composition); record which per source |
| subgroup | subgroup | `H ≤ G` | a smaller group inside a bigger one | Subset alone is not a subgroup — closure + inverses required |
| normal subgroup | normal subgroup | `N ⊲ G` | a subgroup unchanged by conjugation | Normality is relative to the ambient group; not every subgroup is normal (abelian groups: all are) |
| quotient group | quotient group | `G/N` | collapse N to the identity | Defined only for NORMAL N; cosets of a non-normal subgroup do not form a group |
| homomorphism | group homomorphism | `φ: G → H`, `φ(ab) = φ(a)φ(b)` | a map respecting the combining rule | Structure-preserving ≠ bijective; kernel measures the failure of injectivity |
| isomorphism | group isomorphism | `G ≅ H` | same structure, different names | `≅` is domain-relative (groups vs categories vs sets); never read as equality |
| abelian group | abelian group (= commutative group) | operation commutes: `ab = ba` | order of combining does not matter | Named for Abel; 'commutative' is a true synonym here, unlike near-synonyms elsewhere in this matrix |
| group action | group action | `G ↷ X`; `G × X → X` | a group moving points of a set | An action is a homomorphism into Sym(X); the same group can act in inequivalent ways |
| symmetry group | symmetry group | `Sym(X)` | all structure-preserving rearrangements | Sym(X) is for sets; geometric objects use their automorphism/isometry groups — related, not identical |
| kernel of a homomorphism | kernel | `ker φ` | everything the map collapses to nothing | Lossy maps MUST name their ker; ker φ is always normal in the domain; G/ker φ ≅ im φ |
| category of groups | Grp | `Grp` (objects: groups; morphisms: homomorphisms) | the world of groups and their maps | Grp is a category OF groups — not itself a group; do not file under group |

**Operational crosswalks (fleet notation spec, CLAUDE.md §Notation, 2026-11-01).** The fleet writes in the (G, ∘) frame: closure + associativity for ∘, `e` = ∅-op (no-op), `x⁻¹` = correction/undo, `⟨S⟩` generated subgroup, `≤` subgroup, `◁`/`⊲` normal, `G/H` quotient, `G ↷ X` action, `Sym` symmetry group. A homomorphism IS a composition-preserving map — a crosswalk that breaks ∘ is a defect, not a variant. `≅` is proof-gated (no proof ⇒ write `≈`). Lossy maps must name their kernel. **Non-abelian is the default**: never assume `ab = ba` unless the group is stated abelian.

Cross-domain links (all `related_match`, candidate): binary operation ↔ category_theory.composition (the operation is composition in the one-object-category view; direction conventions per the composition rows above) · identity element ↔ category_theory.morphism (e is the identity morphism in that view; cf. the 'Identity morphism/function' row) · Grp ↔ category_theory.morphism (definitional: morphisms of Grp are homomorphisms). **Monoid adjacency flag:** a group is a monoid *with inverses*; Haskell/FP `Monoid` has no inverse law, so Monoid ¬= group — adjacency recorded in seed mapping `map-gt-group-monoid-adjacency` at low confidence precisely to block any equivalence claim until a monoid concept is seeded and reviewed.

## Workflow and promotion policy

1. **Discover:** extract candidate terms from Issue #320, related issues/PRs, comments, branch docs, and commits.
2. **Normalize:** assign concept IDs; preserve raw source text and commit/comment URLs.
3. **Classify:** label type, audience, language, domain, register, temporal status, and proposed relation.
4. **Evidence:** attach sources supporting the meaning and the asserted relationship.
5. **Disambiguate:** flag homonyms, overloaded symbols, domain conflicts, direction/order mismatches, and near-synonyms.
6. **Review:** human/domain reviewer approves, rejects, or requests evidence.
7. **Validate:** enforce schema, controlled values, referential integrity, source links, confidence bounds, and no unsupported exact matches.
8. **Project:** generate notation/INDEX/ICM views from the authoritative data; do not hand-maintain competing copies.
9. **Version:** keep immutable history of changes, rationale, provenance, and reviewer decisions.
10. **Audit:** periodically detect stale URLs, source changes, contradictory definitions, deprecated labels, and unreviewed candidates.

Suggested lifecycle: `discovered → candidate → evidence-backed → reviewed → accepted`, with `rejected`, `deprecated`, and `superseded` as explicit outcomes. Do not use confidence alone as a substitute for review or formal semantic checks.

## Source references

1. **W3C, SKOS Simple Knowledge Organization System Reference** — defines preferred/alternative/hidden lexical labels and semantic/mapping relationships, including exact/close/broader/narrower/related mappings.  
   https://www.w3.org/TR/skos-reference/
2. **W3C, SKOS Primer** — examples of preferred labels, synonyms, near-synonyms, abbreviations, acronyms, misspellings, and mapping concepts.  
   https://www.w3.org/TR/skos-primer/
3. **Wolfram Language, WordData** — sense-sensitive synonym and broader/narrower-term lookup; illustrates why word matching must be scoped to meaning/sense.  
   https://reference.wolfram.com/language/ref/WordData.html
4. **Wolfram Function Repository, SynonymGraph** — synonym graph exploration; useful as a candidate-discovery aid, not an authority for technical equivalence.  
   https://resources.wolframcloud.com/FunctionRepository/resources/SynonymGraph/
5. **Wikipedia, Category (mathematics)** — general orientation for category-theory terminology; use as a tertiary overview and verify formal claims against textbooks or authoritative domain sources.  
   https://en.wikipedia.org/wiki/Category_(mathematics)
6. **Repository source: Issue #320 — Notation Sets** — origin of the cross-domain notation matrix and its candidate comparisons.  
   https://github.com/timerloggedout-spec/termux-monorepo/issues/320
7. **Repository source: Issue #1115 — Domain Composition Matrix** — source-of-truth boundary and evidence/versioning contract.  
   https://github.com/timerloggedout-spec/termux-monorepo/issues/1115
8. **Repository source: Issue #274 — Linguist/Grimoire/A2A governance** — related guidance on canonical sources, symbolic mappings, and separation of representation from security guarantees.  
   https://github.com/timerloggedout-spec/termux-monorepo/issues/274

## Research limitations and resource policy

- Wolfram's semantic/context search returned useful documentation for sense-aware synonyms and lexical graphs, but its direct natural-language queries for this project's custom phrase did not identify an established named standard. Therefore this proposal uses “Nomenclature Equivalency Matrix” as a project label, not as a claim that a universal standard already exists under that name.
- Web/search snippets are discovery evidence; cite the underlying standard/page in any promoted record.
- Scite connection in this session presented a credit-card-required seven-day trial. No trial was activated. Scite-derived claims are therefore not asserted in this document.
- Scholarly search can expand the bibliography in a later pass; this initial version is grounded in W3C standards, Wolfram documentation, and the repository's own provenance.

## Research expansion: colloquial, ad hoc, and near-equivalent terminology

The candidate seed now adds explicit concepts for lexical labels, controlled vocabularies, colloquial-to-formal mapping, and near-synonymy. The seed also records source leads from W3C, Wolfram, DARIAH-Campus, the J. Paul Getty Trust, Europe PMC/BioHackrXiv, Wikipedia, and scholarly linguistic research. Wikipedia is orientation-only; normative claims should be verified against the standard or primary research source.

### Terminology rule: label type is not mapping relation

A label is a string attached to a concept. A mapping is an assertion connecting concepts or vocabularies. Do not represent colloquial language as an exact synonym merely because a practitioner uses it to discuss the same general topic. Store it as a candidate label or a scoped mapping, and preserve its register, audience, language, domain, source, and evidence.

### Candidate vocabulary additions

- `hidden_search_alias`: a retrieval-only spelling or form that should not ordinarily be displayed as the preferred user-facing label. This is aligned with the SKOS hidden-label use case for search indexing; it is not an endorsement of the spelling.
- `preferred_plain_language`: a reviewed explanation for a specified audience, not necessarily a lexical synonym.
- `colloquial` / `ad_hoc`: a community-used or locally coined expression. Keep provenance and local scope; do not silently globalize it.
- `near_synonym` / `related_term`: useful for discovery but not sufficient evidence for interchangeability.

The broader terminology proposal and its cross-domain mappings remain candidate-only. The x86 instruction-name records are a separate, evidence-backed (partial) import documented below; they add no canonical operation mapping. Source discovery by Wolfram, Parallel Search, Liner, Firecrawl, or SciSpace is a provenance lead; it does not independently promote a row. Scite was not used because its trial gate required a payment card, and no subscription was activated.


## Candidate expansion: architecture vocabulary and term mapping (2026-12-09)

⌖scope → DO keep this addition inside the Linguist Matrice and its existing candidate seed.

▶action → DO use the user-supplied Perplexity resource map as a discovery index for architecture-specific concepts, labels, source locators, and future cross-architecture term mappings.

⊗constraint → At initial import, retain the supplied Markdown export as the content record; mark the hosted thread and each cited locator `unverified` until source-level review. The later source-check sections record narrowly scoped lifecycle changes.

⤵output → DO store architecture terms in `nomenclature-matrix/seed.json` under `architecture_terms`, with relational equivalents in `nomenclature-matrix/schema.sql`. The existing concept `mappings` collection carries typed cross-concept relations; each architecture-term row carries a nullable `canonical_operation_concept_id` to support later alignment to a shared operation vocabulary.

~state → The initial import was candidate-only; later evidence-backed exceptions are recorded in the source-check sections below. Remaining source review and owner-supplied mappings precede broader promotion or a separate proposal.

### Mapping boundaries

- Keep `x64` as a candidate alternate label on `x86-64`; record the `x86-64` → `x86` family relation as `broad_match`, because the target is broader than the source.
- Keep Arm A32, A64, Thumb, and A-profile; AMD RDNA/CDNA; and NVIDIA PTX as candidate terms at their stated architecture layers. PTX remains a virtual-ISA term.
- Keep StableHLO and HLO as compiler-IR terms, separate from the TPU architecture concept. Their links to TPU use candidate `related_match` relations, rather than ISA equivalence.
- Keep TPU and Groq LPU at architecture level. Hardware characteristics, ISA availability, instruction counts, resource coverage, and source versions remain provisional where the supplied map reports them.
- Seed canonical-operation concepts for addition, load, and matrix multiplication without assigning architecture-specific opcodes. Populate those mappings only after term-level sources and operation scope are reviewed.

### Programmatic architecture-term fields

Each row has `term_record_id`, `concept_id`, nullable `canonical_operation_concept_id`, `arch`, and `architecture_layer`; instruction-level fields include `mnemonic`, `encoding`, `operands`, `category`, and `source_version`. Architecture comparison fields include `scheduling`, `main_memory`, `compute_primitive`, `isa_size`, `isa_size_unit`, `isa_size_basis`, `host_dependent`, `public_isa`, and `public_isa_claim`. `claim_status`, `mapping_status`, `status`, `source_ids`, and `notes` preserve verification, mapping lifecycle, and provenance. Unknown values remain JSON `null` and SQL `NULL`; booleans and numeric size values use typed fields.

The schema stores `architecture_term_sources` separately and indexes architecture, layer, and canonical-operation references. `mappings` continues to distinguish `same_concept_label`, exact/close/broad/narrow/related matches, and other relation types. A populated shared-operation reference supports comparison across architectures while leaving each source-specific mnemonic, encoding, and version independently traceable.


### x86 instruction-level catalog import (2026-12-09)

⌖scope → Add instruction-level x86 vocabulary inside the existing candidate seed, without changing the Matrice schema or adding a separate proposal.

▶action → The seed now holds 1,308 distinct-mnemonic concepts with definitions and 1,308 corresponding `machine_isa` term records. Each record represents one valid source form for that mnemonic: `concepts.preferred_label` and `concepts.definition` carry that form's name and source-derived definition; `architecture_terms` carries the mnemonic, representative encoding and operands, source version, source IDs, and a source-row locator in `notes`. The choice prefers a form valid in 64-bit mode where available; otherwise it uses a valid legacy form.

⊗constraint → This is a reduced vocabulary, not a mirror of the 3,595-form source CSV: one representative form per distinct mnemonic is retained and other encoding forms are omitted. At import, the records were `candidate`; the pinned-edition check below now promotes all 1,308 x86 concepts and terms to `evidence_backed` for mnemonic presence only. Term claims stay `partially_verified`; definitions, representative encoding and operands, mode validity, and feature flags remain unchecked field-by-field. All mappings remain `unmapped`, with no canonical operation assigned. The source repository declares MIT, while its README cites Intel SDM Volume 2 without pinning an edition or upstream license; that lineage limitation remains recorded. The CSV row marked invalid in all mode columns (`ARPL`) is excluded.

⤵output → At import, added 1,308 candidate instruction concepts and 1,308 machine-ISA term records. The source corpus and one-off parser remain outside the repository; downloaded content was parsed only as CSV data. Existing ADD/LODS/TDPBSSD operation candidates remain unchanged.

~state → Definitions and operation crosswalks await review; no automation or new data pipeline was added.


## Pinned Intel SDM check and x86 import count (2026-12-09)

⌖scope → Verify the x86-csv instruction vocabulary against a pinned official Intel edition and count the terms represented in the Matrice.

▶action → Checked all 1,308 distinct imported mnemonic strings against Intel’s [official Volume 2 instruction reference](https://cdrdv2-public.intel.com/835757/325383-sdm-vol-2abcd.pdf), Order Number 325383-085US, October 2024 (PDF SHA-256 `9e7e8214b2ec35082c10e89c4ca63870a733bf91bf45c76421c6cc722d37b72f`). The manual’s A–Z reference and the separate Xeon Phi Chapter 8 together contain each exact mnemonic token. Each imported x86 term row in `seed.json` records a printed-page locator.

⊗constraint → Promote the 1,308 x86 concepts and term records to `evidence_backed` for mnemonic existence only. Term claims stay `partially_verified`; CSV-derived definitions, representative encodings and operands, mode-validity, and feature annotations remain unchecked field-by-field. Keep all x86 mappings `unmapped` and canonical-operation links null. The unpinned upstream-lineage record remains `unverified`; the cross-check does not establish that the 2021 CSV exactly reproduces or is licensed by this 2024 manual.

⤵output → Use `architecture_terms` rows with the `x86-instr-x86csv-c638bbba-` prefix as the imported-term count: **1,308 rows, 1,308 distinct mnemonics, and 1,308 corresponding concepts**. The source CSV instead has 3,595 instruction-form rows and 1,309 raw distinct names; `ARPL` is excluded because all three source mode columns mark its row invalid. The seed-wide total is 1,350 architecture-term rows; the x86 import contains 1,308. Owner clarification: “Standard Engineering language” denotes ASD-STE100 Issue 9; 1,308 remains the x86-csv mnemonic count. See the separate source review for the ASD-STE100 term counts.

~state → Mnemonic presence is supported by the pinned manual; full field verification and operation mappings remain open. The 13 broad architecture terms and 29 operation-candidate rows retain their existing statuses.

## x86 representative-field evidence update (2026-12-10; supplemental review 2026-12-11)

All 1,308 x86 records have five field assertions—6,540 total. The initial pass used Intel’s [official Volume 2 SDM](https://cdrdv2-public.intel.com/835757/325383-sdm-vol2abcd.pdf), Order 325383-085US, October 2024 (SHA-256 `9e7e8214b2ec35082c10e89c4ca63870a733bf91bf45c76421c6cc722d37b72f`). A supplemental review of the 12 records without unique Intel opcode rows found direct evidence for parts of nine records; 41 assertions moved from open to supported, while three records remain wholly open: VMOVD, VPINSRW, and XCHG AX,r16.

| Field | Verified | Partially verified | Open |
|---|---:|---:|---:|
| Definition | 1,220 | 1 | 87 |
| Representative encoding | 847 | 457 | 4 |
| Operands | 1,301 | 3 | 4 |
| Mode validity | 0 | 1,304 | 4 |
| Feature flags | 669 | 4 | 635 |

The remaining partial/open evidence preserves specific boundaries: Intel’s combined mode columns do not establish an independent 16-bit result; LAHF’s 64-bit availability is gated by CPUID.80000001H:ECX[0] while it is always available in other modes; FBLD’s Intel operand spelling is `m80bcd` rather than the seed’s `m80dec`; INT 3’s dedicated `CC` form is distinct from general `INT imm8` / `CD 03`; VPINSRB’s SDM encoding notation omits the seed’s `NDS` token; and VMOVDQU32’s summary row (`mm128`) differs from its prose (`m128`). Blank CPUID cells are recorded without inferring feature absence. The detailed row-level evidence and sources appear in [`nomenclature-matrix/RESEARCH-SOURCES.md`](./nomenclature-matrix/RESEARCH-SOURCES.md).

The seed stores one assertion per x86 term and field in `architecture_term_field_evidence`, with matching SQL storage and validator coverage. No record is fully verified across all five fields. X86 terms remain `partially_verified`, evidence-backed for mnemonic presence, `unmapped`, and null-linked to canonical operations. The 13 broad terms, 29 operation candidates, and existing STE corpus remain unchanged.

## ASD-STE100 Issue 9 vocabulary evaluation (2026-12-09)

⌖scope → Include all rows from the pinned public Issue 9 base and technical-word files in the existing Linguist Matrice for research evaluation.

▶action → Preserve each JSONL row and its source status, type/category, examples, definitions, spellings, alternatives, file/row locator, and pinned provenance. Apply the existing typed label scheme: 881 approved base entries → `preferred_plain_language`; 1,278 rejected entries with explicit alternatives → `alternative_synonym`; 41 rejected entries without alternatives → `related_term`; and 779 TN/TV entries (616 TN, 163 TV) → `jargon`.

⊗constraint → All 2,979 lexical records and 1,847 alternative links remain `candidate`. Library `approved`/`rejected` labels remain separate from Matrice lifecycle status. Alternative links use candidate `related_match`, preserving source suggestions without claiming exact equivalence. The source has no slang/colloquial flag; the import assigns no unsupported colloquial register.

⤵output → `seed.json` now contains 2,979 `lexical_terms` and 1,847 `lexical_mappings`. Of the alternative links, 1,664 resolve to included approved terms (1,580 exact name/type/category; 84 exact name/type with a category difference); 183 retain the source target text without an included approved match. The relational schema and validator cover both collections. Full source details and the exact source ledger appear in [`nomenclature-matrix/RESEARCH-SOURCES.md`](./nomenclature-matrix/RESEARCH-SOURCES.md).

~state → Source statuses and all four duplicate `(name, status, type_, category)` rows are preserved; official ASD entry-level page locators and any independently confirmed slang/colloquial assignments remain open for later review.
