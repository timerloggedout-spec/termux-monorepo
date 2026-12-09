# Termux Continuity — QUE #6030 Build Packet

> **Status:** Ready to claim · specification/plan only · implementation unstarted  
> **Fleet slug:** termux-continuity-6030  
> **Device:** BLU B160V · Android / Termux  
> **SSH principal / port:** u0_a243 / 8022  
> **Repository:** timerloggedout-spec/termux-monorepo  
> **Task branch:** chatgpt/termux-continuity-6030  
> **Integration target:** master

## 1. Executive contract

Build a durable, low-footprint Termux session-continuity lane on the existing BLU B160V. Keep the device reachable through its established key-only SSH service, restore that service after Android boot, run a session-layer capture driver shaped on deepcli/deepcli/core.py, stream authorized session captures to the private GitHub backup repository, and retain only bounded local recovery state.

The implementation MUST extend the existing ops/chatgpt-webwrapper/termux2/ and ops/mesh/b160v-persistent/ systems. It MUST preserve the repository's Termux-first, free-service, no-public-SSH posture. It MUST keep participant authentication and GitHub writer credentials device-local. It MUST make capture progress restartable and every captured item traceable to a remote commit or bounded local outbox record.

This packet is self-contained for a build seat. It defines scope, interfaces, persistence, security, failure behavior, file ownership, implementation order, and acceptance evidence. This PR carries the specification only; implementation belongs in a subsequent build task/PR.

## 2. Evidence and assumptions

| Classification | Item | Treatment |
|---|---|---|
| Operator-specified route | BLU B160V; Termux SSH principal u0_a243; port 8022; boot persistence | Binding target contract; verify live device state before runtime changes |
| Operator-specified behavior | Session-layer driver shaped on deepcli/core.py; stream captures to GitHub; small-cache discipline | Binding requirements |
| Repository-verified | deepcli/deepcli/core.py provides persistent HTTP-session, per-conversation cache, export, and save-hook patterns | Architecture reference; do not import provider-specific API behavior |
| Repository-verified | ops/chatgpt-webwrapper/termux2/core.py, driver.py, sink.py, session_store.py, and run.sh implement the session-layer v2 pattern | Primary implementation surface; extend in place |
| Repository-verified | ops/mesh/b160v-persistent/ documents persistent B160V SSH/tunnel supervisor and boot integration | Reuse existing transport/persistence package |
| Repository-verified | scripts/termux/devices/boot/10-tmx-sshd.sh starts sshd with a process guard; B160V package documents ~/.termux/boot/00-sshd.sh and slot-20 persistence | Preserve installed device boot numbering; reconcile actual state before changes |
| Repository-verified | scripts/ci/termux_smoke.py is stdlib-first and designed for CI and Termux | Required portable smoke gate |
| Unverified live state | Device reachability, live sshd process, authorized-key set, boot entries, tunnel state, battery/memory/storage | Build-seat preflight evidence required |
| Unverified identity detail | u0_a243 as current Termux account name | Confirm with id -un before writing SSH client configuration |

The existing B160V platform card is marked stale and treats the device declaration as an operating constraint, not a live health assertion. The build seat MUST record fresh observations and timestamps in its implementation receipt.

## 3. Goals, non-goals, invariants

### Goals

1. Maintain key-only SSH reachability to the B160V on TCP 8022 through the existing approved LAN/ADB/private rendezvous path.
2. Restore sshd and the existing persistence supervisor after Termux:Boot without duplicate daemons.
3. Run the existing v2 session driver without Selenium, ChromeDriver, Node, browser automation, or mandatory third-party Python packages.
4. Capture the authorized project/conversation stream in the established role/content JSON and Markdown export shapes.
5. Stream each completed capture to the private GitHub backup repository with durable receipt and retry semantics.
6. Bound local cache and outbox size; preserve resumability after process death, Android suspension, network loss, or GitHub API failure.
7. Keep credentials, cookies, raw tokens, and authentication headers out of Git, logs, telemetry, stdout, and PR artifacts.

