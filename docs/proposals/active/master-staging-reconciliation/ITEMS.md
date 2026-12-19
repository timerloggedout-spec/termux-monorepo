# Work Items — master-staging-reconciliation

| ID | Priority | Status | Work | Acceptance criteria |
|---|---:|---|---|---|
| MSR-001 | P0 | done | Refresh canonical refs, ancestry, source identities, and open staging PR inventory. | Current master/staging/Termux SHAs, merge bases, ahead/behind counts, and all eight open staging PR dispositions are recorded in the reconciliation ledger. |
| MSR-002 | P0 | executing | Scope Termux smoke to Termux runtime and device operations; align every promotion consumer with the same scope decision. | General repository changes use repo-gate; Termux-scoped changes additionally require exact-head Termux smoke; promotion queue and merge steward apply the same predicate. |
| MSR-003 | P1 | executing | Move bucket-headroom contract tests into their own validation workflow. | Termux smoke owns Termux runtime checks; bucket-headroom tests run in a dedicated workflow on relevant paths. |
| MSR-004 | P1 | done | Define bounded extraction policy for staging-only commits and open PRs. | Each staging PR has an explicit disposition; source refs remain preserved; divergent branch history remains intact. |
| MSR-005 | P1 | todo | Extract validated staging workstreams onto fresh current-master branches. | Each workstream has an owning proposal item, current-master base, focused tests, reviewable PR, and exact-SHA validation evidence. |
