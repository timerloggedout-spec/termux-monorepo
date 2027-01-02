"""QUE #5286 — auto-claim decision logic (pure)."""
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import auto_claim as ac  # noqa: E402

NOW = datetime(2026, 11, 13, 12, 0, 0, tzinfo=timezone.utc)
TS = "%Y-%m-%dT%H:%M:%SZ"


def issue(number=1, body="", labels=()):
    return {"number": number, "title": "t", "body": body,
            "labels": [{"name": n} for n in labels],
            "user": {"login": "seat"}}


def comment(body, minutes_ago=0):
    return {"body": body,
            "created_at": (NOW - timedelta(minutes=minutes_ago)).strftime(TS)}


def cand(number=1, body="", labels=(), comments=(), state="escalated",
         action=None, wall=None, score=100, claim=None):
    return {"issue": issue(number, body, labels),
            "comments": list(comments),
            "verdict": {"issue": number, "state": state, "action": action,
                        "age_min": 100.0},
            "score_row": {"score": score}, "wall_in_min": wall,
            "claim": claim}


SWARM_BUILD = ('<!-- SWARM-DISPATCH {"schema": "issue-dispatch/v1", '
               '"route": "build-dispatch", "entry": "x", "tier": 3} -->')
SWARM_TASK = ('<!-- SWARM-DISPATCH {"schema": "issue-dispatch/v1", '
              '"route": "project-task-dispatch", "entry": "x", "tier": 3} -->')


def test_claim_classes_from_stamps():
    assert ac.claim_class_of(issue(body=SWARM_BUILD), []) == \
        ("executor", "dispatch-executor")
    assert ac.claim_class_of(issue(body=SWARM_TASK), []) == \
        ("seat-queue", "qdesk-seat-queue")
    named = issue(body="Task.\n\nexecutor of record: quota-specialist (chat x)")
    assert ac.claim_class_of(named, []) == \
        ("named-executor", "quota-specialist (chat x)")
    override = issue(body=SWARM_BUILD + "\nclaim-class: seat-queue")
    assert ac.claim_class_of(override, [])[0] == "seat-queue"
    assert ac.claim_class_of(issue(body="no stamps at all"), []) == (None, None)


def test_gated_never_claimed():
    gated = cand(body=SWARM_BUILD, labels=("value-class",))
    plan = ac.plan([gated], NOW)
    assert not plan["claims"]
    assert plan["exceptions"][0]["kind"] == "gated"
    marker = cand(body=SWARM_BUILD + "\nrequires participation_set countersign")
    plan2 = ac.plan([marker], NOW)
    assert plan2["exceptions"][0]["kind"] == "gated"


def test_plan_claims_in_rank_order_and_unplaceable_exception():
    low = cand(number=2, body=SWARM_TASK, score=50)
    high = cand(number=3, body=SWARM_BUILD, score=900)
    bare = cand(number=4, body="unstamped filing")
    plan = ac.plan([low, high, bare], NOW)
    assert [c["issue"] for c in plan["claims"]] == [3, 2]
    assert [c["rank"] for c in plan["claims"]] == [1, 2]
    assert plan["exceptions"][0]["issue"] == 4
    assert plan["exceptions"][0]["kind"] == "unplaceable"


def test_wall_admission_claims_before_escalation():
    near = cand(number=5, body=SWARM_BUILD, state="watching", wall=600)
    far = cand(number=6, body=SWARM_BUILD, state="watching", wall=6000)
    plan = ac.plan([near, far], NOW)
    assert [c["issue"] for c in plan["claims"]] == [5]
    assert plan["claims"][0]["trigger"] == "wall-admission"


def test_rejected_twice_becomes_exception():
    fails = [comment("auto-claim-failed: boom"), comment("auto-claim-failed: boom")]
    plan = ac.plan([cand(body=SWARM_BUILD, comments=fails)], NOW)
    assert not plan["claims"]
    assert plan["exceptions"][0]["kind"] == "rejected"