### Non-goals

- Replacing deepcli, hub_mcp, ArchWiz, the existing webWrapper v2 driver, or the existing B160V mesh transport.
- Introducing a second scheduler, daemon supervisor, SSH tunnel, telemetry schema, or GitHub publishing system.
- Public SSH exposure, router port forwarding, password authentication, credential forwarding through GitHub Actions, or cloud-hosted device execution.
- Automated login, CAPTCHA solving, MFA interception, browser challenge bypass, or session renewal.
- Full-device backup, broad filesystem mirroring, indefinite local transcript archival, or dependencies added solely for this lane.

### Invariants

- One device-side sshd listener and one driver process per task key.
- SSH host identity is pinned; client authentication is public-key-only.
- Device-originated outbound rendezvous remains the transport model; the device has no public inbound SSH exposure.
- Session credentials remain participant-owned and device-local.
- GitHub capture credentials are fine-grained and scoped to the private backup repository's required Contents write access.
- Every capture has exactly one recoverable state: pending, outboxed, uploaded, or failed_terminal with a reason.
- Local deletion follows verified remote persistence; pending outbox records are never pruned to satisfy a quota.
- Missing credentials produce dry/outbox mode; captures remain recoverable.
- Friction, session expiry, and rate limiting stop the run and preserve checkpoints.

## 4. Thinking — decision record

This section records engineering rationale, alternatives, and convergence points for the build seat.

### Alternatives considered

| Approach | Advantages | Costs / conflicts | Decision |
|---|---|---|---|
| A. Extend existing termux2 session stack and B160V persistence package | Reuses verified boundaries, export contract, sink, checkpoint store, and boot layout; smallest footprint | Requires targeted hardening of local retention, sink receipts, and locking | **Selected** |
| B. Create a second continuity daemon and SSH/tunnel package | Clear greenfield boundaries | Duplicates SSH supervisor, creates competing boot ownership, adds another cache and retry path | Rejected; duplicate control planes increase failure and maintenance cost |
| C. Move capture orchestration to GitHub Actions/cloud runner | Centralized logs and compute | Device session still needs a live bridge; adds remote execution and credential exposure; conflicts with device-first/free-tier constraint | Rejected as primary; CI remains validation surface |
| D. Import deepcli.core directly as runtime dependency | Maximum code reuse | Couples ChatGPT wrapper to provider-specific client, token model, HTTP behavior, and cache side effects | Rejected; reuse the session-driver shape, retain surface-specific implementation |

### Convergence

The existing ops/chatgpt-webwrapper/termux2/ package already matches the requested deepcli-shaped architecture: persistent authenticated session, session enumeration/fetch, conversation cache hooks, structured exports, checkpointed driver, and GitHub sink. The B160V persistence package already owns the SSH listener and outbound rendezvous. Converge on a narrow hardening pass across those owners.

### Divergence and required correction

The current driver writes message arrays through core.save_session_cache() while also streaming captures to GitHub. The current sink can fall back to a local outbox after a failed push and uploads Markdown and JSON as separate Contents API writes. Those behaviors need an explicit bounded-retention and partial-upload contract. The build MUST separate minimal run checkpoints from full transcript retention, cap the outbox, and make each two-file capture recoverable after a partial remote write.

The deepcli reference is a shape reference, not a dependency or authorization to reuse provider-specific authentication, network endpoints, proof-of-work behavior, or credential storage.

## 5. Target architecture

~~~text
                         BLU B160V / TERMUX
                                  |
             +--------------------+--------------------+
             |                    |                    |
          Android              Termux:Boot          Termux shell
             |                    |                    |
             |             00-sshd + slot-20             |
             |             supervisor/start             |
             |                    |                    |
             +--------------------+--------------------+
                                  |
                       sshd :8022 / u0_a243
                                  |
                  existing outbound rendezvous path
                                  |
                       continuity entrypoint
                                  |
                    run lock + immediate telemetry
                                  |
                     session-layer core.py
                                  |
                enumerate -> fetch -> normalize/export
                                  |
                    per-item checkpoint/receipt
                                  |
                         GitHub sink.py
                         /             \
                remote commit       bounded outbox
                         \             /
                          reconcile/flush
                                  |
                    minimal local run state
