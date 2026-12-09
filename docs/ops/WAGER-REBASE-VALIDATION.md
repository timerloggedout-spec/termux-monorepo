# Wager #6026 — rebase and validation packet

**Slug:** wager-rebase-validation  
**Prepared:** 2026-12-08  
**Repository:** timerloggedout-spec/termux-monorepo  
**Source PR:** https://github.com/timerloggedout-spec/termux-monorepo/pull/6026  
**Paired source PR:** https://github.com/timerloggedout-spec/moneyball/pull/74  
**Packet branch:** chatgpt/wager-rebase-validation  
**Packet base:** master @ 5b6a8120cd69c6ddf1f6d4e28e6025897377b222

## 0. Operating boundary

This packet defines the rebase, regeneration, validation, and evidence procedure for QUE #5987. It is documentation and execution guidance. It leaves PR #6026, PR #74, default branches, workflow dispatch, and wagering/ledger state unchanged.

Keep these states independent:

COMMITTED → EXECUTED → VALIDATED → PROMOTED

A static comparison proves static consistency only. A successful validator applies only to the inputs and exact commit it executed against. A queued workflow is admission evidence, not a pass.

## 1. Live baseline and drift receipt

Observed from GitHub on 2026-12-08:

| Signal | Observation |
|---|---|
| Monorepo PR | #6026, OPEN, non-draft |
| Source branch | chatgpt/wager-feeds-5987 |
| Source HEAD | 0beac00f7e7ee75e30d2e4f86397996fbcfa199a |
| PR base branch | master |
| PR metadata base SHA | 6b32a7d4b2af9c48c2b947d4eef11cc9a1742352 |
| Current master SHA | 5b6a8120cd69c6ddf1f6d4e28e6025897377b222 |
| Compare status | diverged |
| Topic commits ahead | 11 |
| Master commits beyond merge base | 9,625 |
| Merge base | acf0ab25bf4899e6a2054ec17b38501c66ec4bc5 |
| PR mergeability observation | false |

Compare decomposition:
- acf0ab25... → master: 9,625 commits.
- acf0ab25... → source HEAD: 11 commits.
- Both comparisons identify acf0ab25... as merge base.

**Decision:** build a new integration branch from current master and reconstruct the minimal QUE #5987 intent. Preserve #6026 as the historical implementation record. Treat the 9,625-commit drift as a ref synchronization boundary, rather than replaying the source branch wholesale.

### 1.1 Six-path conflict inventory

The source PR changes six paths. Current-master and merge-base blob identities were fetched individually.

| Path | Master blob | Merge-base blob | Source-branch blob | Inventory |
|---|---|---|---|---|
| apps/tribute-dashboard/data/pools-feed.json | 0e12db620005c69bd08bdb6b5b8af1318d09cad6 | same | 493c7e80d8d1ba90762ad641c9347cbf651649cc | Target path unchanged on master since merge base; generated-data refresh required |
| tests/fixtures/pools-feed.fixture.json | 0e12db620005c69bd08bdb6b5b8af1318d09cad6 | same | 493c7e80d8d1ba90762ad641c9347cbf651649cc | Target path unchanged on master since merge base; regenerate from canonical feed |
| ops/agentic-gambling/book/book-feed.json | 29634d7af52b61e921d562c1383d2244688e5ae3 | same | ed0bebd9eaaf0e0c5a04c5defc0537b075d7de3c | Target path unchanged on master since merge base; source stamp/schema normalization required |
| tests/test_wagering_feed_freshness.py | 139f8a5165cc56416280d63418201f8463b70b08 | same | 141e04c9987a28599087eecf90d5e89ca3f07332 | Target path unchanged on master since merge base; reapply additive regression cases |
| docs/ops/QUE-5987-SYNC-VALIDATION-PLAN.md | absent | absent | dc9d51f822ba8e5c1090def7d9e38706cb8e6c14 | Topic-only document; this packet is the current execution plan |
| docs/ops/QUE-5987-live-feed-audit.md | absent | absent | 98e60e8c38101b2cb8e9bb5916077f27a2a3732b | Topic-only audit note; preserve useful provenance in final receipt |

**Conflict conclusion:** no content overlap exists on the four shared target paths between merge base and current master. The two topic documents are additions. This is a path-level result from exact blob comparisons. GitHub's compare file listing is capped at 300 entries for this large master delta, so the six-path blob checks are the authoritative overlap evidence for this packet.

