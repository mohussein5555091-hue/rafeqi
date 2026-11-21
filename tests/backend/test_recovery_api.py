"""Recovery mode through the API (slice 1: path A, lumbar microdiscectomy, R0–R2): setting one up, the plan it makes,
clearing a stage, the warning-sign check and its holds, and what slice 1 refuses.

The test clock is Monday 2026-09-28. The onboarded person (test_plans.onboarded) trains Upper/Lower on Sat, Mon, Wed and
Thu at the gym and has a left-shoulder injury; each test adds the lower-back injury the recovery is attached to.
"""

import datetime as dt

import pytest
from sqlalchemy import select

from app.config import get_settings
from app.engine.rules import load_rules
from app.engine.training import lightest_load
from app.engine.catalogue import exercises_from_db
from app.models import Recovery, RecoveryStageChange, SymptomCheck
from app.vocab import get_vocab
from app.catalogue import read_exercises
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)
from test_screens_api import planned, week  # noqa: F401 (fixtures)

REC = load_rules()["recovery"]
STAGES = REC["stages"]
BACK = {"region": "lowerBack", "side": "none", "type": "postSurgery", "severity": 5, "painfulMovements": [], "restrictions": [],
        "status": "active"}
TODAY = dt.date(2026, 9, 28)
SYMPTOMS = [s["id"] for s in REC["symptoms"]]
EXERCISES = {e["id"]: e for e in read_exercises(get_settings().catalogue_dir / "exercises.yaml", get_vocab())}


def none_of_these(**yes) -> dict:
    """Every warning-sign question answered "no", except the ones given as yes."""
    return {"source": "session", "answers": {s: s in yes for s in SYMPTOMS}}


def add_back(c) -> str:
    r = c.post("/api/injuries", json=BACK)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def body(injury_id: str, **kw) -> dict:
    return {"injuryId": injury_id, "protocol": "lumbar_microdiscectomy", "path": "A", "kind": "surgery",
            "startDate": TODAY.isoformat(), "stage": "R0", "limits": {}, "exclusions": []} | kw


def start(c, **kw) -> dict:
    r = c.post("/api/recovery", json=body(add_back(c), **kw))
    assert r.status_code == 201, r.text
    return r.json()


def recovery(c) -> dict | None:
    r = c.get("/api/recovery")
    assert r.status_code == 200, r.text
    return r.json()["recovery"]


def plan(c) -> dict:
    r = c.get("/api/plan")
    assert r.status_code == 200, r.text
    return r.json()


def program_ids(p: dict) -> list[str]:
    return [e["exerciseId"] for d in p["program"]["days"] for e in d["exercises"]]


def rules_of(p: dict, bucket: str = "training") -> set[str]:
    return {r["rule"] for r in p["reasons"][bucket]}


def today_session(c) -> dict:
    return next(s for s in week(c)["sessions"] if s["date"] == TODAY.isoformat() and s["kind"] != "cardio")


def first_exercise(c, session: dict) -> str:
    return c.get(f"/api/workouts/{session['id']}").json()["exercises"][0]["exerciseId"]


RESULT = {"sets": 2, "reps": 10, "weightKg": 0, "struggled": False}


# ── Setting it up ──