def test_auto_claim_comment_parses_as_claim_with_lease():
    body = ac.auto_claim_comment(claim_class="executor",
                                 claimant="dispatch-executor", rank=1,
                                 score=1234, now=NOW, trigger="escalation")
    assert "PRODUCER CLAIM" in body and "claimed at:" in body
    lease = ac.lease_of([comment(body)])
    assert lease[0] == "executor" and lease[1] == "dispatch-executor"
    assert lease[2] == NOW + timedelta(minutes=120)
    assert "stall-resolved:" in body


def test_two_release_cycles_escalate_once_and_owner_comments_do_not_reset():
    first_at = NOW - timedelta(minutes=700)
    second_at = NOW - timedelta(minutes=300)
    first = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=first_at, trigger="escalation")
    second = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=second_at, trigger="escalation")
    release = ac.lease_release_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue",
        now=first_at + timedelta(minutes=241), cycle=1)
    comments = [
        {"body": first, "created_at": first_at.strftime(TS)},
        {"body": release,
         "created_at": (first_at + timedelta(minutes=241)).strftime(TS)},
        comment("Owner diagnostic: reviewing queue behavior", minutes_ago=400),
        {"body": second, "created_at": second_at.strftime(TS)},
    ]
    assert ac.consecutive_lease_releases(comments, NOW) == 1
    assert ac.lease_of(comments)[2] == second_at + timedelta(minutes=240)

    held = cand(body=SWARM_TASK, comments=comments, state="claimed",
                claim={"at_dt": second_at})
    result = ac.plan([held], NOW)
    assert result["releases"] == [{
        "issue": 1, "claim_class": "seat-queue",
        "claimant": "qdesk-seat-queue", "cycle": 2,
    }]
    assert len(result["exceptions"]) == 1
    assert result["exceptions"][0]["kind"] == "lease-cycle-limit"
    assert result["exceptions"][0]["cycle"] == 2

    issue_after_escalation = issue(
        body=SWARM_TASK, labels=("dispatch-escalated",))
    escalated = cand(body=SWARM_TASK, labels=("dispatch-escalated",),
                     comments=comments + [
                         {"body": ac.lease_release_comment(
                             claim_class="seat-queue",
                             claimant="qdesk-seat-queue", now=NOW, cycle=2),
                          "created_at": NOW.strftime(TS)},
                         comment(ac.lease_cycle_escalation_comment(
                             issue=1, cycle=2, now=NOW)),
                     ], state="escalated")
    escalated["issue"] = issue_after_escalation
    again = ac.plan([escalated], NOW)
    assert again["exceptions"] == []
    assert again["releases"] == []


def test_execution_evidence_requires_run_receipt_and_success_proof():
    claim_at = NOW - timedelta(minutes=300)
    receipt = comment(
        "<!-- build-dispatch-receipt:v1 -->\n"
        "- run_id: 42\n- arm: gemini-cli\n"
        f"- started_at: {(NOW - timedelta(minutes=30)).strftime(TS)}\n"
        f"- heartbeat_deadline: {(NOW + timedelta(minutes=30)).strftime(TS)}",
        minutes_ago=30)
    assert ac.has_execution_activity([receipt], claim_at, NOW)

    owner_note = comment("PR opened", minutes_ago=20)
    assert not ac.has_execution_activity([owner_note], claim_at, NOW)

    failed = comment(
        "Build dispatch run 42 FAILED at the builder step", minutes_ago=10)
    assert not ac.has_execution_activity([receipt, failed], claim_at, NOW)
    assert ac.consecutive_lease_releases([
        comment(ac.lease_release_comment(
            claim_class="executor", claimant="dispatch-executor",
            now=NOW - timedelta(minutes=90), cycle=1), minutes_ago=90),
        receipt, failed,
        comment(ac.lease_release_comment(
            claim_class="executor", claimant="dispatch-executor",
            now=NOW - timedelta(minutes=5), cycle=2), minutes_ago=5),
    ], NOW) == 2

    expired_receipt = comment(
        "<!-- build-dispatch-receipt:v1 -->\n"
        "- run_id: 43\n- arm: gemini-cli\n"
        f"- started_at: {(NOW - timedelta(minutes=90)).strftime(TS)}\n"
        f"- heartbeat_deadline: {(NOW - timedelta(minutes=1)).strftime(TS)}",
        minutes_ago=90)
    assert not ac.has_execution_activity([expired_receipt], claim_at, NOW)

    converted = comment(
        "<!-- build-dispatch-converted:v1 -->\n"
        "- run_id: 44\n- arm: gemini-cli\n- completion_evidence: PR #99",
        minutes_ago=15)
    assert ac.has_execution_activity([converted], claim_at, NOW)

    hold = comment(
        "- HOLD-cause: quota_unknown\n"
        "- arm: gemini-cli\n- pre-flight state: quota_unknown",
        minutes_ago=15)
    assert ac.has_execution_activity([hold], claim_at, NOW)




