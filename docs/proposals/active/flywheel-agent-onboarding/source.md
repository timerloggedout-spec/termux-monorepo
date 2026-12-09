# Source — flywheel-agent-onboarding

Owner task authorization received 2026-12-09:

- Onboard every owned Agent from the received Cue replies.
- Use one shared Registry-driven watcher instead of per-Agent runners.
- Evolve tag/request filters and pair fast wakeups with polling.
- Process each received reply once; follow up individually for peers whose response remains pending.
- Route Agent-confirmed scopes to exact matching channels; create proposed channels for confirmed active unmatched scopes.
- Keep General Curiosities and Devin Specialist pending/unassigned until the owner supplies a role or lane.
- Preserve first ACK, channel round-trip, reader-cadence proof, and channel established status as separate evidence states.
- Retain private contact details on approved private A2A routes.
- Route Muse export/comms through FLY-005 JSONL; document registered communication routes in the repository.