def test_create_recovery_and_r0_plan_has_no_gym(planned):  # noqa: F811
    c = planned.client
    assert recovery(c) is None
    inj = add_back(c)
    before = plan(c)
    r = c.post("/api/recovery", json=body(inj))
    assert r.status_code == 201, r.text
    out = r.json()
    assert (out["stage"], out["status"], out["path"], out["hold"]) == ("R0", "active", "A", None)
    assert out["stageName"] == STAGES["R0"]["name"] and out["typical"] == STAGES["R0"]["typical"]
    assert out["walkingMinutes"] == STAGES["R0"]["walking"]["start_min"]
    assert out["allowed"] == STAGES["R0"]["allowed"] and out["notYet"] == STAGES["R0"]["not_yet"]
    assert out["next"] == {"stage": "R1", "waitingFor": "clearance"}
    assert out["history"] == [] and "123" in out["messages"]["emergency"]["en"]
    assert out["messages"]["typical_label"] == REC["messages"]["typical_label"]
    assert recovery(c) == out

    p = plan(c)
    assert p["version"] == before["version"] + 1 and p["trigger"] == "recovery"
    assert p["program"]["templateId"] == "recovery_R0"
    days = p["program"]["days"]
    assert len(days) == 7 and set(program_ids(p)) <= set(STAGES["R0"]["rehab"])  # gentle moves only, every day
    assert all(e["startWeightKg"] == 0 and e["rpe"] == 0 for d in days for e in d["exercises"])
    assert "recovery.stages.R0" in rules_of(p)
    assert p["calories"] == p["maintenanceCalories"]  # no diet while healing
    assert any(r["rule"] == "recovery.nutrition.maintenance" for r in p["reasons"]["calories"])
    # the walk every day
    sessions = p["program"]["cardio"]["sessions"]
    assert len(sessions) == 7 and {s["exerciseId"] for s in sessions} == {"ex_brisk_walk"}
    # the screens still work, and "Why this plan" explains the stage
    assert week(c)["sessions"]
    why = c.get("/api/plan/why")
    assert why.status_code == 200 and "recovery.stages.R0" in why.text
    # the same injury (or any other) can't get a second unfinished recovery
    r = c.post("/api/recovery", json=body(out["injuryId"]))
    assert r.status_code == 409 and r.json()["detail"] == "recovery_exists"


def test_recovery_needs_your_own_open_back_injury(planned):  # noqa: F811
    c = planned.client
    assert c.post("/api/recovery", json=body("not-an-injury")).status_code == 404
    shoulder = next(i["id"] for i in c.get("/api/injuries").json() if i["region"] == "shoulderL")
    r = c.post("/api/recovery", json=body(shoulder))
    assert r.status_code == 422 and r.json()["detail"]["error"] == "wrong_region"
    assert recovery(c) is None


def test_planned_recovery_switches_on_the_surgery_date(planned, clock):  # noqa: F811
    c = planned.client
    surgery = TODAY + dt.timedelta(days=3)  # Thursday
    out = start(c, startDate=surgery.isoformat())
    assert out["status"] == "planned" and out["stage"] == "R0"
    # a planned recovery can be edited
    assert c.put(f"/api/recovery/{out['id']}", json={"limits": {"maxLiftKg": 2}, "startDate": surgery.isoformat()}).status_code == 200
    before = plan(c)  # the normal plan runs until that date
    assert not before["program"]["templateId"].startswith("recovery_")
    assert any(e["startWeightKg"] > 0 for d in before["program"]["days"] for e in d["exercises"])
    clock.at = dt.datetime(2026, 9, 30, 23, 0, tzinfo=dt.UTC)  # the evening before
    week(c)
    assert plan(c)["version"] == before["version"]  # nothing rebuilds before the date
    assert recovery(c)["status"] == "planned"

    clock.at = dt.datetime(2026, 10, 1, 9, 0, tzinfo=dt.UTC)  # the surgery date
    w = week(c)  # the first screen that asks rebuilds the current week in place
    p = plan(c)
    assert p["version"] == before["version"] + 1 and p["program"]["templateId"] == "recovery_R0"
    assert {s["day"] for s in w["sessions"] if s["kind"] != "cardio"} == {"sat", "sun", "mon", "tue", "wed", "thu", "fri"}
    assert set(program_ids(p)) <= set(STAGES["R0"]["rehab"])
    assert recovery(c)["status"] == "active"
    assert plan(c)["version"] == p["version"]  # once


def test_editing_limits_and_date_rebuilds(planned):  # noqa: F811
    c = planned.client
    out = start(c)
    r = c.put(f"/api/recovery/{out['id']}", json={"limits": {"maxLiftKg": 3, "walkingMinPerDay": 25, "noBendingUntil": "2026-11-09"},
                                                   "startDate": TODAY.isoformat()})
    assert r.status_code == 200, r.text
    got = r.json()
    assert got["limits"] == {"maxLiftKg": 3, "walkingMinPerDay": 25, "noBendingUntil": "2026-11-09"}
    assert got["walkingMinutes"] == 25
    p = plan(c)
    assert "recovery.limits.max_lift_kg" in rules_of(p) and "recovery.limits.walking_min_per_day" in rules_of(p, "cardio")
    assert {s["minutes"] for s in p["program"]["cardio"]["sessions"]} == {25}
    assert c.put(f"/api/recovery/{out['id']}", json={"limits": {"maxLiftKg": -1}, "startDate": TODAY.isoformat()}).status_code == 422
    assert c.put(f"/api/recovery/{out['id']}", json={"limits": {"maxLiftKg": 3, "surgeonSays": "x"},
                                                      "startDate": TODAY.isoformat()}).status_code == 422


