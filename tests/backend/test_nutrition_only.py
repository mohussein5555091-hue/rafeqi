""""Nutrition only" plan mode (docs/superpowers/specs/2026-11-29-nutrition-only-design.md): a plan with no program,
the weekly review and rebuilds without one, the screens' endpoints, and switching modes in Profile."""

import datetime as dt

import pytest
from sqlalchemy import func, select

from app import clock
from app.models import Plan, ProgramDay, TrainingProgram
from app.plans import current_plan, person_for, rebuild_plan, run_weekly_review
from test_nutrition_accuracy import weigh
from test_onboarding import ALL, INJURIES, TRAINING, answer_all, answer_nutrition_only
from test_plans import catalogue, checkin  # noqa: F401  (fixture)
from test_recovery_api import BACK, body as recovery_body

# The nutrition-only check-in: no training, injuries or "days you can train" answers.
NUTRITION_BASE = {"adherence_pct": 90, "hunger": 3, "sleep": 4, "energy": 4, "stress": 2}


@pytest.fixture
def nutrition_user(make_user, catalogue):  # noqa: F811
    u = make_user()
    answer_nutrition_only(u.client)
    assert u.client.post("/api/onboarding/complete").status_code == 200
    return u


@pytest.fixture
def planned(nutrition_user):
    r = nutrition_user.client.post("/api/plan")
    assert r.status_code == 200, r.text
    return nutrition_user


def programs(db, user_id) -> int:
    return db.scalar(select(func.count()).select_from(TrainingProgram).where(TrainingProgram.user_id == user_id))


# ── Plan generation ──

def test_plan_without_a_program(planned, db):
    plan = planned.client.get("/api/plan").json()
    assert plan["program"] is None and programs(db, planned.id) == 0
    assert "training" not in plan["reasons"] and "cardio" not in plan["reasons"]
    assert {"calories", "protein", "fat", "carbs", "water", "meals"} <= set(plan["reasons"])
    assert plan["reasons"]["calories"][1]["rule"] == "nutrition.activity_standard"
    assert plan["calories"] == plan["maintenanceCalories"]  # goal: maintain
    assert len(plan["meals"]) == 7 * ALL["food"]["mealsPerDay"]
    assert {g["period"] for g in plan["grocery"]} == {"week", "month"}


def test_the_person_has_no_training_answers(planned, db):
    p = person_for(db, planned.id)
    assert p.plan_mode == "nutrition" and p.days_per_week is None and p.experience is None and p.injuries == ()


def test_lose_fat_nutrition_only(make_user, catalogue):  # noqa: F811
    u = make_user()
    answer_nutrition_only(u.client, goal={"planMode": "nutrition", "goal": "loseFat", "pace": "steady"})
    u.client.post("/api/onboarding/complete")
    plan = u.client.post("/api/plan").json()
    assert plan["calories"] < plan["maintenanceCalories"] and plan["program"] is None
    assert any(r["rule"] == "nutrition.goal.loseFat" for r in plan["reasons"]["calories"])


def test_why_this_plan_has_no_training_sections(planned):
    why = planned.client.get("/api/plan/why").json()
    groups = {g["id"] for g in why["groups"]}
    assert groups <= {"calories", "protein", "carbsFat", "water", "meals", "review"}
    assert {"calories", "protein", "meals"} <= groups
    assert why["total"] == sum(len(g["decisions"]) for g in why["groups"]) and why["rules"]["total"] > 0
    activity = next(d for g in why["groups"] for d in g["decisions"] if d["rule"] == "nutrition.activity_standard")
    assert activity["source"]["kind"] == "formula" and activity["answers"] == [{"key": "daily_activity", "value": "sitting"}]


# ── Weekly review and rebuilds without a program ──

