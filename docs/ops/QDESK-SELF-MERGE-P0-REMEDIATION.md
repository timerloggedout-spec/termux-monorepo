# QDesk Self-Merge P0 Governance Remediation

**Status:** Advisory build packet; implementation and runtime validation remain a separate build-seat task  
**Target repository:** `timerloggedout-spec/termux-monorepo`  
**Target branch:** `master`  
**Evidence cutoff:** `master` at `8f56c01766fefe6f975c77310c22533028294c63`  
**Related source blobs:** `scripts/que/self_repair.py` `0aa728eaaf3e2f6d0c197a2f5e21c2ca740600c3`; `.github/workflows/qdesk-self-repair.yml` `ac579efdd89e31b909aed39e66796445c2f7a73c`

## 1. Executive decision

The current QDesk self-repair path combines automated diagnosis with automated PR merge authority. Its promotion predicate treats `success`, `skipped`, and `neutral` check conclusions as green, then calls GitHub's `PUT /pulls/{number}/merge` endpoint. The workflow also grants repository-content write access and pushes learned weights directly to `master`.

**P0 disposition: remove automated merge authority and direct-master write capability.**

Required invariants:

1. A check is green only when its status is `completed` and its conclusion is exactly `success`.
2. `skipped`, `neutral`, `cancelled`, missing, pending, and unknown check states classify as `BLOCKED`.
3. The automated promotion decision never returns `self_merge`.
4. The automation contains no call to `PUT /pulls/{number}/merge`.
5. Human promotion occurs through the repository's explicit PR review/approval and merge path.
6. QDesk's scheduled workflow receives `contents: read`; learned-weight changes enter the default branch through a reviewed PR.
7. Branch-reconciliation rows with absent or null `room` fields are treated as unowned by another room and continue through intake without raising `KeyError`.

This packet changes governance boundaries while preserving observation, issue intake, evidence retention, and learned-weight calculation.

## 2. Evidence and scope

### Confirmed source observations

- `promote_decision()` in `scripts/que/self_repair.py` currently accepts `success`, `skipped`, and `neutral` as successful conclusions.
- When the candidate count and outside DoE conditions pass, the decision returns `self_merge`.
- `promote()` executes `PUT /repos/{REPO}/pulls/{n}/merge` for that decision.
- `tests/test_que_self_repair.py` explicitly asserts that the success case returns `self_merge`.
- `.github/workflows/qdesk-self-repair.yml` currently grants `contents: write`, `issues: write`, and `pull-requests: write`.
- Its final step commits learned weights and pushes/rebases directly against `master`.
- `branch_reconciliation_groups()` returns row dictionaries without a `room` key; `file_items()` currently indexes `g["room"]`, raising `KeyError` on BRR rows.
- The supplied ruleset evidence reports that `master-no-rewind` restricts deletion and non-fast-forward updates only, with protection disabled. That ruleset does not establish a merge-approval boundary.

### Scope boundary

This packet is documentation and an implementation specification. It does not claim that code changes, CI, branch protection, rulesets, or runtime behavior have been applied or validated.

## 3. Remediation sequence

Apply in this order:

1. Replace the promotion classifier and remove the merge API call.
2. Reduce the workflow token permissions and remove the direct-master weights push.
3. Repair BRR room handling and add missing/null-room regression tests.
4. Replace the former self-merge expectation with fail-closed and human-review assertions.
5. Run exact-head CI, inspect all terminal conclusions, and verify the repository governance settings independently.

## 4. Code patch plan

### 4.1 `scripts/que/self_repair.py`: fail-closed promotion classifier

Replace the complete existing `promote_decision()` function with:

```python
def promote_decision(files: list[dict], checks: list[dict], candidates: int,
                     doe_pass_by: list[str], pr_author: str) -> dict:
    """Classify PR readiness; automated execution never grants merge authority."""
    reasons = []
    destructive = [
        f.get("filename", "<unknown>")
        for f in files
        if f.get("status") in ("removed", "renamed")
    ]
    patches = "\\n".join(f.get("patch") or "" for f in files)
    if destructive:
        reasons.append("destructive:" + ",".join(destructive[:5]))
    if SECRET_RX.search(patches):
        reasons.append("secrets")
    if MONEY_RX.search(patches):
        reasons.append("money")
    if reasons:
        return {"action": "owner_packet", "reasons": reasons}

    # Empty check sets, incomplete checks, skipped/neutral/cancelled checks,
    # and every unknown conclusion are blocked. Only explicit success passes.
    if not checks:
        return {"action": "blocked", "reasons": ["checks_missing"]}

    blocked = []
    for check in checks:
        name = check.get("name") or "<unnamed>"
        status = check.get("status")
        conclusion = check.get("conclusion")
        if status != "completed":
            blocked.append(f"{name}:status={status or 'missing'}")
            continue
        if conclusion != "success":
            blocked.append(f"{name}:conclusion={conclusion or 'missing'}")
    if blocked:
        return {"action": "blocked", "reasons": ["checks_blocked:" + ",".join(blocked[:10])]}

    if candidates < 2:
        return {"action": "blocked", "reasons": [f"candidates:{candidates}<2"]}

    outside = [
        user for user in doe_pass_by
        if user.lower() != (pr_author or "").lower()
    ]
    if not outside:
        return {"action": "blocked", "reasons": ["doe_review_missing"]}

    # Passing evidence qualifies the PR for the ordinary human review path.
    # This function intentionally has no self_merge outcome.
    return {
        "action": "human_review",
        "reasons": ["checks_success", "additive", f"candidates:{candidates}",
                    f"doe:{outside[0]}", "human_approval_required"],
    }
```

The classifier intentionally treats skipped checks as blocked. If a workflow legitimately permits a skipped check, that exception belongs in a separately reviewed, explicit policy allowlist with a named check and rationale; it does not belong in the generic success classifier.

### 4.2 `scripts/que/self_repair.py`: remove automated merge execution

Replace the complete existing `promote()` function with:

```python
def promote(gh: GH, dry: bool) -> list[str]:
    """Report promotion readiness and create owner packets; never merge PRs."""
    log = []
    prs = gh.get(
        f"/repos/{REPO}/issues?labels={urllib.parse.quote(LABEL)}"
        "&state=open&per_page=50"
    )
    for pr in [item for item in prs if item.get("pull_request")]:
        number = pr["number"]
        detail = gh.get(f"/repos/{REPO}/pulls/{number}")
        files = gh.get(
            f"/repos/{REPO}/pulls/{number}/files?per_page=100"
        )
        checks = gh.get(
            f"/repos/{REPO}/commits/{detail['head']['sha']}/check-runs?per_page=100"
        ).get("check_runs", [])
        checks = [
            check for check in checks
            if check.get("name") != "qdesk self-repair"
        ]

        match = re.search(r"#(\\d+)", detail.get("body") or "")
        candidates, doe = 0, []
        if match:
            comments = gh.get(
                f"/repos/{REPO}/issues/{match.group(1)}/comments?per_page=100"
            )
            candidate_numbers = {
                found.group(1)
                for comment in comments
                if CAND_MARK in (comment.get("body") or "")
                for found in [re.search(r"pr=#(\\d+)", comment["body"])]
                if found
            }
            candidates = len(candidate_numbers)

        for comment in gh.get(
            f"/repos/{REPO}/issues/{number}/comments?per_page=100"
        ):
            if DOE_PASS in (comment.get("body") or ""):
                doe.append(comment["user"]["login"])

        decision = promote_decision(
            files, checks, candidates, doe, detail["user"]["login"]
        )
        log.append(
            f"#{number} {decision['action']} "
            f"{','.join(decision['reasons'])}"
        )

        if dry or decision["action"] in ("blocked", "human_review"):
            continue

        if decision["action"] == "owner_packet":
            key = f"que-self-repair-owner-packet:{number}"
            queue = gh.get(
                f"/repos/{REPO}/issues?labels=hark%3Aqueue"
                "&state=open&per_page=100"
            )
            if not any(key in (item.get("body") or "") for item in queue):
                gh.req("POST", f"/repos/{REPO}/issues", {
                    "title": (
                        f"Owner packet: self-repair PR #{number} needs "
                        f"{OWNER_MONIKER}'s decision"
                    ),
                    "labels": ["hark:queue"],
                    "body": (
                        f"<!-- hark-key: {key} -->\\n"
                        "priority: P2\\n"
                        f"PR: {detail['html_url']}\\n"
                        f"reasons: {', '.join(decision['reasons'])}\\n"
                        "done_when: Owner records an explicit decision."
                    ),
                })
    return log
```