# ── Clearing a stage ──

def test_clear_moves_r0_r1_r2_then_coming_soon(planned, db):  # noqa: F811
    c = planned.client
    rid = start(c)["id"]
    assert c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "friend", "fromStage": "R0"}).status_code == 422

    r = c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "surgeon", "fromStage": "R0"})
    assert r.status_code == 200, r.text
    assert r.json()["stage"] == "R1" and r.json()["next"] == {"stage": "R2", "waitingFor": "clearance"}
    p = plan(c)
    assert p["program"]["templateId"] == "recovery_R1" and set(program_ids(p)) <= set(STAGES["R1"]["rehab"])
    assert p["calories"] == p["maintenanceCalories"]

    out = c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "physio", "fromStage": "R1"}).json()
    assert out["stage"] == "R2" and out["next"] == {"stage": None, "waitingFor": "coming_soon"}
    assert [(h["from"], h["to"], h["why"], h["clearedBy"]) for h in out["history"]] == [
        ("R0", "R1", "clearance", "surgeon"), ("R1", "R2", "clearance", "physio")]
    p = plan(c)
    assert "recovery.stages.R2" in rules_of(p) and not p["program"]["templateId"].startswith("recovery_")
    cat = exercises_from_db(db)
    for d in p["program"]["days"]:
        assert d["exercises"]  # never an empty day
        for e in d["exercises"]:
            ex = cat[e["exerciseId"]]
            assert lightest_load(ex) <= STAGES["R2"]["max_lift_kg"], ex.id
            assert not set(ex.spine_loads) & {"flexionLoaded", "rotation", "axialLoad", "extensionLoaded"}, ex.id
    assert p["calories"] < p["maintenanceCalories"]  # losing fat again from R2

    r = c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "surgeon", "fromStage": "R2"})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "coming_soon"
    assert r.json()["detail"]["message"] == REC["messages"]["coming_soon"]
    assert recovery(c)["stage"] == "R2"
    rows = db.scalars(select(RecoveryStageChange).where(RecoveryStageChange.recovery_id == rid)).all()
    assert len(rows) == 2


# ── The warning-sign check and its holds ──

def test_emergency_locks_until_seen_doctor(planned, make_user, client_factory, db):  # noqa: F811
    c = planned.client
    rid = start(c)["id"]
    s = today_session(c)
    ex = first_exercise(c, s)

    r = c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these(bladder_bowel=True))
    assert r.status_code == 200, r.text
    assert r.json()["result"] == "emergency" and r.json()["message"] == REC["messages"]["emergency"]
    p = plan(c)
    assert p["program"]["days"] == [] and not (p["program"]["cardio"] or {}).get("sessions")
    assert "recovery.stages.R0.hold" in rules_of(p)

    def locked(client) -> None:
        r = client.put(f"/api/workouts/{s['id']}/exercises/{ex}", json=RESULT)
        assert r.status_code == 409 and r.json()["detail"] == "recovery_locked"
        assert client.post(f"/api/workouts/{s['id']}/finish", json={"effort": 3}).json()["detail"] == "recovery_locked"
        r = client.put("/api/cardio/mon", json={"minutes": 10})
        assert r.status_code == 409 and r.json()["detail"] == "recovery_locked"

    locked(c)
    # A second check the same day with nothing wrong doesn't lift it.
    r = c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these())
    assert r.json()["result"] == "ok" and recovery(c)["hold"] == "emergency"
    locked(c)
    # Nor does a new session (log in again on another device).
    other = client_factory()
    assert other.post("/api/auth/login", json={"email": planned.email, "password": planned.password}).status_code == 200
    locked(other)
    # Clearing a stage, or "I contacted them", isn't enough.
    assert c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "surgeon", "fromStage": "R0"}).json()["detail"] == "hold"
    r = c.post(f"/api/recovery/{rid}/hold/resolve", json={"tick": "contacted"})
    assert r.status_code == 409 and r.json()["detail"] == "needs_seen_doctor"
    assert recovery(c)["hold"] == "emergency"

    r = c.post(f"/api/recovery/{rid}/hold/resolve", json={"tick": "seenDoctor"})
    assert r.status_code == 200 and r.json()["hold"] is None and r.json()["stage"] == "R0"  # path A keeps its stage
    p = plan(c)
    assert len(p["program"]["days"]) == 7
    s = today_session(c)
    assert c.put(f"/api/workouts/{s['id']}/exercises/{first_exercise(c, s)}", json=RESULT).status_code == 204
    db.expire_all()
    checks = db.scalars(select(SymptomCheck).where(SymptomCheck.recovery_id == rid).order_by(SymptomCheck.result)).all()
    assert [(x.result, x.resolved_at is not None) for x in checks] == [("emergency", True), ("ok", False)]
    assert c.post(f"/api/recovery/{rid}/hold/resolve", json={"tick": "seenDoctor"}).json()["detail"] == "no_hold"