def test_weekly_review_without_a_program(planned, db):
    before = current_plan(db, planned.id)
    ci = checkin(db, planned.id, NUTRITION_BASE | {"meals_to_change": [before_recipe(planned)]})
    review = run_weekly_review(db, planned.id, ci.id)
    db.commit()
    after = current_plan(db, planned.id)
    assert after.version == before.version + 1 and after.trigger == "checkin" and programs(db, planned.id) == 0
    assert review.status in ("onTrack", "attention") and not review.red_flag
    assert {c["kind"] for c in review.changes} <= {"calories", "meals"} and any(c["kind"] == "meals" for c in review.changes)
    out = planned.client.get(f"/api/reviews/{review.id}").json()
    assert out["stats"]["sessionsPlanned"] == 0


def before_recipe(u) -> str:
    return u.client.get("/api/plan").json()["meals"][0]["recipeId"]


def test_calories_still_follow_the_weight_trend(planned, db, clock):
    before = current_plan(db, planned.id)
    clock.advance(days=35)
    weigh(db, planned.id, -0.9, 35)  # losing on maintain
    ci = checkin(db, planned.id, NUTRITION_BASE, weights_last=(), weights_this=())
    review = run_weekly_review(db, planned.id, ci.id)
    db.commit()
    assert any(c["kind"] == "calories" for c in review.changes)
    assert current_plan(db, planned.id).calories > before.calories


def test_rebuild_without_a_program(planned, db):
    before = current_plan(db, planned.id)
    after = rebuild_plan(db, planned.id, "injury")
    db.commit()
    assert after.version == before.version + 1 and programs(db, planned.id) == 0
    assert after.calories == before.calories and "training" not in after.reasons


# ── Screens ──

@pytest.mark.parametrize("path", ["/api/workouts/week", "/api/swaps", "/api/me/equipment", "/api/me/focus", "/api/me/program"])
def test_training_endpoints_say_nutrition_only(planned, path):
    r = planned.client.get(path)
    assert r.status_code == 409 and r.json()["detail"] == "nutrition_only"


def test_home_endpoints_work(planned):
    c = planned.client
    for path in ("/api/me", "/api/onboarding", "/api/plan", "/api/meals/day/today", "/api/meals/week", "/api/injuries",
                 "/api/reviews", "/api/weights", "/api/checkins/next", "/api/groceries", "/api/pantry", "/api/progress",
                 "/api/recovery", "/api/checkins/draft"):
        assert c.get(path).status_code == 200, path


def test_injuries_can_be_added_and_the_plan_has_no_program(planned, db):
    c = planned.client
    body = INJURIES["injuries"][0] | {"status": "active"}
    r = c.post("/api/injuries", json=body)
    assert r.status_code == 201 and r.json()["avoided"] == []
    assert c.get(f"/api/injuries/{r.json()['id']}").status_code == 200
    assert c.get("/api/plan").json()["program"] is None and programs(db, planned.id) == 0
    assert c.delete(f"/api/injuries/{r.json()['id']}").status_code == 204


def test_recovery_mode_keeps_its_nutrition_without_a_program(planned, db):
    c = planned.client
    inj = c.post("/api/injuries", json=BACK).json()
    r = c.post("/api/recovery", json=recovery_body(inj["id"]))
    assert r.status_code == 201, r.text
    plan = c.get("/api/plan").json()
    assert plan["program"] is None and programs(db, planned.id) == 0
    assert any(x["rule"] == "recovery.nutrition.maintenance" for x in plan["reasons"]["calories"])
    assert c.get("/api/recovery").json()["recovery"]["stage"] == "R0"


def test_checkin_questions_hide_training_and_injuries(planned):
    qs = planned.client.get("/api/checkins/questions").json()
    assert qs["steps"] == ["body", "nutrition", "life", "note"]
    ids = {q["id"] for q in qs["questions"]}
    assert not ids & {"sessions_done", "difficulty", "soreness", "injury_pain", "sharp_pain", "days_available"}
    assert {"weight_kg", "adherence_pct", "sleep", "note"} <= ids


def test_full_users_still_get_every_question(make_user, catalogue):  # noqa: F811
    u = make_user()
    answer_all(u.client)
    assert u.client.get("/api/checkins/questions").json()["steps"] == ["body", "training", "injuries", "nutrition", "life", "note"]