~~~

### Ownership boundaries

- **Android/Termux:** process lifecycle, local storage, key custody, and resource policy.
- **SSH/persistence:** existing ops/mesh/b160v-persistent/ and existing boot entries; no second listener or supervisor.
- **Session core:** ops/chatgpt-webwrapper/termux2/core.py; owns participant session state, read-only surface requests, normalization, and export.
- **Driver:** ops/chatgpt-webwrapper/termux2/driver.py; owns bounded iteration, ordering, lock, checkpoint progression, and stop conditions.
- **Sink:** ops/chatgpt-webwrapper/termux2/sink.py; owns GitHub writes, remote verification, idempotent retry, and outbox lifecycle.
- **Run state:** ops/chatgpt-webwrapper/termux2/session_store.py; owns compact, atomic progress metadata only.
- **Telemetry:** existing telemetry.py and telemetry_export.py; metadata-only lifecycle and provenance.
- **GitHub:** private backup repository is the durable capture destination; termux-monorepo contains source/specifications, never participant session material.

## 6. Interfaces and contracts

### 6.1 SSH contract

| Field | Contract |
|---|---|
| Device | BLU B160V |
| Remote account | u0_a243 (confirm live with id -un) |
| SSH port | 8022 |
| Authentication | Existing fleet-approved public key; PasswordAuthentication no |
| Listener | Termux OpenSSH sshd, process-guarded |
| Reachability | LAN/ADB recovery or existing private outbound rendezvous; choose from current evidence |
| Host identity | known_hosts pin verified from device console; changed key is an incident |
| Public exposure | Disabled; no router forwarding or public SSH ingress |

Client configuration shape; replace the placeholder with the current approved host or rendezvous name:

~~~sshconfig
Host b160v-continuity
    HostName <verified-host>
    User u0_a243
    Port 8022
    IdentityFile ~/.ssh/id_ed25519_b160v
    IdentitiesOnly yes
    StrictHostKeyChecking yes
    ServerAliveInterval 30
    ServerAliveCountMax 3
~~~

Record the actual host source separately from this template. Hostnames, tunnel tokens, private keys, and temporary endpoints stay out of tracked files.

### 6.2 Session core API

Existing v2 names are the compatibility baseline. Preserve or adapt these contracts with tests:

~~~python
get_session() -> HttpSession
session_state() -> dict
list_project_conversations(project_id: str, project_url: str) -> list[dict]
fetch_conversation(conversation_id: str) -> tuple[str, list[dict]]
export_json(messages: list[dict]) -> str
export_markdown(messages: list[dict]) -> str
~~~

Messages use the canonical shape [{"role": str, "content": str}]. The core MUST use an already established participant session and read-only fetch operations. It MUST classify no_session, captcha, account_warning, rate_limit, transport failure, and malformed response distinctly. Authentication values MUST be omitted from return values, exceptions, traces, and telemetry.

The core MUST NOT import deepcli.core at runtime. It follows the proven pattern: one reusable HTTP session, collision-resistant in-memory session key, scoped config custody, per-conversation fetch, canonical exports, and an additive save/dispatch seam.

### 6.3 Driver API

~~~python
main(argv: list[str] | None = None) -> int
run_capture(project: dict, *, max_items: int, max_runtime_s: int) -> dict
capture_conversation(conversation: dict, state: dict) -> CaptureReceipt
~~~

Driver requirements:

- Emit run_started before session checks or capture work.
- Acquire a PID-aware lock keyed by canonical task key; a live lock returns already_running.
- Read the existing project census and preserve its order.
- Skip IDs with verified uploaded receipts; retry outboxed items through the sink.
- Checkpoint after every item using atomic write/replace.
- Enforce max_items and max_runtime_s; return partial with a resumable cursor at either bound.
- Preserve the existing request pacing unless current source/tests justify a measured change.
- Stop on session expiry or friction; preserve the last completed checkpoint.
- Return structured JSON status on stdout; keep diagnostics on stderr and redact credentials/content.

### 6.4 Sink API

~~~python
store_capture(
    project_id: str,
    conversation_id: str,
    markdown_text: str,
    session_json_text: str,
) -> tuple[str, str]

flush_outbox() -> dict  # {pushed: int, failed: int, remaining: int}
verify_remote_capture(project_id: str, conversation_id: str) -> CaptureReceipt
~~~

Remote paths retain the existing layout:

~~~text
chatgpt-harvest/<project_id>/<conversation_id>.md
chatgpt-harvest/<project_id>/sessions/<conversation_id>.json
chatgpt-harvest/<project_id>/receipts/<conversation_id>.json
~~~

The receipt records schema version, safe project/conversation identifiers, capture timestamp, content byte lengths, SHA-256 digests, remote commit SHA(s), and terminal upload state. It excludes transcript content, tokens, cookies, and private host details.

A capture is uploaded only after both remote payload objects and the receipt are verified. Partial remote writes remain retryable and idempotent. Repeated writes of identical content converge on the same content digest and update the receipt without duplicate logical captures. Use GitHub Contents API semantics already present in sink.py; a Git Data API transaction is acceptable only if the same interface and ref-update behavior under retries are proven.

### 6.5 Checkpoint schema

The run-state record contains only:

~~~json
{
  "schema_version": 1,
  "run_key": "<stable-task-key>",
  "project_id": "<opaque-project-id>",
  "status": "partial",
  "census_total": 0,
  "cursor": 0,
  "completed_ids": [],
  "pending_ids": [],
  "updated_at": "<UTC ISO-8601>"
}
~~~

The implementation may add fields through a versioned schema. The checkpoint stores identifiers, counts, timestamps, digests, and sink states only. It stores no message bodies, cookies, access tokens, headers, or raw API responses.

## 7. Persistence and resource policy

### 7.1 Boot and service lifecycle

1. Reconcile current device boot entries before editing; preserve existing slot ownership.
2. Keep the existing 00-sshd startup entry as the single sshd owner where present.
3. Keep the existing B160V slot-20 persistence entry and supervisor integration as tunnel/supervisor owner.
4. Add a continuity driver boot hook only if current boot inventory proves an existing owner does not already start the required component.
5. Every launcher uses PID-aware single-instance guards, bounded startup waits, and append-only rotated operational logs.
6. Android battery optimization and wake-lock policy follow the existing B160V runbook and require live device validation.

### 7.2 Local state layout

| Path | Contents | Retention |
|---|---|---|
| ~/.chatgpt-webwrapper/config.json | Owner-provisioned participant session and optional GitHub token | Persistent; mode 0600; parent 0700 |
| ~/.chatgpt-webwrapper/session_store/ | Minimal run checkpoints and task/session identifiers | Current task plus one prior recovery generation |
| ops/chatgpt-webwrapper/termux2/outbox/ | Captures awaiting verified remote persistence | Bounded; pending items are never automatically deleted |
| ops/chatgpt-webwrapper/termux2/exports/ | Metadata-only JSONL provenance | Rotate by size; keep bounded recent window |
| ~/b160v-persistent/ | Existing tunnel config/token, loop state, and operational logs | Existing package policy; credentials 0600 |
| ~/.ssh/ | Device/peer SSH keys and pinned hosts | Existing owner custody; private keys 0600 |

### 7.3 Required default budgets

