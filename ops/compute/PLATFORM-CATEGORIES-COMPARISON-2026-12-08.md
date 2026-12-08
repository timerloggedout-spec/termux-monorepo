# Platform Categories x Compute Availability Mesh — Comparison (2026-12-08)

Owner frame (2026-11-02, recurring): "% of maximum benefits?" per platform category, against the compute availability mesh.
Built by QDesk 2026-12-08. Follow-up machinery: QUE #6074.
Rule: no invented percentages — a utilization figure appears only with its evidence; otherwise NOT_ESTABLISHED + the measurement that would establish it.

Mesh census of record: 42 services (mesh-service-probe, rebuilt 2026-12-03; latest sweep 2026-12-08T23:49:24Z, availability.jsonl). Classes: compute 16 - data 8 - storage 2 - queue 3 - inference 13.

| Platform | Category | Fleet analogue / build | Deployment form | Mesh availability | Utilization (% of max benefit) | Gap -> next lever |
|---|---|---|---|---|---|---|
| Temporal | Durable orchestration | Own self-host, fleet-configured (seeded from template) | Self-host {7233/7234/8233}, keepalive-owned (#2028) | Census row `temporal-selfhost` = up @ 2026-12-08T23:49Z sweep; flapping record (6 flips since 2026-12-03, /etc-wipe cycle) | NOT_ESTABLISHED — uptime fraction not ledgered. Measurement: probe-row up/down ratio over a fixed window (rows now exist). | Persistence fix (keepalive owns) -> route fleet work through it (#5632 operationalization) |
| Bifrost | LLM gateway | Proposal-only in the gateway slot (SWD172); actual routing = DoE pool + pre-flight (AgentRouter catalog #5017) | Proposal | Not a census row (nothing deployed) | 0% as a deployed gateway — no instance, no traffic; the benefit is currently realized by the DoE pool layer instead | DoE-scored deploy-or-drop decision on SWD172 |
| Gravitee | API gateway / API surface | Present in code (63 hits, 2026-12-08 code search); self-host trials | Self-host trial (2 runs ever, 2026-10-28; 1 seed API) | Not a census row | NOT_ESTABLISHED — no managed-API/traffic denominator. Measurement: APIs under management x traffic through the gateway | Put the fleet API surface behind it (+ census row) or retire to reference |
| n8n | Workflow automation | `ops/n8n/` compose + intake workflow in repo; SHE bridge in Actions | Compose (self-host) | Not a census row; instance record: 0/1 workflows active | 0% — 0/1 workflows executing (2026-11-02 census, unchanged in repo record; instance-side recheck is the confirming measurement) | Activate the intake workflow + set `N8N_SHE_WEBHOOK_URL` so emit fires |
| Platform201 | Deployment surface | Concept/census references only (69 code hits); no deployed surface identified | Proposal | Not a census row | NOT_ESTABLISHED — no live surface to measure. Measurement: first deployed surface + its traffic | Name the first concrete surface, or fold into Codespaces / org-site surfaces |
| Witness | Telemetry witness / attestation | Resolved as Witness (in-toto) attestation CLI; pilot defined | CLI pilot (proposal) | Not a census row (not a service) | 0% — pilot 0/1, never executed | Run the pilot attestation on one landed artifact (e.g. a release APK); register the receipt consumer |
| HindSight | Memory sink (separate from Provenance) | Client scaffold; payloads blocked | Client scaffold (SaaS target) | Not a census row | 0% — retain 0/388 receipts (2026-11-02 census); exit task #5553 OPEN (multi-arm fleet inference route) | Complete #5553 exit (extraction via fleet inference arms), then close or re-platform the sink |
| Provenance | Attribution | Own machinery: `scripts/provenance/` (ingest_exports.py + tests) on master; classify-on-ingest | Repo machinery (in-house) | Not a mesh service (pipeline, not probed) | 25% corpus coverage — 1 of 4 #5555-scope corpora ingested (Jules 417/417 sessions -> 31,333 records, reconciled exactly 2026-12-08; Muse chats - ChatGPT - Hark not yet backfilled) | Land #5714 publish; ingest remaining corpora (ChatGPT leg moving via #6062/#6073) |
| ML-Ops layer | ML ops (cadence + improvement) | Own layer: `vm-compute-cycle` weekly (ML Ops local verify + DoE package re-verify, 14/14 baseline) + #5641 self-optimization loop design | VM cron + repo machinery | muse-vm = up (census) | NOT_ESTABLISHED — verify cadence runs, but the improvement loop has 0 completed generation receipts (#5641 unconverted). Measurement: #5641 generation receipts with score deltas | First #5641 generation cycle (rides #5646 conversion repair) |

## Pattern (matches the 2026-11-02 census)

For all nine: the fleet-adapted build or wiring exists; the gap is deployment/activation/measurement, not construction. Utilization is provable today only where a hard denominator exists (n8n 0/1, Witness 0/1, HindSight 0/388, Provenance 1/4 corpora). Every other figure waits on a named measurement, carried by QUE #6074.

## Added rows — set is NOT closed (amendment 2026-12-08 15:53 PT)

Mining pass 1 (QDesk, 2026-12-08): dictionary scan of all 417 harvest session titles+prompts. Yield beyond the original set: OpenRouter (3 sessions), G4F (1 session). Prompts under-report platforms — the deep pass over all 31,333 activity records (open vocabulary) rides QUE #6073's classification and appends further rows here. Repo-record candidates added with cites:

| Platform | Category | Fleet analogue / build | Deployment form | Mesh availability | Utilization | Gap -> next lever |
|---|---|---|---|---|---|---|
| OpenRouter | LLM gateway / routing | Live arm in the provider pool (sole live-read arm at 2026-12-03 preflight) | SaaS | Pool-adjacent (pool rows in census) | NOT_ESTABLISHED — transacts, no benefit denominator | Fold into the gateway-slot decision with Bifrost |
| G4F | Provider catalogue source | Harvest merged (PR #2025: 60 providers / 4,242 models into the catalogue) | Repo data | n/a (data source) | NOT_ESTABLISHED | Keep catalogue current via Compounding |
| KrakenD | API gateway | FOSS benefits assessment open (#6071, 2026-12-08) | Proposal | Not a census row | NOT_ESTABLISHED | Assessment -> DoE vs Gravitee for the gateway slot |
| Spacefast | Publishing / deployment surface | Standby build surface (owner 2026-11-18); publishing of record = GitHub Releases in parallel | SaaS (standby) | Not a census row | NOT_ESTABLISHED — standby, deliberately unused | Activate only on an owner order |
| OpenLIT | Telemetry / observability | Enrolled as refTemplates intake (2026-12-01); OpenTelemetry-adjacent | Proposal | Not a census row | NOT_ESTABLISHED — not wired | Wire to Provenance consumers or drop |
