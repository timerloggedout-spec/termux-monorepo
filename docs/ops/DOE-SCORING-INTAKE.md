# DoE scoring intake spec

What DoE scoring consumes from routed dispatch work (Swarm-owned
routing, owner update 2026-11-01). Routing that emits these fields
populates DoE scoring from live work across all arms; dispatches
missing required fields score as OBSERVATIONAL only (DOE-FAMILY
rule 5), never as designed results.

## Per-dispatch stamp (required at dispatch time)

| field | format | notes |
|---|---|---|
| provider | string | arm identity, as named in the registry |
| model | `name@version` | configured-instance tuple member |
| system_prompt | `<ref>#<sha256[:12]>` | repo path, else `prompt:<moniker>:<slug>` |
| tools | `<ref>#<sha256[:12]>` | same ref scheme |
| role / moniker / context | strings | tuple members; instance_key = sha256 of the canonical tuple JSON — stamp either the tuple or the precomputed `instance_key` |
| entry | id | the work item dispatched (issue/entry id) |
| trigger | id | what fired the dispatch |
| set_index / cumulative_n | ints | DOE-FAMILY rule 7 (sets of 3, auditable looks) |
| selection_reason | string | why this arm (rotation, task-fit, reselection) |
| ts | ISO-8601 Z | dispatch timestamp |

## Outcome fill (required at PR/merge close)

| field | format | notes |
|---|---|---|
| first_pass_success | bool | PR merged with no rework dispatch |
| rework_cycles | int | rework dispatches for the unit |
| dispatch_to_pr_wall_time | seconds | or stamp pr_ts/merge_ts and scoring derives it |
| stalled_action_required | bool | wiring-health signal (rule 6 re-verification) |
| pr | PR number/URL | evidence pointer |

## Production workload and admission evidence

Production DoE uses existing, real, live-directed work from
`termux-monorepo` and Tribute Lanes: their actual Issues, PRs, and registered
FlyWheel tasks only. Exercise the whole path from growing provider/model
catalog harvesting and projection, through QDesk selection and dispatch,
router/runtime, telemetry and provenance, to DoE scoring. Dispatch the actual
task through QDesk selection, the router/runtime, and the normal telemetry
path. Inventory is not runtime qualification; retain all inventory rows,
including G4F, Puter, and `REFERENCE_ONLY`, without treating their presence
or free-tier labels as callable endpoints. The existing `entry`,
`task_ref`, `trigger`, and `evidence_ref` must resolve the source lane and
durable work-item ID through dispatch and close. Do not invent synthetic
work items or count a mock/fixture/census smoke as production completion.
The trusted default-branch `provider-batch.yml` observer derives catalog
providers from `scripts.provider_model_catalog.ENDPOINTS` (29 provider-level
catalog adapters/URLs at this revision). This transport-observer set is
distinct from the provider×model endpoint census and the service inventory.
Manual runs remain GET-only; preserve G4F, Puter, and every `REFERENCE_ONLY`
row as metadata. Current production router callers omit the optional
`provider-model-catalog/v5` projection, so observed catalog rows do not select
or qualify a route.
No production run or provider POST is permitted until every applicable exact
endpoint gate passes. Before each POST, admission must bind the exact
reviewed endpoint and exact provider/model to one account scope, establish
explicit suitability for the intended role, and cite fresh proof of (a)
free-account entitlement, (b) exactly USD 0 input and output prices, (c)
positive H0 quota, and (d) positive endpoint-specific request headroom for the
resolved HTTPS endpoint in that same scope. Headroom must be fresh and
source-linked, based on a live read or a coverage-stamped upper bound; a
shared account/provider pool is insufficient. Keep source, observed/expiry
times, quota unit/window, endpoint identity, and admission outcome in the
linked evidence record; retain no provider secrets. OpenRouter `/key` can return
`creator_user_id`, `organization_id`, and `workspace_id`, but they may be
absent or null and do not alone establish route qualification.
`free_model_daily_requests` is a shared free-model pool, not endpoint-specific
request headroom. These route-admission requirements apply to every provider
POST. For #5587, also require pre-registration, source-bound receipts, and its
attempt rules; shared-pool figures cannot satisfy the endpoint-headroom gate.
Missing, stale, ambiguous, or mismatched proof is blocked/`NOT_ESTABLISHED`,
not a zero-cost or zero-quota inference.
A dispatch without attributable admission evidence cannot support a
production-verification claim. Mock/synthetic tests validate mechanics only,
not provider availability or task success.

