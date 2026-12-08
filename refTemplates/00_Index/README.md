# refTemplates — Index (SSOT)

**Narrow slice** of the full environment reconstruction. See RECOVERY.md.

| Path | Role |
|------|------|
| 00_Index/ | Metadata index, source provenance, navigation + recovery |
| 00_Index/EXTERNAL-RE-TARGETS.md | Metadata-only register for external Reverse Engineering targets; includes Bixberry intake #5810 |
| 01_Agent_Runtime/ … 14_* | Categorical metadata from skeleton |
| 15_Research_Repo_Templates/ | Consolidated research scaffolds, including the Dicklesworthstone Flywheel stack profile |
| 16_Org_Phased/ | Orgs + Enterprise phase gates |
| 17_Papers/ | Cited research + implementation sources |
| smods/ | **Implementation lane**: full-source repositories, customized forks, submodules, symlinks, and reusable templates |

## Continuous evaluation

- Policy: docs/ops/REFTEMPLATES-CONTINUOUS-EVAL.md (ELO layers, DeepWiki batch, commit slices)
- Integration lane: docs/ops/RESEARCH-INTEGRATION-LANE.md
- Flywheel stack integration: docs/ops/DICKLESWORTHSTONE-FLYWHEEL-INTEGRATION.md
- Inspiration register: 00_Index/INSPIRATION-SOURCES.md (metadata-only source citations, including Opik)
- Inventory script: scripts/ci/refTemplates_inventory.py
- Workflow hooks: docs/ops/REFTEMPLATES-WORKFLOW-HOOKS.md

All numbered slots and 00_Index records are metadata/navigation targets. Full implementation references live under smods/. Live gitlinks require a real custom fork, immutable reviewed pin, compatibility evidence, and passing gates.
