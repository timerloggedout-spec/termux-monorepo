"""Tests for the dispatch claim/lease machinery.

Watchdog classification (claimed / watching / flag / escalate,
dedupe by posted markers, age from the routing receipt), the claim
comment format, and the routing receipt's claim-expectation line.
All offline fixtures — the sweep's API shell is not exercised here.
"""

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from claim_task import claim_comment  # noqa: E402
from dispatch_watchdog import (classify, claim_of, has_claim, queued_since)  # noqa: E402
from project_task import receipt_comment  # noqa: E402

NOW = datetime(2026, 11, 3, 12, 0, tzinfo=timezone.utc)


def _issue(number=1, minutes_old=0, labels=(), author="filer"):
    created = (NOW - timedelta(minutes=minutes_old)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    return {"number": number, "created_at": created,
            "labels": [{"name": n} for n in labels],
            "user": {"login": author}}


def _comment(body, minutes_old):
    created = (NOW - timedelta(minutes=minutes_old)).strftime(
        "%Y-%m-%dT%H:%M:%SZ")
    return {"body": body, "created_at": created}


RECEIPT = _comment("ROUTING RECEIPT — task accepted", 0)


def test_age_runs_from_receipt_not_creation():
    issue = _issue(minutes_old=600)
    comments = [_comment("ROUTING RECEIPT — x", 45)]
    assert queued_since(issue, comments) == NOW - timedelta(minutes=45)
    verdict = classify(issue, comments, NOW)
    assert verdict["age_min"] == 45.0
    # QUE #5286 timing decision (countersign c.6843070784): the
    # standard escalation threshold is 15m, so 45m unclaimed
    # escalates (and auto-claims) instead of merely flagging.
    assert verdict["action"] == "escalate"


def test_lease_release_supersedes_prior_auto_claim():
    import auto_claim as ac

    issue = _issue(minutes_old=300)
    claim_at = NOW - timedelta(minutes=200)
    claim_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=claim_at, trigger="escalation")
    claim = {"body": claim_body,
             "created_at": claim_at.strftime("%Y-%m-%dT%H:%M:%SZ")}
    release_at = NOW - timedelta(minutes=70)
    release_body = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor",
        now=release_at, claim_at=claim_at.strftime("%Y-%m-%dT%H:%M:%SZ"))
    release = {"body": release_body,
               "created_at": release_at.strftime("%Y-%m-%dT%H:%M:%SZ")}
    assert not has_claim(issue, [RECEIPT, claim, release])

    reclaimed_at = NOW - timedelta(minutes=50)
    reclaimed_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=reclaimed_at, trigger="escalation")
    reclaimed = {"body": reclaimed_body,
                 "created_at": reclaimed_at.strftime("%Y-%m-%dT%H:%M:%SZ")}
    assert has_claim(issue, [RECEIPT, claim, release, reclaimed])
    assert claim_of([claim, release]) is None
    assert claim_of([claim, release, reclaimed]) is not None
def test_claim_by_label_and_by_comment():
    issue = _issue(minutes_old=300, labels=("dispatch-claimed",))
    assert classify(issue, [RECEIPT], NOW)["state"] == "claimed"
    issue2 = _issue(minutes_old=300)
    claim = _comment("PRODUCER CLAIM — dispatch pickup.", 290)
    assert has_claim(issue2, [RECEIPT, claim])
    assert classify(issue2, [RECEIPT, claim], NOW)["state"] == \
        "claimed"


def test_thresholds_and_dedupe():
    young = classify(_issue(minutes_old=10),
                     [_comment("ROUTING RECEIPT", 10)], NOW)
    assert young["state"] == "watching" and young["action"] is None
    old = classify(_issue(minutes_old=90),
                   [_comment("ROUTING RECEIPT", 90)], NOW)
    assert old["action"] == "escalate"
    flagged = _comment("DISPATCH WATCHDOG — FLAG — ...", 20)
    again = classify(_issue(minutes_old=45),
                     [_comment("ROUTING RECEIPT", 45), flagged], NOW)
    # QUE #5286: at 45m the 15m standard escalation threshold is
    # crossed, so a prior flag no longer parks the verdict.
    assert again["state"] == "unclaimed" and again["action"] == "escalate"
    esc = _comment("DISPATCH WATCHDOG — ESCALATION — ...", 5)
    escalated = classify(_issue(minutes_old=120),
                         [_comment("ROUTING RECEIPT", 120), esc], NOW)
    assert escalated["state"] == "escalated"
    assert escalated["action"] is None


