# Classifier Trial Dispatch — observatory role implementations and candidate execution

The local observatory modules expose four role contracts: Mev (text
generation), Jev (rubric critique), Kev (reference verification), and
Laya (evidence reduction). These labels identify local implementation roles. External projects retain independent identities. The current
dispatch composes these roles for one trial; the tournament's next
evolution compares alternate implementations and graphs laterally.

The implementation history below records the first dispatch path and
its dated execution evidence. The current candidate identity contract
keeps each artifact, critique, and verification result attached to the
same candidate even when a stage fails.

## What landed

- `deepcli/deepcli/llm/adapters/` — stdlib-only provider adapters
  implementing the contract Mev/Jev expect (`Adapter()` with a settable
  `.model`, async `ask(prompt)` returning text/tokens/cost). Credentials
  come from the environment only. First routes: `gemini`
  (GEMINI_API_KEY) and `openrouter` (OPENROUTER_API_KEY), both
  already-provisioned keys on free routes.
- `deepcli/deepcli/observatory/dispatch.py` — CLI entry point:
  parses `prov:model` endpoints, enforces the free-only policy, runs one
  trial, writes the full trial record JSON, and exits non-zero unless a
  real trial produced a winning artifact.
- `.github/workflows/classifier-trial-dispatch.yml` — workflow_dispatch
  surface. Inputs: prompt, producer endpoint, judge endpoint (must
  differ from the producer — Jev refuses self-judging), rubric JSON,
  optional Kev reference text, task label, and `free_only` (default
  true). The trial record is uploaded as the `classifier-trial-record`
  artifact on every run. HindSight persistence uses the provisioned
  HINDSIGHT_* secrets (mapped to trial.py's HS_REMOTE_URL /
  HINDSIGHT_API_KEY / HINDSIGHT_BANK_ID env).

## Free-only policy (owner rule)

Default routes are the Gemini free tier and OpenRouter free models
(`openrouter/free` or any `*:free` model). Any other provider or a paid
OpenRouter model makes the dispatch refuse before any call is made.
`--allow-paid` / `free_only: false` is the explicit escape hatch and is
owner-gated — Jev's paid use requires explicit owner approval.

## Execution evidence (2026-10-27, steward verification runs)

The adapter layer and dispatch were exercised against the real provider
APIs from Actions (runs 40504965897–40506393011). Established state:

- **The wiring works.** Run 40505817467 produced a real producer
  artifact through the OpenRouter free router (2,119-byte trial record):
  Mev called the API, parsed the completion, and the trial proceeded to
  the judge stage. The observed states below originate from provider-side conditions; the run records each in its annotations and trial record.
- **Gemini route: blocked by entitlement; code path provisioned.** The provisioned
  GEMINI_API_KEY resolves and its model catalog is observed (see
  PROVIDER-FREE-INFERENCE.md), but generateContent returns HTTP 404 for
  both gemini-2.5-flash and gemini-2.0-flash, with account-specific free-tier entitlement evidence pending. The fleet's own continuity
  path is catalog-only for Gemini for the same reason. Verify the Gemini adapter after entitlement evidence and a bounded smoke pass.
- **OpenRouter specific `:free` model IDs: direct-call verification pending.**
  Direct chat calls to catalog ids (llama-3.3-70b:free, qwen3-coder:free,
  deepseek-r1:free) return HTTP 404. The fleet-verified path is the
  exact allowlisted model below, requested with provider-routing
  constraints (allow_fallbacks: false, zero max prices) — see
  PROVIDER-FREE-INFERENCE.md.
- **Allowlisted model: currently rate-limited.** The one allowlisted
  zero-price model, `liquid/lfm-2.5-2.6b:free`, authenticates with
  `is_free_tier: true` and verified zero pricing, but inference returns
  HTTP 429 — the same result as the fleet's production smoke
  (run 39432211461). The limit scope (account-wide, daily, model-specific or upstream capacity) remains under diagnosis.
- **Defaults.** The workflow defaults are now producer =
  `openrouter:liquid/lfm-2.5-2.6b:free`, judge =
  `openrouter:openrouter/free`. Acceptance condition for the first
  completed trial: a dispatch after the allowlisted route clears its rate limit, preceded by the provider-batch workflow's
  read-only `diagnose_free_limits` check (unblocked 2026-10-27 by
  PR #1780, which repaired the contracts gate; diagnose run
  40508502147 completed successfully). A 429 response routes through fresh diagnostics and owner-approved retry policy.
- **First completed trial — acceptance condition met.** Run
  40509162104 (2026-10-27, after PR #1782 set the verified defaults)
  completed successfully: producer `liquid/lfm-2.5-2.6b:free`, judge
  `openrouter/free`; all four local role stages completed, and the
  Laya reducer ranked a winner (2,353-byte trial record). The route remains
  rate-limit-prone, so a failed future dispatch should be read against
  fresh diagnose evidence before any retry.

## Candidate identity and partial failures

The candidate-alignment defect is corrected in the current tournament
branch. `trial.run_trial` assigns a stable per-trial candidate ID and
retains one result slot per candidate at each stage. `laya.synthesize`
validates candidate ID sets and joins Jev/Kev evidence by ID independent
of stage-array order, excludes incomplete evidence triples, and records
excluded candidates. Regression coverage
includes direct identity mismatch and a multi-candidate trial where the
first Jev critique fails and the second candidate remains correctly
ranked. Test execution is pending CI.

## Typed-decision stage (System One and Gemini)

`observatory/decide.py` + `llm/adapters/systemone.py` connect a trial
result to the System One typed-decision lane (proposal
`system-one-classifier-census`, catalog
`docs/ops/SYSTEM-ONE-CATALOG.md`): any TypeSafe-compatible decision
server (self-hosted Kev, simple-jev, Ollaya, …) can verify a text.
The rubric maps to Score questions with criteria ["0", "1"] — the
server's interpolated score is the 0..1 field score — plus a Noul
fabrication check. This is a separate typed-decision lane: the System
One adapter implements decide(state, questions), while ask(prompt)
raises NotImplementedError. These endpoints are candidates for typed evaluation; Mev generation and Jev chat critique require dedicated adapters. Dispatch flags: `--decide` (verify the winning
text after the trial; endpoint from `--decide-url` or the
SYSTEMONE_BASE_URL env), `--decide-only` (run just the check on the
prompt). Workflow inputs: `systemone_url`, `systemone_model`. Local servers support credential-optional requests; SYSTEMONE_API_KEY remains optional.