### 1.2 Current data freshness warning

Current master source book feed lacks generated_at (blob 29634d7...). Current master pools feed also lacks generated_at (blob 0e12db6...).

The source-branch book feed and pools feed carry generated_at = 2026-12-03T19:46:25Z. Moneyball PR #74's pools feed and the monorepo topic mirror currently share blob 493c7e8..., 693 pool rows, 717 ledger events, head sequence 717, and ledger blob 0b0c4d5e302ebdb14c59d5f532c5b22f487ade2b.

That timestamp is older than the 48-hour freshness limit as of this packet date. Treat the 693/717 census and ledger blob as the last observed source snapshot, then re-fetch the live ledger and regenerate immediately before validation. The current source stamp must come from the generator execution; preserve its exact timestamp and provenance.

## 2. Rebase / reconstruction plan

### 2.1 Preconditions

1. Re-fetch master, PR #6026 HEAD, PR #6026 base metadata, and Moneyball PR #74 HEAD.
2. Record UTC observation time and all full SHAs.
3. Confirm the candidate branch starts at the fetched current master.
4. Confirm the canonical wallet ledger path and current blob identity: ops/agentic-gambling/site/wallet-ledger.jsonl.
5. Confirm Moneyball #74 remains based on main with behind_by=0; observed HEAD was 61798534ec933289867e25b394c359faa49708ff.
6. Preserve #6026 and #74 refs as recovery points.

### 2.2 Recommended branch strategy

Use a clean branch from current master. Reconstruct the intent as a small, reviewable change set; do not cherry-pick the 11-commit topic stack as a unit.

~~~bash
git fetch origin --prune
git switch --create chatgpt/wager-rebase-validation origin/master
git status --short
git rev-parse HEAD
~~~

For an eventual implementation branch, use the same current-master base and apply these intent units in order:

1. **Source book feed:** add the generator-owned generated_at stamp and schema placement/normalization changes from the approved source output. Keep all book subjects, positions, settlements, and ledger-derived values grounded in current source-of-record files.
2. **Moneyball pools output:** wait for PR #74 to merge and its generator/validator workflow to publish a fresh feed from the current monorepo wallet ledger and Moneyball cards feed.
3. **Dashboard mirror + fixture:** copy the exact resulting Moneyball data/pools-feed.json bytes into the monorepo dashboard mirror and fixture. Preserve provenance metadata and row semantics.
4. **Tests:** reapply the two QUE #5987 regressions to the current master test module: source book stamp presence/timezone and pools schema/provenance/census invariants.
5. **Documentation:** link this packet from the eventual implementation PR; retain the prior audit only as dated historical evidence.

Generated JSON is an output, not a merge-resolution workspace. Regenerate from authoritative source inputs and compare bytes. Avoid hand-merging arrays or synthesizing a ledger SHA, timestamp, card reference, or census value.

### 2.3 Conflict handling

For each changed path:

- **Unchanged target path on master:** reapply the minimal topic intent, then run its validator.
- **Changed target path on master:** stop and inspect current source, merge-base source, topic source, and owning generator. Resolve by regenerating from current source-of-record inputs.
- **Renamed/deleted path:** locate the current canonical path before applying changes; update references and tests together.
- **Schema/contract change:** retain the current master contract unless a reviewed QUE #5987 requirement explicitly changes it. Add a migration/regression test for every intentional contract change.
- **Ledger or wallet source change:** re-fetch the full ledger, validate sequence continuity, compute its Git blob SHA, and regenerate downstream outputs.
- **Unexpected conflict outside the six paths:** preserve current master and classify the conflict before any source change.

Keep a backup ref for every implementation rebase. Push only after the exact-head diff, tests, validators, and parity checks pass.

## 3. Live-feed validator inventory

### 3.1 Monorepo validators and tests

| Component | Scope | What it establishes |
|---|---|---|
| scripts/moneyball/validate_wagering_book_feed.py | Generated public wagering-book projection | Schema moneyball.wagering-book/v2; timezone-aware generated_at; 48-hour freshness; future-time rejection; pct_block.computed_at identity; byte-identical feed/mirror/fixture |
| scripts/moneyball/wagering_book_feed.py | Projection generator | Rebuilds public wagering-book feed from source book feed, challenges book, and ledger reference; writes requested output/mirror/fixture |
| tests/test_wagering_feed_freshness.py | Freshness and regeneration regression suite | Stale/future/timezone-naive stamps; pct-block stamp identity; mirror/fixture byte parity; generator output; deployment workflow contract; QUE #5987 source-book and pools provenance cases |
| .github/workflows/tribute-dashboard-deploy.yml | Publication workflow | Regenerates and validates generated wagering-book projection before publication |