def test_claim_comment_carries_who_when_seat():
    body = claim_comment("optimizations-assurance", "Some seat",
                         "command-dispatch", "sess-1", NOW)
    assert "PRODUCER CLAIM" in body
    assert "command-dispatch" in body and "sess-1" in body
    assert "2026-11-03T12:00:00Z" in body
    assert "dispatch-claimed" in body


def test_receipt_states_the_claim_expectation():
    fields = {"entry": "D1", "scope": "x", "target-repo": "r"}
    text = receipt_comment(42, fields)
    assert "dispatch-queued" in text
    assert "claim_task.py" in text
    assert "watchdog" in text


# ---- priority_timebox riding (owner addendum 2026-11-03) ----

from dispatch_watchdog import (current_tier, entry_of,  # noqa: E402
                               escalation_comment, flag_comment,
                               load_timeboxes, thresholds_for)

D1_TIMEBOX = {
    "wall": "2026-11-04T23:59:00-08:00",
    "tiers": [
        {"tier": 0, "name": "BASE", "from": "window open"},
        {"tier": 1, "name": "CUSHION",
         "at": "2026-11-03T09:00:00-08:00"},
        {"tier": 2, "name": "WALL-DAY",
         "at": "2026-11-04T00:00:00-08:00"},
        {"tier": 3, "name": "ESCALATION",
         "at": "2026-11-04T19:59:00-08:00"},
        {"tier": 4, "name": "FINAL",
         "at": "2026-11-04T23:29:00-08:00"},
    ],
}


def test_entry_parsed_from_receipt():
    comments = [{"body": "ROUTING RECEIPT\n- entry: D1\n- scope: x",
                 "created_at": "2026-11-03T00:00:00Z"}]
    assert entry_of(comments) == "D1"
    assert entry_of([]) is None


def test_current_tier_from_timebox_clock():
    before = datetime(2026, 11, 3, 8, 0, tzinfo=timezone.utc)
    assert current_tier(D1_TIMEBOX, before) == (0, "BASE")
    cushion = datetime(2026, 11, 3, 10, 30, tzinfo=timezone.utc)
    # 09:00-08:00 == 17:00Z — not yet; use 18:00Z
    cushion = datetime(2026, 11, 3, 18, 0, tzinfo=timezone.utc)
    assert current_tier(D1_TIMEBOX, cushion) == (1, "CUSHION")
    final = datetime(2026, 11, 5, 7, 35, tzinfo=timezone.utc)
    assert current_tier(D1_TIMEBOX, final) == (4, "FINAL")
    # state-triggered tiers never advance the clock ladder
    domino = {"tiers": [{"tier": 0, "name": "BASE", "at": "now"},
                         {"tier": 1, "name": "CUSHION",
                          "at": "state: filing-ready"}]}
    assert current_tier(domino, cushion) == (0, "BASE")


def test_thresholds_tighten_with_tier():
    assert thresholds_for(0, "BASE") == (30, 60)
    assert thresholds_for(1, "CUSHION") == (20, 40)
    assert thresholds_for(2, "WALL-DAY") == (10, 20)
    assert thresholds_for(3, "ESCALATION") == (5, 10)
    assert thresholds_for(4, "FINAL") == (0, 5)
    # D4-style 6-tier ladder: GATE tier sits at CUSHION class
    assert thresholds_for(1, "GATE — Kiro credit form", 6) == (20, 40)
    assert thresholds_for(5, "FINAL", 6) == (0, 5)


