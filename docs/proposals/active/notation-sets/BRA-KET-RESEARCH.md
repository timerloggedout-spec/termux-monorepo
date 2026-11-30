# Dirac Bra–Ket Notation — Linguist Research Record

**Work item:** NSE-025  
**Domain:** quantum mechanics · quantum information · complex linear algebra  
**Disposition:** candidate notation family; Linguist class ruling pending  
**Research date:** 2026-11-30

## 1. Scope and semantic model

Dirac notation (bra–ket notation) is a compact surface syntax for vectors, dual vectors, inner products, outer products, operator matrix elements, and composite states. It represents ordinary linear-algebraic objects and supplies a compact notation layer over them.

| Construct | Canonical form | Mathematical type | Meaning |
|---|---|---|---|
| Ket | &#124;ψ⟩ | vector in a complex Hilbert space H | state/vector |
| Bra | ⟨φ&#124; | dual vector / adjoint-associated covector | linear functional on kets |
| Inner product | ⟨φ&#124;ψ⟩ | complex scalar | pairing / overlap |
| Outer product | &#124;ψ⟩⟨φ&#124; | linear operator | rank-one map |
| Matrix element | ⟨φ&#124;A&#124;ψ⟩ | complex scalar | component of operator A between states |
| Adjoint | A† | operator | conjugate transpose / Hilbert-space adjoint |
| Tensor product | &#124;ψ⟩ ⊗ &#124;φ⟩ | vector in a tensor-product space | composite state |
| Rank-one projector | &#124;ψ⟩⟨ψ| | operator | projection for normalized &#124;ψ⟩ |

Under the standard physics convention, ⟨φ&#124;ψ⟩ is conjugate-linear in φ and linear in ψ. The ket-to-bra adjoint map is therefore conjugate-linear. A bra can be represented by a conjugate-transposed row only after a basis and coordinate representation have been selected; the abstract bra is a dual-space object.

## 2. Core laws and invariants