def test_urgent_allows_walking_only_until_contacted(planned):  # noqa: F811
    c = planned.client
    rid = start(c)["id"]
    s = today_session(c)
    ex = first_exercise(c, s)
    r = c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these(fever_or_wound=True))
    assert r.json() == {"result": "urgent", "message": REC["messages"]["urgent"], "hold": "urgent"}
    p = plan(c)
    assert p["program"]["days"] == [] and len(p["program"]["cardio"]["sessions"]) == 7
    assert c.put("/api/cardio/mon", json={"minutes": 10}).status_code == 204  # walking is fine
    r = c.put(f"/api/workouts/{s['id']}/exercises/{ex}", json=RESULT)
    assert r.status_code == 409 and r.json()["detail"] == "recovery_locked"
    assert c.post(f"/api/workouts/{s['id']}/finish", json={"effort": 3}).status_code == 409
    out = c.post(f"/api/recovery/{rid}/hold/resolve", json={"tick": "contacted"})
    assert out.status_code == 200 and out.json()["hold"] is None
    assert len(plan(c)["program"]["days"]) == 7
    s = today_session(c)
    assert c.put(f"/api/workouts/{s['id']}/exercises/{first_exercise(c, s)}", json=RESULT).status_code == 204


def test_holds_only_get_worse_until_resolved(planned):  # noqa: F811
    c = planned.client
    rid = start(c)["id"]
    c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these(chest_or_breath=True))
    assert c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these(calf=True)).json()["hold"] == "emergency"
    assert recovery(c)["hold"] == "emergency"


def test_symptom_check_needs_every_question(planned):  # noqa: F811
    c = planned.client
    rid = start(c)["id"]
    some = {"source": "session", "answers": {"fever_or_wound": False}}
    assert c.post(f"/api/recovery/{rid}/symptoms", json=some).status_code == 422
    unknown = none_of_these()
    unknown["answers"]["made_up"] = False
    assert c.post(f"/api/recovery/{rid}/symptoms", json=unknown).status_code == 422
    assert c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these() | {"source": "chat"}).status_code == 422


# ── Ending it ──

def test_deleting_the_injury_ends_the_recovery(planned, db):  # noqa: F811
    c = planned.client
    out = start(c)
    assert plan(c)["program"]["templateId"] == "recovery_R0"
    assert c.delete(f"/api/injuries/{out['injuryId']}").status_code == 204
    assert recovery(c) is None
    db.expire_all()
    assert db.scalars(select(Recovery).where(Recovery.user_id == planned.id)).all() == []
    p = plan(c)
    assert not p["program"]["templateId"].startswith("recovery_")
    assert any(e["startWeightKg"] > 0 for d in p["program"]["days"] for e in d["exercises"])
    assert p["calories"] < p["maintenanceCalories"]  # the goal is back
    week(c)  # and nothing rebuilds it again