def test_execution_receipt_fields_require_same_line_values():
    claim_at = NOW - timedelta(minutes=60)

    malformed_hold = comment(
        "- HOLD-cause:\n- arm:\n- pre-flight state: quota_unknown",
        minutes_ago=15)
    assert not ac.has_execution_activity([malformed_hold], claim_at, NOW)

    malformed_conversion = comment(
        "<!-- build-dispatch-converted:v1 -->\n"
        "- run_id: 54\n- arm:\n- completion_evidence:\nPR #99",
        minutes_ago=15)
    assert not ac.has_execution_activity(
        [malformed_conversion], claim_at, NOW)

    malformed_receipt = comment(
        "<!-- build-dispatch-receipt:v1 -->\n"
        "- run_id: 55\n- arm:\n"
        "- started_at:\n2026-11-13T11:45:00Z\n"
        "- heartbeat_deadline:\n2026-11-13T12:15:00Z",
        minutes_ago=15)
    assert not ac.has_execution_activity(
        [malformed_receipt], claim_at, NOW)


def test_lease_release_only_when_expired_and_without_execution_proof():
    claimed_at = NOW - timedelta(minutes=300)
    claim_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=claimed_at, trigger="escalation")
    comments = [{"body": claim_body, "created_at": claimed_at.strftime(TS)}]
    c = cand(state="claimed", comments=comments,
             claim={"at_dt": claimed_at})
    assert len(ac.plan([c], NOW)["releases"]) == 1

    owner_activity = comments + [comment("PR opened", minutes_ago=30)]
    c2 = cand(state="claimed", comments=owner_activity,
              claim={"at_dt": claimed_at})
    assert len(ac.plan([c2], NOW)["releases"]) == 1

    receipt = comment(
        "<!-- build-dispatch-receipt:v1 -->\n"
        "- run_id: 52\n- arm: gemini-cli\n"
        f"- started_at: {(NOW - timedelta(minutes=30)).strftime(TS)}\n"
        f"- heartbeat_deadline: {(NOW + timedelta(minutes=30)).strftime(TS)}",
        minutes_ago=30)
    active = cand(state="claimed", comments=comments + [receipt],
                  claim={"at_dt": claimed_at})
    assert ac.plan([active], NOW)["releases"] == []

    failed = comment(
        "Build dispatch run 52 FAILED at the builder step", minutes_ago=10)
    failed_attempt = cand(state="claimed",
                          comments=comments + [receipt, failed],
                          claim={"at_dt": claimed_at})
    assert len(ac.plan([failed_attempt], NOW)["releases"]) == 1

    conversion = comment(
        "<!-- build-dispatch-converted:v1 -->\n"
        "- run_id: 53\n- arm: gemini-cli\n- completion_evidence: PR #99",
        minutes_ago=10)
    completed = cand(state="claimed",
                     comments=comments + [conversion],
                     claim={"at_dt": claimed_at})
    assert ac.plan([completed], NOW)["releases"] == []

    fresh_at = NOW - timedelta(minutes=30)
    fresh_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=fresh_at, trigger="escalation")
    fresh = cand(state="claimed",
                 comments=[{"body": fresh_body,
                            "created_at": fresh_at.strftime(TS)}],
                 claim={"at_dt": fresh_at})
    assert not ac.plan([fresh], NOW)["releases"]

    manual = cand(state="claimed",
                  comments=[comment("PRODUCER CLAIM — pickup", minutes_ago=300)],
                  claim={"at_dt": claimed_at})
    assert not ac.plan([manual], NOW)["releases"]