**Boundary:** the monorepo projection validator defaults to ops/moneyball/wagering-book.json, apps/tribute-dashboard/data/wagering-book.json, and tests/fixtures/wagering-book.fixture.json. It does not replace the Moneyball source-feed validator for ops/agentic-gambling/book/book-feed.json or the pools-feed validator.

### 3.2 Moneyball validators and workflows

| Component | Scope | What it establishes |
|---|---|---|
| scripts/validate_feeds.py | Moneyball published feeds | Six feed timestamps; 48-hour freshness; timezone awareness; future tolerance; book schema/subject/position integrity; B5 numeric win-probability boundary; cards schema/ID/receipt/moniker constraints; pool/card references |
| tests/test_feed_generated_at.py | Six published feed timestamps | Every listed feed has a parseable timezone-aware generated_at |
| tests/test_pool_card_refs.py | Pools generator | Legacy moniker resolution; generic pool remains unlinked; unknown legacy/explicit card refs fail closed |
| .github/workflows/validate-feeds.yml | PR/push/manual validation | Runs python3 scripts/validate_feeds.py |
| .github/workflows/pools-feed-refresh.yml | Scheduled/manual/repository-dispatch regeneration | Fetches canonical monorepo wallet ledger; checks non-empty contiguous sequence; computes Git blob SHA; regenerates pools from ledger + cards; validates feeds; commits changed pools output |

The Moneyball refresh workflow is scheduled hourly at minute 37 and supports workflow_dispatch and repository-dispatch events wallet-ledger-changed / cards-feed-changed. It uses the repository's configured GitHub App installation token for the feed commit.

### 3.3 Paired PR state

Moneyball PR #74 was observed OPEN, non-draft, mergeable, with HEAD 61798534ec933289867e25b394c359faa49708ff, base main, 19 commits ahead, and zero commits behind. This establishes clean base alignment at observation time; it does not establish pytest completion, merge, or a post-merge feed refresh.

Monorepo PR #6026 was observed OPEN, non-draft, mergeability false, with source HEAD 0beac00f... and 9,625 commits of master drift beyond the shared merge base.

## 4. Validation execution plan and pass/fail criteria

Run all checks on a single recorded candidate SHA. Re-fetch refs before execution and after completion.

### V0 — Ref and source identity

**Commands**

~~~bash
git fetch origin --prune
git rev-parse origin/master
git rev-parse HEAD
git merge-base origin/master HEAD
git status --short
~~~

**PASS**
- Candidate branch base is the recorded current master SHA.
- Worktree is clean before validation.
- Source PR and Moneyball PR full SHAs are recorded.
- Ledger blob identity is computed from the exact fetched bytes.

**FAIL**
- Master moves during preparation without a refreshed comparison.
- Worktree has unrecorded changes.
- Source/ledger identity is missing or inconsistent.

### V1 — Wallet-ledger integrity and provenance

**Commands**

~~~bash
python3 - <<'PY'
import json
from pathlib import Path
p = Path("ops/agentic-gambling/site/wallet-ledger.jsonl")
rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
assert rows, "wallet ledger is empty"
assert [row.get("seq") for row in rows] == list(range(1, len(rows) + 1)), "wallet ledger sequence is not contiguous"
print({"ledger_events": len(rows), "head_seq": rows[-1]["seq"]})
PY
git hash-object ops/agentic-gambling/site/wallet-ledger.jsonl
~~~

**PASS**
- Every row parses as JSON.
- Sequence is exactly 1..N.
- Final sequence equals event count.
- Git blob SHA is captured and matches generated_from.ledger_blob in regenerated pools feed.

**FAIL**
- Empty/malformed ledger, sequence gap/duplicate, head mismatch, or blob mismatch.

### V2 — Moneyball feed validator

**Commands, from Moneyball repository root**

~~~bash
python3 -m pytest -q tests/test_feed_generated_at.py tests/test_pool_card_refs.py
python3 scripts/validate_feeds.py
~~~

**PASS**
- Both pytest modules exit 0.
- scripts/validate_feeds.py exits 0.
- All six feeds have valid timezone-aware stamps within 48 hours.
- Book/card schemas and referential integrity pass.
- Numeric win-probability B5 guard passes.
- Pool references resolve; generic pools retain honest unlinked semantics.