**Required source audit:** after replacement, search `scripts/que/self_repair.py` and the workflow for `/pulls/`, `self_merge`, and `git push`. The promotion path must contain no merge endpoint or equivalent merge mutation. Owner-packet issue creation remains an issue write.

### 4.3 BRR room normalization

In `file_items()`, replace:

```python
if g["room"]:
```

with:

```python
room = g.get("room")
if room:
```

Keep the existing skip log using the normalized local variable:

```python
log.append(f"skip {g['key']} owned_by={room}")
```

This makes absent and explicit-null room values equivalent to an unowned intake row. A non-empty room continues to route the item to its owning room.

## 5. Workflow replacement

Replace the complete `.github/workflows/qdesk-self-repair.yml` with the following least-privilege, read-only-content version:

```yaml
name: qdesk self-repair

# QDesk observes failures, files QUE issues, and calculates learned weights.
# PR promotion is a human-governed repository operation.
on:
  schedule:
    - cron: "41 */3 * * *"

permissions:
  contents: read
  issues: write
  pull-requests: read
  actions: read
  checks: read

concurrency:
  group: qdesk-self-repair
  cancel-in-progress: false

jobs:
  loop:
    if: vars.QDESK_LOOP_ENABLED != 'false'
    runs-on: ubuntu-latest
    timeout-minutes: 10
    steps:
      - uses: actions/checkout@v4
        with:
          persist-credentials: false

      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Build branch reconciliation inventory
        env:
          GH_TOKEN: ${{ github.token }}
        run: |
          gh auth setup-git
          python3 scripts/branch_reconciliation_registry.py \\
            --repo "${GITHUB_REPOSITORY}" \\
            --default-branch "${{ github.event.repository.default_branch }}"

      - name: Observe, classify, and calculate weights
        env:
          GH_TOKEN: ${{ github.token }}
          QUE_SR_WINDOW_HOURS: "6"
        run: |
          python3 scripts/que/self_repair.py \\
            --branch-inventory artifacts/branch-reconciliation/inventory.json

      - name: Retain BRR evidence
        uses: actions/upload-artifact@v4
        with:
          name: branch-reconciliation-${{ github.run_id }}
          path: artifacts/branch-reconciliation/
          if-no-files-found: error
          retention-days: 90

      - name: Retain proposed learned weights
        uses: actions/upload-artifact@v4
        with:
          name: qdesk-learned-weights-${{ github.run_id }}
          path: ops/que/self-repair/weights.json
          if-no-files-found: ignore
          retention-days: 30
```

Notes for the implementation seat:

- The workflow removes App-token minting and uses the run-scoped `GITHUB_TOKEN` with explicit permissions. If repository policy requires a GitHub App token for issue creation, mint a repository-scoped token with only `issues: write`, `pull_requests: read`, `actions: read`, `checks: read`, and `contents: read`; keep its credential isolated to this job.
- Confirm `gh auth setup-git` is required by the branch inventory script's Git fetch path. The script uses `gh api` and `git fetch`; `GH_TOKEN` supplies CLI authentication. Remove the setup step if the pinned runner environment does not require it.
- Keep `contents: read`; keep checkout credentials ephemeral with `persist-credentials: false`.
- The workflow writes the calculated weights only in its ephemeral checkout and retains the proposed file as an artifact. It does not commit or push.
- A separate, explicitly approved PR-publication workflow may consume the artifact, create a dedicated branch, and open a PR. That workflow must use a separate job boundary, narrowly scoped `contents: write` and `pull-requests: write`, branch-only writes, and the repository's required approval environment. Its merge authority remains absent.
- `issues: write` remains necessary for QDesk issue intake and owner packets. `pull-requests: read` supports PR inspection. `actions: read` and `checks: read` support run/check observation.

## 6. Regression tests

### 6.1 Replace the `Promote` test class

In `tests/test_que_self_repair.py`, replace the existing `Promote` class with:

