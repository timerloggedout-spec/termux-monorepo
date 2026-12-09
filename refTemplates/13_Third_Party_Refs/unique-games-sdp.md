# Unique Games / SDP — refTemplates entry (Polylog video + OpenAI proof)

- **What:** Video explainer "One algorithm to rule them all" (Polylog 2, 2026-12-07, 16:01, FPspja2HQ0s) — Václav Rozhoň interviews Dana Moshkovitz on OpenAI's claimed proof of the Unique Games Conjecture (UGC): semidefinite programming (SDP) is the best possible polynomial-time approximation algorithm for every constraint satisfaction problem (CSP), conditional on UGC (Raghavendra 2008) + P≠NP.
- **Source:** https://www.youtube.com/watch?v=FPspja2HQ0s · Channel site https://polylog.cc · Full interview https://vasekrozhon.substack.com/p/dana-moshkovitz-on-the-unique-games · Dana's talk https://www.youtube.com/watch?v=de-CszI9YXc
- **Transcript:** creator-provided EN subtitles, retrieved 2026-12-08, cross-checked vs description + chapters — confidence HIGH. ≟ spans: "2-LIN codeword test" phrasing in the closing section; surname appears as "Moshkowitz" in some third-party pages — description spelling **Moshkovitz** governs.
- **Status (QUE #5591 standing mandate):** INTAKE ONLY — concepts + inspection, never a dependency. Adoption, if any, is a separate DoE-scored leg.
- **Proof status, stated plainly:** manuscript dated 2026-09-23, posted by OpenAI 2026-10-06 with a Lean formalization; **not peer reviewed**. Moshkovitz's ECCC exposition (2026-11-28) states "The conjecture was proved by OpenAI" — the only named-expert assessment on record at intake time.

## Resources (all verified live 2026-12-08; HTTP status in brackets)

| Resource | URL | Note |
|---|---|---|
| OpenAI, The Unique Games Theorem (paper.pdf, pinned commit) | https://github.com/openai/math/blob/3344da59991ed94f9ba711217b29c1d760badfa6/preprints/The-Unique-Games-Theorem-September-23-2026/paper.pdf [200] | 58 pp; deterministic poly-time reduction 3SAT→Unique Games, completeness ≥1−ε, soundness ≤δ, alphabet F₂^s, Lean-formalized |
| Goemans & Williamson, Max-Cut | https://math.mit.edu/~goemans/PAPERS/maxcut-jacm.pdf [200] | SDP rounding, α_GW ≈ 0.878 |
| Khot, Kindler, Mossel, O'Donnell | https://doi.org/10.1137/S0097539705447372 [403 bot-guard; DOI resolves] | UGC ⇒ Max-Cut hardness at α_GW |
| Raghavendra | https://www.cs.utexas.edu/~danama/courses/projection/raghavendra.pdf [200] | Every CSP: basic SDP optimal under UGC |
| TCS 500 Atlas | https://vaclavrozhon.github.io/atlas/ [200] | 500 open TCS problems (open on 2026-01-01) across 35 areas; progress page: 95/500 with public solutions by 2026-12-01 |
| Canvas Commons (TypeScript animation library) | https://canvascommons.io/ [200] | Video's animation tooling — smod candidate only, see C5 |
| Credits | https://rihl.cz · https://vaclavrozhon.github.io [200] | Richard Hladík (animator/editor); Rozhoň (animator/editor/narrator/interviewer) |

## The substance (from transcript, chaptered)

- **00:32 Max-Cut** — greedy gives ½-approximation; SDP (vectors on a sphere, minimize Σ dot products = convex/SDP, random-hyperplane rounding) gives ≈0.878.
- **02:00–04:47 SDP** — discrete→continuous relaxation trick; SDPs are poly-time solvable; beating α_GW is NP-hard *assuming UGC*.
- **04:47 Raghavendra** — for *every* CSP, the basic SDP algorithm is optimal under UGC: one algorithm, provably the ceiling for the whole class.
- **07:00 UGC** — permutation constraints (x_i − x_j = c form); easy at 100% satisfiability (propagation), conjectured NP-hard to distinguish 99%-satisfiable from ≤1%-satisfiable.
- **09:17 Gap amplification ("dough mixing")** — hardness proofs need an operation that propagates one bad clause to the whole instance (99% vs 90% gap for 3-SAT known ~30 years).
- **11:59 Error-correcting codes** — dough mixing = code design: Hadamard code (parity of every subset; one flipped bit changes half the codeword) spreads local error globally.
- **13:26 The new idea** — OpenAI massaged the Hadamard code (recursive-tree construction) so it passes **both** a *codeword test* and a *consistency test* — the missing piece identified since ~2008.
- **14:38 By-products** — invariance principle, non-embedding and isoperimetric theorems: the attempt generated the field's tools.

## Concepts for the fleet (intake hypotheses — DoE scores adoption separately)

- **C1 · Dough-mixing = error amplification by design.** Build transforms where a single bad input provably spoils the whole batch — the fleet analogue is provenance/telemetry that amplifies one defect into a system-wide visible signal instead of letting it dilute (cf. the F1/F2 gate findings on PR #5759).
- **C2 · Two-test verification.** A code is accepted only if it passes a *codeword test* (is this object well-formed at all?) **and** a *consistency test* (do two independent reads agree?). Maps directly onto verify-before-claim: format/existence check + independent-source agreement, neither alone sufficient.
- **C3 · Basic-algorithm ceiling (Raghavendra).** For a whole problem class, one basic method can be provably optimal — so benchmark every fancy arm against the *basic* method first; an arm that cannot beat the basic method's ratio has a hard ceiling claim against it, not a tuning problem. Tournament scoring input.
- **C4 · Atlas census pattern.** TCS500 = fixed census of open problems + dated public-solution progress (95/500 by 2026-12-01, >90%-confidence inclusion rule). Same shape as the endpoint/challenge censuses: fixed denominator, confidence-gated numerator, dated snapshots.
- **C5 · Canvas Commons → smod candidate ONLY.** TypeScript library used to render the explainer's animations. Not enrolled in refTemplates/smods by this intake; fork/enrol only if a fleet explainer-surface need is scored.

## Placement decision (2026-12-08)

- **Here (13_Third_Party_Refs)** = intake + concepts. **17_Papers/citations** = citation record for the four papers (companion file `unique-games-theorem.md`).
- **smods: NO** — nothing here is forkable fleet code except Canvas Commons (C5, candidate only).
- **Research-Astute org: NO new repo** — org holds 6 repos (forks/labs + molecular-biology-research), no TCS silo; a one-video silo would be drift. Revisit if TCS500 tracking becomes a standing lane.

## Related

- `formal-papers-lean.md` (this directory) — Google DeepMind's Lean 4 formalization collection + PaperLib: same Mathlib/Batteries substrate as this preprint's Lean formalization and the fleet NSE-023 set (`research/nse-023/`).