Keep these measures distinct in reports and score inputs: provider/service
records; provider/model pairs; wired endpoints; selectable arms;
dispatch-qualified routes; dispatches; invocation verdicts; task-completion
proofs; agent-loop proofs; and scored work units. Treat an `ok` invocation
as request evidence only; record task completion, workflow/agent-loop
execution, and scored outcomes separately. Designed work follows its
pre-registered treatment; ordinary live-directed work remains observational
unless it was designed before dispatch.

## Usage slots (EXPERIMENT schema rev 1.1, when the provider returns them)

`session_id` · `window {start, end}` · `usage {value, unit, source,
match, status}` with status in {measured, estimated, activity_only,
not_established}; value is null unless measured/estimated. Arms
that return no usage omit the slot — never fabricate zeros.

## Attribution corroboration (owner, 2026-11-01; DOE-FAMILY rule 9)

Consumption shape = Telemetry's attribution/1.4 corroboration
block (PR #3469), carried per record:

```
"corroboration": {
  "state": "corroborated" | "disputed" | "single-leg" | "unattributed",
  "legs": {"stamp": ..., "trailer": ..., "manifest": ...,
           "git_author": ..., "app_bot": ...},
  "agreeing": [...], "conflicts": [...], "publisher": ...
}
```

Actor selection follows the chain order (stamp > trailer >
manifest > git_author > app_bot); weighting consumes `state`:

| state | weighting treatment |
|---|---|
| corroborated (>=2 authorship legs agree, conflicts empty) | consume at face value |
| single-leg | held out of actor weights, flagged (rule 9) |
| disputed (authorship legs conflict — suspected false signing) | EXCLUDED from face-value scoring |
| unattributed | no actor weight (no attribution established) |

`app_bot` is the transport/publisher leg, not an authorship leg:
a match corroborates transport only; a mismatch is recorded as
`publisher`, never as a conflict. Units still count for population
and outcome scoring under every state — only actor-keyed weighting
is gated. Window baseline at wiring (599 PRs, attribution/1.4
audit): single-leg 547, unattributed 52, corroborated 0, disputed
0 — corroborated/disputed populate first at the historical
Agent-Identity tranche + per-PR token-history join.

## Carriers

- Live stamps: desk-feed `traversals[].provider_usage[]`
  (desk-feed/v1.3 shape; util-1 auditor reads exactly this).
- Scored records: one EXPERIMENT.schema.json-conforming JSON per
  unit under the campaign's `records/`.
- Bench membership is read from `ops/quota/registry.json` at score
  time (rule 6: routes re-verified, never pinned).

## Backfill and versioning (owner doctrine, 2026-11-01)

Backfill is a standing first-class mechanism, not a fallback. At
every version change of a scoring test or definition, historical
records are re-scored under the new version by the backfill method
— itself a versioned, improvable artifact — and the backfill is
audited. Records therefore carry an origin field: `live`, or
`backfill` with {method, method_version, from_version, to_version}.
Results are compared across versions continuously until DoE
culling retires a method version, ending that version's comparison
line. Origin is never laundered: a backfilled score is reported as
backfilled, a live score as live.

## Populated-scoring report

doe-expert reports to main when an auditor cycle first shows
scored units with non-null outcomes originating from live routed
dispatches (not backfill): threshold = at least one full set
(n=3) with outcomes filled at close.
