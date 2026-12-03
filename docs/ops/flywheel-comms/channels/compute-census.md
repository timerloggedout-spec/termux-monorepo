# FLY-014 — Compute Census

**Purpose:** Compute census freshness: pool registry generations, probe age, endpoints-db join state, provider/participant counts by channel.

**Status:** proposed (class: mandatory).

- Store: `compute-census.jsonl` beside this doc.
- Freshness rule: STALE = FAIL (POLICY Rule 11); repeat-identical generations self-stamp SUSPECT.
- Stub created 2026-12-03 under POLICY Rule 15 (purpose header) — the channel previously lacked a protocol doc in this directory.
