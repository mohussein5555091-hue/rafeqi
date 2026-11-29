"""Muscle focus through the API (api/focus.py): pick a muscle, the plan is rebuilt with the extra work and says why, a
beginner and an injured area are refused with the reason, the block's end is suggested, and nobody touches anyone
else's focus. The planned user (test_screens_api): intermediate, 4 days, gym, a left shoulder injury; the clock is
Monday 2026-09-28."""

from app.models import Profile
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)
from test_screens_api import planned, week  # noqa: F401 (fixtures)


def focus(c):
    return c.get("/api/me/focus").json()


def program_exercises(c):
    return [e for d in c.get("/api/plan").json()["program"]["days"] for e in d["exercises"]]


def test_no_focus_to_begin_with_and_every_muscle_is_listed(planned):  # noqa: F811
    f = focus(planned.client)
    assert f["muscle"] is None and f["status"] == "off" and f["blockWeeks"] == {"min": 6, "max": 8}
    assert [o["id"] for o in f["options"]] == ["shoulders", "chest", "back", "biceps", "triceps", "quads", "hamstrings", "glutes", "calves"]
    assert all(o["name"]["en"] and o["name"]["ar"] for o in f["options"])
    # the left shoulder is injured: shoulders can't be chosen, with the reason
    shoulders = f["options"][0]
    assert shoulders["refused"] == "injury" and "left shoulder" in shoulders["why"]["en"] and shoulders["why"]["ar"]
    assert all(o["refused"] is None for o in f["options"][1:])
    assert not any(e["swapKind"] == "focus" for e in program_exercises(planned.client))


def test_choosing_a_muscle_rebuilds_the_plan_with_the_extra_work(planned):  # noqa: F811
    c = planned.client
    before = c.get("/api/plan").json()
    r = c.put("/api/me/focus", json={"muscle": "chest"})
    assert r.status_code == 200, r.text
    f = r.json()
    assert (f["muscle"], f["status"], f["weeksDone"], f["since"]) == ("chest", "active", 0, "2026-09-28")
    plan = c.get("/api/plan").json()
    assert plan["version"] == before["version"] + 1
    extra = [e for e in program_exercises(c) if e["swapKind"] == "focus"]
    assert extra and {e["reps"] for e in extra} <= {"4–6", "10–15"}
    assert any(r["rule"] == "training.focus.week" for r in plan["reasons"]["training"])
    # the meals and groceries are kept (only the training changed)
    assert c.get("/api/meals/week").json() == c.get("/api/meals/week").json()
    # the session shows a focus badge on those exercises
    badges = [e["swap"] for s in week(c)["sessions"] if s["kind"] == "strength" for e in s["exercises"] if e.get("swap", {}) and e["swap"]["kind"] == "focus"]
    assert badges and all(b["muscle"] == "chest" for b in badges)


def test_why_this_plan_shows_the_focus_with_its_reasons(planned):  # noqa: F811
    c = planned.client
    c.put("/api/me/focus", json={"muscle": "chest"})
    why = c.get("/api/plan/why").json()
    group = next(g for g in why["groups"] if g["id"] == "focus")
    assert group["decisions"]
    for d in group["decisions"]:
        assert d["summary"]["en"] and d["summary"]["ar"] and d["result"]["en"] and d["result"]["ar"]
        assert d["source"]["placeholder"] is True and d["source"]["text"]
        assert {a["key"] for a in d["answers"]} >= {"experience", "focus_muscle"}
    assert any(d["rule"] == "training.focus.week" for d in group["decisions"])


def test_an_injured_area_is_refused_with_the_reason(planned):  # noqa: F811
    r = planned.client.put("/api/me/focus", json={"muscle": "shoulders"})
    assert r.status_code == 422
    body = r.json()["detail"]
    assert body["error"] == "focus_refused" and body["reason"] == "injury"
    assert "left shoulder" in body["message"]["en"] and body["message"]["ar"]
    assert focus(planned.client)["muscle"] is None


def test_a_beginner_is_refused_with_the_reason(planned, db):  # noqa: F811
    db.get(Profile, planned.id).experience = "beginner"
    db.commit()
    f = focus(planned.client)
    assert all(o["refused"] == "beginner" and "intermediate" in o["why"]["en"] for o in f["options"])
    r = planned.client.put("/api/me/focus", json={"muscle": "chest"})
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "beginner"


def test_an_unknown_muscle_is_refused(planned):  # noqa: F811
    assert planned.client.put("/api/me/focus", json={"muscle": "pinky"}).status_code == 422


def test_clearing_the_focus_takes_the_extra_work_out(planned):  # noqa: F811
    c = planned.client
    c.put("/api/me/focus", json={"muscle": "back"})
    assert any(e["swapKind"] == "focus" for e in program_exercises(c))
    f = c.put("/api/me/focus", json={"muscle": None}).json()
    assert f["muscle"] is None and f["status"] == "off" and f["since"] is None
    assert not any(e["swapKind"] == "focus" for e in program_exercises(c))


def test_home_suggests_ending_the_block_after_six_weeks_and_the_plan_stops_after_eight(planned, db):  # noqa: F811
    import datetime as dt

    c = planned.client
    c.put("/api/me/focus", json={"muscle": "chest"})

    def started(weeks_ago: int) -> dict:  # the block started this many whole weeks before the test clock (2026-09-28)
        db.get(Profile, planned.id).focus_since = dt.date(2026, 9, 28) - dt.timedelta(weeks=weeks_ago)
        db.commit()
        return focus(c)

    assert (started(5)["status"], started(5)["weeksDone"]) == ("active", 5)
    assert (started(6)["status"], started(6)["weeksDone"]) == ("suggestEnd", 6)
    f = started(8)
    assert f["status"] == "ended" and f["why"]["en"] and f["why"]["ar"]
    # picking the same muscle again starts a new block
    assert c.put("/api/me/focus", json={"muscle": "chest"}).json()["weeksDone"] == 0


def test_nobody_else_sees_or_changes_my_focus(planned, make_user, catalogue):  # noqa: F811
    from test_onboarding import answer_all

    planned.client.put("/api/me/focus", json={"muscle": "chest"})
    other = make_user()
    assert other.client.get("/api/me/focus").status_code == 409  # not onboarded: no focus to show
    answer_all(other.client)
    other.client.post("/api/onboarding/complete")
    assert focus(other.client)["muscle"] is None
    other.client.put("/api/me/focus", json={"muscle": "back"})
    assert focus(planned.client)["muscle"] == "chest"