| Resource | Default cap | At cap |
|---|---:|---|
| One local pending capture | 8 MiB combined Markdown + JSON | Mark oversize; preserve metadata; stop capture for that item |
| Total outbox | 32 MiB | Pause new transcript fetches; attempt bounded flush; report outbox_pressure |
| Run checkpoint | 256 KiB | Compact completed IDs into cursor/digest summary; reject unbounded growth |
| Metadata telemetry | 4 MiB per active JSONL file | Rotate; retain bounded recent files |
| Concurrent driver runs | 1 per task key | Return already_running |
| Per-run capture | 10 conversations or 15 minutes, whichever comes first | Record partial and resume cursor |

The build may tune these values only with measured B160V memory/storage evidence and updated tests. The device resource sentinel remains the source for memory, swap, and storage pressure. Storage at or above 95% is a hard stop for nonessential writes; pending capture state remains intact.

### 7.4 Small-cache enforcement

- Keep full message arrays in memory only for the active conversation.
- Keep the checkpoint independent from transcript cache content.
- After remote verification, remove the corresponding local full-message cache entry and temporary export bytes.
- In dry mode, keep only the bounded outbox copy until a verified flush.
- Apply 0700 directory and 0600 file modes; reject symlinked cache/outbox targets and path traversal identifiers.
- Use atomic temporary-file write, fsync, and os.replace for checkpoints and outbox receipts.
- Expose cache byte/item counts in doctor; never print capture content or credentials.

## 8. Security and privacy controls

1. The participant session is imported by the owner through the existing v2 import path. The code never requests or handles an account password.
2. WEBWRAPPER_GH_TOKEN is owner-provisioned on the device, fine-grained to timerloggedout-spec/muse-vm-workspace-backup with only required Contents write permission. The bundle and repository contain no token value.
3. Credential resolution remains environment-first, then protected local config. Logs expose credential-present booleans only.
4. The capture destination is the private backup repository. Verify repository visibility before the first write; a public destination is a hard failure.
5. Redact credential-like values, authorization headers, cookie headers, and known secret formats before telemetry or error reporting. Transcript content is written only to authorized private capture objects.
6. SSH accepts pinned keys only. Host-key mismatch, unknown host identity, or authentication failure halts remote work and requests operator verification.
7. GitHub Actions validates source and tests; it never receives the device participant session or writer token and never opens SSH to the phone.
8. Keep the driver read-only against the participant surface. Challenge pages, CAPTCHA, account warning, or rate limit are stop conditions.

## 9. Failure modes and recovery behavior

| Failure | Detection | Required state / response | Recovery |
|---|---|---|---|
| Android reboot / Termux process death | Boot entry and PID probe | Start one sshd/supervisor/driver; retain checkpoint | Reopen Termux if Android blocks boot; inspect status.sh |
| SSH port unreachable | TCP/SSH probe to verified host:8022 | ssh_unreachable; capture run remains local | Check device network, sshd, host route, and pinned host key |
| SSH host-key mismatch | Strict host-key check | host_identity_changed; stop remote session | Verify key on physical device console, then update pin deliberately |
| sshd missing | Process/port probe | Start through existing boot owner; report bind failure | Inspect Termux OpenSSH config and port collision |
| Tunnel/rendezvous unavailable | Existing tunnel status and rendezvous heartbeat | transport_unavailable; local capture may continue within cache budget | Restore existing named tunnel/supervisor path; preserve its current owner |
| Participant session expired | Session endpoint returns unauthenticated state / 401 | no_session; checkpoint and stop | Owner signs in and re-imports session |
| CAPTCHA/security friction | Existing friction classifier | friction_stop with class only; no evasion retries | Owner resolves surface state manually |
| HTTP 429/rate limit | Status/classifier | rate_limit; checkpoint and bounded cool-down before a later run | Respect surface response; retain cursor |
| GitHub token absent | Sink credential check | outboxed while under budget; dry_mode receipt | Owner provisions fine-grained token on device and runs flush |
| GitHub 401/403 | API response | sink_auth_failed; retain outbox | Owner checks token scope/expiry and updates local credential |
| GitHub 409/stale content SHA | Contents API conflict | sink_conflict; re-fetch remote SHA and reconcile digest | Retry idempotently after compare; preserve local payload |
| Partial two-file upload | One payload exists, receipt incomplete | upload_partial; keep local payload and retry missing object | Verify both remote digests, then publish final receipt |
| GitHub timeout/network loss | Timeout or transport exception | outboxed; bounded retry with jitter on next flush | Restore network and flush |
| Corrupt checkpoint | JSON/schema validation failure | checkpoint_corrupt; quarantine copy and retain last valid generation | Recover previous generation; rebuild cursor from verified receipts |
| Cache/outbox budget reached | Byte counters | outbox_pressure; pause fetch; retain pending records | Flush remotely or operator-approved capacity action |
| Low memory/storage pressure | Resource snapshot thresholds | resource_pressure; stop new capture work | Operator-approved housekeeping; rerun snapshot |
| Duplicate invocation | PID-aware lock | already_running; second process exits | Inspect owning PID and lock age before intervention |
| Malformed/oversize conversation | Schema/size check | capture_rejected with safe reason; continue only if policy permits | Retry after source/schema change; retain item identifier |