def test_classify_uses_tier_thresholds():
    receipt = {"body": "ROUTING RECEIPT\n- entry: D1",
               "created_at": "2026-11-03T17:30:00Z"}
    issue = {"number": 9, "created_at": "2026-11-03T17:30:00Z",
             "labels": [], "user": {"login": "filer"}}
    at_1755 = datetime(2026, 11, 3, 17, 55, tzinfo=timezone.utc)
    # CUSHION tier (since 17:00Z), 25 min unclaimed. QUE #5286
    # timing decision (c.6843070784): the standard 15m escalation
    # threshold caps CUSHION's 40m frame, so 25m escalates (and
    # auto-claims) in both the tier and BASE frames.
    verdict = classify(issue, [receipt], at_1755,
                       timeboxes={"D1": D1_TIMEBOX})
    assert verdict["tier"] == "CUSHION"
    assert verdict["action"] == "escalate"
    plain = classify(issue, [receipt], at_1755)
    assert plain["action"] == "escalate" and plain["tier"] == "BASE"


def test_load_timeboxes_from_feed(tmp_path):
    feed = tmp_path / "desk-feed.json"
    feed.write_text('{"traversals": [{"entry": "D1", '
                    '"priority_timebox": {"wall": "x"}}, '
                    '{"entry": "D0"}]}')
    boxes = load_timeboxes(str(feed))
    assert set(boxes) == {"D1"}
    assert load_timeboxes("/nonexistent.json") == {}
    assert load_timeboxes(None) == {}


def test_match_entry_resolves_descriptive_filings():
    from dispatch_watchdog import match_entry
    boxes = {"D1": {}, "AMD M2": {}, "DOMINO": {}}
    assert match_entry("D1", boxes) == "D1"
    assert match_entry(
        "D1 StudySprint — v0.5.0 batch B of 3 (RFP-D1-6)", boxes) \
        == "D1"
    assert match_entry("AMD M2 — something", boxes) == "AMD M2"
    assert match_entry("Other", boxes) is None
    assert match_entry(None, boxes) is None
    # classify() reports the MATCHED key, not the raw string
    receipt = {"body": "ROUTING RECEIPT\n- entry: D1 StudySprint "
                       "— batch B",
               "created_at": "2026-11-03T17:30:00Z"}
    issue = {"number": 10, "created_at": "2026-11-03T17:30:00Z",
             "labels": [], "user": {"login": "filer"}}
    at = datetime(2026, 11, 3, 17, 55, tzinfo=timezone.utc)
    verdict = classify(issue, [receipt], at,
                       timeboxes={"D1": D1_TIMEBOX})
    assert verdict["entry"] == "D1"
    assert verdict["tier"] == "CUSHION"
    # QUE #5286: 25m unclaimed crosses the 15m standard (see above).
    assert verdict["action"] == "escalate"


# ------------------------------------------- dispatch-state feed (#4350)

from dispatch_watchdog import (build_feed, claim_of, feed_row,  # noqa: E402
                               stall_events_of, write_feed)

_RECEIPT_D1 = "ROUTING RECEIPT — task accepted\n\n- entry: D1\n"
_CLAIM = ("[MUSEai]@{role:{optimizations-assurance}} PRODUCER CLAIM — "
          "dispatch pickup.\n\n- resolved provider: command-dispatch\n"
          "- producer: command-dispatch seat-build (Swarm)\n"
          "- session: sess-9\n- claimed at: 2026-11-03T11:30:00Z")


def _row(issue, comments, timeboxes=None):
    verdict = classify(issue, comments, NOW, timeboxes=timeboxes)
    return feed_row(issue, comments, verdict, timeboxes, NOW)


def test_feed_classifies_queued_claimed_escalated():
    queued = _row(_issue(number=11, minutes_old=10),
                  [_comment(_RECEIPT_D1, 10)])
    assert queued["state"] == "queued" and queued["claim"] is None
    assert queued["entry"] == "D1" and queued["age_min"] == 10.0
    assert queued["tier"] == {"index": 0, "name": "BASE"}
    # QUE #5286 timing decision: standard escalate = 15m (was 60).
    assert queued["thresholds_min"] == {"flag": 30, "escalate": 15}

    claimed = _row(_issue(number=12, minutes_old=300),
                   [_comment(_RECEIPT_D1, 300), _comment(_CLAIM, 290)])
    assert claimed["state"] == "claimed"
    assert claimed["claim"] == {"by": "optimizations-assurance",
                                "at": "2026-11-03T11:30:00Z"}

    escalated = _row(_issue(number=13, minutes_old=120),
                     [_comment(_RECEIPT_D1, 120),
                      _comment("DISPATCH WATCHDOG — ESCALATION — ...", 5)])
    assert escalated["state"] == "escalated" and escalated["claim"] is None