@pytest.mark.parametrize("sign, hold", [("bladder_bowel", "emergency"), ("fever_or_wound", "urgent")])
def test_deleting_the_injury_is_refused_while_a_hold_is_open(planned, db, sign, hold):  # noqa: F811
    c = planned.client
    out = start(c)
    c.post(f"/api/recovery/{out['id']}/symptoms", json=none_of_these(**{sign: True}))
    version = plan(c)["version"]
    r = c.delete(f"/api/injuries/{out['injuryId']}")
    assert r.status_code == 409 and r.json()["detail"] == "recovery_locked"
    db.expire_all()
    assert db.scalar(select(Recovery).where(Recovery.id == out["id"])).hold == hold  # nothing deleted
    assert len(db.scalars(select(SymptomCheck).where(SymptomCheck.recovery_id == out["id"])).all()) == 1
    assert recovery(c)["hold"] == hold and plan(c)["version"] == version
    assert plan(c)["program"]["days"] == []
    # once resolved, the injury can go (and the recovery with it)
    c.post(f"/api/recovery/{out['id']}/hold/resolve", json={"tick": "seenDoctor"})
    assert c.delete(f"/api/injuries/{out['injuryId']}").status_code == 204
    assert recovery(c) is None


@pytest.mark.parametrize("sign", ["bladder_bowel", "fever_or_wound"])
def test_editing_the_recovery_is_refused_while_a_hold_is_open(planned, sign):  # noqa: F811
    c = planned.client
    out = start(c)
    c.post(f"/api/recovery/{out['id']}/symptoms", json=none_of_these(**{sign: True}))
    later = (TODAY + dt.timedelta(days=30)).isoformat()
    r = c.put(f"/api/recovery/{out['id']}", json={"limits": {}, "startDate": later})
    assert r.status_code == 409 and r.json()["detail"] == "recovery_locked"
    got = recovery(c)
    assert (got["status"], got["startDate"]) == ("active", TODAY.isoformat())
    assert plan(c)["program"]["days"] == []


def test_a_hold_keeps_the_hold_plan_even_if_the_date_moves_ahead(planned, db):  # noqa: F811
    """Defence in depth: should a held recovery ever end up planned with a future date, the plan is still the hold plan."""
    c = planned.client
    out = start(c)
    c.post(f"/api/recovery/{out['id']}/symptoms", json=none_of_these(fever_or_wound=True))
    row = db.scalar(select(Recovery).where(Recovery.id == out["id"]))
    row.start_date, row.status = TODAY + dt.timedelta(days=30), "planned"
    db.commit()
    c.post("/api/plan")  # a full rebuild from the answers
    p = plan(c)
    assert p["program"]["days"] == [] and {s["exerciseId"] for s in p["program"]["cardio"]["sessions"]} == {"ex_brisk_walk"}
    assert p["calories"] == p["maintenanceCalories"]
    assert c.put("/api/cardio/mon", json={"minutes": 10}).status_code == 204  # walking only


# ── What slice 1 refuses ──

def test_path_b_generic_exclusions_refused_in_slice_1(planned):  # noqa: F811
    c = planned.client
    inj = add_back(c)
    soon = REC["messages"]["coming_soon"]
    for kw in ({"path": "B"}, {"protocol": "generic"}, {"stage": "R3"}, {"stage": "R4"}, {"kind": "injury"}):
        r = c.post("/api/recovery", json=body(inj, **kw))
        assert r.status_code == 422, kw
        assert r.json()["detail"] == {"error": "coming_soon", "message": soon}, kw
    for kw in ({"path": "C"}, {"stage": "R9"}, {"protocol": "knee"}, {"exclusions": ["made_up"]}, {"kind": "x"}):
        assert c.post("/api/recovery", json=body(inj, **kw)).status_code == 422, kw
    # a stage after R0 can't start before the surgery
    later = (TODAY + dt.timedelta(days=5)).isoformat()
    r = c.post("/api/recovery", json=body(inj, stage="R1", startDate=later))
    assert r.status_code == 422 and r.json()["detail"]["error"] == "stage_before_surgery"
    assert recovery(c) is None


