# ITEMS — continuous-capability-evolution-lab

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| CCEL-001 | P1 | executing | Establish CEEL architecture, boundaries, participant families, and source-of-truth map. | CLAUDE entry points to the design; CEEL reuses Integration Intelligence, DoE, ATES, Delphi and proposal authorities; no parallel control plane. |
| CCEL-002 | P1 | executing | Define capability opportunity graph, strict JSON Schema, seed inventory and deterministic validator. | Graph parses; node IDs unique; edge endpoints resolve; lifecycle/provenance states explicit; tests cover valid, duplicate, unresolved and malformed cases. |
| CCEL-003 | P1 | executing | Register Langfuse, PromptLayer, PostHog and Braintrust as distinct observational candidates and define fair comparison. | Four entries in canonical registry and human catalog; claims remain candidate/unverified; comparison includes native baseline, individual treatments, combinations and interactions. |
| CCEL-004 | P1 | executing | Define event-driven awareness and GitHub-native trigger mapping. | PR/push/release/issues/workflow events map to existing paths; events are primary; bounded cursor reconciliation is fallback; weekly discovery scheduler: excluded. |
| CCEL-005 | P1 | queued | Define DoE campaign admission, execution, analysis and promotion evidence. | Shared cohort/configuration identity, immutable run evidence, randomization/blocking, interaction analysis, uncertainty, costs and fail-closed promotion specified. |
| CCEL-006 | P1 | queued | Document FOSS template inspiration, benefit compounding and evolutionary reuse. | Candidates have disposition and source provenance; reuse/combination measured; Pareto trade-offs and maintenance/security costs visible. |
| CCEL-007 | P1 | executing | Adapt Self-Improvement Memory (SIM) for optimizer-side harness evolution using the existing evidence and orchestration planes. | Paper and refTemplates source records are linked; closed JSON Schema captures problem, selected edit, rationale, prediction, observation and source/target model/benchmark/run context; read-only stdlib validator checks schema, unique IDs, problem-open ordering, attempt ordinals and prediction/observation chronology; deterministic bounded retrieval ranks compatible lessons and retains negative outcomes; tests enforce task-set, chronology and held-out feedback boundaries; Termux smoke executes a checked-in SIM fixture and the focused unit suite; parallel memory database, telemetry store, and autonomous promotion: excluded; runtime proposer/selector integration remains explicitly experimental. |
| CCEL-008 | P1 | executing | Register W&B Models as experiment-lineage companion, W&B Weave as compatibility/transition surface, and CoreWeave Agent Lens as successor candidate within CoreWeave Forge; create FLY-034; map sanitized evidence to canonical JSONL + OpenTelemetry; compare Agent Lens/Weave-compatibility with native, Langfuse, and Phoenix on a frozen cohort. | Official-source provenance records the Weave-successor vs Agent-Lens-complement discrepancy (≟); integration registry/catalog and capability graph validate; evaluation/observability registries distinguish product roles; FLY-034 has Registry row, protocol, append-only store and opening announcement; status stays proposed until round-trip ACK + reader-cadence evidence; CLAUDE pair + Loopy route validate; account provisioning, credential use, paid calls, runtime writes and production routing remain separately gated; canonical evidence authority stays repository-owned. |

| MOS-007 | P0 | executing | Implement the root Brain's domain-neutral, versioned specialist extension contract; implement the pure MOSAIC crate and adapter under `archwiz/mosaic_brain/`; register root Brain/MOSAIC scopes and ICM navigation; compose it from the existing host only after host ownership is verified. | `termux-brain` exports a validated typed extension contract; MOSAIC implements it through a one-way path dependency; run/cycle/attempt identity is preserved; contract/domain mismatches fail closed; evidence and recommendation rules are deterministic and tested; CRG scopes and ICM cards are present; generated graph publication remains with the publisher; root-to-MOSAIC dependency and duplicate registry: excluded; host runtime routing remains a separately verified follow-on. |

## Validation

- python3 scripts/integrations/validate_capability_graph.py
- python3 -m unittest discover -s tests -p 'test_capability_opportunity_graph.py' -v
- python3 scripts/integrations/validate_portfolio.py
- python3 scripts/proposals/validate_registry.py
- python3 -B -m unittest discover -s tests -p 'test_sim_memory.py' -v
- python3 scripts/ci/validate_sim_memory.py --path /path/to/sim-memory.jsonl
- python3 scripts/ci/repo_gate.py
- python3 scripts/ci/termux_smoke.py

GitHub object creation/retrieval is available in this session; a local checkout and shell runner are not. The PR's Actions runs are the executable validation evidence. Queued/running is not a pass.