**FAIL**
- Any missing, malformed, timezone-naive, stale, or disallowed future timestamp.
- Any schema, duplicate ID, dangling reference, receipt, card mapping, or B5 violation.
- Any test or validator non-zero exit.

Record Moneyball repo SHA, command, stdout/stderr, exit code, and workflow run ID if CI supplied the execution.

### V3 — Pools refresh and ledger census

**Workflow**
- Run pools-feed-refresh after #74 is merged to Moneyball main, or observe its scheduled run after merge.
- Record run ID/attempt, checked-out SHA, fetched ledger blob SHA, event count, head sequence, generator output, validator result, and resulting commit SHA.

**PASS**
- Workflow reaches terminal success.
- Ledger is non-empty and contiguous.
- Generator consumes the current ledger and canonical cards feed.
- Feed generated_from.ledger_blob equals fetched ledger blob.
- generated_from.ledger_events == generated_from.head_seq.
- census.feed_pools == len(pools).
- All explicit card references resolve.
- Generic pools remain without synthetic card IDs.
- Fresh generated_at is timezone-aware and inside the 48-hour window.

**FAIL**
- Workflow fails/cancels; source fetch or generator fails; provenance mismatch; census delta; invalid card ref; timestamp stale/future/naive.

The previous observed snapshot was 717 events / head_seq 717 / 693 pools / four card-linked pools. Use those figures only as a historical comparison; current run output is authoritative.

### V4 — Monorepo source book stamp and generated projection

**Commands, from monorepo root**

~~~bash
python3 - <<'PY'
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path
p = Path("ops/agentic-gambling/book/book-feed.json")
feed = json.loads(p.read_text(encoding="utf-8"))
stamp = feed.get("generated_at")
assert isinstance(stamp, str) and stamp
dt = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
assert dt.tzinfo is not None and dt.utcoffset() is not None
age = datetime.now(timezone.utc) - dt.astimezone(timezone.utc)
assert timedelta(0) <= age < timedelta(hours=48), f"source book stamp age/future failure: {age}"
print({"generated_at": stamp, "age_seconds": age.total_seconds()})
PY
python3 scripts/moneyball/wagering_book_feed.py \
  --root . \
  --out ops/moneyball/wagering-book.json \
  --mirror apps/tribute-dashboard/data/wagering-book.json \
  --fixture tests/fixtures/wagering-book.fixture.json
python3 scripts/moneyball/validate_wagering_book_feed.py
~~~

**PASS**
- Source book feed is valid JSON with schema agentic-gambling-book-feed/v1.
- Source generated_at is timezone-aware, current, and less than 48 hours old.
- Projection generator exits 0.
- Projection validator exits 0.
- Projection feed, dashboard mirror, and wagering-book fixture are byte-identical.
- pct_block.computed_at equals projection generated_at.

**FAIL**
- Source stamp missing/invalid/stale/future.
- Generator or validator non-zero exit.
- Schema mismatch, stale projection, pct-block stamp mismatch, or byte drift.

### V5 — Cross-repository pools mirror parity

After the Moneyball refresh has committed to main, fetch that exact data/pools-feed.json and copy its bytes to both monorepo targets.

**Commands**

~~~bash
cmp moneyball/data/pools-feed.json apps/tribute-dashboard/data/pools-feed.json
cmp moneyball/data/pools-feed.json tests/fixtures/pools-feed.fixture.json
sha256sum moneyball/data/pools-feed.json \
  apps/tribute-dashboard/data/pools-feed.json \
  tests/fixtures/pools-feed.fixture.json
~~~

**PASS**
- Both cmp commands exit 0.
- All three SHA-256 digests are identical.
- Schema, generated_at, ledger provenance, census, and row count agree.

**FAIL**
- Any byte difference, different digest, or provenance/census mismatch.

### V6 — Monorepo regression suite

**Command**

~~~bash
python3 -m pytest -q tests/test_wagering_feed_freshness.py
~~~

**PASS**
- Entire focused test module exits 0.
- Tests cover stale/future/timezone-naive stamps, pct-block identity, mirror/fixture drift, generator parity, deployment workflow contract, source book stamp, and pools provenance/census.

**FAIL**
- Any assertion or subprocess failure.
- Test coverage is absent for either QUE #5987 regression.

### V7 — Repository gates and PR checks

