#!/usr/bin/env python3
"""Dispatch watchdog — the unclaimed-aging sweep.

The project-task intake queues tasks (`dispatch-queued`) but does
not execute them; a task executes when a producer claims it (see
claim_task.py: claim comment + `dispatch-claimed` label). Before
this watchdog existed, an unclaimed task was indistinguishable from
an owned one — the 2026-11-03 D1 surface stall sat ~2h because of
exactly that. This sweep makes unclaimed aging LOUD:

- unclaimed age > flag threshold (default 30 min): a FLAG comment
  on the issue (once).
- unclaimed age > escalate threshold (default 60 min): an
  ESCALATION comment naming the filing seat (the issue author) +
  the `dispatch-escalated` label (once).

Age is measured from the routing-receipt comment (when the task
entered the queue), falling back to the issue's creation time.
A task counts as claimed when the `dispatch-claimed` label is
present OR any comment carries the PRODUCER CLAIM marker.

Every run prints the full queued set with its state — claimed,
watching, flagged, escalated — which is the acceptance evidence
that the sweep sees the queue correctly.

ONE ESCALATION SYSTEM, TWO TRIGGER CLASSES (owner addendum,
2026-11-03): the priority_timebox system (desk-feed rows, PR
#4126/#4130) escalates on time-to-wall; this watchdog is its
task-stall trigger. Stall thresholds TIGHTEN with the entry's
CURRENT tier, read from the timebox of record
(ops/challenge/desk-feed.json at the checkout): BASE 30/60 ->
CUSHION 20/40 -> WALL-DAY 10/20 -> ESCALATION 5/10 -> FINAL 0/5
(flag/escalate minutes). Flag/escalation comments carry the
tier frame + a machine-readable `stall-event:` line, on the
issue record where receipts and claims already live.

Runs in Actions (.github/workflows/dispatch-watchdog.yml, every
15 min + on dispatch) on the Termux Fleet Swarm App installation token.
That installation bucket is shared across workflows using the same App;
see #4164 and docs/ops/DISPATCH-WATCHDOG-RATE-LIMIT.md.
--flag-min / --escalate-min override the BASE tier only.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import http.client
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "..", "que"))
import task_ranking  # noqa: E402  (QUE #5283 ranking method of record)
import auto_claim  # noqa: E402  (QUE #5286 auto-claim decision logic)

API = "https://api.github.com"
DEFAULT_REPO = "timerloggedout-spec/termux-monorepo"
CLAIM_MARKER = "PRODUCER CLAIM"
STALL_EVENT_MARKER = "stall-event:"
# (flag_min, escalate_min) by ladder position 0..4
TIER_THRESHOLDS = [(30, 60), (20, 40), (10, 20), (5, 10), (0, 5)]
TIER_LADDER = ["BASE", "CUSHION", "WALL-DAY", "ESCALATION",
               "FINAL"]
DEFAULT_FEED = "ops/challenge/desk-feed.json"
RECEIPT_MARKER = "ROUTING RECEIPT"
FLAG_MARKER = "DISPATCH WATCHDOG — FLAG"
ESCALATION_MARKER = "DISPATCH WATCHDOG — ESCALATION"


class RateLimitDeferred(RuntimeError):
    """A GitHub rate-limit response deferred this sweep to a later window."""

    def __init__(self, message: str, defer_until: datetime | None = None):
        super().__init__(message)
        self.defer_until = defer_until


def load_timeboxes(feed_path: str | None) -> dict:
    """{entry: priority_timebox} from the desk-feed of record."""
    if not feed_path:
        return {}
    try:
        with open(feed_path, encoding="utf-8") as fh:
            feed = json.load(fh)
    except (OSError, ValueError):
        return {}
    out = {}
    for row in feed.get("traversals") or []:
        tb = row.get("priority_timebox")
        if row.get("entry") and tb:
            out[row["entry"]] = tb
    return out


def entry_of(comments: list) -> str | None:
    """The entry named on the routing receipt (- entry: D1).
    Filers sometimes write a descriptive string ("D1 StudySprint
    — v0.5.0 batch B of 3 ...") — the raw value is returned here;
    match_entry() resolves it to a timebox key."""
    for c in comments:
        body = c.get("body") or ""
        if RECEIPT_MARKER in body:
            for line in body.splitlines():
                line = line.strip()
                if line.startswith("- entry:"):
                    return line.split(":", 1)[1].strip()
    return None


def match_entry(raw: str | None, timeboxes: dict) -> str | None:
    """Resolve a receipt's entry string to a timebox key: exact
    match, else the longest key the string starts with (the
    descriptive-filing form), else the first token."""
    if not raw:
        return None
    if raw in timeboxes:
        return raw
    for key in sorted(timeboxes, key=len, reverse=True):
        if raw.startswith(key):
            return key
    first = raw.split()[0] if raw.split() else ""
    return first if first in timeboxes else None


def current_tier(timebox: dict | None, now: datetime):
    """(index, name) of the entry's current tier: the highest
    tier whose `at` is a timestamp already reached. State-
    triggered tiers (non-timestamp `at`) never advance the clock
    ladder — they report tier 0."""
    if not timebox:
        return (0, "BASE")
    best = (0, "BASE")
    for t in timebox.get("tiers") or []:
        at = t.get("at")
        if not at:
            continue
        try:
            when = parse_ts(str(at))
        except ValueError:
            continue
        if when <= now and int(t.get("tier", 0)) >= best[0]:
            best = (int(t.get("tier", 0)), str(t.get("name",
                                                    "BASE")))
    return best


def thresholds_for(tier_index: int, tier_name: str,
                   tier_count: int = 5):
    """Tightening thresholds: by ladder NAME first, else by the
    tier's scaled position on its own ladder (entries with 6
    tiers, e.g. D4's GATE tier, still tighten monotonically)."""
    if tier_name in TIER_LADDER:
        return TIER_THRESHOLDS[TIER_LADDER.index(tier_name)]
    if tier_count <= 1:
        return TIER_THRESHOLDS[0]
    scaled = round(tier_index / (tier_count - 1) * 4)
    return TIER_THRESHOLDS[max(0, min(4, scaled))]


def parse_ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def queued_since(issue: dict, comments: list) -> datetime:
    """When the task entered the queue: the routing receipt's
    timestamp, else the issue creation time."""
    stamps = [parse_ts(c["created_at"]) for c in comments
              if RECEIPT_MARKER in (c.get("body") or "")]
    if stamps:
        return min(stamps)
    return parse_ts(issue["created_at"])


def has_claim(issue: dict, comments: list) -> bool:
    labels = {l["name"] for l in issue.get("labels") or []}
    # The newest claim/release transition is authoritative. A released
    # auto-claim remains in comment history and must not keep the task
    # permanently claimed (or let a stale label replay the release).
    if claim_of(comments) is not None:
        return True
    if any(CLAIM_MARKER in (c.get("body") or "") for c in comments):
        return False
    # Preserve label-only/manual claims when claim history is absent.
    return "dispatch-claimed" in labels

def _posted(comments: list, marker: str) -> bool:
    return any(marker in (c.get("body") or "") for c in comments)


def classify(issue: dict, comments: list, now: datetime,
             flag_min: int = 30, escalate_min: int = 60,
             timeboxes: dict | None = None) -> dict:
    """Pure classification of one queued issue. When the issue's
    entry carries a priority_timebox, the CURRENT tier's
    thresholds replace the BASE defaults (owner addendum)."""
    since = queued_since(issue, comments)
    age_min = max(0.0, (now - since).total_seconds() / 60.0)
    raw_entry = entry_of(comments)
    entry = match_entry(raw_entry, timeboxes or {})
    tb = (timeboxes or {}).get(entry) if entry else None
    tier_index, tier_name = current_tier(tb, now)
    tier_count = len((tb or {}).get("tiers") or []) or 5
    if tb:
        flag_min, escalate_min = thresholds_for(
            tier_index, tier_name, tier_count)
    # Timing decision of record (QUE #5286 — owner c.6843045932,
    # QDesk c.6843060529, Cadence countersign c.6843070784): the
    # standard escalation threshold is 15m; a tighter tier frame
    # governs, the standard caps the rest (supersedes BASE 60m).
    escalate_min = min(escalate_min, auto_claim.STANDARD_ESCALATE_MIN)
    base = {"issue": issue["number"], "age_min": round(age_min, 1),
            "entry": entry, "tier": tier_name,
            "flag_min": flag_min, "escalate_min": escalate_min,
            "stall_breach": age_min > auto_claim.STALL_CEILING_MIN}
    if has_claim(issue, comments):
        return {**base, "state": "claimed", "action": None}
    if _posted(comments, ESCALATION_MARKER):
        return {**base, "state": "escalated", "action": None}
    if age_min > escalate_min:
        return {**base, "state": "unclaimed", "action": "escalate"}
    if age_min > flag_min and not _posted(comments, FLAG_MARKER):
        return {**base, "state": "unclaimed", "action": "flag"}
    if age_min > flag_min:
        return {**base, "state": "flagged", "action": None}
    return {**base, "state": "watching", "action": None}


def _tier_frame(verdict):
    """(tier, flag_min, escalate_min) from a classify() verdict,
    with BASE defaults for verdict-less callers."""
    v = verdict or {}
    return (v.get("tier") or "BASE", int(v.get("flag_min", 30)),
            int(v.get("escalate_min", 60)))


def flag_comment(age_min: float, verdict=None) -> str:
    # The verdict parameter is the sweep's call shape (#4362: the
    # builders took one argument fewer than sweep passes, so every
    # flag/escalate action died on TypeError). The comment carries
    # the tier frame + the machine-readable stall-event line the
    # module docstring promises (the #4350 feed collector scans
    # comments for it).
    tier, flag_min, esc_min = _tier_frame(verdict)
    return (
        f"[MUSEai]@{{role:{{dispatch-watchdog}}}} {FLAG_MARKER} — "
        f"this task has sat `dispatch-queued` UNCLAIMED for "
        f"{age_min:.0f} minutes.\n\n"
        "Queued is not owned: no producer has stamped a claim "
        "(claim comment + `dispatch-claimed` label, via "
        "`scripts/dispatch/claim_task.py`). The producing seat "
        "should claim at pickup; the filing seat should confirm a "
        f"claim exists. Escalation follows at {esc_min} minutes "
        "unclaimed.\n\n"
        f"Tier frame: {tier} — thresholds flag {flag_min} min / "
        f"escalate {esc_min} min (priority_timebox, "
        "ops/challenge/desk-feed.json).\n\n"
        f"stall-event: flag tier={tier} age_min={age_min:.0f} "
        f"flag_min={flag_min} escalate_min={esc_min}"
    )


def escalation_comment(issue: dict, age_min: float,
                       verdict=None) -> str:
    author = (issue.get("user") or {}).get("login", "unknown")
    tier, flag_min, esc_min = _tier_frame(verdict)
    return (
        f"[MUSEai]@{{role:{{dispatch-watchdog}}}} "
        f"{ESCALATION_MARKER} — this task has sat `dispatch-queued` "
        f"UNCLAIMED for {age_min:.0f} minutes (filing seat: "
        f"@{author}).\n\n"
        "Escalated per the dispatch claim/lease mechanism: a "
        "form-only filing with no claim stalls silently without "
        "this signal (instance of record: the 2026-11-03 D1 "
        "surface stall, issue #4164). Remedy: a producing seat "
        "claims via `scripts/dispatch/claim_task.py`, or the "
        "filing seat routes it to a named seat directly.\n\n"
        f"Tier frame: {tier} — thresholds flag {flag_min} min / "
        f"escalate {esc_min} min (priority_timebox, "
        "ops/challenge/desk-feed.json).\n\n"
        f"stall-event: escalation tier={tier} "
        f"age_min={age_min:.0f} flag_min={flag_min} "
        f"escalate_min={esc_min}"
    )


def _defer_until(headers) -> datetime:
    now = datetime.now(timezone.utc)
    try:
        retry_after = int(headers.get("Retry-After") or 0)
    except (TypeError, ValueError):
        retry_after = 0
    try:
        remaining = str(headers.get("X-RateLimit-Remaining") or "")
    except (TypeError, ValueError):
        remaining = ""
    try:
        reset = int(headers.get("X-RateLimit-Reset") or 0)
    except (TypeError, ValueError):
        reset = 0
    if retry_after > 0:
        return now + timedelta(seconds=retry_after)
    if remaining == "0" and reset > int(now.timestamp()):
        return datetime.fromtimestamp(reset, timezone.utc)
    return now + timedelta(minutes=1)

def _request(method: str, url: str, token: str, payload=None,
             return_headers: bool = False):
    data = json.dumps(payload).encode() if payload is not None \
        else None
    # Retry idempotent GETs only; POST/DELETE effects remain single-shot.
    attempts = 3 if method.upper() == "GET" else 1
    for attempt in range(attempts):
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Authorization", f"Bearer {token}")
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("User-Agent",
                       "dispatch-machinery (timerloggedout-spec/"
                       "termux-monorepo)")
        req.add_header("X-GitHub-Api-Version", "2022-11-28")
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req) as resp:
                result = json.loads(resp.read().decode() or "{}")
                if return_headers:
                    return result, resp.headers
                return result
        except http.client.IncompleteRead as exc:
            if attempt + 1 >= attempts:
                raise RuntimeError(
                    f"GitHub API {method} {url} -> incomplete response "
                    f"after {attempts} attempt(s): {exc}"
                ) from exc
            delay = 2 ** attempt
            print(
                f"GitHub API GET {url} returned an incomplete response; "
                f"retry {attempt + 1}/{attempts - 1} in {delay}s"
            )
            time.sleep(delay)
        except urllib.error.HTTPError as exc:
            body = exc.read().decode(errors="replace")[:400]
            headers = exc.headers or {}
            remaining = str(headers.get("X-RateLimit-Remaining") or "")
            retry_after = headers.get("Retry-After")
            rate_limited = (
                exc.code == 429
                or (exc.code == 403 and (
                    "rate limit" in body.lower()
                    or remaining == "0"
                    or retry_after is not None
                ))
            )
            if rate_limited:
                until = _defer_until(headers)
                resource = headers.get("X-RateLimit-Resource") or "unknown"
                raise RateLimitDeferred(
                    f"GitHub API {method} {url} -> HTTP {exc.code}; "
                    f"resource={resource}; defer_until="
                    f"{until:%Y-%m-%dT%H:%M:%SZ}; {body}",
                    until,
                ) from exc
            raise RuntimeError(
                f"GitHub API {method} {url} -> {exc.code}: {body}"
            ) from exc


