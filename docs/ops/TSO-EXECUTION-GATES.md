# TSO Execution Gates — Independent Evidence and Device Availability

**Status:** operating contract proposal for TSO-002 through TSO-004  
**Workstream:** adaptive-thinking-style-orchestration  
**Coordination:** FLY-021 — GVS5H DoE Routing Arena

## Purpose

Keep software correctness, repository validation, local-device availability, experiment admission, and promotion as independent gates. Each gate owns its own evidence and terminal state. Each gate result remains independent from every other gate.

## Gate matrix

| Gate | Scope | Pass evidence | Failure/degraded handling |
|---|---|---|---|
| G1 — Brain contract | Pure Strategy profile resolution and seven-stage Brain invariants | Brain crate format, check, tests, Clippy; focused resolver tests | Record failing test/check and exact commit SHA |
| G2 — Repository CI | Repository policy, schema, proposal lifecycle, Termux smoke on CI runner | Exact-head GitHub Actions checks and repository gate | Preserve each check conclusion and exact head SHA |
| G3 — Device availability | B160V identity, local hub worker, SSH listener, transport/rendezvous, heartbeat freshness | Device-originated status receipt with device ID, observation time, transport path, and probe result | Record ONLINE, DEGRADED, OFFLINE, or UNKNOWN; defer device-bound work while unavailable |
| G4 — Experiment admission | QUE/QDesk admission, DoE cohort eligibility, frozen assignment policy | Explicit admission and preregistration receipts | Preserve blocked/deferred/cancelled terminal states |
| G5 — Promotion authority | Evidence sufficiency, hard gates, uncertainty, owner decision | Explicit domain-owner decision and evidence references | Keep candidate observational or shadow-only |

## B160V availability boundary

The operator reports intermittent connectivity for the local BLU View 5 B160V device(s). Treat the device gate as **DEGRADED / intermittent by operator observation** until a fresh device-originated receipt establishes a current state.

Repository evidence is historical context only:

- `ops/termux-bridge/current.json` records the primary node as `stale`, with its last observed endpoint timestamped 2026-10-22.
- The `device-heartbeat` branch lookup for the primary and secondary heartbeat records returned 404 during this pass.
- `docs/icm/objects/platform/blu-b160v-free-services.md` explicitly classifies its device constraint as an operator constraint rather than a live health assertion.
- Direct Termux/ADB/SSH control is unavailable in this ChatGPT session; live device probing remains pending.

The operator observation and repository snapshot therefore establish a degraded availability gate, while the current live device state remains unverified. A fresh device-side status receipt can change that gate independently.

## Work classification

- Pure Brain adapter tests are device-independent. Set the device gate to `not_applicable` for these runs.
- Repository CI runs on GitHub-hosted infrastructure. Its result is independent of B160V reachability.
- Device-bound integration checks require a fresh device-originated receipt and a successful transport handshake.
- Device outages produce `blocked` or `deferred` records with an explicit `device_unavailable` reason. Preserve the assigned treatment and cohort; classify the event as infrastructure availability, distinct from reasoning-style performance.
- Keep device identity, Android/Termux environment fingerprint, transport path, observation time, and heartbeat freshness separate from provider/model identity.
- A recovery observation opens the device gate for subsequent work; earlier blocked runs retain their original terminal state.

## TSO-003 schema requirement

Add independent gate receipts to the tournament companion envelope. Each receipt should identify:

- `gate_id`: `brain_contract`, `repository_ci`, `device_availability`, `experiment_admission`, or `promotion_authority`;
- `status`: `passed`, `failed`, `degraded`, `blocked`, `deferred`, `unknown`, or `not_applicable`;
- `observed_at` and evidence references;
- optional device identity, transport path, freshness interval, and reason;
- exact source run or commit identity.

Keep the per-run canonical EXPERIMENT record authoritative. Gate receipts complement EXPERIMENT, ATES, MVT, DoE, QUE/QDesk, and promotion records.

## Promotion invariant

A candidate is promotion-eligible only when its required software, experiment, device (where applicable), privacy, safety, and ownership gates have explicit evidence. Device availability is required only for device-bound cohorts. Pure software tests remain runnable while a B160V is offline.
## Device evidence freshness

- Every device availability receipt records `observed_at`, the probe path, and the applicable freshness threshold.
- The existing B160V origin-status lane defines a 45-minute heartbeat freshness boundary; retain its `OK`, `DEGRADED`, `DOWN`, and `UNKNOWN` semantics when that lane supplies the receipt.
- Treat repository rendezvous manifests as historical state until a fresh device-originated observation arrives.
- Preserve intermittent transport failures as availability evidence, separate from Brain correctness and repository CI.