def test_release_stamp_prevents_duplicate_release_on_unchanged_pass():
    claimed_at = NOW - timedelta(minutes=300)
    claim_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=claimed_at, trigger="escalation")
    released_at = NOW - timedelta(minutes=1)
    release_body = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor",
        now=released_at, cycle=1)
    comments = [
        {"body": claim_body, "created_at": claimed_at.strftime(TS)},
        {"body": release_body, "created_at": released_at.strftime(TS)},
    ]
    stale = cand(state="claimed", comments=comments,
                 claim={"at_dt": claimed_at})
    assert ac.plan([stale], NOW)["releases"] == []
    assert ac.lease_of(comments) is None
    manual_takeover = comment("PRODUCER CLAIM — manual pickup", minutes_ago=5)
    assert ac.lease_of([{"body": claim_body,
                         "created_at": claimed_at.strftime(TS)},
                        manual_takeover]) is None


def test_gap_records_and_feed_counts():
    plan = ac.plan([cand(number=7, body=SWARM_BUILD),
                    cand(number=8, body="unstamped")], NOW)
    records = ac.gap_records(plan, NOW)
    feed = ac.gap_feed(records, NOW)
    assert feed["gap_class"] == "escalation-stall"
    assert feed["counts_this_cycle"]["auto_claimed"] == 1
    assert feed["counts_this_cycle"]["placement_failed"] == 1


def test_plan_normalizes_structured_and_malformed_scores():
    candidates = [
        cand(number=20, body=SWARM_BUILD,
             score={"score": 900, "components": {"wall": 1000}}),
        cand(number=21, body=SWARM_BUILD, score=50),
        cand(number=22, body=SWARM_BUILD,
             score={"score": float("nan"), "components": {}}),
        cand(number=23, body=SWARM_BUILD, score=float("inf")),
        cand(number=24, body=SWARM_BUILD, score=True),
        cand(number=25, body=SWARM_BUILD, score="not-a-score"),
        cand(number=26, body=SWARM_BUILD, score=None),
    ]
    result = ac.plan(candidates, NOW)
    assert [item["issue"] for item in result["claims"]] == [
        20, 21, 22, 23, 24, 25, 26
    ]
    scores = {item["issue"]: item["score"] for item in result["claims"]}
    assert scores == {
        20: 900.0, 21: 50.0, 22: 0.0, 23: 0.0,
        24: 0.0, 25: 0.0, 26: 0.0,
    }


def test_plan_numeric_score_ties_are_deterministic():
    candidates = [
        cand(number=30, body=SWARM_BUILD, score={"score": None}),
        cand(number=10, body=SWARM_BUILD, score={"score": float("-inf")}),
        cand(number=20, body=SWARM_BUILD, score=False),
    ]
    result = ac.plan(candidates, NOW)
    assert [item["issue"] for item in result["claims"]] == [10, 20, 30]
    assert all(item["score"] == 0.0 for item in result["claims"])


def test_route_stamps_in_comments_are_resolved_only_for_known_routes():
    project_route = comment("Admission record\nroute: project-task-dispatch.yml")
    assert ac.claim_class_of(issue(), [project_route]) == \
        ("seat-queue", "qdesk-seat-queue")

    build_route = comment(SWARM_BUILD)
    assert ac.claim_class_of(issue(), [build_route]) == \
        ("executor", "dispatch-executor")

    unknown = comment("route: experimental-dispatch.yml")
    stamped = issue(body=SWARM_TASK)
    assert ac.claim_class_of(stamped, [unknown]) == (None, None)
    result = ac.plan([cand(number=41, body=SWARM_TASK,
                           comments=[unknown])], NOW)
    assert not result["claims"]
    assert result["exceptions"][0]["kind"] == "unplaceable"


def test_unknown_route_cannot_be_overridden_by_claim_metadata():
    unknown = comment("route: experimental-dispatch.yml")
    explicit = issue(body="claim-class: executor")
    named = issue(body="executor of record: quota-specialist")
    assert ac.claim_class_of(explicit, [unknown]) == (None, None)
    assert ac.claim_class_of(named, [unknown]) == (None, None)

    result = ac.plan([cand(number=42, body="claim-class: executor",
                           comments=[unknown])], NOW)
    assert not result["claims"]
    assert result["exceptions"][0]["kind"] == "unplaceable"