def _rate_limit_preflight(token: str) -> dict:
    """Read the token's live core budget and preserve shared headroom."""
    snapshot, headers = _request(
        "GET", f"{API}/rate_limit", token, return_headers=True)
    core = (snapshot.get("resources") or {}).get("core") or {}
    try:
        limit = int(headers.get("X-RateLimit-Limit") or core["limit"])
        remaining = int(
            headers.get("X-RateLimit-Remaining") or core["remaining"])
        reset_epoch = int(
            headers.get("X-RateLimit-Reset") or core["reset"])
    except (KeyError, TypeError, ValueError) as exc:
        raise RuntimeError(
            "GitHub /rate_limit response lacks a valid core budget"
        ) from exc
    if limit <= 0 or reset_epoch <= 0:
        raise RuntimeError("GitHub /rate_limit returned invalid core limit/reset data")
    reserve = max(100, limit // 10)
    reset_at = datetime.fromtimestamp(reset_epoch, timezone.utc)
    print(f"GitHub core budget: {remaining}/{limit} remaining; "
          f"reserve={reserve}; reset={reset_at:%Y-%m-%dT%H:%M:%SZ}")
    if remaining < reserve:
        raise RateLimitDeferred(
            f"preflight deferred: core remaining={remaining}/{limit}; "
            f"reserve={reserve}; reset={reset_at:%Y-%m-%dT%H:%M:%SZ}",
            reset_at,
        )
    return {"limit": limit, "remaining": remaining,
            "reserve": reserve, "reset_at": reset_at}

def _get_all(url: str, token: str) -> list:
    out, page = [], 1
    while True:
        batch = _request("GET", f"{url}&per_page=100&page={page}"
                         if "?" in url else
                         f"{url}?per_page=100&page={page}", token)
        if not batch:
            return out
        out.extend(batch)
        page += 1


def sweep(repo: str, token: str, now: datetime, flag_min: int,
          escalate_min: int, apply: bool = True,
          timeboxes: dict | None = None,
          feed_sink: list | None = None,
          gap_sink: list | None = None,
          budget: dict | None = None) -> list:
    issues = _get_all(
        f"{API}/repos/{repo}/issues?state=open"
        f"&labels=dispatch-queued", token)
    if budget is not None:
        def page_count(count: int) -> int:
            return count // 100 + 1 if count % 100 == 0 else (count + 99) // 100

        planned_reads = page_count(len(issues))
        planned_reads += sum(
            page_count(int(issue.get("comments") or 0))
            for issue in issues if int(issue.get("comments") or 0) > 0
        )
        remaining_after_plan = budget["remaining"] - planned_reads
        if remaining_after_plan < budget["reserve"]:
            raise RateLimitDeferred(
                f"queue scan deferred: planned_reads={planned_reads}; "
                f"remaining={budget['remaining']}; "
                f"reserve={budget['reserve']}; "
                f"reset={budget['reset_at']:%Y-%m-%dT%H:%M:%SZ}",
                budget["reset_at"],
            )
    results = []
    contexts = []
    for issue in issues:
        if "pull_request" in issue:
            continue
        comments = (
            _get_all(
                f"{API}/repos/{repo}/issues/{issue['number']}/comments",
                token,
            )
            if int(issue.get("comments") or 0) > 0 else []
        )
        verdict = classify(issue, comments, now, flag_min,
                           escalate_min, timeboxes=timeboxes)
        results.append(verdict)
        if feed_sink is not None:
            feed_sink.append(feed_row(issue, comments, verdict,
                                      timeboxes, now))
        contexts.append({"issue": issue, "comments": comments,
                         "verdict": verdict})
    if apply:
        _run_auto_claim(repo, token, now, contexts, timeboxes,
                        gap_sink)
    for ctx in contexts:
        verdict = ctx["verdict"]
        if not apply or not verdict["action"]:
            continue
        if verdict["action"] in ("auto-claimed", "exception-escalated",
                                  "lease-released"):
            continue  # handled by the QUE #5286 leg above
        issue = ctx["issue"]
        base = f"{API}/repos/{repo}/issues/{issue['number']}"
        try:
            if verdict["action"] == "flag":
                _request("POST", f"{base}/comments", token,
                         {"body": flag_comment(verdict["age_min"],
                                               verdict)})
            elif verdict["action"] == "escalate":
                _request("POST", f"{base}/comments", token,
                         {"body": escalation_comment(
                             issue, verdict["age_min"], verdict)})
                _request("POST", f"{base}/labels", token,
                         {"labels": ["dispatch-escalated"]})
        except RateLimitDeferred:
            raise
        except Exception as exc:  # one bad action must not kill
            verdict["action"] = f"ERROR: {exc}"  # the whole sweep;
            verdict["state"] = "error"          # surface it instead
    return results


def _run_auto_claim(repo: str, token: str, now: datetime,
                    contexts: list, timeboxes: dict | None,
                    gap_sink: list | None) -> None:
    """QUE #5286 leg of the sweep: plan auto-claims in #5283 rank
    order, execute claims / lease releases / exception escalations,
    and emit the SIE gap records. Mutates verdicts in place."""
    candidates = []
    for ctx in contexts:
        verdict = ctx["verdict"]
        tb = (timeboxes or {}).get(verdict.get("entry")) \
            if verdict.get("entry") else None
        _, wall_in_min = task_ranking.nearest_wall(tb, now)
        claim = claim_of(ctx["comments"])
        at_dt = None
        if claim and claim.get("at"):
            try:
                at_dt = datetime.strptime(
                    claim["at"], "%Y-%m-%dT%H:%M:%SZ").replace(
                    tzinfo=timezone.utc)
            except (ValueError, TypeError):
                at_dt = None
        tier_index = TIER_LADDER.index(verdict["tier"]) \
            if verdict.get("tier") in TIER_LADDER else 0
        feed_state = _FEED_STATES.get(verdict["state"], "queued")
        score_row = {"tier": {"index": tier_index},
                     "age_min": verdict["age_min"], "state": feed_state,
                     "wall_in_min": wall_in_min}
        # score_dispatch returns {score, components}: fold both in so
        # score_row["score"] stays a number (2026-11-12..18 crash:
        # auto_claim.plan sort hit -dict ⇒ DSF stale ≈5d).
        score_row.update(task_ranking.score_dispatch(score_row))
        candidates.append({
            "issue": ctx["issue"], "comments": ctx["comments"],
            "verdict": verdict, "score_row": score_row,
            "wall_in_min": wall_in_min,
            "claim": {"at_dt": at_dt} if claim else None})
    plan_result = auto_claim.plan(candidates, now)
    ctx_by_issue = {c["issue"]["number"]: c for c in contexts}

    for rel in plan_result["releases"]:
        ctx = ctx_by_issue[rel["issue"]]
        base = f"{API}/repos/{repo}/issues/{rel['issue']}"
        try:
            fresh_comments = _get_all(f"{base}/comments", token)
            fresh_claim = claim_of(fresh_comments)
            fresh_body = latest_claim_body(fresh_comments)
            if (not fresh_claim or fresh_claim.get("at") != rel.get("claim_at")
                    or not auto_claim._LEASE_RE.search(fresh_body)):
                ctx["verdict"]["action"] = "lease-release-skipped-newer-claim"
                continue
            _request("POST", f"{base}/comments", token,
                     {"body": auto_claim.lease_release_comment(
                         claim_class=rel["claim_class"],
                         claimant=rel["claimant"], now=now,
                         claim_at=rel.get("claim_at"))})
            latest_comments = _get_all(f"{base}/comments", token)
            latest_claim = claim_of(latest_comments)
            latest_body = latest_claim_body(latest_comments)
            if latest_claim and (
                    latest_claim.get("at") != rel.get("claim_at")
                    or not auto_claim._LEASE_RE.search(latest_body)):
                ctx["verdict"]["action"] = "lease-released-manual-claim-preserved"
                continue
            try:
                _request("DELETE", f"{base}/labels/dispatch-claimed",
                         token)
            except RateLimitDeferred:
                raise
            except Exception:
                pass  # label may not be present; the release stands
            final_comments = _get_all(f"{base}/comments", token)
            final_claim = claim_of(final_comments)
            final_body = latest_claim_body(final_comments)
            if final_claim and (
                    final_claim.get("at") != rel.get("claim_at")
                    or not auto_claim._LEASE_RE.search(final_body)):
                _request("POST", f"{base}/labels", token,
                         {"labels": ["dispatch-claimed"]})
                ctx["verdict"]["action"] = "lease-released-manual-claim-preserved"
                continue
            ctx["verdict"]["action"] = "lease-released"
        except RateLimitDeferred:
            raise
        except Exception as exc:
            ctx["verdict"]["action"] = f"ERROR: {exc}"
            ctx["verdict"]["state"] = "error"

    for claim in plan_result["claims"]:
        ctx = ctx_by_issue[claim["issue"]]
        verdict = ctx["verdict"]
        base = f"{API}/repos/{repo}/issues/{claim['issue']}"
        try:
            _request("POST", f"{base}/comments", token,
                     {"body": auto_claim.auto_claim_comment(
                         claim_class=claim["claim_class"],
                         claimant=claim["claimant"],
                         rank=claim["rank"], score=claim["score"],
                         now=now, trigger=claim["trigger"])})
            _request("POST", f"{base}/labels", token,
                     {"labels": ["dispatch-claimed"]})
            try:
                _request("DELETE", f"{base}/labels/dispatch-escalated",
                         token)
            except RateLimitDeferred:
                raise
            except Exception:
                pass  # label may not be present; the claim stands
            verdict["action"] = "auto-claimed"
            verdict["state"] = "claimed"
            if claim["claim_class"] == "executor":
                # Claim -> execution bridge: fire the build-dispatch
                # route for the claimed issue (its gate accepts only
                # workflow_dispatch or a literal build comment, so an
                # auto-claim alone engages no execution). A failed
                # dispatch never unmakes the claim; it stamps its own
                # receipt on the issue instead.
                try:
                    _request("POST",
                             f"{API}/repos/{repo}/actions/workflows/"
                             "build-dispatch.yml/dispatches", token,
                             {"ref": "master",
                              "inputs": {
                                  "issue_number": str(claim["issue"]),
                                  "arm": "auto",
                                  "quota_class": "escalation"
                                  if claim["trigger"] == "escalation"
                                  else "primary"}})
                except RateLimitDeferred:
                    raise
                except Exception as exc:
                    try:
                        _request("POST", f"{base}/comments", token,
                                 {"body": "[MUSEai]@{role:{dispatch-"
                                  "watchdog}} claim->execution bridge: "
                                  f"build-dispatch dispatch failed: "
                                  f"{exc}"})
                    except RateLimitDeferred:
                        raise
                    except Exception:
                        pass
        except RateLimitDeferred:
            raise
        except Exception as exc:
            try:
                _request("POST", f"{base}/comments", token,
                         {"body": "[MUSEai]@{role:{dispatch-watchdog}} "
                                  f"auto-claim-failed: {exc}"})
            except RateLimitDeferred:
                raise
            except Exception:
                pass
            verdict["action"] = f"ERROR: {exc}"
            verdict["state"] = "error"
            plan_result["exceptions"].append(
                {"issue": claim["issue"], "kind": "rejected",
                 "reason": f"claim POST failed: {exc}"})

    for exc in plan_result["exceptions"]:
        ctx = ctx_by_issue.get(exc["issue"])
        if ctx is None or ctx["verdict"].get("action") != "escalate":
            continue  # already-escalated exceptions never re-fire
        verdict = ctx["verdict"]
        base = f"{API}/repos/{repo}/issues/{exc['issue']}"
        try:
            body = escalation_comment(ctx["issue"],
                                      verdict["age_min"], verdict)
            body += (f"\n\nauto-claim: NOT PLACED — {exc['reason']} "
                     f"(QUE #5286: escalation is the exception; the "
                     f"reason is stamped, never silence).")
            if verdict.get("stall_breach"):
                body += (f"\n\nstall-event: stall_ceiling_breach "
                         f"age_min={verdict['age_min']:.0f} "
                         f"ceiling_min={auto_claim.STALL_CEILING_MIN}")
            _request("POST", f"{base}/comments", token,
                     {"body": body})
            _request("POST", f"{base}/labels", token,
                     {"labels": ["dispatch-escalated"]})
            verdict["action"] = "exception-escalated"
        except RateLimitDeferred:
            raise
        except Exception as exc2:
            verdict["action"] = f"ERROR: {exc2}"
            verdict["state"] = "error"

    if gap_sink is not None:
        gap_sink.extend(auto_claim.gap_records(plan_result, now))


# ------------------------------------------------- dispatch-state feed (#4350)
# Schema dispatch-state-feed/v1: the web-visible stamp of the state this
# sweep already computes. The collector reuses classify / current_tier /
# thresholds_for / has_claim verbatim -- it re-derives NOTHING. Absent
# values stay null, never zero-filled. The watchdog writes the feed ONLY
# when its content changed (generated_at excluded), and the workflow
# commits that write (canon + dashboard mirror, byte-identical).
FEED_SCHEMA = "dispatch-state-feed/v1"
FEED_PATHS = ("ops/challenge/dispatch-state-feed.json",
              "apps/tribute-dashboard/data/dispatch-state-feed.json")
_FEED_STATES = {"claimed": "claimed", "escalated": "escalated"}


def _claim_record(comments: list, active_only: bool) -> dict | None:
    """Resolve the newest claim, optionally applying lease closure."""
    for index in range(len(comments) - 1, -1, -1):
        c = comments[index]
        body = c.get("body") or ""
        if CLAIM_MARKER not in body:
            continue
        lease = auto_claim._LEASE_RE.search(body)
        stamp = re.search(r"^-\s*claimed at:\s*(\S+)", body, re.M)
        claim_at = stamp.group(1) if stamp else c.get("created_at")
        if active_only and lease:
            for later in comments[index + 1:]:
                later_body = later.get("body") or ""
                if (auto_claim.LEASE_RELEASE_MARKER in later_body
                        and auto_claim.release_matches_lease(
                            later_body, claim_at, lease.group(3))):
                    return None
        by = None
        for pat in (r"@\{role:\{([^}]+)\}\}", r"^-\s*role:\s*(.+)$",
                    r"^-\s*producer:\s*(.+)$"):
            m = re.search(pat, body, re.M)
            if m:
                by = m.group(1).strip()
                break
        out = {"by": by, "at": claim_at}
        if c.get("html_url"):
            out["ref"] = c["html_url"]
        return out
    return None


def claim_of(comments: list) -> dict | None:
    """Return current ownership; releases close only their matching auto lease.

    Manual claims remain authoritative, while legacy release receipts close
    the preceding automated lease when no correlation timestamp exists.
    """
    return _claim_record(comments, active_only=True)


def stall_resolution_of(comments: list) -> dict | None:
    """Return the latest historical claim that resolved the stall.

    Lease release changes ownership, while preserving the earlier stall
    resolution as audit evidence until a later claim resolves a new stall.
    """
    return _claim_record(comments, active_only=False)


def latest_claim_body(comments: list) -> str:
    """Return the newest claim receipt body for lease-type checks."""
    for comment in reversed(comments):
        body = comment.get("body") or ""
        if CLAIM_MARKER in body:
            return body
    return ""

def stall_events_of(comments: list) -> list:
    """Machine stall events: one {at, kind} per `stall-event:` line in
    the issue's comments (at = the carrying comment's creation time,
    kind = the line's first token after the marker)."""
    out = []
    for c in comments:
        for line in (c.get("body") or "").splitlines():
            line = line.strip()
            if line.startswith(STALL_EVENT_MARKER):
                rest = line[len(STALL_EVENT_MARKER):].strip()
                kind = rest.split()[0].rstrip(":,") if rest else "stall"
                out.append({"at": c.get("created_at"), "kind": kind})
    return out


def feed_row(issue: dict, comments: list, verdict: dict,
             timeboxes: dict | None, now: datetime) -> dict:
    """One feed row for an open dispatch, from the sweep's verdict."""
    tb = (timeboxes or {}).get(verdict.get("entry")) \
        if verdict.get("entry") else None
    tier_index, tier_name = current_tier(tb, now)
    wall_iso, wall_in_min = task_ranking.nearest_wall(tb, now)
    claim = claim_of(comments)
    resolution_claim = stall_resolution_of(comments)
    stalls = stall_events_of(comments)
    if resolution_claim:
        # Claiming resolves the stall; lease release changes ownership
        # but preserves that historical resolution. A later lease-release
        # event remains open until a subsequent claim resolves it.
        try:
            claim_time = parse_ts(str(resolution_claim.get("at")))
        except (TypeError, ValueError):
            claim_time = None
        for event in stalls:
            try:
                event_time = parse_ts(str(event.get("at")))
            except (TypeError, ValueError):
                continue
            if claim_time and event_time <= claim_time:
                event["resolved"] = True
                event["resolution"] = (
                    f"claim by {resolution_claim.get('by')} at "
                    f"{resolution_claim.get('at')}"
                    + (f" ({resolution_claim['ref']})"
                       if resolution_claim.get("ref") else ""))
    return {
        "issue": issue["number"],
        "title": issue.get("title"),
        "entry": entry_of(comments),
        "state": _FEED_STATES.get(verdict["state"], "queued"),
        "claim": claim,
        "age_min": verdict["age_min"],
        "nearest_wall": wall_iso,
        "wall_in_min": wall_in_min,
        "tier": {"index": tier_index, "name": tier_name},
        "thresholds_min": {"flag": verdict["flag_min"],
                           "escalate": verdict["escalate_min"]},
        "stall_events": stalls,
    }


def build_feed(rows: list, now: datetime) -> dict:
    counts = {"queued": 0, "claimed": 0, "escalated": 0}
    for r in rows:
        counts[r["state"]] += 1
    # QUE #5283: score + rank on every dispatch (method
    # que-task-rank/v1, additive -- counts/measurement unchanged).
    # Ranking derives from row content only, so the write-on-change
    # fingerprint below stays a content gate, not a clock gate.
    ranked, ranking = task_ranking.rank_dispatches(rows)
    return {"schema": FEED_SCHEMA,
            "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "source": "dispatch-watchdog",
            # frozen envelope (#4350 schema freeze): counts keyed by
            # state EXACTLY -- the distribution chart consumes the
            # keys directly, so no extra keys (no total) ride along
            "counts": counts,
            "ranking": ranking,
            "dispatches": sorted(ranked, key=lambda r: r["issue"])}


def feed_fingerprint(feed: dict) -> str:
    """Content identity excluding generated_at: the change gate."""
    stable = {k: v for k, v in feed.items() if k != "generated_at"}
    return json.dumps(stable, sort_keys=True)


def write_feed(feed: dict, root: str = ".") -> bool:
    """Stamp the feed at BOTH paths (byte-identical) ONLY when its
    content changed vs the canon file of record. Returns True when a
    write landed."""
    canon = os.path.join(root, FEED_PATHS[0])
    try:
        with open(canon, encoding="utf-8") as fh:
            existing = json.load(fh)
        if feed_fingerprint(existing) == feed_fingerprint(feed):
            return False
    except (OSError, ValueError):
        pass
    blob = json.dumps(feed, indent=1, sort_keys=True) + "\n"
    for rel in FEED_PATHS:
        path = os.path.join(root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(blob)
    return True


def render_table(results: list) -> str:
    lines = ["issue | entry | tier | state | age_min | action",
             "--- | --- | --- | --- | --- | ---"]
    for r in sorted(results, key=lambda r: r["issue"]):
        lines.append(f"#{r['issue']} | {r.get('entry') or '—'} | "
                     f"{r.get('tier') or '—'} | {r['state']} | "
                     f"{r['age_min']} | {r['action'] or '—'}")
    return "\n".join(lines)


GAP_FEED_PATH = "ops/que/feeds/stall-gap-feed.json"


def _repo_root() -> str:
    """Repo root for this script: scripts/dispatch/ -> scripts/ -> root.

    Restored 2026-11-18 (#5614): write_gap_feed called _repo_root()
    but the definition was missing, so every watchdog run crashed
    with NameError at the gap-feed write — after the sweep itself
    had run — and the feed-commit step never landed.
    """
    return os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))))