## 10. Implementation file map

| Path | Action | Responsibility |
|---|---|---|
| ops/chatgpt-webwrapper/termux2/core.py | Modify | Session read path, ephemeral message lifecycle, export, cache purge, friction mapping |
| ops/chatgpt-webwrapper/termux2/driver.py | Modify | Single-flight lock, bounded batches, resumable cursor, per-item receipt transitions |
| ops/chatgpt-webwrapper/termux2/sink.py | Modify | Idempotent remote writes, partial-upload recovery, remote digest verification, bounded outbox |
| ops/chatgpt-webwrapper/termux2/session_store.py | Modify | Versioned metadata-only checkpoint schema, atomic persistence, retention |
| ops/chatgpt-webwrapper/termux2/telemetry.py | Modify | Metadata-only state transitions and redaction |
| ops/chatgpt-webwrapper/termux2/run.sh | Modify | Stable CLI dispatch and immediate run_started event |
| ops/chatgpt-webwrapper/termux2/doctor.py or existing doctor entry in core.py | Modify in place | SSH/session/sink/cache health report without secret values |
| ops/mesh/b160v-persistent/ | Inspect; modify only if evidence requires | Reuse current sshd, tunnel, boot, and supervisor ownership |
| scripts/termux/devices/boot/ | Inspect; add only if required | Existing boot slot policy and process guard |
| tests/termux2/test_core_continuity.py | Create | Session shape, friction, permissions, path validation, ephemeral cache |
| tests/termux2/test_driver_continuity.py | Create | Lock, bounds, cursor, restart, duplicate handling |
| tests/termux2/test_sink_continuity.py | Create | Dry mode, idempotency, partial upload, remote verification, quota behavior |
| tests/termux2/test_persistence_contract.py | Create | Boot/supervisor invariants and SSH config safety |
| docs/ops/TERMUX-CONTINUITY-6030.md | This packet | Claimable implementation contract |

The build seat MUST inspect the current tree before adding tests or a doctor module. Reuse existing test directories and doctor commands where present; this map names ownership, not permission to duplicate a component.

## 11. Verification plan and acceptance criteria

### 11.1 Static and offline verification

- [ ] python3 -m unittest discover -s tests -p 'test_*.py' passes for the focused continuity suite.
- [ ] python3 scripts/ci/repo_gate.py passes on candidate branch.
- [ ] python3 scripts/ci/validate_siglary_mandate.py --base origin/master passes.
- [ ] python3 scripts/ci/termux_smoke.py --json passes on CI; optional skips are reported accurately.
- [ ] git diff --check passes.
- [ ] Python compilation of ops/chatgpt-webwrapper/termux2 passes without leaving generated files tracked.
- [ ] Tests prove cache/outbox bounds, path traversal rejection, symlink rejection, restrictive permissions, and atomic checkpoint recovery.
- [ ] Tests prove sink transitions: no token, successful upload, API auth failure, timeout, conflict, partial Markdown/JSON upload, digest mismatch, retry, and verified cleanup.
- [ ] Tests prove driver restart after every checkpoint boundary and duplicate-run exclusion.
- [ ] Secret scan confirms no token/cookie/private key/host endpoint entered tracked files or test fixtures.