- Adjoint: ⟨ψ| = (&#124;ψ⟩)†; adjoints reverse product order.
- Conjugate symmetry: ⟨φ&#124;ψ⟩ = overline(⟨ψ|φ⟩).
- Norm: ||ψ||² = ⟨ψ&#124;ψ⟩; normalized states satisfy ⟨ψ&#124;ψ⟩ = 1.
- Orthonormal basis: ⟨i|j⟩ = δᵢⱼ.
- Completeness: Σᵢ |i⟩⟨i| = I for a complete orthonormal discrete basis.
- Operator action: A&#124;ψ⟩ is a ket; ⟨φ&#124;A&#124;ψ⟩ is a scalar.
- Outer-product order: &#124;ψ⟩⟨φ&#124; and |φ⟩⟨ψ| are generally different operators.
- Measurement probability: for normalized pure states and a projective measurement, P(φ|ψ) = |⟨φ&#124;ψ⟩|².

Continuous position/momentum labels use generalized eigenvectors and distributional normalization (Dirac delta); discrete-basis identities require the corresponding integral form and domain assumptions.

## 3. Siglary class boundary

The current Siglary taxonomy records GLYPHS, CHORDS, and OPERATORS. Bra–Ket introduces a domain-specific notation family with paired delimiters and typed expression templates.

| Token / construct | Structural role | Proposed treatment |
|---|---|---|
| ⟨ | left angle delimiter | structural notation token; class ruling pending |
| U+007C VERTICAL LINE | bra/ket separator and ket opener | structural notation token; class ruling pending |
| ⟩ | right angle delimiter | structural notation token; class ruling pending |
| † | adjoint marker | candidate formal operator, domain-scoped |
| ⊗ | tensor-product operator in mathematics | reuse existing code point with explicit math-register meaning; retain repository Siglary meaning “constrained combine” as a separate scoped use |
| ⟨φ&#124;ψ⟩, &#124;ψ⟩⟨φ&#124; | typed expression templates | symbolic_notation labels; delimiter tokens retain their structural role |

**Ruling request:** keep delimiter tokens outside the current GLYPH/CHORD inventory pending Linguist class review. Linguist reviews whether delimiters belong in OPERATORS as formal syntax symbols or require a separately governed notation-construct class. Preserve the current three-class Siglary taxonomy pending owner disposition. Treat † as candidate pending review. Preserve the existing ⊗ repository-register definition; math context disambiguates tensor product.

## 4. Unicode, TeX, and parser representation

| Surface | Recommended representation | Notes |
|---|---|---|
| Unicode display | ⟨φ&#124;ψ⟩ | preserve exact code points; distinguish ⟨ from ASCII < and other angle-bracket characters |
| TeX / LaTeX | \bra{φ}, \ket{ψ}, \braket{φ|ψ} | named macros where supported |
| KaTeX extended matrix element | \Braket{φ|A|ψ} | KaTeX documents the capitalized form with multiple separators |
| Plain-text fallback | bra(phi) ket(psi) or explicit tagged syntax | use only when math rendering is unavailable |
| Machine record | canonical expression + token spans + domain + type + source | retain Unicode code points and normalized TeX separately |

Avoid lossy normalization that conflates ⟨, <, 〈, |, or ∣. Record original source text alongside any normalized parse. The vertical bar is overloaded in mathematics (absolute value, divisibility, set-builder notation, conditional probability, and Dirac syntax); parse by domain and grammar context rather than character alone.

## 5. FOSS implementation and reference survey

| Project | Verified relevant capability | License evidence | Proposed role |
|---|---|---|---|
| SymPy | LaTeX parser docs explicitly list bra, ket, inner-product, and outer-product parsing | New BSD / BSD 3-Clause | parser and symbolic-algebra reference |
| QuTiP | quantum objects expose ket/bra states, overlaps, matrix elements, projectors, tensor structures, and operator operations | BSD 3-Clause | computational semantics and test oracle |
| KaTeX | supported-functions reference documents bra, ket, braket, Bra, Ket, and Braket macros | MIT | lightweight web-rendering reference |
| MathJax | TeX macro documentation lists bra/ket commands in braket/physics macro families | Apache-2.0 | broad TeX rendering and extension reference |
| CTAN braket | TeX package provides Dirac bra–ket and set-notation macros | Public Domain Software per CTAN package record | canonical TeX macro reference |

All five are reference-only in this pass. License identification and documented capability provide research signals; dependency adoption, vendoring, submodule creation, and runtime integration each require separate review. Any future pin requires source-level review, exact immutable revision, compatibility tests, and the repository’s refTemplates/smods admission gates.

## 6. Proposed acceptance and validation

1. Keep all Nomenclature Matrix records at candidate until a domain reviewer verifies definitions and source mappings.
2. Add round-trip fixtures for Unicode ↔ TeX ↔ canonical expression records.
3. Validate expression types: ket, bra, scalar inner product, operator outer product, scalar matrix element, adjoint, tensor product, projector.
4. Test conjugate-linearity, conjugate symmetry, adjoint order reversal, normalization, orthogonality, completeness, and outer-product order.
5. Add ambiguity fixtures for vertical-bar overloads and Unicode delimiter lookalikes.
6. Compare SymPy parsing and QuTiP computations as independent FOSS references; treat them as test oracles only after version-pinned local execution.
7. Separate rendering tests from semantic/parser tests; validate mathematical correctness independently of KaTeX/MathJax visual output.
8. Record owner/Linguist disposition in the Matrice and evolution ledger before any candidate becomes issued notation.

## 7. Evidence and source register

- Microsoft Quantum, [Dirac notation](https://quantum.microsoft.com/en-us/insights/education/concepts/dirac-notation).
- [Bra–Ket Notation](https://qm.qft.org/learn/bra-ket-notation/) and [Dirac Notation as Linear Algebra](https://qm.qft.org/math-toolkit/dirac-notation-as-linear-algebra/).
- SymPy [LaTeX parsing documentation](https://docs.sympy.org/latest/modules/parsing.html) and [repository](https://github.com/sympy/sympy).
- QuTiP [Guide: basics](https://qutip.readthedocs.io/en/latest/guide/guide-basics.html) and [repository](https://github.com/qutip/qutip).
- KaTeX [Supported Functions](https://katex.org/docs/supported.html) and [repository](https://github.com/KaTeX/KaTeX).
- MathJax [TeX macro documentation](https://docs.mathjax.org/en/latest/input/tex/macros/index.html) and [repository](https://github.com/mathjax/MathJax).
- CTAN [braket package](https://ctan.org/pkg/braket).

**Evidence boundary:** source pages document mathematical conventions and project capabilities. Repository installation, execution, and integration of external projects remain future validation work.