def write_gap_feed(feed: dict) -> bool:
    """Write-on-change for the SIE stall-gap feed (QUE #5286 point
    5): same content gate as the dispatch-state feed. Returns True
    when a write landed."""
    path = os.path.join(_repo_root(), GAP_FEED_PATH)
    existing = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            existing = json.load(fh)
    if existing is not None and \
            feed_fingerprint(existing) == feed_fingerprint(feed):
        return False
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(feed, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return True


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--repo",
                    default=os.environ.get("GITHUB_REPOSITORY",
                                           DEFAULT_REPO))
    ap.add_argument("--flag-min", type=int,
                    default=int(os.environ.get("WATCHDOG_FLAG_MIN",
                                               "30")))
    ap.add_argument("--escalate-min", type=int,
                    default=int(os.environ.get(
                        "WATCHDOG_ESCALATE_MIN", "60")))
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--feed", default=os.environ.get(
        "WATCHDOG_FEED", DEFAULT_FEED),
        help="desk-feed.json carrying the priority_timebox rows")
    args = ap.parse_args(argv)
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get(
        "GH_TOKEN")
    if not token:
        print("dispatch_watchdog: GITHUB_TOKEN / GH_TOKEN not set",
              file=sys.stderr)
        return 2
    now = datetime.now(timezone.utc)
    timeboxes = load_timeboxes(args.feed)
    feed_rows: list = []
    gap_records: list = []
    try:
        budget = _rate_limit_preflight(token)
        results = sweep(args.repo, token, now, args.flag_min,
                        args.escalate_min, apply=not args.dry_run,
                        timeboxes=timeboxes, feed_sink=feed_rows,
                        gap_sink=gap_records, budget=budget)
    except RateLimitDeferred as exc:
        message = f"DEFERRED — {exc}"
        print(f"::notice title=dispatch-watchdog::{message}")
        print(message)
        output = os.environ.get("GITHUB_OUTPUT")
        if output:
            with open(output, "a", encoding="utf-8") as fh:
                fh.write("deferred=true\n")
        summary = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary:
            with open(summary, "a", encoding="utf-8") as fh:
                fh.write("### Dispatch watchdog — deferred\n\n"
                         + message + "\n")
        return 0
    if not args.dry_run:
        stamped = write_feed(build_feed(feed_rows, now))
        print(f"dispatch-state feed: {'stamped (content changed)' if stamped else 'unchanged — no write'} "
              f"({len(feed_rows)} open dispatch(es))")
        gap_stamped = write_gap_feed(auto_claim.gap_feed(gap_records,
                                                          now))
        print(f"stall-gap feed: {'stamped (content changed)' if gap_stamped else 'unchanged — no write'} "
              f"({len(gap_records)} gap record(s) this cycle)")
    table = render_table(results)
    print(f"dispatch watchdog @ {now:%Y-%m-%dT%H:%M:%SZ} — "
          f"{len(results)} queued issue(s)")
    print(table)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as fh:
            fh.write("### Dispatch watchdog\n\n" + table + "\n")
    errors = [r for r in results
              if str(r.get("action") or "").startswith("ERROR")]
    if errors:
        print(f"watchdog: {len(errors)} action(s) failed — "
              "the sweep did not fully land; failing the run so "
              "the failure is loud, not silent")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