def test_feed_tier_resolved_thresholds():
    tb = {"D1": {"tiers": [{"tier": 0, "name": "BASE",
                            "at": "2026-11-02T00:00:00Z"},
                           {"tier": 1, "name": "CUSHION",
                            "at": "2026-11-03T09:00:00Z"}]}}
    row = _row(_issue(number=14, minutes_old=10),
               [_comment(_RECEIPT_D1, 10)], timeboxes=tb)
    assert row["tier"] == {"index": 1, "name": "CUSHION"}
    # QUE #5286: effective escalate = min(tier 40, standard 15).
    assert row["thresholds_min"] == {"flag": 20, "escalate": 15}


def test_feed_null_honesty():
    bare = _row(_issue(number=15, minutes_old=10), [])
    assert bare["entry"] is None and bare["claim"] is None
    assert bare["stall_events"] == []
    by_label = _row(_issue(number=16, minutes_old=300,
                           labels=("dispatch-claimed",)),
                    [_comment(_RECEIPT_D1, 300)])
    assert by_label["state"] == "claimed" and by_label["claim"] is None
    assert claim_of([_comment("no claim here", 1)]) is None


def test_feed_stall_events_and_counts():
    comments = [_comment(_RECEIPT_D1, 90),
                _comment("watchdog note\nstall-event: flag tier=BASE", 30),
                _comment("stall-event: escalation", 5)]
    assert stall_events_of(comments) == [
        {"at": comments[1]["created_at"], "kind": "flag"},
        {"at": comments[2]["created_at"], "kind": "escalation"}]
    feed = build_feed([{"issue": 2, "state": "claimed"},
                       {"issue": 1, "state": "queued"}], NOW)
    assert feed["schema"] == "dispatch-state-feed/v1"
    assert feed["source"] == "dispatch-watchdog"
    assert feed["counts"] == {"queued": 1, "claimed": 1, "escalated": 0}
    assert [d["issue"] for d in feed["dispatches"]] == [1, 2]


def test_write_feed_only_on_content_change(tmp_path):
    rows = [{"issue": 1, "state": "queued"}]
    feed = build_feed(rows, NOW)
    assert write_feed(feed, str(tmp_path)) is True
    canon = tmp_path / "ops/challenge/dispatch-state-feed.json"
    mirror = tmp_path / "apps/tribute-dashboard/data/dispatch-state-feed.json"
    assert canon.read_bytes() == mirror.read_bytes()
    first = canon.read_bytes()
    later = build_feed(rows, NOW + timedelta(minutes=15))
    assert write_feed(later, str(tmp_path)) is False  # only generated_at moved
    assert canon.read_bytes() == first
    changed = build_feed([{"issue": 1, "state": "claimed"}], NOW)
    assert write_feed(changed, str(tmp_path)) is True
    assert canon.read_bytes() == mirror.read_bytes() != first


# ---- #4362: flag/escalation comment contract ----

def _verdict(tier="CUSHION", flag=20, esc=40):
    return {"tier": tier, "flag_min": flag, "escalate_min": esc}


def test_flag_escalation_comments_accept_the_sweep_call_shape():
    # sweep() calls flag_comment(age, verdict) and
    # escalation_comment(issue, age, verdict) positionally; before
    # #4362 both builders took one argument fewer and every
    # flag/escalate action died on TypeError -> ERROR row.
    issue = {"number": 99, "user": {"login": "filer"}}
    flag = flag_comment(45.0, _verdict())
    esc = escalation_comment(issue, 90.0, _verdict())
    assert "Tier frame: CUSHION" in flag and "Tier frame: CUSHION" in esc
    assert "stall-event: flag " in flag
    assert "stall-event: escalation " in esc
    # the flag text quotes the tier's real escalation threshold,
    # not the BASE hardcode
    assert "Escalation follows at 40 minutes" in flag


