# Paper2Agent — Paper → Agent Implementation Pattern

**Seed paper / post:** [Toward Recursive Self-Improvement: How GLM Built Its Own Inference Infrastructure](https://z.ai/blog/glm-built-its-inference-infrastructure) (2026-09-17)  
**Role in monorepo:** Template for turning research into attributable agent loops (a local pattern distinct from GLM infrastructure).

---

## 1. Core claim (from GLM)

End-to-end metrics alone are **sparse feedback**. Agents need **dense feedback**:

1. **Local** — tied to kernel / path / change / input shape
2. **Cheap & timely** — microbench / unit / kernel test before full deploy
3. **Objectively verifiable** — reference impl + controlled experiments

Loop: engineers set objectives & boundaries → agent hypothesizes & patches → environment returns layered feedback → dual-gate promotion requires local + end-to-end agreement.

---

## 2. Mapping to termux-monorepo

| GLM dense-feedback idea | Our surface |
|-------------------------|-------------|
| Correctness feedback | dual-gate checks, submodule_integrity, inventory strict |
| System behavior feedback | engineering_health, OTEL/spanmetrics, adaptive-wait |
| Performance feedback | model_performance_index, free-catalog lag, Codespace smoke |
| Infra Agent | Codespace agent lane + help-wanted LLM assist + evidence-led |
| Human holds objectives/risk | dual-gate hold matrix; human approval follows green gates |
| RSI horizon | continuous eval of refTemplates + research agents — bounded evaluation, human-governed objectives |

---

## 3. Paper2Agent process (operational)

Paper / post (17_Papers citation)
    → extract method + claims + code links
    → slot under 15_Research or pattern note under CONTINUOUS-EVAL
    → define local checks
    → agent implements thin adapter; route credentials through credential-router
    → dual-gate + evidence receipt
    → promote or hold with attributable reason

Needle 3 is a parallel seed for resource-constrained agent runtimes → 01_Agent_Runtime evaluation candidate.

---

## 4. AlphaEvolve + Dream-RSI extension

The repo now adds a bounded **evolutionary replay** layer at scripts/agent_evolution/replay_simulator.py and documents it in docs/ops/EVOLUTIONARY-REPLAY.md.

The integration adopts two research mechanisms:

- **Evaluator-first evolution:** AlphaEvolve combines program proposals with automated evaluation and evolutionary selection. Here, the evaluator is an explicit experiment contract; it is not allowed to become an implicit model-quality score.
- **History-as-simulator:** Dream-RSI replays alternative exploration policies against realized discovery trees, avoiding repeated online executions for the offline policy-selection phase. Here, replay is deterministic and read-only over recorded outcomes.

The incumbent policy remains in every candidate set. This provides a replay-level non-regression invariant while preserving the existing online dual gate. A replay improvement is therefore **candidate evidence**, not production proof.

The resulting extended process is:

research source
    → method extraction
    → thin replay/evaluator adapter
    → local dense feedback
    → replay cohort / incumbent control
    → bounded policy evolution
    → fresh online cohort
    → WAIT → WATCH → VALIDATE → RE-FETCH → COMPARE
    → dual gate
    → promote / hold
    → append new discovery history

External references:
- AlphaEvolve: https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/
- Dream-RSI paper: https://arxiv.org/abs/2609.14858
- Dream-RSI report/demo: https://dream-rsi.com/

---

## 5. Self-Improvement Memory / Continual RSI

The paper [Self-Improvement Memory Enables Continual Recursive Self-Improvement](https://arxiv.org/abs/2611.18856) adds a distinct optimizer-side memory layer. SIM stores the rationale, predicted outcome, observed outcome and evaluation context for selected harness edits, grouped by recurring problem. The proposer and selector both consult it; later attempts append to the history.

Repository adaptation:
- Hindsight remains the general-purpose memory backend and separate telemetry-retain sink; SIM is optimizer-side meta-memory for harness evolution. Deepagent lifecycle hooks remain tracked in `docs/ops/sessions/HINDSIGHT.md`.
- Canonical JSONL/receipts, ATES, Action→Effect, manager tournaments and evolutionary replay remain the evidence and execution owners.
- The append-only contract is [SELF-IMPROVEMENT-MEMORY.md](SELF-IMPROVEMENT-MEMORY.md), with [schema](SELF-IMPROVEMENT-MEMORY.schema.json), read-only validator, deterministic retrieval adapter (`scripts/agent_evolution/sim_memory.py`) and focused tests.
- Predictions are recorded before evaluation; selected attempts retain negative and unresolved outcomes.
- Only evolve-split feedback may guide proposals, selection and memory updates. Held-out feedback stays sealed.
- Model/provider attribution remains evidence-backed; missing identity stays unknown.
- The paper reads its complete SIM. This repository keeps the full ledger but uses bounded retrieval to control context cost; this is an explicit adaptation.
- Runtime proposer/selector integration and independent reproduction remain future experimental work.

Source-reported evidence includes ten paired coding continuations where SIM wins nine and averages +2.36 score points; one pair favors SIM-free continuation, and one Gemini generation-chain result trails fresh RSI. The preprint supports transfer in tested settings; universal transfer and guaranteed improvement remain unestablished. Repository replication status: pending.

---

## 6. Adaptive validated coverage

The Nature paper [“Evolving transition-state search with agentic large language models”](https://doi.org/10.1038/s41524-026-02301-9) contributes an unresolved-case exploration strategy. Its reported strict endpoint-validation result (80.88%) is distinct from its 99.99% Hessian-only saddle-localization result; neither is a repository benchmark. The bounded adaptation, metric contract and full-cohort regression safeguard are defined in [Adaptive Validated Coverage](ADAPTIVE-VALIDATED-COVERAGE-DESIGN.md) and implemented as a data-only scorer in `scripts/agent_evolution/adaptive_frontier.py`.

The adaptation records outcomes supplied by a fixed external validator; chemistry-specific code and generated-source execution remain outside its scope, while evidence-ledger ownership and promotion authority stay with existing owners. Existing DoE/MVT/ATES evidence and owner gates remain in force.

---

## 7. Non-goals

- Full recursive self-improvement without human objective lock
- Claiming GLM, AlphaEvolve, Dream-RSI or SIM numbers as our metrics
- Credential-bearing research agents remain within credential-router
- Executing generated source code inside the replay simulator
- Treating replay score as correctness or as an intelligence ranking
- Letting SIM modify credentials, permissions, branch protection, objectives, evaluation boundaries or promotion policy

**Agent-Identity:** Grok (Administrator) CXO
