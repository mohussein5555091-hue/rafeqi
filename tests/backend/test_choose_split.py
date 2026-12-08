"""Choose your split: Profile → "Your program". The choice takes effect from next week; this week never changes."""

import datetime as dt
from dataclasses import replace

from sqlalchemy import select

from app.engine.recovery import recovery_program
from app.engine.training import Adjustments
from app.models import Plan, Profile, TrainingProgram
from engine_fixtures import exercise_catalogue
from test_engine_recovery import BACK, SURGERY, person as recovery_person, recovery
from test_plans import catalogue, onboarded  # noqa: F401  (fixtures)

# The test persona is intermediate, trains 4 days at the gym: Rafeqi's pick is the sample Upper / Lower. The test clock
# starts on Monday 2026-09-28 (week of Saturday 09-26), so a choice made then starts on Saturday 2026-10-03.
AUTO, CHOSEN = "sample_upper_lower", "sample_full_body"
NEXT_WEEK = dt.date(2026, 10, 3)


def program(db, user_id) -> TrainingProgram:
    plan = db.scalar(select(Plan).where(Plan.user_id == user_id, Plan.status == "active"))
    return db.scalar(select(TrainingProgram).where(TrainingProgram.plan_id == plan.id))


def test_the_cards(onboarded):
    c = onboarded.client
    c.post("/api/plan")
    s = c.get("/api/me/program").json()
    assert s["current"]["templateId"] == AUTO and s["choice"] is None and s["pending"] is None
    assert s["automatic"]["id"] == AUTO
    cards = {p["id"]: p for p in s["programs"]}
    assert set(cards) == {AUTO, CHOSEN}
    assert cards[CHOSEN]["days"] == [2, 3] and cards[CHOSEN]["daysPerWeek"] == 3  # the closest to the 4 days they train now
    assert cards[AUTO]["daysPerWeek"] == 4 and cards[AUTO]["sessionMinutes"] % 5 == 0 and cards[AUTO]["sessionMinutes"] > 0
    assert cards[AUTO]["name"]["en"] and cards[AUTO]["name"]["ar"] and cards[AUTO]["advice"] is None  # intermediate: no advice


def test_the_switch_waits_for_next_week(onboarded, db, clock):
    c = onboarded.client
    first = c.post("/api/plan").json()
    s = c.put("/api/me/program", json={"programId": CHOSEN}).json()
    assert s["pending"]["programId"] == CHOSEN and s["pending"]["from"] == NEXT_WEEK.isoformat()
    assert s["pending"]["daysPerWeek"] == 3 and len(s["pending"]["dayNames"]) == 3
    assert s["current"]["templateId"] == AUTO and s["choice"] is None
    # The days follow the split, but this week's sessions are the same ones.
    assert c.get("/api/onboarding").json()["training"]["daysPerWeek"] == 3
    c.get("/api/workouts/week")
    assert program(db, onboarded.id).days_per_week == 4
    assert c.get("/api/plan").json()["id"] == first["id"]
    # A change in the same week (a swapped-out piece of equipment) rebuilds it with the same program and days.
    assert c.put("/api/me/equipment", json={"missing": ["cable"]}).status_code == 200
    again = program(db, onboarded.id)
    assert (again.template_id, again.days_per_week) == (AUTO, 4)
    # Next week the chosen program starts, with the reason.
    clock.advance(days=5)  # Saturday 2026-10-03
    c.get("/api/workouts/week")
    plan = db.scalar(select(Plan).where(Plan.user_id == onboarded.id, Plan.status == "active"))
    tp = program(db, onboarded.id)
    assert (tp.template_id, tp.days_per_week) == (CHOSEN, 3) and plan.trigger == "newWeek"
    user_reason = [r for r in plan.reasons["training"] if r["rule"] == "training.template_choice.user"]
    assert user_reason and "chosen by you on 2026-09-28" in user_reason[0]["en"] and user_reason[0]["ar"] and user_reason[0]["source"]
    s = c.get("/api/me/program").json()
    assert s["choice"] == CHOSEN and s["current"]["templateId"] == CHOSEN and s["pending"] is None
    # It starts at the program's week 1, and stays put the rest of the week.
    assert plan.inputs["program_week"] == 1
    c.get("/api/workouts/week")
    assert db.scalar(select(Plan.id).where(Plan.user_id == onboarded.id, Plan.status == "active")) == plan.id