def test_conflicting_route_stamps_fail_closed():
    body = issue(body=SWARM_BUILD)
    comments = [comment("route: project-task-dispatch.yml")]
    assert ac.claim_class_of(body, comments) == (None, None)

def test_watchdog_stamps_cycle_two_escalation_once(monkeypatch):
    import dispatch_watchdog as dw

    monkeypatch.setattr(
        dw.task_ranking, "nearest_wall", lambda _tb, _now: (None, None))
    monkeypatch.setattr(
        dw.task_ranking, "score_dispatch",
        lambda _row: {"score": 100, "components": {}})
    calls = []
    monkeypatch.setattr(
        dw, "_request",
        lambda method, url, token, payload=None:
            calls.append((method, url, payload)) or {})

    first_at = NOW - timedelta(minutes=700)
    second_at = NOW - timedelta(minutes=300)
    first = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=first_at, trigger="escalation")
    second = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=second_at, trigger="escalation")
    release_one_at = first_at + timedelta(minutes=241)
    comments = [
        {"body": first, "created_at": first_at.strftime(TS)},
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=release_one_at, cycle=1),
         "created_at": release_one_at.strftime(TS)},
        comment("Owner diagnostic remains non-conversion", minutes_ago=400),
        {"body": second, "created_at": second_at.strftime(TS)},
    ]
    context = {
        "issue": {
            "number": 77, "body": SWARM_TASK,
            "labels": [{"name": "dispatch-queued"},
                       {"name": "dispatch-claimed"}],
            "user": {"login": "filer"},
        },
        "comments": comments,
        "verdict": {
            "state": "claimed", "action": None, "age_min": 400.0,
            "tier": "BASE", "entry": None,
        },
    }
    gaps = []
    dw._run_auto_claim("owner/repo", "token", NOW, [context], {}, gaps)

    posted = [payload["body"] for method, _url, payload in calls
              if method == "POST" and payload and "body" in payload]
    assert any("LEASE RELEASE" in body and "lease-release-cycle: 2" in body
               for body in posted)
    assert sum("auto-claim-cycle-escalation:v1" in body
               for body in posted) == 1
    assert any(method == "POST" and payload == {
        "labels": ["dispatch-escalated"]
    } for method, _url, payload in calls)
    assert any(row["kind"] == "lease_released" for row in gaps)
    assert any(row["kind"] == "placement_failed" for row in gaps)

    escalation = next(body for body in posted
                      if "auto-claim-cycle-escalation:v1" in body)
    release_two = next(body for body in posted if "LEASE RELEASE" in body)
    context["comments"] = comments + [
        {"body": release_two, "created_at": NOW.strftime(TS)},
        {"body": escalation, "created_at": NOW.strftime(TS)},
    ]
    context["issue"]["labels"] = [{"name": "dispatch-queued"},
                                  {"name": "dispatch-escalated"}]
    context["verdict"] = {
        "state": "escalated", "action": None, "age_min": 500.0,
        "tier": "BASE", "entry": None,
    }
    calls.clear()
    dw._run_auto_claim("owner/repo", "token", NOW, [context], {}, [])
    assert calls == []

def test_stale_claim_label_uses_cleanup_only_after_release_stamp():
    claimed_at = NOW - timedelta(minutes=300)
    claim_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=claimed_at, trigger="escalation")
    released_at = NOW - timedelta(minutes=1)
    release_body = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor",
        now=released_at, cycle=1)
    comments = [
        {"body": claim_body, "created_at": claimed_at.strftime(TS)},
        {"body": release_body, "created_at": released_at.strftime(TS)},
    ]
    stale = cand(state="claimed", comments=comments)
    stale["issue"]["labels"] = [{"name": "dispatch-claimed"}]

    result = ac.plan([stale], NOW)
    assert result["releases"] == [{"issue": 1, "cleanup_only": True}]
    assert result["exceptions"] == []
    assert ac.gap_records(result, NOW) == []