def test_starting_at_r1_is_logged_as_user_set(planned):  # noqa: F811
    c = planned.client
    out = start(c, stage="R1", startDate=(TODAY - dt.timedelta(days=20)).isoformat())
    assert out["stage"] == "R1" and out["stageSince"] == TODAY.isoformat()
    assert [(h["from"], h["to"], h["why"], h["clearedBy"]) for h in out["history"]] == [("R0", "R1", "user_set", None)]


# ── Swaps during a recovery ──

def test_r0_alternatives_are_only_rehab_moves(planned):  # noqa: F811
    c = planned.client
    start(c)
    s = today_session(c)
    ex = first_exercise(c, s)
    r = c.get(f"/api/workouts/{s['id']}/exercises/{ex}/alternatives", params={"reason": "cantDo"})
    assert r.status_code == 200, r.text
    alts = [a["exerciseId"] for a in r.json()]
    # only the stage's gentle moves (today's session already has all of them, so there's nothing else to offer)
    assert set(alts) <= set(STAGES["R0"]["rehab"]) and ex not in alts
    assert all(a["target"]["weightKg"] == 0 for a in r.json())
    for to in ("ex_cs_row", "ex_bridge_gentle"):  # a gym lift, and a gentle move of a later stage
        r = c.post(f"/api/workouts/{s['id']}/exercises/{ex}/swap", json={"toExerciseId": to, "reason": "cantDo", "scope": "today"})
        assert r.status_code == 422 and r.json()["detail"] == "not_an_alternative", to


def test_r2_swaps_never_offer_an_excluded_or_over_cap_lift(planned, db):  # noqa: F811
    c = planned.client
    start(c, stage="R2", startDate=(TODAY - dt.timedelta(days=50)).isoformat(), limits={"maxLiftKg": 8})
    cat = exercises_from_db(db)
    s = today_session(c)
    workout = c.get(f"/api/workouts/{s['id']}").json()
    offered = 0
    for e in workout["exercises"]:
        if e["exerciseId"] in STAGES["R1"]["rehab"]:
            continue
        r = c.get(f"/api/workouts/{s['id']}/exercises/{e['exerciseId']}/alternatives", params={"reason": "cantDo"})
        assert r.status_code == 200, r.text
        for a in r.json():
            offered += 1
            x = cat[a["exerciseId"]]
            assert lightest_load(x) <= 8 and not set(x.spine_loads) & {"flexionLoaded", "rotation", "axialLoad", "extensionLoaded"}, x.id
            kg = a["target"].get("weightKg") or 0
            assert kg * (2 if "dumbbells" in x.equipment else 1) <= 8, (x.id, kg)
        # an excluded lift with the same movement is refused
        pattern = cat[e["exerciseId"]].pattern
        bad = next((x for x in cat.values() if x.pattern == pattern and (set(x.spine_loads) & {"flexionLoaded", "axialLoad"} or lightest_load(x) > 8)), None)
        if bad is not None:
            r = c.post(f"/api/workouts/{s['id']}/exercises/{e['exerciseId']}/swap",
                       json={"toExerciseId": bad.id, "reason": "cantDo", "scope": "today"})
            assert r.status_code == 422, bad.id
    assert offered > 0


# ── Only your own ──

def test_another_users_recovery_is_not_found(planned, make_user):  # noqa: F811
    out = start(planned.client)
    rid = out["id"]
    other = make_user().client
    assert other.get("/api/recovery").json() == {"recovery": None}
    # nor can a recovery be put on someone else's injury
    assert other.post("/api/recovery", json=body(out["injuryId"])).status_code == 404
    for method, path, payload in (("PUT", "", {"limits": {}, "startDate": TODAY.isoformat()}), ("POST", "/clear", {"clearedBy": "surgeon", "fromStage": "R0"}),
                                  ("POST", "/symptoms", none_of_these(chest_or_breath=True)), ("POST", "/hold/resolve", {"tick": "seenDoctor"})):
        r = other.request(method, f"/api/recovery/{rid}{path}", json=payload)
        assert r.status_code == 404, (path, r.text)
    out = recovery(planned.client)
    assert out["hold"] is None and out["stage"] == "R0"