def test_back_to_rafeqis_pick_is_from_next_week_too(onboarded, db, clock):
    c = onboarded.client
    c.post("/api/plan")
    c.put("/api/me/program", json={"programId": CHOSEN})
    clock.advance(days=5)
    c.get("/api/workouts/week")
    assert program(db, onboarded.id).template_id == CHOSEN
    s = c.put("/api/me/program", json={"programId": None}).json()
    assert s["pending"]["programId"] is None and s["pending"]["name"] == s["automatic"]["name"]
    assert s["current"]["templateId"] == CHOSEN   # this week stays
    c.put("/api/me/equipment", json={"missing": ["cable"]})  # a rebuild in the same week keeps the chosen program
    assert program(db, onboarded.id).template_id == CHOSEN
    clock.advance(days=7)
    c.get("/api/workouts/week")
    s = c.get("/api/me/program").json()
    assert s["choice"] is None and s["pending"] is None and s["current"]["templateId"] in {AUTO, CHOSEN}
    assert program(db, onboarded.id).template_id == s["automatic"]["id"]


def test_choosing_what_is_already_chosen_changes_nothing(onboarded, db):
    c = onboarded.client
    c.post("/api/plan")
    c.put("/api/me/program", json={"programId": CHOSEN})
    since = db.get(Profile, onboarded.id).program_choice_since
    c.put("/api/me/program", json={"programId": CHOSEN})
    db.expire_all()
    assert db.get(Profile, onboarded.id).program_choice_since == since


def test_unknown_program_and_unfinished_onboarding(onboarded, make_user, catalogue):  # noqa: F811
    c = onboarded.client
    r = c.put("/api/me/program", json={"programId": "no_such_program"})
    assert r.status_code == 422 and r.json()["detail"]["error"] == "unknown_program"
    assert c.put("/api/me/program", json={"programId": 5}).status_code == 422
    new = make_user().client
    assert new.get("/api/me/program").status_code == 409 and new.put("/api/me/program", json={"programId": CHOSEN}).status_code == 409


def test_the_books_advice_shows_for_a_beginner_choosing_a_harder_program(onboarded):
    c = onboarded.client
    c.put("/api/onboarding/training", json={"experience": "beginner", "daysPerWeek": 3, "sessionMinutes": 60, "location": "gym", "dailyActivity": "onFeet"})
    cards = {p["id"]: p for p in c.get("/api/me/program").json()["programs"]}
    assert cards[AUTO]["advice"]["en"] and cards[AUTO]["advice"]["ar"] and cards[CHOSEN]["advice"] is None
    assert c.put("/api/me/program", json={"programId": AUTO}).status_code == 200  # it informs, it doesn't block


def test_a_choice_is_private(onboarded, make_user, catalogue):  # noqa: F811
    from test_onboarding import answer_all

    other = make_user()
    answer_all(other.client)
    other.client.post("/api/onboarding/complete")
    onboarded.client.put("/api/me/program", json={"programId": CHOSEN})
    s = other.client.get("/api/me/program").json()
    assert s["pending"] is None and s["choice"] is None
    assert other.client.get("/api/onboarding").json()["training"]["daysPerWeek"] == 4


def test_recovery_stages_r0_to_r2_ignore_the_choice():
    cat = exercise_catalogue()
    p = replace(recovery_person(), program_choice=CHOSEN, program_choice_on=dt.date(2026, 11, 1))
    plan = recovery_program(replace(p, recovery=recovery("R2")), cat, 0, SURGERY, Adjustments())
    assert plan.template_id == "sample_upper_lower"  # Rafeqi's own pick, whatever they chose
    assert not any(r.rule == "training.template_choice.user" for r in plan.reasons)


def test_the_why_page_shows_the_choice_with_its_rule(onboarded, clock):
    c = onboarded.client
    c.post("/api/plan")
    c.put("/api/me/program", json={"programId": CHOSEN})
    # Build the week it starts in (the check-in and "regenerate" plan the week they are made in; next week's plan is
    # built by the first screen that asks, so ask on that Saturday).
    clock.advance(days=5)
    c.get("/api/workouts/week")
    why = c.get("/api/plan/why").json()
    mine = [d for g in why["groups"] for d in g["decisions"] if d["rule"] == "training.template_choice.user"]
    assert mine and mine[0]["group"] == "program" and mine[0]["summary"]["ar"]
    assert {"key": "program_choice", "value": CHOSEN} in mine[0]["answers"]


def test_a_max_reps_exercise_does_not_break_the_workout_week(onboarded, db):
    """The Upper/Lower program writes pull-ups as "max" reps; the week, Home and the session must still load."""
    from app.models import ProgramExercise
    onboarded.client.post("/api/plan")
    assert onboarded.client.get("/api/workouts/week").status_code == 200
    pe = db.scalars(select(ProgramExercise).where(ProgramExercise.user_id == onboarded.id)).first()
    pe.reps = "max"
    db.commit()
    week = onboarded.client.get("/api/workouts/week")
    assert week.status_code == 200
    shown = [e for s in week.json()["sessions"] for e in s.get("exercises", []) if e["reps"] == "max"]
    assert shown and all(e["target"]["reason"] == "start" for e in shown)