def test_checkin_with_the_drafts_training_answers_runs_the_review(planned, clock):
    c = planned.client
    clock.advance(days=3)
    draft = c.get("/api/checkins/draft").json()
    assert draft["draft"]["training"]["sessionsPlanned"] == 0
    body = draft["draft"]
    body["body"]["weightKg"] = 87.4
    r = c.post("/api/checkins", json=body)  # the screen still sends its default training answers: they're left out
    assert r.status_code == 201, r.text
    review = c.get(f"/api/reviews/{r.json()['reviewId']}").json()
    assert review["stats"]["sessionsPlanned"] == 0


# ── Switching modes in Profile ──

def test_switch_to_nutrition_only(make_user, catalogue, db):  # noqa: F811
    u = make_user()
    answer_all(u.client)
    u.client.post("/api/onboarding/complete")
    u.client.post("/api/plan")
    assert u.client.put("/api/me/plan-mode", json={"planMode": "nutrition", "goal": "buildMuscle", "pace": "steady"}).status_code == 422
    r = u.client.put("/api/me/plan-mode", json={"planMode": "nutrition", "goal": "maintain", "pace": "steady", "dailyActivity": "active"})
    assert r.status_code == 200, r.text
    assert r.json()["planMode"] == "nutrition" and r.json()["activity"] == {"dailyActivity": "active"}
    plan = u.client.get("/api/plan").json()
    assert plan["program"] is None and plan["trigger"] == "mode" and plan["version"] == 2
    # The training answers are kept for switching back.
    assert u.client.get("/api/onboarding").json()["training"] == TRAINING | {"dailyActivity": "active"}


def test_switch_to_full_asks_training_and_injuries(planned, db):
    c = planned.client
    bad = c.put("/api/me/plan-mode", json={"planMode": "full", "goal": "buildMuscle", "pace": "steady"})
    assert bad.status_code == 422 and "training_and_injuries_needed" in bad.text
    assert c.put("/api/me/plan-mode", json={"planMode": "full", "goal": "maintain", "pace": "steady", "training": TRAINING,
                                            "injuries": []}).status_code == 422
    r = c.put("/api/me/plan-mode", json={"planMode": "full", "goal": "buildMuscle", "pace": "steady", "training": TRAINING,
                                         "injuries": INJURIES["injuries"]})
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["planMode"] == "full" and s["goal"] == {"goal": "buildMuscle", "pace": "steady"} and len(s["injuries"]) == 1
    plan = c.get("/api/plan").json()
    assert plan["program"] and len(plan["program"]["days"]) == TRAINING["daysPerWeek"] and plan["trigger"] == "mode"
    assert c.get("/api/workouts/week").status_code == 200
    versions = db.scalar(select(func.count()).select_from(Plan).where(Plan.user_id == planned.id))
    assert versions == 2 and programs(db, planned.id) == 1


def test_switching_needs_a_finished_questionnaire(make_user):
    r = make_user().client.put("/api/me/plan-mode", json={"planMode": "nutrition", "goal": "maintain", "pace": "steady"})
    assert r.status_code == 409


def test_switching_is_private(planned, make_user, db):
    other = make_user()
    other.client.put("/api/me/plan-mode", json={"planMode": "nutrition", "goal": "maintain", "pace": "steady"})
    assert planned.client.get("/api/onboarding").json()["planMode"] == "nutrition"
    assert db.scalar(select(func.count()).select_from(ProgramDay).where(ProgramDay.user_id == planned.id)) == 0


def test_muscle_focus_cannot_be_set_for_nutrition_only(planned, db):
    r = planned.client.put("/api/me/focus", json={"muscle": "shoulders"})
    assert r.status_code == 409 and r.json()["detail"] == "nutrition_only"
    db.expire_all()
    assert programs(db, planned.id) == 0


def test_program_cannot_be_chosen_for_nutrition_only(planned):
    r = planned.client.put("/api/me/program", json={"programId": None})
    assert r.status_code == 409 and r.json()["detail"] == "nutrition_only"
