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


def test_latest_lease_wins_and_three_release_cycles_hold_reclaim():
    first_at = NOW - timedelta(minutes=500)
    second_at = NOW - timedelta(minutes=100)
    first = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=first_at, trigger="escalation")
    second = ac.auto_claim_comment(
        claim_class="seat-queue", claimant="qdesk-seat-queue", rank=1,
        score=10, now=second_at, trigger="escalation")
    comments = [
        {"body": first, "created_at": first_at.strftime(TS)},
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=first_at + timedelta(minutes=241)),
         "created_at": (first_at + timedelta(minutes=241)).strftime(TS)},
        {"body": second, "created_at": second_at.strftime(TS)},
    ]
    lease = ac.lease_of(comments)
    assert lease[2] == second_at + timedelta(minutes=240)

    comments.extend([
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=NOW - timedelta(minutes=60)),
         "created_at": (NOW - timedelta(minutes=60)).strftime(TS)},
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=NOW - timedelta(minutes=30)),
         "created_at": (NOW - timedelta(minutes=30)).strftime(TS)},
        {"body": ac.lease_release_comment(
            claim_class="seat-queue", claimant="qdesk-seat-queue",
            now=NOW - timedelta(minutes=10)),
         "created_at": (NOW - timedelta(minutes=10)).strftime(TS)},
    ])
    assert ac.consecutive_lease_releases(comments) == 4
    held = cand(body=SWARM_TASK, comments=comments,
                state="escalated", action=None)
    result = ac.plan([held], NOW)
    assert not result["claims"]
    assert result["exceptions"][0]["kind"] == "lease-cycle-limit"


def test_lease_release_only_when_expired_and_idle():
    claimed_at = NOW - timedelta(minutes=300)
    claim_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=claimed_at, trigger="escalation")
    comments = [{"body": claim_body, "created_at": claimed_at.strftime(TS)}]
    c = cand(state="claimed", comments=comments,
             claim={"at_dt": claimed_at})
    plan = ac.plan([c], NOW)
    assert len(plan["releases"]) == 1  # lease 120m expired, no activity
    active = comments + [comment("PR opened", minutes_ago=30)]
    c2 = cand(state="claimed", comments=active, claim={"at_dt": claimed_at})
    assert not ac.plan([c2], NOW)["releases"]  # execution activity holds it
    fresh_at = NOW - timedelta(minutes=30)
    fresh_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=fresh_at, trigger="escalation")
    fresh = cand(state="claimed",
                 comments=[{"body": fresh_body,
                            "created_at": fresh_at.strftime(TS)}],
                 claim={"at_dt": fresh_at})
    assert not ac.plan([fresh], NOW)["releases"]  # lease not yet expired
    manual = cand(state="claimed",
                  comments=[comment("PRODUCER CLAIM — pickup", minutes_ago=300)],
                  claim={"at_dt": claimed_at})
    assert not ac.plan([manual], NOW)["releases"]  # manual claims: no lease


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


def test_lease_of_uses_latest_claim_and_closes_released_lease():
    old_at = NOW - timedelta(minutes=300)
    old_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=old_at, trigger="escalation")
    release_at = NOW - timedelta(minutes=170)
    release_body = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor",
        now=release_at, claim_at=old_at.strftime(TS))
    history = [
        {"body": old_body, "created_at": old_at.strftime(TS)},
        {"body": release_body, "created_at": release_at.strftime(TS)},
    ]
    assert ac.lease_of(history) is None
    released = cand(state="claimed", comments=history,
                    claim={"at_dt": old_at})
    assert ac.plan([released], NOW)["releases"] == []

    new_at = NOW - timedelta(minutes=30)
    new_body = ac.auto_claim_comment(
        claim_class="executor", claimant="dispatch-executor", rank=1,
        score=10, now=new_at, trigger="escalation")
    history.append({"body": new_body, "created_at": new_at.strftime(TS)})
    lease = ac.lease_of(history)
    assert lease == (
        "executor", "dispatch-executor",
        new_at + timedelta(minutes=120), new_at.strftime(TS),
    )
    stale_release = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor",
        now=NOW, claim_at=old_at.strftime(TS))
    history.append({"body": stale_release, "created_at": NOW.strftime(TS)})
    assert ac.lease_of(history) == lease  # correlated old release cannot close a new lease
    legacy_release = ac.lease_release_comment(
        claim_class="executor", claimant="dispatch-executor", now=NOW)
    history.append({"body": legacy_release, "created_at": NOW.strftime(TS)})
    assert ac.lease_of(history) == lease  # late legacy release predates new expiry
    malformed_release = {
        "body": ac.LEASE_RELEASE_MARKER,
        "created_at": NOW.strftime(TS),
    }
    history.append(malformed_release)
    assert ac.lease_of(history) == lease  # malformed receipt remains audit-only

    history.append(comment("PRODUCER CLAIM — manual pickup", minutes_ago=0))
    assert ac.lease_of(history) is None
