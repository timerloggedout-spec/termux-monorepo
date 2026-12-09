# Formal Papers (Google DeepMind) — refTemplates entry (Lean 4 formalization collection)

- **What:** Open collection of machine-checked mathematical and computer science formalizations in **Lean 4**, built on **PaperLib**, a shared library of reusable definitions/structures/theorems developed while formalizing research papers (background theory not yet in Mathlib). AI-generated formalizations, shared to reduce the formalization burden.
- **Source:** https://github.com/google-deepmind/formal-papers · papers live in per-year sibling repos (e.g. `google-deepmind/formal-papers-2024`), each paper under `arxiv/<id>` with its own `formalization.yaml`.
- **Verified firsthand 2026-12-08:** license **Apache-2.0** · toolchain `leanprover/lean4:v4.36.0` · deps per `lake-manifest.json`: mathlib `fc4f59e5`, batteries `b4b25a38`, LeanSearchClient, TauCeti, cslib + cslib-frontier, aesop, Qq, proofwidgets · PaperLib spans 31 topic areas · repo active (pushed 2026-12-08), 1,403 stars.
- **Trust surface (per its README):** formalizations are AI-generated — "expect mistakes": kernel-checked proofs (no `sorry`), but statements/definitions can misstate the informal math. **Megatheorems** = literature results stated as tagged private axioms (`@[megatheorem]`); the audit surface is axiom dependency (`lake exe axioms`), recorded per paper in `formalization.yaml` `status.axioms`.
- **Status (QUE #5591 standing mandate):** INTAKE ONLY — reference + inspection, never a dependency. Adoption, if any, is a separate DoE-scored leg.
- **Paper count:** NOT_ESTABLISHED from the main repo alone (papers distributed across year repos); a census is a separate leg if wanted.

## Fit with the fleet Lean set (cross-links)

- **NSE-023 constraint-oracle** — `research/nse-023/` (pins in `research/nse-023/DEPENDENCIES.md`; design in `docs/proposals/active/notation-sets/NSE-023-LEAN-MATHLIB-ORACLE.md`): same Mathlib/Batteries substrate. formal-papers' axiom-audit discipline parallels the NSE-023 fail-closed oracle contract (PASS|FAIL|INCONCLUSIVE + provenance + pin; HTTP/workflow success != mathematical PASS).
- **Fleet forks of formal-papers' exact dependency upstreams:** `timerloggedout-spec/batteries_fork` (pin `36cc05ca`, lean4 v4.34.0-rc1; submodule `refTemplates/smods/batteries_fork`), `timerloggedout-spec/mathlib4_fork` (Mathlib pin `cc8b6526`, toolchain v4.36.0-rc2 — same 4.36 line as formal-papers' v4.36.0), `timerloggedout-spec/LeanSearchClient_fork`. Full Lean math family: + `mathlib-phrasebook_fork`, `mathematics_in_lean_fork`, `bors-ng_fork`, `lean-liquid_fork`.
- **Sibling formalization intake:** `unique-games-sdp.md` (this directory) — OpenAI's Unique Games preprint was posted with a Lean formalization; citation at `refTemplates/17_Papers/citations/unique-games-theorem.md`.
- **Lean community infra:** `research-astute/bors-ng_fork-leanprover-community`.