```python
class Promote(unittest.TestCase):
    def test_successful_evidence_routes_to_human_review(self):
        decision = sr.promote_decision(
            ADD, GREEN, 2, ["doe-reviewer"], "swarm[bot]"
        )
        self.assertEqual(decision["action"], "human_review")
        self.assertIn("human_approval_required", decision["reasons"])
        self.assertNotEqual(decision["action"], "self_merge")

    def test_skipped_neutral_cancelled_and_unknown_are_blocked(self):
        for conclusion in (
            "skipped", "neutral", "cancelled", "failure",
            "timed_out", "action_required", None, "unexpected",
        ):
            with self.subTest(conclusion=conclusion):
                checks = [{
                    "name": "ci",
                    "status": "completed",
                    "conclusion": conclusion,
                }]
                decision = sr.promote_decision(
                    ADD, checks, 2, ["doe-reviewer"], "swarm[bot]"
                )
                self.assertEqual(decision["action"], "blocked")

    def test_missing_pending_and_empty_checks_are_blocked(self):
        cases = [
            [],
            [{"name": "ci", "status": "queued"}],
            [{"name": "ci", "status": "in_progress"}],
            [{"name": "ci", "status": "completed"}],
        ]
        for checks in cases:
            with self.subTest(checks=checks):
                decision = sr.promote_decision(
                    ADD, checks, 2, ["doe-reviewer"], "swarm[bot]"
                )
                self.assertEqual(decision["action"], "blocked")

    def test_candidate_and_doe_requirements_remain_fail_closed(self):
        self.assertEqual(
            sr.promote_decision(ADD, GREEN, 1, ["doe"], "author")["action"],
            "blocked",
        )
        self.assertEqual(
            sr.promote_decision(ADD, GREEN, 2, ["author"], "author")["action"],
            "blocked",
        )

    def test_destructive_secrets_money_go_to_owner(self):
        rm = [{"filename": "old.py", "status": "removed", "patch": ""}]
        sec = [{
            "filename": "w.yml", "status": "modified",
            "patch": "+  KEY: ${{ secrets.NEW_TOKEN }}",
        }]
        money = [{
            "filename": "b.py", "status": "modified",
            "patch": "+raise spend-limit",
        }]
        for files in (rm, sec, money):
            with self.subTest(files=files):
                self.assertEqual(
                    sr.promote_decision(
                        files, GREEN, 2, ["doe"], "author"
                    )["action"],
                    "owner_packet",
                )
```

### 6.2 Add BRR room tests

Add this class to `tests/test_que_self_repair.py`:

```python
class BranchReconciliationRoom(unittest.TestCase):
    def test_file_items_accepts_missing_room(self):
        group = {
            "key": "branch:feature-a:abc123:ahead-only",
            "name": "feature-a",
            "path": "refs/heads/feature-a",
            "step": "branch-reconciliation",
            "priority": 2,
        }
        result = sr.file_items(None, [group], dry=True, cap=1)
        self.assertTrue(any("would-open" in line for line in result))

    def test_file_items_accepts_null_room(self):
        group = {
            "key": "branch:feature-b:def456:diverged",
            "name": "feature-b",
            "path": "refs/heads/feature-b",
            "step": "branch-reconciliation",
            "priority": 3,
            "room": None,
        }
        result = sr.file_items(None, [group], dry=True, cap=1)
        self.assertTrue(any("would-open" in line for line in result))

    def test_file_items_skips_explicit_room_owner(self):
        group = {
            "key": "branch:feature-c:ghi789:diverged",
            "name": "feature-c",
            "path": "refs/heads/feature-c",
            "step": "branch-reconciliation",
            "priority": 3,
            "room": "delphi-room",
        }
        result = sr.file_items(None, [group], dry=True, cap=1)
        self.assertTrue(any("owned_by=delphi-room" in line for line in result))
```

These tests use `dry=True`; `file_items()` must avoid all GitHub I/O in dry-run mode. If the current implementation's dry-run path calls `open_items()`, change it so the dry-run path initializes `existing = {}` and performs no API request, as the intended contract already specifies.

### 6.3 Assert the BRR projection contract

In `tests/test_que_branch_reconciliation_intake.py`, extend `test_actionable_only_and_pr_context` with:

```python
self.assertTrue(all("room" not in row for row in rows))
```

The intake projection can remain room-agnostic; the consumer owns normalization via `g.get("room")`. This pins the observed producer contract and prevents a future consumer from assuming an undocumented key.

### 6.4 Assert absence of merge authority

Add a source-level workflow/script contract test (or equivalent repository policy check) that asserts:

- `scripts/que/self_repair.py` contains no `/pulls/{n}/merge` or `/pulls/` merge endpoint construction.
- `promote_decision()` has no `self_merge` return.
- `.github/workflows/qdesk-self-repair.yml` has `contents: read`.
- The workflow contains no `git push`, `git pull --rebase`, or direct-master commit step.
- The workflow's pull-request permission is read-only.
- The tests contain no expectation that automated promotion returns `self_merge`.