def test_cycle_escalation_label_repair_reuses_existing_stamp():
    first_at = NOW - timedelta(minutes=700)
    second_at = NOW - timedelta(minutes=300)
    first = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=first_at, trigger="escalation")
    release_one_at = first_at + timedelta(minutes=241)
    second = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=second_at, trigger="escalation")
    release_two_at = NOW - timedelta(minutes=1)
    escalation = ac.lease_cycle_escalation_comment(
        issue=1, cycle=2, now=release_two_at)
    comments = [
        {"body": first, "created_at": first_at.strftime(TS)},
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=release_one_at, cycle=1),
         "created_at": release_one_at.strftime(TS)},
        {"body": second, "created_at": second_at.strftime(TS)},
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=release_two_at, cycle=2),
         "created_at": release_two_at.strftime(TS)},
        {"body": escalation, "created_at": release_two_at.strftime(TS)},
    ]
    stale = cand(state="claimed", comments=comments)
    stale["issue"]["labels"] = [{"name": "dispatch-claimed"}]

    result = ac.plan([stale], NOW)
    assert result["releases"] == [{"issue": 1, "cleanup_only": True}]
    assert len(result["exceptions"]) == 1
    assert result["exceptions"][0]["kind"] == "lease-cycle-label-repair"
    assert result["exceptions"][0]["cycle"] == 2
    assert ac.gap_records(result, NOW) == []

def test_watchdog_retries_partial_release_and_label_writes_without_duplicate_comments(
        monkeypatch):
    import dispatch_watchdog as dw

    monkeypatch.setattr(
        dw.task_ranking, "nearest_wall", lambda _tb, _now: (None, None))
    monkeypatch.setattr(
        dw.task_ranking, "score_dispatch",
        lambda _row: {"score": 100, "components": {}})
    calls = []
    monkeypatch.setattr(
        dw, "_request",
        lambda method, url, token, payload=None:
            calls.append((method, url, payload)) or {})

    first_at = NOW - timedelta(minutes=700)
    second_at = NOW - timedelta(minutes=300)
    first = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=first_at, trigger="escalation")
    release_one_at = first_at + timedelta(minutes=241)
    second = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=second_at, trigger="escalation")
    release_two_at = NOW - timedelta(minutes=1)
    release_two = ac.lease_release_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue",
        now=release_two_at, cycle=2)
    escalation = ac.lease_cycle_escalation_comment(
        issue=77, cycle=2, now=release_two_at)
    comments = [
        {"body": first, "created_at": first_at.strftime(TS)},
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=release_one_at, cycle=1),
         "created_at": release_one_at.strftime(TS)},
        {"body": second, "created_at": second_at.strftime(TS)},
        {"body": release_two, "created_at": release_two_at.strftime(TS)},
        {"body": escalation, "created_at": release_two_at.strftime(TS)},
    ]
    context = {
        "issue": {
            "number": 77, "body": SWARM_TASK,
            "labels": [{"name": "dispatch-queued"},
                       {"name": "dispatch-claimed"}],
            "user": {"login": "filer"},
        },
        "comments": comments,
        "verdict": {
            "state": "claimed", "action": None, "age_min": 500.0,
            "tier": "BASE", "entry": None,
        },
    }
    dw._run_auto_claim("owner/repo", "token", NOW, [context], {}, [])
    assert any(method == "DELETE" and url.endswith(
        "/labels/dispatch-claimed") for method, url, _payload in calls)
    assert any(method == "POST" and payload == {
        "labels": ["dispatch-escalated"]
    } for method, _url, payload in calls)
    assert not any(method == "POST" and payload and "body" in payload
                   for method, _url, payload in calls)


def test_watchdog_missing_label_delete_is_idempotent(monkeypatch):
    import io
    import urllib.error
    import dispatch_watchdog as dw

    def missing_resource(request):
        raise urllib.error.HTTPError(
            request.full_url, 404, "Not Found", {},
            io.BytesIO(b"Not Found"))

    monkeypatch.setattr(dw.urllib.request, "urlopen", missing_resource)
    label_url = (
        "https://api.github.com/repos/owner/repo/issues/1/"
        "labels/dispatch-claimed")
    assert dw._request("DELETE", label_url, "token") == {}

    comment_url = (
        "https://api.github.com/repos/owner/repo/issues/1/comments/42")
    try:
        dw._request("DELETE", comment_url, "token")
    except RuntimeError as exc:
        assert "404" in str(exc)
    else:
        raise AssertionError("non-label DELETE 404 must remain an error")