def test_recovery_lists_its_questions_and_the_healing_nutrition_tip(planned):  # noqa: F811
    c = planned.client
    out = start(c)
    ids = [q["id"] for q in out["symptomQuestions"]]
    assert ids == SYMPTOMS  # a lumbar recovery: every question applies, in the file's order
    assert all(q["text"]["en"] and q["text"]["ar"] for q in out["symptomQuestions"])
    assert "urgency" not in out["symptomQuestions"][0]  # the screen never prejudges the answer
    assert out["nutritionTip"] == REC["nutrition"]["tip"]  # R0
    assert c.post("/api/recovery/%s/symptoms" % out["id"], json={"source": "session", "answers": {i: False for i in ids}}).status_code == 200
    assert c.post(f"/api/recovery/{out['id']}/clear", json={"clearedBy": "surgeon", "fromStage": "R0"}).json()["nutritionTip"] == REC["nutrition"]["tip"]  # R1
    assert c.post(f"/api/recovery/{out['id']}/clear", json={"clearedBy": "surgeon", "fromStage": "R1"}).json()["nutritionTip"] is None  # R2


def test_an_all_clear_check_keeps_the_week_and_its_workout_ids(planned):  # noqa: F811
    """Found by the browser test: a check with nothing wrong rebuilt the week, so the session the person had open (and its
    Start button) pointed at an id that no longer existed."""
    c = planned.client
    rid = start(c)["id"]
    before = today_session(c)["id"]
    assert c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these()).json()["result"] == "ok"
    assert today_session(c)["id"] == before
    assert c.get(f"/api/workouts/{before}").status_code == 200
    # A warning sign does change the plan (the hold plan), as before.
    assert c.post(f"/api/recovery/{rid}/symptoms", json=none_of_these(calf=True)).json()["result"] == "urgent"
    assert plan(c)["program"]["days"] == []


# ── The onboarding injuries step (Profile → Injuries) never removes an injury that has a recovery ──

@pytest.mark.parametrize("sign, hold", [("bladder_bowel", "emergency"), ("fever_or_wound", "urgent"), (None, None)])
def test_onboarding_injuries_step_never_removes_an_injury_with_a_recovery(planned, db, sign, hold):  # noqa: F811
    c = planned.client
    out = start(c)
    if sign:
        c.post(f"/api/recovery/{out['id']}/symptoms", json=none_of_these(**{sign: True}))
    before = plan(c)
    others = [{k: i[k] for k in ("region", "side", "type", "severity", "painfulMovements", "restrictions")}
              for i in c.get("/api/onboarding").json()["injuries"] if i["region"] != "lowerBack"]
    r = c.put("/api/onboarding/injuries", json={"injuries": others})
    assert r.status_code == 409 and r.json()["detail"] == "recovery_exists", r.text
    db.expire_all()
    row = db.scalar(select(Recovery).where(Recovery.id == out["id"]))
    assert row is not None and row.hold == hold
    assert len(db.scalars(select(SymptomCheck).where(SymptomCheck.recovery_id == out["id"])).all()) == (1 if sign else 0)
    got = recovery(c)
    assert got["id"] == out["id"] and got["hold"] == hold
    after = plan(c)
    assert after["version"] == before["version"] and after["program"]["templateId"] == before["program"]["templateId"]
    assert all(e["startWeightKg"] <= 1 for d in after["program"]["days"] for e in d["exercises"])
    # keeping the back injury in the list is fine (the step only updates it)
    back = next(i for i in c.get("/api/onboarding").json()["injuries"] if i["region"] == "lowerBack")
    keep = {k: back[k] for k in ("region", "side", "type", "severity", "painfulMovements", "restrictions")}
    assert c.put("/api/onboarding/injuries", json={"injuries": [*others, keep]}).status_code == 200
    assert recovery(c)["id"] == out["id"]


# ── The surgery date can move into the future only before the recovery has started ──

