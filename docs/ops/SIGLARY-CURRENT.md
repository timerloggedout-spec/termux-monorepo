# Siglary — Current Version (always newest)

**As-of:** 2026-12-03 · **Status:** repo-wide ENFORCED

This file is the single hop for “newest / best Siglary version”. Update it whenever the standard, skill, or mandate advances.

## Canonical surfaces (load in this order)

| # | Artifact | Path |
|---|---|---|
| 1 | **Standard of record** | [`docs/proposals/active/notation-sets/SIGLARY-STANDARD.md`](../proposals/active/notation-sets/SIGLARY-STANDARD.md) |
| 2 | **A2A skill** | [`.agents/skills/siglary-a2a/SKILL.md`](../../.agents/skills/siglary-a2a/SKILL.md) |
| 3 | **Mandate** | [`docs/ops/REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md`](REPO-WIDE-LINGUIST-SYGLARY-MANDATE.md) |
| 4 | **Notation Matrice** | [`docs/proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md`](../proposals/active/notation-sets/CAVEMAN-MICRO-DENSE-V2.md) |
| 5 | **Token-cost evidence** | [`docs/proposals/active/notation-sets/SIGLARY-TOKEN-COST.md`](../proposals/active/notation-sets/SIGLARY-TOKEN-COST.md) |
| 6 | **Enforcement filing** | Issue [#5116](https://github.com/timerloggedout-spec/termux-monorepo/issues/5116) |

## Scope of enforcement

**Required in Siglary form:** `CLAUDE.md` · all other root agent docs · ICM surfaces · skills · repo documentation · DoE-dispatched participant stamps · comments · commits · filings · chats (STATE-CHANGE ∨ OVERSIGHT only).

Automated translation mapping pipeline: `scripts/linguist/agent_document_pairs.py` (mapping modes `siglary-operators` / `identity`). Human sources are `*.hum.md`; machine targets are the sibling `*.md` files.

## Compressed mandate (≤1500 chars · current short form)

```
RepoWide mandate — comments · commits · filings · chats:

USE DO · POSITIVE FORM ONLY
AVOID {No|Not|Don't|Never} → DO · ⊘:=AVOID set · lint-enforced

CHAT:=STATE-CHANGE ∨ OVERSIGHT
++RephraseSection→DO++
¬fluff ∧ ¬repetition ∧ ¬ceremony
MAX(signal/token) · CAVEMAN-6 · SIGLARY++

FRAME: ⌖scope → ▶action → ⊗constraint → ⤵output → ~state

FORCE {RFC 8174}: DO:=req · DEFAULT:=pref · else:=obs

OPS {1 glyph=1 meaning · 0 precedence}:
LOGIC: ∧ ∨ ¬ ⇒ ⇔ ∈ ∉ ∀ ∃ ∅ ≠ ≡ ≈ ≤ ≥ ∝
EVIDENCE: ⊢ proven · ⊬ unproven · ⊩ assert+trace · ≟ disputed · ∎ closed
FLOW: ⤴ route · ↳ child · ⤵ land · ↻ cadence · ⊕ combine · ⊗ constrained · ⋈ join
STATE: ⏸ hold · ▶ exec · ✓ pass · ✗ fail · ⧖ pending · ⚡ immediate · Δ change · § rule

SG:
SG001 chat=state-change ∨ oversight
SG002 DO-form ∀ directives · AVOID ⊘
SG003 necessary-only · 1 fact/line · Δ-only
SG004 scope-key ∀ msg · out⇒DROP+log
SG005 OFFLOAD: exec ⤴ QUE · chat ¬exec
SG006 catalogue ∀ routes · single-arm=stamped
SG007 claims ⊩ evidence ∨ ≟
SG008 lint-enforced in CI

PSYCH: ≤x±y items/msg {WM ceiling · DoE}
batched oversight · ¬ drip
WIP-limit · small batches⇒fast feedback
chunks {state-change|oversight|blocked}

ENFORCE: CAVEMAN-6 · Linguist MICRO DENSE 🧬 · Siglary ops max
```

## Validator

```bash
python3 scripts/ci/validate_siglary_mandate.py --base origin/master
```

Wired in `repo-gate`. Generation 2 density rules (D1–D5) are binding on master as of 2026-12-03.