**Execution**
- Push candidate branch only after V0–V6 pass.
- Wait for exact pushed SHA Actions checks to reach terminal states.
- Inspect every required job/step and classify skipped, cancelled, neutral, timed-out, and failed states separately.

**PASS**
- repo-gate SUCCESS.
- termux-smoke SUCCESS.
- Required source/contract, lint, and relevant test checks SUCCESS.
- No required check is pending or cancelled.
- PR head SHA equals validated SHA.
- PR base is current master; compare behind_by=0.

**FAIL**
- Any required check fails, is cancelled, remains pending, or belongs to another SHA.
- Base drift reappears before promotion.
- Mergeability metadata is false or unknown.

### V8 — Post-merge source reconciliation

**PASS**
- Fetch Moneyball main and monorepo master after their respective merges.
- Confirm source and mirror feed SHAs/hashes.
- Confirm fresh stamps, ledger blob, head sequence, pool census, and byte parity.
- Capture final workflow run and resulting default-branch commit SHAs.

**FAIL**
- Any mismatch, stale feed, absent runtime receipt, or source SHA that differs from validated provenance.

## 5. Evidence capture format

Capture one immutable receipt per validation cohort. Store raw command output and workflow URLs/artifacts alongside the normalized record. Redact credentials and private payloads.

~~~yaml
receipt_schema: wager-rebase-validation/v1
task: QUE-5987
observed_at: "<UTC ISO-8601>"
repository: timerloggedout-spec/termux-monorepo
branch: "<candidate branch>"
commit_sha: "<full SHA>"
base_branch: master
base_sha: "<full current master SHA>"
source_pr:
  number: 6026
  head_sha: "<full source SHA>"
moneyball_pr:
  repository: timerloggedout-spec/moneyball
  number: 74
  head_sha: "<full Moneyball SHA>"
ledger:
  path: ops/agentic-gambling/site/wallet-ledger.jsonl
  blob_sha: "<Git blob SHA>"
  event_count: <integer>
  head_seq: <integer>
feeds:
  source_book:
    generated_at: "<ISO-8601>"
    sha256: "<digest>"
  pools:
    generated_at: "<ISO-8601>"
    sha256: "<digest>"
    ledger_blob: "<Git blob SHA>"
    feed_pools: <integer>
  dashboard_mirror:
    sha256: "<digest>"
  fixture:
    sha256: "<digest>"
checks:
  - id: V0
    command: "<command or workflow>"
    status: PASS|FAIL|BLOCKED|SKIPPED
    exit_code: <integer|null>
    run_id: "<id|null>"
    run_attempt: <integer|null>
    evidence_uri: "<URL/path>"
    notes: "<short result>"
final:
  repo_gate: SUCCESS|FAIL|PENDING|CANCELLED
  termux_smoke: SUCCESS|FAIL|PENDING|CANCELLED
  behind_by: <integer|null>
  mergeable: true|false|null
  disposition: READY_FOR_REVIEW|HOLD|REPAIR_REQUIRED
~~~

Receipt rules:
- Use full immutable SHAs and exact workflow run/attempt IDs.
- Keep raw stdout/stderr and test reports; attach checksums for downloaded artifacts.
- Separate static checks, local test execution, GitHub Actions execution, and post-merge production observations.
- Preserve failed and cancelled outcomes as observed.
- Record actual current ledger SHA and generated timestamps; historical values are not live claims.
- A successful validator receipt applies only to the exact inputs it read.

## 6. Validation failure / fix-list template

Create one record per defect. Keep failure evidence immutable and link the repair commit and rerun receipt.

~~~yaml
fix_id: QUE5987-FIX-###
check_id: V#
severity: P0|P1|P2|P3
status: OPEN|IN_PROGRESS|FIXED|REVALIDATED|ACCEPTED_RISK
detected_at: "<UTC ISO-8601>"
detected_on_sha: "<full SHA>"
path_or_component: "<file / workflow / feed>"
failure:
  expected: "<pass predicate>"
  actual: "<observed result>"
  exit_code: <integer|null>
  evidence_uri: "<log / artifact / run URL>"
root_cause:
  category: SOURCE_DRIFT|GENERATOR|SCHEMA|FRESHNESS|PROVENANCE|MIRROR|TEST|WORKFLOW|ENVIRONMENT
  explanation: "<evidence-backed cause>"
repair:
  owner: "<person or agent>"
  change: "<minimal corrective action>"
  commit_sha: "<full SHA|null>"
  regression_test: "<test name>"
