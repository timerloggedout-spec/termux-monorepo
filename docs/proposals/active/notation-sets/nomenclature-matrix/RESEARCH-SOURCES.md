# Nomenclature Equivalency Matrix — Research Sources and Evidence Ledger

**Research snapshot:** 2026-10-20  
**Status:** evidence ledger; promotion is limited to the source-checked x86 mnemonic entries documented below; no crosswalk is accepted here
**Parent:** [Notation Sets #320](https://github.com/timerloggedout-spec/termux-monorepo/issues/320) · [Domain Composition Matrix #1115](https://github.com/timerloggedout-spec/termux-monorepo/issues/1115)

## Research question

How should one represent formal terminology, lay explanations, colloquial/community language, ad hoc names, abbreviations, hidden search aliases, and related concepts without falsely treating lexical resemblance as semantic equivalence?

## Findings supported by sources

### 1. Keep labels separate from concepts and mappings

The W3C [SKOS Reference](https://www.w3.org/TR/skos-reference/) models concepts with lexical labels and distinguishes preferred, alternative, and hidden labels. It also provides distinct semantic and cross-vocabulary mapping relationships, including hierarchical, associative, close-equivalent, and exact-equivalent links. The [SKOS Primer](https://www.w3.org/TR/skos-primer/) gives practical examples and explains the role of hidden labels in retrieval.

**Design consequence:** a label type answers “what kind of name is this?” A mapping relation answers “how are these two concepts related?” Never overload either field to mean both.

### 2. Sense and context must be explicit

Wolfram's [WordData documentation](https://reference.wolfram.com/language/ref/WordData.html) supports sense-specific lexical records and exposes definitions, synonyms, broader terms, narrower terms, usage fields, and usage types. Wolfram's [Concept entity documentation](https://reference.wolfram.com/language/ref/entity/Concept.html) includes alternate names, broader/narrower concepts, equivalent entities, similar entities, and WordNet sense information.

**Design consequence:** capture domain, language, sense, audience, and register where available. A general-language synonym result is a discovery lead, not proof that two technical concepts are interchangeable.

### 3. Colloquial language needs an explicit bridge to formal vocabularies

Markham and McLaughlin, [“CWLD: Mapping colloquial wet lab language to ontologies”](https://europepmc.org/article/PPR/PPR570729) (BioHackrXiv preprint, 2022; DOI [10.37044/osf.io/p85m9](https://doi.org/10.37044/osf.io/p85m9)), describe a mismatch between formal ontology terms and practitioners' colloquial language, and a project to collect colloquial expressions and map them to ontology terms.

**Design consequence:** include `colloquial` and `ad_hoc` as explicit label classes, preserve where the expression was observed, and record mapping evidence independently. The source supports the need for this class of workflow; it does not validate any unrelated project-specific slang.

### 4. Cross-vocabulary equivalence must not be assumed

DARIAH-Campus, [“Controlled Vocabularies and SKOS”](https://campus.dariah.eu/resources/hosted/controlled-vocabularies-and-skos), summarizes SKOS mapping distinctions such as exact, close, broader, narrower, and related match. The J. Paul Getty Trust's [CONA / Getty Vocabularies introduction](https://www.getty.edu/research/tools/vocabularies/cona_intro.pdf) describes equivalence, hierarchical, and associative thesaurus relationships and shows multilingual vocabulary practice.

The scholarly study [“Lexical-semantic Mapping between Chinese and English Controlled Vocabularies in the Domain of Chinese Art”](https://doaj.org/article/153f2f1b9bbf4044b5c8210307ec1ef4) reports that only about one-third of the examined NPM-CV terms mapped as exact equivalences to AAT terms, while many more had hierarchical relationships. This is a domain-specific study, not a universal rate; its value here is demonstrating that vocabulary mapping frequently produces non-exact relationships.

**Design consequence:** exact match should be the strongest and most carefully reviewed relation. Preserve close, broader, narrower, and related relations rather than collapsing them into “synonym.”

### 5. Near-synonymy is a separate lexical-semantic issue

The SciSpace search surfaced [“On the Differentiation Between Synonyms and Near-synonyms”](https://doi.org/10.3969/j.issn.1000-5218.2002.05.013). Its returned abstract distinguishes sameness of lexical meaning from similarity of meaning and discusses the role of conceptual correspondence.

**Evidence limitation:** the record was discovered through SciSpace's paper index; full-text verification and bibliographic cross-checking remain desirable before treating it as a primary theoretical authority.

### 6. Wikipedia is orientation, not normative authority

The [Wikipedia overview of SKOS](https://en.wikipedia.org/wiki/Simple_Knowledge_Organization_System) was found as an accessible entry point. Use it to navigate concepts, but cite the W3C Recommendation for normative claims about SKOS.

## Research resources and coverage

| Resource | Use in this pass | Evidence boundary |
|---|---|---|
| Wolfram | Looked up lexical sense, synonym, broader/narrower and concept properties | General lexical resources do not prove domain equivalence |
| Wikipedia | Located the SKOS overview | Orientation only; prefer W3C for normative claims |
| SciSpace | Discovered research on synonymy and near-synonymy | Search metadata/abstract; full-text verification pending |
| Parallel Search | Retrieved W3C SKOS, CWLD, Getty and mapping references | Search excerpts are discovery evidence; cited source pages remain the authority |
| Agentic Search by Liner | Cross-checked SKOS and controlled-vocabulary references | Search output is a research aid, not a normative source |
| Firecrawl | Retrieved relevant source snippets for W3C SKOS and CWLD and surfaced DARIAH resources | Scrape/search results do not replace source-level review |
| Scite | Not used | The offered trial required a payment card; no trial or paid subscription was activated |

## Vocabulary rules to encode

- `preferred_formal`: preferred technical name in a scoped domain.
- `preferred_plain_language`: reviewed explanation for a stated audience; not automatically a synonym.
- `alternative_synonym`: alternate lexical form for the same intended sense; evidence required.
- `colloquial`: informal community/practitioner expression with provenance.
- `ad_hoc`: locally coined or task-specific label; preserve local scope and author/source.
- `jargon`: community- or profession-specific usage; distinguish from the formal term.
- `abbreviation`: shortened form; expand and disambiguate where possible.
- `symbolic_notation`: symbol or expression whose semantics are domain-dependent.
- `historical` / `deprecated`: time-sensitive form; retain lifecycle and replacement links.
- `translation`: language-to-language relation, not automatic conceptual equivalence.
- `analogy`: explanatory comparison, never exact identity.
- `near_synonym` / `related_term`: discovery relations that do not assert interchangeability.
- `hidden_search_alias`: retrieval-only form that is not normally shown as a preferred label; spelling variants should not be promoted merely because they match a query.

## Promotion protocol

1. Preserve the exact observed expression and source locator.
2. Identify concept, domain, sense, language, audience, register, and time/context if known.
3. Classify the label independently from the concept mapping.
4. Record a relation type and source evidence for any cross-concept assertion.
5. Keep the item `candidate` until a reviewer confirms the scope and evidence.
6. Reject or downgrade exact equivalence when evidence only supports analogy, relatedness, or broader/narrower correspondence.
7. Keep search-engine results and repository discussion as provenance leads unless they directly substantiate the claim.

## Bibliography

- W3C. [SKOS Simple Knowledge Organization System Reference](https://www.w3.org/TR/skos-reference/).
- W3C. [SKOS Primer](https://www.w3.org/TR/skos-primer/).
- Wolfram Research. [WordData](https://reference.wolfram.com/language/ref/WordData.html).
- Wolfram Research. [Concept entity](https://reference.wolfram.com/language/ref/entity/Concept.html).
- Markham, D. W., & McLaughlin, J. A. (2022). [CWLD: Mapping colloquial wet lab language to ontologies](https://europepmc.org/article/PPR/PPR570729).
- DARIAH-Campus. [Controlled Vocabularies and SKOS](https://campus.dariah.eu/resources/hosted/controlled-vocabularies-and-skos).
- J. Paul Getty Trust. [Cultural Objects Name Authority: Introduction to the Getty Vocabularies](https://www.getty.edu/research/tools/vocabularies/cona_intro.pdf).
- Chen, S. [Lexical-semantic Mapping between Chinese and English Controlled Vocabularies in the Domain of Chinese Art](https://doaj.org/article/153f2f1b9bbf4044b5c8210307ec1ef4).
- [On the Differentiation Between Synonyms and Near-synonyms](https://doi.org/10.3969/j.issn.1000-5218.2002.05.013).
- Wikipedia contributors. [Simple Knowledge Organization System](https://en.wikipedia.org/wiki/Simple_Knowledge_Organization_System) (orientation only).


## Candidate provenance: architecture resource map (2026-12-09)

⌖scope → The user-supplied Markdown export is the content record for the resource map. Its provenance anchor is the [Perplexity thread](https://www.perplexity.ai/search/1e41560c-b989-4a81-872a-65bb6369c127), recorded in the seed as `perplexity-architecture-resource-map-2026-12-09`; the hosted thread may be access-restricted.

▶action → The seed records each map-named locator as a separate source with `discovered_via_source_id` pointing to that anchor. The map and its references are discovery leads; source records added from this map remain `verification_status: unverified`.

⊗constraint → Source-level coverage, artifact format, revision, licensing, and claims remain unreviewed. Project URLs inferred from project names remain candidate locators. Source review precedes evidence-backed or accepted status.

⤵output → The map's named resources, grouped by domain:

| Domain | Candidate references |
|---|---|
| x86 | [Intel XED](https://github.com/intelxed/xed), [uops.info](https://uops.info/), [XED-to-XML](https://github.com/andreas-abel/XED-to-XML), [Stack Overflow assembly-database discussion](https://stackoverflow.com/questions/66672516/database-for-assembly-instructions), [MazeGen x86 reference](http://ref.x86asm.net/), [asmdb](https://github.com/mrexodia/asmdb) |
| Arm | [Arm MRS data guide](https://developer.arm.com/community/arm-community-blogs/b/architectures-and-processors-blog/posts/working-with-mrs-data), [asmdb](https://github.com/mrexodia/asmdb) |
| AMD GPU | [Machine-readable ISA](https://gpuopen.com/machine-readable-isa/), [architecture programming documentation](https://gpuopen.com/amd-gpu-architecture-programming-documentation/), [ISA specification manager](https://github.com/GPUOpen-Tools/isa_spec_manager), [IsaDecoder API guide](https://gpuopen.com/learn/using-isadecoder-api/) |
| NVIDIA | [Parallel Thread Execution ISA documentation](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html) |
| TPU / OpenXLA | [StableHLO specification](https://openxla.org/stablehlo/spec), [XLA operation semantics](https://openxla.org/xla/operation_semantics), [HLO instruction source](https://github.com/openxla/xla/blob/main/xla/hlo/ir/hlo_instruction.cc), [JAX Scaling Book profiling](https://jax-ml.github.io/scaling-book/profiling/), [TPU v1 paper record](https://arxiv.org/abs/1704.04760) |
| Groq LPU | [Julia Turc video reference](https://youtu.be/yTXHZxXXjPI?is=UHNpycQx0o-a3Ecs) |

~state → At import time, the map’s references had not yet been independently fetched or verified; see the subsequent source-check section for the later review. The candidate set and source metadata live in `nomenclature-matrix/seed.json`.


## Source-checked architecture-operation candidates (2026-12-09)

⌖scope → Review of the 13 imported architecture-term records against the seeded operations `operation.add`, `operation.load`, and `operation.matmul`. The original 13 broad records remain unchanged and unmapped; new records are scoped to named instructions, IR operations, or paper-described architecture actions.

▶action → Directly checked the official [Intel SDM, Vol. 2](https://cdrdv2-public.intel.com/835757/325383-sdm-vol-2abcd.pdf), [Arm A32/T32 base-instruction reference](https://developer.arm.com/documentation/ddi0597/2022-06/Base-Instructions?lang=en), [Arm A64 base-instruction reference](https://support.arm.com/documentation/ddi0602/2022-06/Base-Instructions?lang=en), [Armv7 Thumb ADD](https://support.arm.com/documentation/ddi0406/cb/Application-Level-Architecture/Instruction-Details/Alphabetical-list-of-instructions/ADD--immediate--Thumb-), [Armv7 Thumb LDR](https://developer.arm.com/documentation/ddi0406/cb/Application-Level-Architecture/Instruction-Details/Alphabetical-list-of-instructions/LDR--register--Thumb-), [AMD RDNA4 ISA guide](https://gpuopen.com/download/rdna4-instruction-set-architecture.pdf), [AMD CDNA4 ISA guide](https://www.amd.com/content/dam/amd/en/documents/instinct-tech-docs/instruction-set-architectures/amd-instinct-cdna4-instruction-set-architecture.pdf), [NVIDIA PTX ISA](https://docs.nvidia.com/cuda/parallel-thread-execution/index.html), [TPU v1 paper](https://arxiv.org/abs/1704.04760), [StableHLO specification](https://openxla.org/stablehlo/spec), [XLA operation semantics](https://openxla.org/xla/operation_semantics), and [Groq TSP paper](http://pkamath.com/publications/papers/tsp-isca20.pdf). Exact versions, sections, and evidence notes are attached to source and term records in `seed.json`.

| Parent term | Source-supported candidate operation terms | Evidence boundary |
|---|---|---|
| x86 family | ADD; LODS | Intel SDM terminology; candidate does not generalize Intel vendor extensions. |
| x86-64 | ADD; LODSQ; TDPBSSD | TDPBSSD is AMX signed-byte tile multiply/accumulate, not a generic scalar multiply. |
| Arm A32 | ADD/ADDS (register); LDR (register) | No matrix-multiply term established for this instruction-set record. |
| Arm A64 | ADD (immediate); LDR (register) | No matrix-multiply term established for this instruction-set record. |
| Arm Thumb | ADD (immediate); LDR (register) | ARMv7-A/R Thumb forms; no matrix-multiply term established. |
| AMD RDNA | V_ADD_F32; GLOBAL_LOAD_B128; V_WMMA_F32_16X16X16_F16 | All three are RDNA4-specific evidence; not generalized to every RDNA generation. |
| AMD CDNA | S_ADD_I32; S_LOAD_DWORD; V_MFMA_F32_{*}_F16 family | All three are CDNA4-specific; MFMA table variant spelling remains a candidate family pattern pending normalization. |
| NVIDIA PTX | add; ld; mma | PTX ISA 9.5 instruction sections. |
| TPU v1 | Read_Host_Memory; Read_Weights; MatrixMultiply/Convolve | Paper-described architecture actions, not a TPU machine-ISA claim. |
| StableHLO | stablehlo.add | `dot_general` is generalized; its dimensions are not represented by the current relation fields. |
| HLO | Add; Dot (matrix-matrix case only) | Dot is candidate for matmul only when the documented matrix-matrix case applies. |
| Groq TSP | VXM add; MEM Read; MXM MatMul | Paper-level execution-unit operations, not a general public ISA claim. |
| Arm A-profile | — | A profile is too broad to map directly to an operation; retain it as unmapped. |

⤵output → Added 29 term-level candidate records with source IDs, versions, locators, and evidence notes: 11 records for add, 11 for load, and 7 for matrix multiplication. All have `status: candidate`, `mapping_status: candidate`, and `claim_status: partially_verified`; none is accepted or final. Twelve of the 13 imported parent concepts now have at least one scoped candidate row; the broad Arm A-profile record has none. The 13 original parent records remain `mapping_status: unmapped` by design.

⊗constraint → Open items: no source-backed matrix-multiply instruction was established for x86 family or the Arm A32/A64/Thumb records; no mapping is assigned to the broad Arm A-profile; TPU-v1 addition remains open; StableHLO load and matrix multiplication remain open (`dot_general` is not dimension-scoped here); HLO load remains open; RDNA and CDNA candidates are limited to RDNA4 and CDNA4 respectively. Candidate rows for the generic x86-family, RDNA, and CDNA concepts require review before any architecture-wide claim.

~state → The source records are marked verified as consulted; crosswalks remain provisional. No separate proposal or workflow was created.


## x86 instruction vocabulary import (2026-12-09)

⌖scope → Extend the x86 portion of the existing Matrice from operation examples to instruction-level vocabulary using the machine-readable [x86-csv repository](https://github.com/GregoryComer/x86-csv/tree/c638bbbaa17f0c81abaa7e84a968335c985542fa).

▶action → The pinned repository commit is `c638bbbaa17f0c81abaa7e84a968335c985542fa` (2021-03-24); the temporary CSV SHA-256 is `9e7eca850c8f7c7e9fd882bcffb4ec3b2163fd1e1b3842f4934cdf71f1dcbf45`. Its [LICENSE](https://github.com/GregoryComer/x86-csv/blob/c638bbbaa17f0c81abaa7e84a968335c985542fa/LICENSE) declares MIT. The [README](https://github.com/GregoryComer/x86-csv/blob/c638bbbaa17f0c81abaa7e84a968335c985542fa/README.md) describes the CSV as a machine-readable representation of instruction encoding tables in Intel SDM Volume 2. The CSV has 3,595 instruction-form rows and 1,309 distinct mnemonic names; at import, one representative valid form was selected for each of 1,308 mnemonics with at least one mode marked valid. Its definition is stored on the corresponding concept; encoding, operands, mode/feature notes, source-row locator, version, and source IDs are stored in the architecture-term row.

⊗constraint → The repository's MIT declaration is recorded as the dataset repository license, not as a conclusion about Intel's upstream manual. The CSV does not pin the Intel SDM order number or edition, instruction-page locators, or upstream licensing; that generic lineage record remains `unverified`. At initial import, concepts and terms were `candidate` and term claims `unverified`; the pinned manual check below now promotes them to `evidence_backed` for mnemonic presence only, with term claims `partially_verified`. Definitions and representative forms remain unchecked field-by-field; mappings remain `unmapped` with null canonical-operation links. The source marks its `ARPL r/m16, r16` row invalid in all three mode columns, so that row was excluded. Other encoding forms are intentionally not copied into the Matrice.

⤵output → At import, added 1,308 candidate instruction concepts and 1,308 machine-ISA term records. The source itself and the one-off parser remained outside the repository; the CSV was read as data only. No source corpus, executable source, or automation was added.

~state → Source/version/license provenance is captured in the seed; instruction definitions and any future crosswalks remain subject to review.


## Pinned Intel SDM check for the x86 instruction import (2026-12-09)

⌖scope → Cross-check the imported x86-csv instruction names against one fixed Intel edition. The [official Intel Volume 2 PDF](https://cdrdv2-public.intel.com/835757/325383-sdm-vol-2abcd.pdf) identifies Order Number 325383-085US, October 2024; the local verification copy had SHA-256 `9e7e8214b2ec35082c10e89c4ca63870a733bf91bf45c76421c6cc722d37b72f`. Volume 2 is the A–Z instruction-set reference and includes Chapter 8, the instruction reference unique to Intel Xeon Phi processors.

▶action → Checked all 1,308 distinct imported mnemonic strings on the manual’s instruction-reference pages, including Chapter 8. Every name appears as an exact mnemonic token; each corresponding `architecture_terms` row now carries a printed-page locator. A locator establishes the name’s presence in the reference, not full validation of every source-field value.

⊗constraint → The 1,308 x86 concepts and term records are now `evidence_backed` for mnemonic existence. Each term remains `claim_status: partially_verified`; definition text, representative encoding and operands, mode-validity, and feature annotations remain CSV-derived and were not independently checked field-by-field. Every imported x86 term remains `mapping_status: unmapped` with no canonical operation. The x86-csv repository’s MIT declaration is not a license conclusion about Intel material. Its generic, edition-unspecified upstream-lineage record remains `unverified`.

⤵output → The exact imported-term count is the 1,308 `architecture_terms` rows with the `x86-instr-x86csv-c638bbba-` prefix: 1,308 distinct mnemonic values and 1,308 corresponding concepts. The source CSV has 3,595 form rows and 1,309 raw distinct names before filtering, so the filtered Matrice count differs. `ARPL` is excluded because its source row is invalid in all three mode columns. The seed has 1,350 architecture-term rows across the full architecture set. Owner clarification: “Standard Engineering language” denotes ASD-STE100 Issue 9; 1,308 remains the x86-csv mnemonic count. See the separate source review for the ASD-STE100 term counts.

~state → The pinned edition and each printed-page locator are recorded in `seed.json`. Mnemonic-level evidence supports promotion only to `evidence_backed`; it does not make the records accepted, fully verified, or mapped.

## x86 instruction field-level verification (2026-12-10)

⌖scope → Continue the pinned x86-csv import review by checking each of the 1,308 representative records’ definition, encoding, operands, mode-validity, and feature-flag fields against Intel’s [official Volume 2 SDM PDF](https://cdrdv2-public.intel.com/835757/325383-sdm-vol2abcd.pdf), Order 325383-085US, October 2024 (PDF SHA-256 `9e7e8214b2ec35082c10e89c4a63870a733bf91bf45c76421c6cc722d37b72f`). The pinned x86-csv commit remains a row/value locator only; it is not verification evidence.

▶action → Added one field assertion for each of the five fields on every x86 term (6,540 assertions total). A supported assertion records the Intel source ID, printed-page/opcode-table locator, observed cell value, and field-specific note. An open assertion records `unverified`; when a matched Intel row exposes a cell that does not establish the seeded value, the observed cell and locator are retained but the seed claim remains open. Rows or cells with no direct evidence retain null source, locator, and observed value. Encoding normalization treats only layout punctuation as equivalent; unsupported/different prefix qualifiers or incomplete opcode cells remain partial/open. A CPUID cell verified as blank means only that Intel lists no flag in that cell, not that no processor feature is required. Mode evidence remains partial when Intel’s shared Compat/Legacy or combined 64/32-bit columns do not separately establish every seed mode.

⤵output → Initial field status counts across 1,308 records (before the supplemental review below):

| Field | Verified | Partially verified | Open |
|---|---:|---:|---:|
| Definition | 1,213 | 0 | 95 |
| Representative encoding | 841 | 455 | 12 |
| Operands | 1,296 | 0 | 12 |
| Mode validity | 0 | 1,295 | 13 |
| Feature flags | 664 | 1 | 643 |

At the initial pass, the parser aligned 1,296 representative forms to a unique Intel opcode row; 12 records had no unique row and were entirely open: EXTRACTPS, FBLD, INT, LAHF, LODSQ, VMOVD, VMOVDQU32, VPEXTRB, VPEXTRW, VPINSRB, VPINSRW, and XCHG. The supplemental review below directly supports portions of nine of those records; VMOVD, VPINSRW, and XCHG remain wholly open. VPEXTRQ’s mode field also remains open where the Intel 64/32 cell disagrees with the seeded mode values. No record is fully verified across all five fields; all 1,308 retain at least one partial or open field. The 13 broad architecture terms, 29 operation candidates, all STE records and links, and every x86 unmapped/null canonical-operation state remain unchanged.

~state → The seed is schema version 2 with normalized `architecture_term_field_evidence` records and matching relational storage. Overall x86 claim status remains `partially_verified`; evidence does not promote lifecycle status, assign an operation mapping, or convert unknown values into facts.

## Supplemental x86 field review (2026-12-11)

⌖scope → Revisit the 12 records that had no unique Intel opcode row in the first pass, and assess unresolved mode/feature evidence without expanding combined columns or blank cells into unsupported claims.

▶action → Directly reviewed the pinned [Intel Volume 2 SDM](https://cdrdv2-public.intel.com/835757/325383-sdm-vol2abcd.pdf), Order 325383-085US (October 2024), [Intel Volume 1 SDM](https://cdrdv2-public.intel.com/825743/325462-sdm-vol-1-2abcd-3abcd-4.pdf), Order 325462-084US (June 2024), and [AMD APM Volume 3, Revision 3.39](https://docs.amd.com/api/khub/documents/BqEoC2FadIAgbrUdEzDJIg/content) (October 2026). LAHF’s CPUID availability note was checked in [Intel Volume 2A](https://cdrdv2-public.intel.com/774486/253666-sdm-vol-2a.pdf), CPUID extended function 80000001H, ECX bit 00; that PDF extraction did not expose a reliable edition/revision. Cross-cutting context came from [AMD APM Volume 1](https://docs.amd.com/api/khub/documents/OdDzCKsU4uf~KbI1htdPvA/content), §§1.2.1–1.2.4, and [AMD APM Volume 4](https://docs.amd.com/api/khub/documents/OCw3Z61a0v0jKvHJl_Qmtg/content), §1.4 and per-form tables; these general mode/feature conventions do not close uninspected instruction rows.

| Record | Directly supported or observed | Preserved partial/open fields |
|---|---|---|
| EXTRACTPS | Definition, legacy encoding, operands, SSE4.1 | Mode: combined 64/32 cell; 16-bit result open |
| FBLD | Definition, DF /4 | Operand spelling differs (`m80bcd` vs `m80dec`); mode cell is combined; blank CPUID cell does not prove feature absence |
| INT 3 | Dedicated breakpoint meaning; CC form | Definition/encoding/operand/mode remain partial because the seed also carries general INT imm8 / CD 03 semantics; feature row open |
| LAHF | [Intel CPUID extended function 80000001H, ECX[0]](https://cdrdv2-public.intel.com/774486/253666-sdm-vol-2a.pdf) mode/feature condition | 64-bit availability requires CPUID.80000001H:ECX[0]; other modes are always available; seed’s unqualified tuple/feature label remain partial |
| LODSQ | Definition, REX.W + AD, zero explicit operands | Mode: Valid 64-bit and N.E. in combined Compat/Legacy; blank CPUID cell does not prove feature absence |
| VMOVD | — | All five fields remain open; exact row evidence was limited to search-result/snippet material |
| VMOVDQU32 | Definition, encoding, AVX512VL + AVX512F | Operand source differs between summary (`mm128`) and prose (`m128`); mode has no separate 16-bit result |
| VPEXTRB | Definition, encoding, operands, AVX | Mode has no separate 16-bit result |
| VPEXTRW | Definition, register-form encoding, operands, AVX | Mode remains partial because Compat/Legacy is combined |
| VPINSRB | Definition, operands, AVX | Encoding remains partial: Intel omits the seed’s NDS token while its operand map shows the three-source assignment; mode remains partial |
| VPINSRW | — | All five fields remain open; the instruction-specific row was not retrieved |
| XCHG AX,r16 | — | All five fields remain open; search-result text alone was insufficient for direct row verification |

The review moved **41 of 60** assertions from open to supported: 7 definition fields verified and 1 definition field partial; 6 encodings verified and 2 partial; 5 operand fields verified and 3 partial; 9 mode fields partial; and 5 feature fields verified and 3 partial. The INT feature assertion remains open, with its note clarified because no exact CPUID cell was recovered. Three of the 12 records remain wholly open: VMOVD, VPINSRW, and XCHG AX,r16.

| Field | Verified | Partially verified | Open |
|---|---:|---:|---:|
| Definition | 1,220 | 1 | 87 |
| Representative encoding | 847 | 457 | 4 |
| Operands | 1,301 | 3 | 4 |
| Mode validity | 0 | 1,304 | 4 |
| Feature flags | 669 | 4 | 635 |

Intel SDM §§3.1.1.5–3.1.1.6 explain the combined mode columns and CPUID support column; AMD APM mode taxonomy and feature tables reinforce that mode and feature claims need exact form-level evidence. None of those general rules supports bulk-closing the remaining 1,304 partial mode assertions or 635 open feature assertions. Blank CPUID observations for FBLD and LODSQ remain partial, not evidence of no requirement. All x86 operation mappings remain `unmapped`, with null canonical-operation links.

~state → Nine unmatched records now carry source-linked field evidence; three remain wholly open, and no x86 record is fully verified across all five fields.


## ASD-STE100 Issue 9 source and reuse review (2026-12-09)
⌖scope → The owner clarified that “Standard Engineering language” means aerospace ASD-STE100 Simplified Technical English, Issue 9. Evaluate both source-library status groups; preserve their original status and category rather than collapsing them into one “approved vocabulary” set.
▶action → Checked the [official Issue 9 PDF](https://www.asd-ste100.org/assets/files/ASD-STE100_ISSUE9.pdf), the [public vocabulary-library README](https://github.com/dfch/biz.dfch.AsdSte100Vocab), and its two current data files at pinned commit [`ed586df95436388e9004740ba81de8cb038279bb`](https://github.com/dfch/biz.dfch.AsdSte100Vocab/tree/ed586df95436388e9004740ba81de8cb038279bb). The library describes itself as an Issue 9-compatible dictionary; its README says it includes TN/TV lists, identifies ASD copyright, and disclaims affiliation/endorsement.
⊗constraint → The official PDF records ASD ownership, all rights reserved, and its stated reuse terms; the public library declares AGPL-3.0 for the project and disclaims ASD affiliation/endorsement. The library’s `rejected` field is repository-local, official ASD status mapping remains unverified, and entry-level official page locators remain unverified. The owner-directed public-research import retains source attribution and original source statuses.
⤵output → Counts are from the two pinned source JSONL files only; the lower-case mirror and versioned compatibility copy are excluded to avoid double-counting. “Distinct name” means the exact `name` field case-folded; stemming and spelling normalization remain unapplied.

| Source file | Rows | Source status/category counts | Distinct case-folded names |
|---|---:|---|---|
| `asdste100_issue9_base.jsonl` | 2,200 | `approved` 881; `rejected` 1,319; all category `0` | approved 806; rejected 1,255 |
| `asdste100_issue9_technical_words.jsonl` | 779 | `approved` 779: TN 616, TV 163; categories TN1–TN22 and TV1–TV4 | approved 753 |
| Combined | 2,979 | approved 1,660; rejected 1,319 | approved 1,514; rejected 1,255; 170 names occur under both statuses; 2,599 names overall |

The base-list approved/rejected name sets overlap by 71, and the combined status sets overlap by 170; union totals account for those overlaps. Four duplicate `(name, status, type_, category)` rows were found (three base, one technical). The earlier 875-approved/1,274-unapproved target differs from this pinned public library.
~state → The following NSE-026 record completes the import with every row retained and the source-listed alternatives represented as candidate mappings.

## ASD-STE100 Issue 9 evaluation import (2026-12-09)
⌖scope → Owner-directed public research: include every top-level row from both pinned Issue 9 JSONL files in the existing Linguist Matrice.
▶action → Preserve each source payload, file/row locator, source status, part of speech, category, examples, meanings, spellings, alternatives, and provenance. Apply the existing label taxonomy: base approved entries → `preferred_plain_language`; rejected entries with source alternatives → `alternative_synonym`; rejected entries without alternatives → `related_term`; TN/TV technical entries → `jargon`. Convert each source-listed alternative into a candidate `related_match` link; resolve targets by case-folded name and part of speech, preferring an exact category match.
⊗constraint → Keep all 2,979 terms and all 1,847 links `candidate`; retain source `approved`/`rejected` labels separately. `related_match` records a source-listed alternative for evaluation, not exact equivalence. The source provides TN/TV classes and approved/rejected states; a source-supplied slang/colloquial flag count is 0, so the import leaves those registers unassigned.
⤵output →

| Source file | Rows | Preserved source statuses | Matrice label mapping |
|---|---:|---|---|
| `asdste100_issue9_base.jsonl` | 2,200 | `approved` 881; `rejected` 1,319 | approved 881 → `preferred_plain_language`; rejected 1,278 → `alternative_synonym`; rejected 41 → `related_term` |
| `asdste100_issue9_technical_words.jsonl` | 779 | `approved` 779: TN 616, TV 163 | all 779 → `jargon` |
| Combined | 2,979 | approved 1,660; rejected 1,319 | all Matrice records remain candidates |

The 1,847 source alternatives produce 1,847 candidate `related_match` records: 1,664 resolve to included approved rows (1,580 by case-folded name, part of speech, and category; 84 by name and part of speech with category difference); 183 retain their target text with no matching included approved row. Four duplicate `(name, status, type_, category)` rows remain intact. The source's `approved`/`rejected` values remain library labels; they do not overwrite Matrice lifecycle status.
~state → Full corpus and source-specified alternative links are in `seed.json`, relational `lexical_terms`/`lexical_mappings` tables, and the focused validation path; all added records remain candidate for research evaluation.
