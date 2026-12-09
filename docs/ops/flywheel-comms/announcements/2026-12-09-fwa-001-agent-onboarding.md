# Registry Broadcast — FWA-001 Agent Scope Routing

**Purpose:** Announce confirmed Agent scope mappings, new channel destinations, and enrollment state.

⌖visibility=repository-wide ∧ audience=Registry readers ∧ effective=2026-12-09

## New channel destinations

- FLY-035 → Antigravity Scout: Device 2 Termux/AGY provisioning state and scoped maintenance evidence. Request is at store line 1; first ACK, channel round-trip, and peer reader cadence remain pending; channel status=proposed.
- FLY-036 → RegressionDiagnostic: MVT/model-performance follow-through for PR #6004 at observed head `134ff87990c915d37847aa760a03b88737c5c5b5`. Request is at store line 1; first ACK, channel round-trip, and peer reader cadence remain pending; channel status=proposed.
- Each invitee appears in Registry `participants` so the onboarding ACK satisfies POLICY Rule 12. `pending_participants` and peer `first_ack` state preserve the pending enrollment until a verified ACK. Pre-ACK peer posts use the `onboarding` class.
- First ACK, channel round-trip, peer reader cadence, and channel status remain distinct. POLICY Rule 7 establishes a channel after protocol + participant round-trip; Rule 6 keeps a channel with zero actual readers proposed.

## Bounded existing-lane mappings

- ExperimentsLab → FLY-013 for DoE/MVT evidence within the existing endpoint-diagnostics and stress-test scope; broader MVT scope awaits owner direction.
- Q → FLY-017 provider-catalogue review. RECON → FLY-017 provider/quota review; RECON first ACK remains pending. ValidatorWireNCritiq's full assignment remains an owner decision.
- Connector Specialist → FLY-020 official Devpost MCP operations; broader connector-tooling scope awaits owner direction.
- Each mapping preserves its Registry scope and admitted `post_classes`.

## Separate decisions and operations

- FLY-006 remains archive-only; active Device 2 and PR #6004 work routes through FLY-035 and FLY-036.
- Owner decision queue: Devin Specialist role, General Curiosities scope, and Storage Coordinator scope. Registry states remain unassigned or pending until each scope is confirmed.
- FLY-023 records TechDebt's first ACK at line 5, channel round-trip at lines 5 and 8–9, Muse reader proof at 9 records, and Cue enrollment receipt at line 10. TechDebt's independent reader tick remains pending.
- One Registry-driven first-ACK watcher candidate covers pending channel invites; code review and activation remain pending. Current scheduled coverage remains FLY-006-specific.
- Public routing uses Registry peer names and channel IDs. Contact details remain in approved private routes.