def test_stall_events_round_trip_through_the_feed_collector():
    issue = {"number": 99, "user": {"login": "filer"}}
    comments = [
        {"created_at": "2026-11-03T10:00:00Z",
         "body": flag_comment(45.0, _verdict())},
        {"created_at": "2026-11-03T10:30:00Z",
         "body": escalation_comment(issue, 90.0, _verdict())},
    ]
    events = stall_events_of(comments)
    assert [e["kind"] for e in events] == ["flag", "escalation"]
    assert events[0]["at"] == "2026-11-03T10:00:00Z"



def test_auto_claim_accepts_structured_task_ranking_result(monkeypatch):
    import dispatch_watchdog as dw

    calls = []
    monkeypatch.setattr(
        dw.task_ranking, "nearest_wall", lambda _tb, _now: (None, None))
    monkeypatch.setattr(
        dw.task_ranking, "score_dispatch",
        lambda _row: {"score": 321, "components": {"wall": 400}})
    monkeypatch.setattr(
        dw, "_request",
        lambda method, url, token, payload=None:
            calls.append((method, url, payload)) or {})

    issue = {
        "number": 77,
        "body": ('<!-- SWARM-DISPATCH {"schema": "issue-dispatch/v1", '
                 '"route": "build-dispatch", "entry": "x", "tier": 3} -->'),
        "labels": [],
        "user": {"login": "filer"},
    }
    context = {
        "issue": issue,
        "comments": [],
        "verdict": {
            "state": "escalated", "action": "escalate",
            "age_min": 20.0, "tier": "BASE", "entry": None,
        },
    }
    gap_records = []

    dw._run_auto_claim(
        "owner/repo", "token", NOW, [context], {}, gap_records)

    assert context["verdict"]["state"] == "claimed"
    assert context["verdict"]["action"] == "auto-claimed"
    claim_posts = [
        payload["body"] for method, _url, payload in calls
        if method == "POST" and payload and "body" in payload
        and "PRODUCER CLAIM" in payload["body"]
    ]
    assert len(claim_posts) == 1
    assert "score 321.0" in claim_posts[0]
    assert gap_records[0]["kind"] == "auto_claimed"

def test_get_retries_incomplete_read_and_write_methods_remain_single_shot(monkeypatch):
    import http.client
    import dispatch_watchdog as dw

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"ok": true}'

    calls = []

    def flaky_get(_request):
        calls.append("GET")
        if len(calls) == 1:
            raise http.client.IncompleteRead(b'{"ok":', 3)
        return Response()

    monkeypatch.setattr(dw.urllib.request, "urlopen", flaky_get)
    monkeypatch.setattr(dw.time, "sleep", lambda _seconds: None)
    assert dw._request("GET", "https://api.github.com/test", "token") == {
        "ok": True
    }
    assert calls == ["GET", "GET"]

    calls.clear()

    def incomplete_write(_request):
        calls.append("POST")
        raise http.client.IncompleteRead(b"", 1)

    monkeypatch.setattr(dw.urllib.request, "urlopen", incomplete_write)
    try:
        dw._request("POST", "https://api.github.com/test", "token",
                    {"body": "single-shot"})
    except RuntimeError as exc:
        assert "incomplete response after 1 attempt(s)" in str(exc)
    else:
        raise AssertionError("POST incomplete response should fail once")
    assert calls == ["POST"]


