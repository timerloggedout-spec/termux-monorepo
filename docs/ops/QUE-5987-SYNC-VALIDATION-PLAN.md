# QUE #5987 — synchronization and validation plan

Snapshot: 2026-12-03  
Scope: `timerloggedout-spec/moneyball#74` + `timerloggedout-spec/termux-monorepo#6026`  
Working branch name: `chatgpt/wager-feeds-5987` (independent refs in the two repositories)

## Live baseline

| Surface | Base | Head | Ahead | Behind | Live PR mergeable |
|---|---|---|---:|---:|---|
| Moneyball #74 | `main` @ `91c4a7bd406086f3ca7a04e95603f4f81a349496` | `61798534ec933289867e25b394c359faa49708ff` | 19 | 0 | true |
| Monorepo #6026 | `master` @ `fd7635827f99ccb373e5fb967f9a835ccfd590f5` | `e4cade2c7d7ee4553980a8a340b89f6b7c1aa461` | 8 | 66 | true |

Monorepo merge base: `acf0ab25bf4899e6a2054ec17b38501c66ec4bc5`.

The live GitHub compare currently reports 66 commits behind for the monorepo branch. This supersedes the earlier five-commits-behind estimate. Both PR metadata endpoints currently report `mergeable=true`; treat that as GitHub's mergeability observation, not as proof that the required tests or source-pair checks passed.

Moneyball #74 has zero base drift and requires no rebase. Its `Validate feeds` workflow completed successfully on the current head: run `47194256461`, job `validate`, step `python3 scripts/validate_feeds.py`. This proves the validator executed successfully on that SHA. The added pytest suites still need an explicit run.

No workflow run was returned for the current monorepo head at this snapshot.

## Re-fetch after this plan commit

The plan itself was committed as `019f34282f559884bf4c503a346393dbd4a061bf`. A fresh compare after that commit reports the monorepo branch at 9 commits ahead and 66 behind `master`, still diverged from merge base `acf0ab25bf4899e6a2054ec17b38501c66ec4bc5`. The PR metadata now reports `mergeable=false`. Treat this latest state as authoritative for the next sync pass; re-fetch `master` and the PR head again immediately before rebasing because the base may move.

The Moneyball PR remains `ahead=19`, `behind=0`, with its current `Validate feeds` run successful. Its separate pytest execution remains outstanding.

## Latest metadata re-fetch

At the latest re-fetch, the monorepo branch is at `d98c4ec5b4cfc3757f3849b971b5534e5ea0c94f`; compare remains `ahead=10`, `behind=66`, with merge base `acf0ab25bf4899e6a2054ec17b38501c66ec4bc5`. The PR metadata currently reports `mergeable=true` (it briefly reported false during recalculation after the documentation push). The behind count and diverged compare remain the synchronization requirement; the mergeable flag is a transient GitHub mergeability assessment and does not replace rebase or validation.

## Synchronization order

1. **Freeze and re-fetch both refs.** Record the current PR heads, base heads, and the canonical monorepo wallet-ledger blob/hash. Re-run the compare immediately before mutation.
2. **Keep Moneyball #74 based on current `main`.** Its compare is already `ahead` by 19 and `behind=0`; preserve its existing commit history.
3. **Rebase the monorepo topic branch onto current `origin/master`.** Preserve a recovery ref before rebasing. The branch has eight topic commits and 66 commits of base drift at this snapshot:
   ```bash
   git fetch origin --prune
   git switch chatgpt/wager-feeds-5987
   git status --short
   git branch backup/wager-feeds-5987-pre-master-sync
   git rebase origin/master
   ```
   Resolve conflicts by retaining unrelated current-master changes and reapplying only the QUE #5987 intent. Treat generated JSON as derived output: regenerate or copy from its source of record rather than manually blending arrays.
4. **Regenerate the Moneyball pools feed from the canonical monorepo wallet ledger and Moneyball cards feed.** Use the committed `pools-feed-refresh.yml` workflow path or its exact generator invocation. Confirm contiguous ledger sequence and record the actual Git blob SHA before generation.
5. **Refresh the monorepo dashboard mirror and fixture from the resulting Moneyball pools feed.** Require byte identity among Moneyball `data/pools-feed.json`, monorepo `apps/tribute-dashboard/data/pools-feed.json`, and `tests/fixtures/pools-feed.fixture.json`. Re-run the branch compare and inspect the complete diff.
6. **Push the rebased monorepo branch** and wait for checks on the new exact head. Re-fetch both PRs and compare metadata after the push.

