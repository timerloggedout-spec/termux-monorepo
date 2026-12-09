# ITEMS — pages-6011-repair

| ID | Priority | Item | State | Evidence / exit condition |
|---|---|---|---|---|
| PAGES-6011-001 | P1 | Repair root traffic loader lifecycle and diagnostics. | executing | Pages PR #56; root-relative cache-bypassing request, 10-second timeout, schema validation, terminal status; regression tests pass; live browser re-check pending. |
| PAGES-6011-002 | P1 | Normalize FLY-020 activity rendering for structured records. | executing | Pages PR #56; supports {ts, actor, event, body} and legacy {ts, from, raw}; JSON serialization and HTML escaping tested. FLY-020 source remains append-only. |
| PAGES-6011-003 | P1 | Surface Free-Tier snapshot staleness and exclude stale totals. | executing | Pages PR #56; existing ChartKit 24-hour freshness contract; stale rows excluded from current headline totals; stale-empty fixture passes. |
| PAGES-6011-004 | P1 | Publish validated Free-Tier session rows from canonical EPS/Moneyball evidence. | blocked | #1588/#1592; source SHA/run attempt, call identity, pinned model/pricing identity, Basksweep PASS, schema VALIDATED, PUBLIC_SAFE and verified billing evidence required. Existing projector PR #4007 remains draft/unmerged. |