### 11.2 Device verification — B160V only

Record UTC timestamp, device identity, Android/Termux versions, and command output summaries. Redact serials and secrets.

1. id -un returns u0_a243 or the documented, owner-confirmed account mapping.
2. command -v sshd && sshd -T | grep -E '^(port|passwordauthentication|pubkeyauthentication)' confirms port 8022, password auth disabled, public-key auth enabled.
3. ps -ef | grep '[s]shd' and a local TCP probe confirm one listener on 8022.
4. ssh-keygen -lf "$PREFIX/etc/ssh/ssh_host_ed25519_key.pub" records host-key fingerprint; client pin matches it.
5. Inspect ~/.termux/boot/ and ~/bin/supervisor.sh; confirm existing 00/20 owners and no duplicate listener entry.
6. Reboot under operator supervision; confirm sshd and supervisor return without manual duplicate starts.
7. From an approved peer, run ssh -F <verified-config> b160v-continuity 'id -un; printf ready'; expect verified account and ready.
8. Run ./run.sh doctor and ./run.sh probe; confirm credential values remain hidden.
9. Run a one-item bounded capture to the private backup repo; verify Markdown, JSON, receipt, SHA-256 digests, and remote commit.
10. Interrupt a second run after one completed item; restart; confirm completed IDs are skipped and pending items resume.
11. Withhold the GitHub token in a controlled test profile; verify dry mode outboxes within budget, then provision the token and flush to verified remote state.
12. Simulate network loss, 401, 429, malformed checkpoint, and outbox pressure; verify each failure state and recovery path.
13. Run scripts/termux-resource-snapshot.sh; record memory available, swap free, storage used, and status. Keep storage below the 95% hard-stop threshold before capture.

A CI pass does not substitute for device verification. A simulator or generic Linux runner does not establish B160V persistence.

### 11.3 Completion definition

The build is complete only when offline gates pass, exact device boot/SSH checks are evidenced, a remote capture is verified by digest, restart resumes correctly, and cache/outbox budgets are demonstrated. Report COMMITTED, CI_VALIDATED, DEVICE_VALIDATED, and PROMOTED as independent states. This document-only PR establishes none of the runtime states.

## 12. Build sequence — claimable task list

### Task 0 — Preflight and ownership

- [ ] Read this packet and current ops/chatgpt-webwrapper/termux2/README.md.
- [ ] Read deepcli/deepcli/core.py, ops/mesh/b160v-persistent/README.md, docs/ops/termux-b160v-hub-runbook.md, and scripts/ci/termux_smoke.py.
- [ ] Inspect existing tests, boot entries, SSH config, and current resource snapshot.
- [ ] Confirm device account, port, host key, private rendezvous, and private backup repo visibility.
- [ ] Record preflight evidence and divergences before code changes.

### Task 1 — Checkpoint and cache contract

- [ ] Add failing tests for metadata-only checkpoints, atomic recovery, path/symlink defense, and byte budgets.
- [ ] Implement bounded checkpoint storage and active-conversation-only transcript retention.
- [ ] Prove uploaded payload cleanup and outbox preservation under failure.

### Task 2 — Sink receipt and retry contract

- [ ] Add failing tests for dry mode, two-object partial upload, conflict, digest verification, and idempotent flush.
- [ ] Implement receipt schema and remote verification.
- [ ] Prove local outbox cleanup occurs only after both payload objects and receipt verify.

### Task 3 — Driver lifecycle