def test_released_auto_claim_is_unclaimed_until_a_new_claim_receipt():
    import auto_claim as ac

    old_at = NOW - timedelta(minutes=300)
    old_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=old_at, trigger="escalation")
    release_at = NOW - timedelta(minutes=170)
    release_body = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor",
        now=release_at)
    comments = [
        _comment("ROUTING RECEIPT — task accepted", 310),
        _comment("DISPATCH WATCHDOG — ESCALATION — prior stall", 305),
        {"body": old_body, "created_at": old_at.strftime("%Y-%m-%dT%H:%M:%SZ")},
        {"body": release_body, "created_at": release_at.strftime("%Y-%m-%dT%H:%M:%SZ")},
    ]
    issue = _issue(minutes_old=310, labels=("dispatch-claimed",))
    assert claim_of(comments) is None
    assert has_claim(issue, comments) is False
    assert classify(issue, comments, NOW)["state"] == "escalated"

    new_at = NOW - timedelta(minutes=10)
    new_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=new_at, trigger="escalation")
    comments.append({
        "body": new_body,
        "created_at": new_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    assert claim_of(comments)["at"] == new_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert has_claim(issue, comments) is True
    legacy_release = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor", now=NOW)
    comments.append({
        "body": legacy_release,
        "created_at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ"),
    })
    assert claim_of(comments)["at"] == new_at.strftime("%Y-%m-%dT%H:%M:%SZ")
    assert classify(issue, comments, NOW)["state"] == "claimed"


def test_release_receipt_preserves_a_newer_manual_claim():
    import auto_claim as ac

    old_at = NOW - timedelta(minutes=180)
    old_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=old_at, trigger="escalation")
    manual = _comment("PRODUCER CLAIM — manual pickup", 0)
    release = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor", now=NOW,
        claim_at=old_at.strftime("%Y-%m-%dT%H:%M:%SZ"))
    comments = [
        {"body": old_body, "created_at": old_at.strftime("%Y-%m-%dT%H:%M:%SZ")},
        manual,
        {"body": release, "created_at": NOW.strftime("%Y-%m-%dT%H:%M:%SZ")},
    ]
    active = claim_of(comments)
    assert active is not None
    assert active["at"] == manual["created_at"]
    issue = _issue(minutes_old=300, labels=("dispatch-claimed",))
    assert has_claim(issue, comments) is True
    assert classify(issue, comments, NOW)["state"] == "claimed"


def test_released_claim_keeps_prior_stall_resolution_and_opens_release_event():
    import auto_claim as ac

    claim_at = NOW - timedelta(minutes=130)
    claim_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=claim_at, trigger="escalation")
    release_at = NOW - timedelta(minutes=5)
    release_body = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor",
        now=release_at,
        claim_at=claim_at.strftime("%Y-%m-%dT%H:%M:%SZ"))
    comments = [
        _comment("stall-event: escalation", 145),
        {"body": claim_body, "created_at": claim_at.strftime("%Y-%m-%dT%H:%M:%SZ")},
        {"body": release_body, "created_at": release_at.strftime("%Y-%m-%dT%H:%M:%SZ")},
    ]
    row = _row(_issue(number=88, minutes_old=150), comments)
    assert row["claim"] is None
    assert row["stall_events"][0]["resolved"] is True
    assert row["stall_events"][1]["kind"] == "lease-release"
    assert "resolved" not in row["stall_events"][1]


def test_release_planning_rechecks_newer_manual_claim_before_effects(monkeypatch):
    import dispatch_watchdog as dw
    import auto_claim as ac

    old_at = NOW - timedelta(minutes=180)
    old_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=old_at, trigger="escalation")
    manual = _comment("PRODUCER CLAIM — manual pickup", 1)
    original_comments = [
        {"body": old_body, "created_at": old_at.strftime("%Y-%m-%dT%H:%M:%SZ")},
    ]
    fresh_comments = original_comments + [manual]
    calls = []
    monkeypatch.setattr(
        dw.task_ranking, "nearest_wall", lambda _tb, _now: (None, None))
    monkeypatch.setattr(
        dw.task_ranking, "score_dispatch",
        lambda _row: {"score": 10, "components": {}})
    monkeypatch.setattr(dw, "_get_all", lambda _url, _token: fresh_comments)
    monkeypatch.setattr(
        dw, "_request",
        lambda method, url, token, payload=None:
            calls.append((method, url, payload)) or {})

    context = {
        "issue": {
            "number": 89, "body": "", "labels": [{"name": "dispatch-claimed"}],
            "user": {"login": "filer"},
        },
        "comments": original_comments,
        "verdict": {"state": "claimed", "action": None,
                    "age_min": 200.0, "tier": "BASE", "entry": None},
    }
    dw._run_auto_claim("owner/repo", "token", NOW, [context], {}, [])

    assert context["verdict"]["action"] == "lease-release-skipped-newer-claim"
    assert calls == []