Prefer an AST/source-contract test with narrowly scoped assertions over broad text matching where practical.

## 7. Verification and acceptance criteria

### Exact-head CI

Run the repository's required checks against the exact remediation commit SHA. Capture the commit SHA before dispatch and verify every check is attached to that SHA.

Acceptance criteria:

| Area | Required evidence |
|---|---|
| Unit tests | `tests/test_que_self_repair.py` passes |
| BRR intake | `tests/test_que_branch_reconciliation_intake.py` passes |
| Fail-closed classifier | skipped, neutral, cancelled, unknown, missing, queued, and in-progress cases all return `blocked` |
| Human promotion | fully qualifying additive PR returns `human_review`, never `self_merge` |
| Merge authority | source audit confirms zero automated merge endpoint calls |
| Workflow permissions | workflow declares `contents: read`, `pull-requests: read`, and the minimum remaining scopes |
| Weight publication | scheduled workflow produces an artifact and performs no commit/push |
| BRR room handling | absent/null room reaches dry-run intake; explicit room routes to its owner |
| PR checks | all required checks terminal; only explicit `success` is accepted |
| Governance | master protection and required review rules independently inspected |

### Required manual inspection

1. Inspect the effective ruleset/branch protection for `master`, including whether protection is enabled and whether PR review, required checks, and administrator bypass are configured.
2. Confirm the repository's merge queue/merge settings and the human approval policy.
3. Confirm the GitHub App installation permissions if an App token remains in use.
4. Inspect the Actions run's effective `GITHUB_TOKEN` permissions and artifact retention.
5. Inspect the final branch diff and ensure no unrelated generated files or weight mutations are included.

**CI success does not itself prove that repository branch protection enforces human approval.** Record ruleset evidence separately.

## 8. Rollback notes

- Revert the remediation commit on its feature branch if the documentation or implementation patch introduces regressions.
- Restore prior workflow behavior only through a reviewed follow-up PR with explicit governance approval. The previous self-merge behavior must remain disabled during rollback.
- If issue intake fails under reduced permissions, add only the specific missing read/write scope required for that API operation; preserve `contents: read` and preserve the prohibition on direct pushes.
- If weight artifacts cannot be uploaded, retain the calculated file as a run artifact using a supported artifact path or disable weight publication while preserving issue observation. Do not restore direct-master writes as a workaround.
- If BRR intake still fails, stop intake for the affected run and preserve the inventory artifact for diagnosis. Avoid silently dropping reconciliation rows.
- Re-run exact-head checks after every rollback or permission adjustment and record the new SHA.

## 9. Convergence and alternatives

| Alternative | Assessment |
|---|---|
| Keep self-merge but tighten the success classifier | Diverges from the P0 governance objective; check correctness alone does not justify automated merge authority |
| Permit `skipped`/ `neutral` as green | Diverges from fail-closed semantics; skipped work does not establish successful execution |
| Keep `contents: write` and remove only the final push | Leaves unnecessary write authority in the scheduled automation |
| Publish learned weights by reviewed PR | Converges with least privilege and auditable promotion |
| Remove all QDesk write permissions | Over-corrects: issue intake and owner packets require `issues: write` |
| Normalize `room` in the producer | Possible, but broadens the producer contract; consumer-side `g.get("room")` is the minimal compatibility fix |

**Convergence:** keep the useful observation/intake/learning logic, narrow the scheduled token, classify every ambiguous check as blocked, and move promotion and weight publication onto explicit human-reviewed PR paths.

**Divergence:** automated self-merge, green-by-skipping, and direct-master learned-weight pushes all conflict with the stated governance boundary.

## 10. Build-seat handoff

The implementation seat should deliver:

- [ ] Updated `scripts/que/self_repair.py`
- [ ] Updated `.github/workflows/qdesk-self-repair.yml`
- [ ] Updated `tests/test_que_self_repair.py`
- [ ] BRR room regression coverage
- [ ] Source-level guard proving the automated merge path is absent
- [ ] Exact-head CI receipt with terminal conclusions
- [ ] Effective master ruleset/protection evidence
- [ ] A reviewed PR path for learned-weight updates

**Completion state:** this document specifies the remediation. Implementation, CI execution, runtime validation, and governance-setting verification remain pending until evidenced independently.