- [ ] Add failing tests for single-flight lock, bounded run, resume cursor, stop-on-friction, and interruption after each checkpoint.
- [ ] Implement structured status and safe telemetry transitions.
- [ ] Prove restart skips only verified uploaded IDs.

### Task 4 — SSH/boot integration

- [ ] Inspect live B160V boot and supervisor state; preserve existing owners.
- [ ] Add or adjust a boot hook only when preflight demonstrates a missing owner.
- [ ] Verify key-only SSH on u0_a243:8022, host-key pinning, reboot persistence, and no public ingress.

### Task 5 — End-to-end verification and receipt

- [ ] Run focused tests and repository gates on exact candidate SHA.
- [ ] Run the one-item capture and remote digest verification.
- [ ] Run interruption/resume and dry-mode/outbox-flush tests.
- [ ] Record resource snapshot, CI run URLs, device evidence, remote commit SHA, and residual risks.
- [ ] Open a separate implementation PR with Implements: <registered item ID> after proposal registration.

## 13. Rollback and operator controls

- Stop new capture work by stopping the driver entrypoint; preserve run state and outbox.
- Restore the prior version of only modified v2 files from the reviewed Git commit.
- Preserve existing 00-sshd, slot-20 boot entry, supervisor, and tunnel package unless the implementation explicitly owns and tests a rollback.
- Revert driver boot integration first; leave SSH reachability available for recovery.
- Keep pending outbox records until remote persistence is verified or the owner explicitly authorizes disposition.
- Rotate credentials only through the owner-controlled provider workflow; record secret names and rotation evidence, never values.
- Keep the private backup repository as durable capture source. The monorepo PR contains implementation code, tests, and metadata contracts only.

## 14. Claim handoff

**Claim:** implement QUE #6030 from this packet on a fresh branch based on current master.

**Builder entry point:** ops/chatgpt-webwrapper/termux2/README.md  
**Session architecture reference:** deepcli/deepcli/core.py  
**SSH/persistence owner:** ops/mesh/b160v-persistent/README.md  
**Operational runbook:** docs/ops/termux-b160v-hub-runbook.md  
**Required gates:** repository gate + Siglary mandate validator + Termux smoke + focused continuity tests + live B160V verification.

**Ready-to-claim means:** scope and interfaces are fixed; existing owners are named; build sequence is ordered; verification and rollback are explicit. Device state, runtime behavior, and implementation outcomes remain claims for the build seat to prove.

## 15. Source map

- [deepcli/deepcli/core.py](../../deepcli/deepcli/core.py)
- [ops/chatgpt-webwrapper/termux2/README.md](../../ops/chatgpt-webwrapper/termux2/README.md)
- [ops/chatgpt-webwrapper/termux2/core.py](../../ops/chatgpt-webwrapper/termux2/core.py)
- [ops/chatgpt-webwrapper/termux2/driver.py](../../ops/chatgpt-webwrapper/termux2/driver.py)
- [ops/chatgpt-webwrapper/termux2/sink.py](../../ops/chatgpt-webwrapper/termux2/sink.py)
- [ops/mesh/b160v-persistent/README.md](../../ops/mesh/b160v-persistent/README.md)
- [ops/mesh/b160v-persistent/install.sh](../../ops/mesh/b160v-persistent/install.sh)
- [scripts/termux/devices/boot/10-tmx-sshd.sh](../../scripts/termux/devices/boot/10-tmx-sshd.sh)
- [scripts/termux/devices/inventory.sh](../../scripts/termux/devices/inventory.sh)
- [scripts/termux-resource-snapshot.sh](../../scripts/termux-resource-snapshot.sh)
- [scripts/ci/termux_smoke.py](../../scripts/ci/termux_smoke.py)
- [docs/ops/termux-b160v-hub-runbook.md](termux-b160v-hub-runbook.md)
- [docs/icm/objects/platform/blu-b160v-free-services.md](../icm/objects/platform/blu-b160v-free-services.md)