If rebase produces conflicts in source-owned data, stop and reconcile against the current source files and ledger. Preserve the backup ref until the final validation receipt is recorded.

## Validation execution route

### Moneyball repository

From the Moneyball repository root:

```bash
python3 -m pip install pytest
python3 -m pytest -q tests/test_feed_generated_at.py tests/test_pool_card_refs.py
python3 scripts/validate_feeds.py
```

The PR workflow `.github/workflows/validate-feeds.yml` runs `python3 scripts/validate_feeds.py` on pull requests. The current head already has a successful run (run `47194256461`). The workflow does not run the added pytest modules, so execute those explicitly and retain their output/exit code.

The scheduled/manual/repository-dispatch `.github/workflows/pools-feed-refresh.yml` is the operational regeneration route. It fetches the canonical monorepo wallet ledger, checks that the ledger is non-empty and its final sequence equals the event count, invokes `scripts/generate_pools_feed.py` with `data/cards-feed.json`, and then invokes `scripts/validate_feeds.py`.

### Monorepo repository

From the monorepo root, after rebase and mirror refresh:

```bash
python3 -m pip install pytest
python3 -m pytest -q tests/test_wagering_feed_freshness.py
python3 scripts/moneyball/validate_wagering_book_feed.py
cmp apps/tribute-dashboard/data/pools-feed.json tests/fixtures/pools-feed.fixture.json
python3 - <<'PY'
import json
from datetime import datetime
from pathlib import Path
p = Path("ops/agentic-gambling/book/book-feed.json")
feed = json.loads(p.read_text(encoding="utf-8"))
stamp = feed.get("generated_at")
assert isinstance(stamp, str) and stamp
assert datetime.fromisoformat(stamp.replace("Z", "+00:00")).tzinfo is not None
print("canonical source book stamp: PASS", stamp)
PY
```

The wagering-book validator defaults to the canonical `ops/moneyball/wagering-book.json`, dashboard mirror, and fixture; it checks schema, timezone-aware freshness (48-hour default), `pct_block.computed_at` identity, and byte-for-byte mirror/fixture equality.

The `tribute-dashboard-deploy.yml` workflow runs on pushes to `master`; its existing source freshness tests are therefore an explicit branch-validation task here. The current monorepo PR head had no Actions run returned in the inspected pull-request or push event queries.

## Expected results

- Moneyball pytest: all timestamp and card-reference regression tests pass.
- Moneyball `scripts/validate_feeds.py`: exit 0; six published feeds have parseable timezone-aware stamps within the 48-hour limit; schemas, book/card/proposal/pool invariants pass.
- Pools regeneration: 693 pool rows from 717 ledger events, `head_seq=717`, four canonical card-linked pools resolved, zero invalid explicit card references, and 689 generic pools remain without synthetic card IDs. Record the actual ledger blob SHA from the execution; the previously inspected source snapshot recorded `0b0c4d5e302ebdb14c59d5f532c5b22f487ade2b`.
- Monorepo pytest: all `tests/test_wagering_feed_freshness.py` tests pass.
- Monorepo wagering-book validator: exit 0; canonical feed, dashboard mirror, and fixture are fresh and byte-identical.
- Pools mirror parity: all three pool-feed files are byte-identical after the final regeneration.
- Monorepo branch compare after rebase: `behind_by=0`; PR checks and mergeability are evaluated against the new exact head.
- Every validation receipt records repository, branch, commit SHA, command/workflow run, exit/conclusion, and artifact or digest where applicable.

## Merge sequencing

1. Complete Moneyball pytest plus the already-green feed validator on the exact Moneyball PR head. Merge #74 after its normal review/check gates.
2. Run `pools-feed-refresh` on the merged Moneyball `main` (or wait for its scheduled run), then fetch the resulting `data/pools-feed.json` and synchronize the monorepo dashboard mirror and fixture to those exact bytes.
3. Complete the monorepo rebase, mirror parity, focused pytest, source-book stamp check, and wagering-book validator on one exact head. Merge #6026 only after all required checks report success on that head.
4. Re-fetch both default-branch feeds after merge. Confirm timestamps, ledger provenance, and three-way pools mirror identity. Record the resulting source SHAs and workflow receipts against QUE #5987.

## Completion boundary

Static JSON reconciliation and the Moneyball validator workflow are observed. The Moneyball pytest suites, a post-merge scheduled/manual pool refresh, monorepo focused tests after rebase, and final cross-repository mirror verification remain execution gates until their exact-SHA receipts exist.
