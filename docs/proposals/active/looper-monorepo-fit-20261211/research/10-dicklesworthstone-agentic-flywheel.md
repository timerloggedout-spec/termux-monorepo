# Agentic Coding Flywheel Setup: research reference

**Registered project:** `Dicklesworthstone/agentic_coding_flywheel_setup`\
**Upstream:** https://github.com/Dicklesworthstone/agentic_coding_flywheel_setup\
**Research scope:** documented architecture/workflow facts relevant only as comparison patterns for evaluating Looper’s fit with Termux MonoRepo. This is not a recommendation to adopt ACFS.

## Findings

1. **The documented core workflow separates planning from persistent execution coordination.** The v0.7.0 core-loop guide describes planning with multiple frontier models into a Markdown plan, encoding it as dependency-bearing beads (`br`), using `bv` to route work, and coordinating multi-agent work through Agent Mail. It explicitly distinguishes the planning substrate from the three-tool operating loop. **Bounded implication:** evaluate Looper’s fit against these discrete roles and handoffs, not against an assumed all-in-one agent runtime; the sources do not establish Looper integration. ([The Flywheel Core Loop](https://github.com/Dicklesworthstone/agentic_coding_flywheel_setup/blob/v0.7.0/docs/methodology/THE_FLYWHEEL_CORE_LOOP.md))

2. **ACFS presents a manifest-driven installer architecture, but documents a deliberate authored/generated seam.** The README identifies `acfs.manifest.yaml` as the inventory for module install/verification metadata and TypeScript/Bun generation of installer libraries/checks, while noting that production `install.sh` and orchestration retain hand-authored responsibilities. **Bounded implication:** this is a useful evaluation pattern for separating declarative tool/module metadata from orchestration and checking their seams; it is not evidence that Looper can be wired into ACFS or Termux MonoRepo. ([README.md](https://github.com/Dicklesworthstone/agentic_coding_flywheel_setup/blob/main/README.md))

3. **The documented agent coordination model externalizes work ownership and collision avoidance.** `acfs/AGENTS.md` prescribes Beads for task status, priorities, and dependencies; Agent Mail for conversation/audit and file reservations; and shared issue IDs to connect task threads and reservations. It says `br` does not run git commands automatically. **Bounded implication:** when evaluating Looper, inspect whether the MonoRepo needs explicit task state, communication, and edit-surface coordination, and what boundaries it already supplies; do not infer that Looper implements any of these. ([acfs/AGENTS.md](https://github.com/Dicklesworthstone/agentic_coding_flywheel_setup/blob/main/acfs/AGENTS.md))

4. **The upstream manifest is explicitly targeted to Debian/Ubuntu-style bootstrap assumptions, not documented Termux support.** The README’s component and manifest descriptions show installer/config deployment roles; the manifest’s `base.system` module checks for `apt-get` and its skip message specifies Debian/Ubuntu package-manager expectations. **Bounded implication:** this makes platform/package-manager assumptions a concrete evaluation question for Termux MonoRepo; the cited materials provide no basis for claiming Android/Termux compatibility or incompatibility of Looper itself. ([acfs.manifest.yaml](https://github.com/Dicklesworthstone/agentic_coding_flywheel_setup/blob/main/acfs.manifest.yaml))

## Meaningful unknowns

- The cited pages do not document Looper, its interfaces, or any direct Looper-to-ACFS/MonoRepo integration.
- No cited source establishes Android or Termux support; the manifest evidence is an Ubuntu/Debian-oriented installer module, not a complete compatibility assessment.
- This note makes no claim about runtime behavior or production wiring beyond what the cited documentation says; upstream code was not installed, cloned, or executed.