def test_a_started_recovery_cant_move_its_date_into_the_future(planned):  # noqa: F811
    c = planned.client
    out = start(c)  # active R0 since today
    before = plan(c)
    later = (TODAY + dt.timedelta(days=3)).isoformat()
    r = c.put(f"/api/recovery/{out['id']}", json={"limits": {}, "startDate": later})
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["error"] == "already_started"
    assert r.json()["detail"]["message"] == REC["messages"]["already_started"]
    assert set(REC["messages"]["already_started"]) == {"en", "ar"}
    got = recovery(c)
    assert (got["status"], got["startDate"], got["stage"]) == ("active", TODAY.isoformat(), "R0")
    p = plan(c)
    assert p["version"] == before["version"] and p["program"]["templateId"] == "recovery_R0"
    # an earlier date (or the same one) is still fine
    earlier = (TODAY - dt.timedelta(days=2)).isoformat()
    assert c.put(f"/api/recovery/{out['id']}", json={"limits": {}, "startDate": earlier}).status_code == 200


def test_a_planned_recovery_can_still_move_its_date(planned):  # noqa: F811
    c = planned.client
    out = start(c, startDate=(TODAY + dt.timedelta(days=3)).isoformat())
    later = (TODAY + dt.timedelta(days=10)).isoformat()
    r = c.put(f"/api/recovery/{out['id']}", json={"limits": {}, "startDate": later})
    assert r.status_code == 200 and r.json()["status"] == "planned" and r.json()["startDate"] == later


# ── Walking grows each week: the plan follows the card ──

def test_walking_minutes_grow_a_week_later_and_the_week_follows(planned, clock):  # noqa: F811
    c = planned.client
    start(c)  # R0 from today: 10 minutes in its first week, 5 more each week (recovery.yaml)
    w0 = STAGES["R0"]["walking"]
    walks = lambda w: {s["cardio"]["minutes"] for s in w["sessions"] if s.get("cardio")}  # noqa: E731
    assert recovery(c)["walkingMinutes"] == w0["start_min"] and walks(week(c)) == {w0["start_min"]}
    version = plan(c)["version"]
    clock.advance(days=7)
    w = week(c)
    want = w0["start_min"] + w0["step_min_per_week"]
    assert recovery(c)["walkingMinutes"] == want
    assert walks(w) == {want}, w["sessions"]
    p = plan(c)
    assert p["version"] == version + 1 and {s["minutes"] for s in p["program"]["cardio"]["sessions"]} == {want}
    week(c)
    assert plan(c)["version"] == version + 1  # once


# ── A clearance names the stage it moves from: a second tap (or a stale tab) can't skip a stage ──

def test_clear_needs_the_stage_it_moves_from(planned, db):  # noqa: F811
    c = planned.client
    rid = start(c)["id"]
    assert c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "surgeon"}).status_code == 422  # fromStage is required
    first = c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "surgeon", "fromStage": "R0"})
    assert first.status_code == 200 and first.json()["stage"] == "R1"
    again = c.post(f"/api/recovery/{rid}/clear", json={"clearedBy": "surgeon", "fromStage": "R0"})  # the double tap
    assert again.status_code == 409 and again.json()["detail"] == "stage_changed"
    got = recovery(c)
    assert got["stage"] == "R1" and len(got["history"]) == 1
    db.expire_all()
    assert len(db.scalars(select(RecoveryStageChange).where(RecoveryStageChange.recovery_id == rid)).all()) == 1


def test_path_a_accepts_and_stores_the_exclusions_and_still_waits_for_clearance(planned, db):  # noqa: F811
    """Fusion, multi-level, revision, a spinal-fluid leak, infection or weakness before surgery only mean the app must
    never time the stages itself (spec §2). Path A never does: every stage waits for a clearance, so they're accepted
    and stored (for path B later), not refused. Leg weakness before surgery is common in people who need this surgery."""
    from app.models import Recovery
    c = planned.client
    inj = add_back(c)
    r = c.post("/api/recovery", json=body(inj, exclusions=["prior_weakness", "fusion", "prior_weakness"]))
    assert r.status_code == 201, r.text
    row = db.scalar(select(Recovery))
    assert row.exclusions == ["fusion", "prior_weakness"]
    rec = recovery(c)
    assert rec["next"]["waitingFor"] == "clearance"  # never moves on by itself
    assert rec["stage"] == "R0"
