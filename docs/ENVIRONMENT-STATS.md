# Environment Stats

**Page route:** `/environment-stats/` on the repository GitHub Pages site.

## Source and projection

- Source of record: Muse VM `~/workspace/backend-mesh-resiliency/availability.jsonl`.
- Optional replacement evidence: Muse VM `~/workspace/backend-mesh-resiliency/vm-state.jsonl`; replacement events in `availability.jsonl` are also recognized.
- Transport: the existing `TS_AUTHKEY` + Tailscale SSH path already used by `.github/workflows/mesh-tailnet-probe.yml`.
- Generator: `scripts/ops/build_environment_stats.py`.
- Published projection: `apps/environment-stats/generated/`.
- Publisher: `.github/workflows/tribute-dashboard-deploy.yml`, the existing `gh-pages` publisher.

The generator validates the 537-reading baseline and emits three charts: RAM available/used, one-minute load, and VM replacement/restoration markers. RAM used is derived as `vm_ram_total_gb - vm_ram_avail_gb`.

The published projection includes numeric readings, UTC timestamps, source hashes, replacement event markers, and the source file for each marker. Tailnet peer names, machine IDs, and raw host logs remain on the source VM.

## Refresh cadence

- Scheduled source check: every 15 minutes.
- Freshness gate: latest reading age ≤90 minutes, allowing three missed 30-minute probe cycles.
- Event-driven refresh: `repository_dispatch` event `mesh-availability-updated`.
- Manual refresh: workflow dispatch of `Environment Stats refresh`.
- Deterministic output: source hashes and latest source timestamps determine the published projection; unchanged inputs leave the published projection current.

The scheduled hash check detects source changes within 15 minutes. Configure the VM probe with this optional immediate event hook after it appends a record:

```sh
gh api repos/timerloggedout-spec/termux-monorepo/dispatches \\
  -f event_type=mesh-availability-updated
```

The scheduled refresh remains the recovery path for missed event delivery.

## Dispatch provenance

`docs/BUILD-DISPATCH-PROVENANCE.schema.json` defines the v2 union stamp. `scripts/ops/dispatch_provenance.py emit` runs after arm selection and before the dispatch receipt. It records the actual provider/model, DoE arm, Actions run ID/attempt, routing, the task-title/body fingerprints, available context references and exact byte inventory, prompt/tool fingerprints, and runner headroom. The byte inventory identifies referenced material; it remains distinct from a token-count estimate. The completion step merges those immutable fields into the existing DoE stamp before scoring-plane fan-out.

The pre-flight headroom state uses runner RAM availability: HEALTHY at 20% or above, LOW from 10% to below 20%, and CRITICAL below 10%. The stamp stores references and hashes; prompt bodies, tool payloads, provider secrets, and completions remain outside the evidence plane.

## Naming

The page uses the neutral title **Environment Stats**. Fleet identity rename remains governed by QUE #5584; the page footer identifies that decision as pending until the rename tournament records its outcome.
