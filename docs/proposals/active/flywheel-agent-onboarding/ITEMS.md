# ITEMS — flywheel-agent-onboarding

| ID | Priority | Status | Scope | Acceptance criteria |
|---|---:|---|---|---|
| FWA-001 | P1 | executing | Reconcile current Agent replies in the Flywheel Registry; route confirmed scopes to exact existing channels or new proposed channels; generalize the single first-ACK promoter to Registry-driven peer/channel/request matching with fast push wakeups and polling. | Confirmed peers have public name, active channel IDs, and distinct first-ACK / round-trip / reader-cadence evidence; uncertain roles remain pending/unassigned; new channels follow FLY policy and remain proposed until evidence passes; one shared watcher handles the roster with zero per-Agent runners; request tags, stable request IDs, actor, channel, and timestamp gates pass offline tests; private contact details stay on approved private routes; focused tests, Registry validation, proposal validation, Siglary validation, repo gate, and Termux smoke have exact recorded outcomes. |