revalidation:
  run_id: "<id|null>"
  run_attempt: <integer|null>
  validated_sha: "<full SHA|null>"
  result: PASS|FAIL|PENDING
  evidence_uri: "<URL/path>"
closure:
  reviewer: "<identity|null>"
  disposition: "<closure rationale>"
  closed_at: "<UTC ISO-8601|null>"
~~~

### Fix priority

- **P0:** ledger integrity, incorrect source provenance, invalid card reference, corrupted source book, or unsafe data publication. Hold promotion.
- **P1:** schema/freshness failure, mirror drift, missing regression, or failed required gate. Repair and rerun.
- **P2:** incomplete evidence metadata, reproducibility gap, or non-blocking workflow observability defect. Resolve before final closeout.
- **P3:** wording or navigation improvement with no validation impact. Batch into documentation follow-up.

## 7. Merge and execution sequence

1. Complete Moneyball #74 review and its pytest + validate_feeds.py checks on exact Moneyball HEAD.
2. Merge #74 through its normal repository gates.
3. Run or observe pools-feed-refresh on merged Moneyball main; capture fresh feed and ledger provenance.
4. Reconstruct the minimal monorepo change on a branch from latest master.
5. Copy the exact Moneyball pools feed into the monorepo mirror and fixture.
6. Run V0–V6; push candidate; complete V7 on its exact SHA.
7. Open/update the implementation PR against current master; preserve #6026 as source-history reference.
8. Merge only after review and all required checks pass.
9. Run V8 against both default branches and publish the final evidence receipt.

## 8. Thinking — decision record and alternatives

This section records the shareable decision rationale, alternatives, and convergence for auditability.

### Alternatives evaluated

| Alternative | Benefit | Risk / cost | Decision |
|---|---|---|---|
| Rebase original 11-commit branch directly | Preserves topic history | 9,625-commit master drift; noisy conflict surface; generated feeds can replay stale | Retain as historical source; use only with recovery ref and fresh compare |
| Cherry-pick all topic commits onto current master | Familiar Git operation | Carries intermediate snapshots and docs history beyond final intent | Reject as default |
| Fresh master branch + selective reconstruction | Minimal diff; current ownership and generator contracts remain authoritative | Requires rerunning generators and tests | **Selected** |
| Manually merge generated JSON | Fast local edit | Risks invalid provenance, stale stamps, altered ledger census, and mirror byte drift | Reject |
| Treat GitHub mergeability as validation | Quick status signal | Mergeability does not prove test execution, feed freshness, or provenance | Reject |

### Convergence

- Four shared target paths are unchanged between merge base and current master; path-level blob checks establish a low-conflict reconstruction surface.
- Generated pools and wagering-book outputs must be rebuilt from current sources, because topic snapshots are dated 2026-12-03 and exceed the 48-hour freshness contract as of 2026-12-08.
- Moneyball #74 is the producer-side change; monorepo #6026 is the consumer/mirror and source-stamp change. Their sequencing is a data-provenance dependency.
- The cleanest path is current-master reconstruction, source regeneration, byte-parity validation, focused tests, then exact-SHA Actions observation.

### Divergence to preserve

- The source PR's 11-commit history remains useful provenance, while generated data snapshots are replaceable outputs.
- The 693-pool / 717-event census is a prior observed baseline, not a permanent acceptance constant. The live ledger and generator determine current values.
- A successful Moneyball validator, monorepo unit suite, repository gate, and post-merge feed refresh are separate evidence classes. Keep each result distinct.

## 9. Current disposition

**Packet status:** prepared for execution.  
**Rebase status:** planned; source PR branch remains unchanged.  
**Conflict inventory:** six target paths inspected; no target-path changes on master since merge base.  
**Feed freshness:** current master source book and pools feed lack generated_at; source-branch snapshots dated 2026-12-03 are stale against the 48-hour contract on 2026-12-08.  
**Moneyball #74:** OPEN; base-aligned at observation time; merge and fresh post-merge feed refresh remain gates.  
**Monorepo #6026:** OPEN; 11 ahead / 9,625 behind shared merge base; GitHub reports mergeability false.  
**Execution evidence:** static ref/file inspection completed; runtime pytest, validator, refresh workflow, and post-merge parity receipts remain pending.

**Promotion rule:** advance only when every required V0–V8 predicate has an exact-SHA evidence receipt and the current base remains aligned.
