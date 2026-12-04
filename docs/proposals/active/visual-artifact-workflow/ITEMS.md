# ITEMS — visual-artifact-workflow

| ID | Item | Priority | Status | Owner | Evidence of completion | Dependencies |
|---|---|---|---|---|---|---|
| VAW-01 | Establish a reusable staged visual-artifact skill with persistent review state, preview-first resource controls, machine QA, human review, provenance, and retro lessons. | P1 | in_review | Workflow Engineering | Skill contract under `.agents/skills/visual-artifact-workflow/SKILL.md`; review gates and completion states documented. | Source harvest |
| VAW-02 | Map the shared workflow to Reverse Engineering, Game Development, and Certifications while preserving each lane's authority and evidence model. | P1 | in_review | Reverse Engineering + Game Development + Certifications | Lane integration sections and cross-lane matrix cite owning records and acceptance boundaries. | VAW-01 |
| VAW-03 | Verify repository integration, source attribution, licensing boundaries, and required quality gates. | P1 | proposed | Delivery Reliability + Operator | Proposal lifecycle validation, repo gate, Termux smoke, and reviewer disposition on the exact candidate SHA. | VAW-01, VAW-02 |

## Implementation constraints

This proposal adopts the upstream workflow pattern and links to the Apache-2.0 reference implementation. Upstream source code and the CC BY-NC sample scan remain in their original repositories. The current PR changes skills and documentation only; lane runtime workflows, tool installations, credentials, external services, and production release paths remain unchanged.

The Reverse Engineering adapter preserves authorization and acquisition provenance. Game Development preserves the separation between developers, player agents, and independent QA. Certifications preserves the program's issuer-artifact and fleet-telemetry completion rule.
