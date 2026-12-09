# Proposals

**Agents: start at [`registry.yaml`](registry.yaml).**  
**Humans: start at [`PROCESS.md`](PROCESS.md).**  
**Permissions: [`AGENTIC-PERMISSIONS.md`](AGENTIC-PERMISSIONS.md).**  
**Consensus tiers: [`../CONSENSUS.md`](../CONSENSUS.md).**  
**Automation: `scripts/proposals/` + `.github/workflows/proposal-lifecycle.yml`.**

## Active

| ID | Priority | Status | Path |
|----|----------|--------|------|
| chatgpt-critical-eval | P0 | executing | [active/chatgpt-critical-eval/](active/chatgpt-critical-eval/) |
| enterprise-org-preservation | P0 | executing | [active/enterprise-org-preservation/](active/enterprise-org-preservation/) |
| kimi-cloud-offload | P1 | posted | [active/kimi-cloud-offload/](active/kimi-cloud-offload/) |
| chatgpt-initial | P2 | posted | [active/chatgpt-initial/](active/chatgpt-initial/) |
| chatgpt-droidapp | P2 | posted | [active/chatgpt-droidapp/](active/chatgpt-droidapp/) |
| agent-contributor-provenance | P1 | in_review | [active/agent-contributor-provenance/](active/agent-contributor-provenance/) |
| notation-sets-evolution | P1 | posted | [active/notation-sets/](active/notation-sets/) |
| context-relationship-graph | P1 | executing | [active/context-relationship-graph/](active/context-relationship-graph/) — includes proposed CRG-15 Historical Corpus Explorer |
| provider-family-doe-observatory | P1 | executing | [active/provider-family-doe-observatory/](active/provider-family-doe-observatory/) |
| continuous-capability-evolution-lab | P1 | executing | [active/continuous-capability-evolution-lab/](active/continuous-capability-evolution-lab/) — event-driven FOSS discovery and DoE combination evaluation |
| agent-lifecycle-control-plane | P1 | posted | [active/agent-lifecycle-control-plane/](active/agent-lifecycle-control-plane/) — autonomous lifecycle policy and typed tool recovery |

## Large sources / debate branches

| Pointer on master | Full text branch | Notes |
|-------------------|------------------|-------|
| `corrected_cloud_offload_evaluation.md` | `docs/kimi-cloud-offload-evaluation` | Kimi corrections; nested as `active/kimi-cloud-offload/` |
| `active/notation-sets/` | `docs/notation-sets-evolution` | #320 notation vocabulary + living lexicon/index research; related #309/#182/#175 |

Flat historical sources still on master:

- `ChatGPT_Critical-Eval(TER0-15+other-branches).md`
- `ChatGPT-initial.md`
- `ChatGPT_droidApp.md`

## Scripts

```bash
python3 scripts/proposals/validate_registry.py
python3 scripts/proposals/record_vote.py --proposal kimi-cloud-offload \
  --term kimi-cloud-offload/accept/1 --voter YOU --vote accept --reason "…"
python3 scripts/proposals/promote_proposal.py --id kimi-cloud-offload \
  --to accepted --evidence "VOTE accept from …"
```
