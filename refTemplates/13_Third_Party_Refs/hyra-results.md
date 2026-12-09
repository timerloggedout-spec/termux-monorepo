# Hyra-results (Tencent Hunyuan) — refTemplates entry (autonomous research agent artifacts)

- **What:** Official artifact repository of **Hyra** (/ˈhaɪ.rɑː/), Tencent Hunyuan's **autonomous research agent**. Hyra 1.0 attacked open problems in math/science/AI engineering; **Hyra 2.0** builds reusable scientific tools, foundation models, and research workflows. Every result ships a checkable artifact: solution file, paper, certificate, or released weights + inference code + technical report.
- **Source:** https://github.com/Tencent-Hunyuan/Hyra-results · blogs https://hy.tencent.com/research/hyra and https://hy.tencent.ai/research/hyra2
- **Verified firsthand 2026-12-08:** 8,049 files (556 .py, 4,955 .md) across `AI4Science/` (per-problem artifact dirs), `AI4AI/` (nanochat_autoresearch, nanogpt_speedrun, sol_execbench), `AI4Fun/`, `docs/` (NEWS.md, RESULTS.md) · **license:** Tencent custom header — Tencent-authored materials under **Apache-2.0**, third-party materials under their own terms (GitHub reports NOASSERTION for this reason) · active (pushed 2026-12-04), 332 stars · **weights actually released** via GitHub Releases (HyEEG, HyPDE, HyFF, HyPLM-Flash, HYM140 trajectories — 416 runs).
- **Results claimed (Tencent-reported; confidence MODERATE — artifacts checkable, headline numbers self-evaluated unless noted):**
  - HYM140 benchmark release (2026-12-01): 52 Hy4 solutions + 13 HyProver assets.
  - HyProver: agent workflow for pure mathematics (Lean — see cross-ref).
  - hyqec: exact distances proved for 165/184 non-CSS codes on the qldpc-challenge board (certificates = independently checkable class).
  - HyPDE: 323M-param 2D PDE foundation model, zero-shot lower one-step error than Walrus (1.29B) on 9/13 datasets.
  - HyFF V1.5: force MAE 4.57 meV/Å at 15.5× DPA4-Pro speed; Mat-Pro-V1.5 Matbench Discovery CPS 0.938 (**self-evaluated**, flagged in source) at 76× MD speed.
  - HyEEG: three model scales take top-3 places on six frozen-probe benchmarks.
- **Status (QUE #5591 standing mandate):** INTAKE ONLY — reference + inspection, never a dependency. Adoption = separate DoE-scored leg.

## Fleet cross-refs

- **Lean set:** HyProver + HYM140 extend the Lean-formalization evidence line opened by `formal-papers-lean.md` (this directory) and the fleet NSE-023 set (`research/nse-023/`) — autonomous agents producing kernel-checkable math.
- **Sibling intake:** `fantastic-ml-benchmark.md` (this directory) — the benchmark-side evidence on agents doing ML research; Hyra is the industrial-system side. Both converge: value concentrates where outputs are independently verifiable.
- **Artifact discipline** ≅ fleet receipt law: no result without a checkable artifact (solution/certificate/weights) mirrors verdicts-on-receipts.
