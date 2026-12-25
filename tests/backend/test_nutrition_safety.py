"""The three safety problems found in the December 2026 review (data/REVIEW.md Part T):

- T1 kidney disease: the recipes can't go as low as a kidney diet needs, so there is no meal plan at all, only "see a
  kidney dietitian".
- T2 underweight (BMI under 18.5): never a calorie deficit, and "lose fat" can't be chosen.
- T3 health answers changed after onboarding rebuild the plan at once, not at the next "Regenerate".
"""

import datetime as dt
import re
from pathlib import Path

from sqlalchemy import select

from app.engine import nutrition
from app.engine.meals import Targets, plan_week
from app.engine.nutrition import compute_targets
from app.engine.rules import load_rules
from app.engine.types import Health
from app.models import Plan
from app.plans import current_plan
from app.replan import replan_from
from test_engine_meals import FOODS, RECIPES
from test_engine_nutrition import person
from test_onboarding import ABOUT, HEALTH, answer_all
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)

KIDNEY = HEALTH | {"kidneyDisease": True}
THIN = {"sex": "female", "age": 25, "heightCm": 170, "weightKg": 50, "waistCm": None}  # BMI 17.3


def with_plan(make_user, **answers):
    u = make_user()
    answer_all(u.client, **answers)
    assert u.client.post("/api/onboarding/complete").status_code == 200
    assert u.client.post("/api/plan").status_code == 200
    return u


def rules_of(plan: dict, bucket: str) -> set[str]:
    return {r["rule"] for r in plan["reasons"][bucket]}


# ── T1: kidney disease ──

def test_the_meal_planner_plans_nothing_with_kidney_disease():
    p = person(health=Health(kidney_disease=True))
    t = compute_targets(p)
    week = plan_week(dt.date(2026, 9, 26), p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), RECIPES, foods=FOODS)
    assert week.meals == []
    [why] = week.reasons
    assert why.rule == "safety.kidney" and "kidney dietitian" in why.en and "الكلى" in why.ar


def test_a_kidney_disease_plan_has_no_meals_or_groceries_and_says_why(make_user, catalogue):  # noqa: F811
    c = with_plan(make_user, health=KIDNEY).client
    plan = c.get("/api/plan").json()
    assert plan["meals"] == [] and plan["grocery"] == []
    assert plan["program"]["days"]  # the training stays
    day = c.get("/api/meals/day/today").json()
    assert day["meals"] == [] and "kidney dietitian" in day["noMeals"]["en"] and "الكلى" in day["noMeals"]["ar"]
    groceries = c.get("/api/groceries").json()
    assert groceries["items"] == [] and groceries["noMeals"] == day["noMeals"]


def test_other_people_have_no_such_notice(onboarded):  # noqa: F811
    onboarded.client.post("/api/plan")
    assert "noMeals" not in onboarded.client.get("/api/meals/day/today").json()
    assert "noMeals" not in onboarded.client.get("/api/groceries").json()


def test_replanning_meals_never_gives_a_kidney_plan_meals(make_user, catalogue, db):  # noqa: F811
    u = with_plan(make_user, health=KIDNEY)
    assert replan_from(db, u.id, dt.date(2026, 9, 28)) == 0
    assert u.client.get("/api/plan").json()["meals"] == []


def test_a_kidney_plan_can_still_have_its_weekly_review(make_user, catalogue):  # noqa: F811
    c = with_plan(make_user, health=KIDNEY).client
    draft = c.get("/api/checkins/draft").json()
    assert draft["mealOptions"] == []


# ── T2: underweight ──

def test_underweight_is_a_bmi_under_18_5():
    assert nutrition.is_underweight(person(height_cm=170, weight_kg=53.4))  # 18.48
    assert not nutrition.is_underweight(person(height_cm=170, weight_kg=53.5))  # 18.51


def test_an_underweight_person_never_gets_a_deficit():
    t = compute_targets(person(sex="female", age=25, height_cm=170, weight_kg=50, goal="loseFat"))
    assert t.calories == t.maintenance
    [line] = [r for r in t.reasons["calories"] if r.rule == "safety.underweight"]
    assert "17.3" in line.en and "doctor" in line.en and "دكتور" in line.ar


def test_the_weekly_review_can_t_push_an_underweight_person_into_a_deficit():
    t = compute_targets(person(sex="female", age=25, height_cm=170, weight_kg=50), calories_override=1400)
    assert t.calories == t.maintenance


def test_an_underweight_person_can_still_gain():
    t = compute_targets(person(sex="female", age=25, height_cm=170, weight_kg=50, goal="buildMuscle"))
    assert t.calories > t.maintenance and not any(r.rule == "safety.underweight" for r in t.reasons["calories"])


def test_lose_fat_is_refused_when_underweight(make_user):
    c = make_user().client
    c.put("/api/onboarding/about", json=THIN)
    r = c.put("/api/onboarding/goal", json={"goal": "loseFat", "pace": "steady"})
    assert (r.status_code, r.json()["detail"]) == (422, "underweight_no_deficit")
    assert c.get("/api/onboarding").json()["goal"] is None  # nothing saved
    assert c.put("/api/onboarding/goal", json={"goal": "buildMuscle", "pace": "steady"}).status_code == 200


def test_switching_to_nutrition_only_refuses_lose_fat_when_underweight(make_user, catalogue):  # noqa: F811
    c = with_plan(make_user, about=THIN, goal={"goal": "buildMuscle", "pace": "steady"}).client
    body = {"planMode": "nutrition", "goal": "loseFat", "pace": "steady", "dailyActivity": "sitting"}
    r = c.put("/api/me/plan-mode", json=body)
    assert (r.status_code, r.json()["detail"]) == (422, "underweight_no_deficit")
    assert c.put("/api/me/plan-mode", json=body | {"goal": "maintain"}).status_code == 200


def test_the_app_uses_the_same_bmi_limit():
    text = (Path(__file__).resolve().parents[2] / "frontend/src/constants.ts").read_text(encoding="utf-8")
    assert float(re.search(r"MIN_BMI_TO_LOSE = ([\d.]+)", text).group(1)) == load_rules()["safety"]["underweight"]["min_bmi"]


def test_logged_weights_that_reach_underweight_stop_the_deficit(make_user, catalogue, db):  # noqa: F811
    u = with_plan(make_user, about=THIN | {"weightKg": 55})  # BMI 19.0: "lose fat" is allowed
    before = u.client.get("/api/plan").json()
    assert before["calories"] < before["maintenanceCalories"]
    assert u.client.post("/api/weights", json={"date": "2026-09-28", "weightKg": 52}).status_code == 200
    after = u.client.get("/api/plan").json()
    assert after["version"] == 2 and after["trigger"] == "health"
    assert after["calories"] == after["maintenanceCalories"] and "safety.underweight" in rules_of(after, "calories")
    assert u.client.get("/api/plan").json()["version"] == 2  # built once


# ── T3: health answers rebuild the plan ──

def test_a_changed_health_answer_rebuilds_the_plan_at_once(make_user, catalogue):  # noqa: F811
    c = with_plan(make_user, about=ABOUT | {"sex": "female", "weightKg": 75, "heightCm": 165}).client
    before = c.get("/api/plan").json()
    c.put("/api/onboarding/health", json=HEALTH | {"pregnancy": True, "pregnancyStage": "second"})
    after = c.get("/api/plan").json()
    assert (after["version"], after["trigger"]) == (before["version"] + 1, "health")
    assert abs(after["calories"] - (after["maintenanceCalories"] + 260)) <= 10
    assert "safety.pregnancy" in rules_of(after, "calories")
    # Back to no: the deficit comes back, not the pregnancy calories.
    c.put("/api/onboarding/health", json=HEALTH)
    assert c.get("/api/plan").json()["calories"] == before["calories"]


def test_a_yes_to_kidney_disease_takes_the_meals_away_at_once(onboarded):  # noqa: F811
    c = onboarded.client
    c.post("/api/plan")
    c.put("/api/onboarding/health", json=KIDNEY)
    assert c.get("/api/plan").json()["meals"] == []
    c.put("/api/onboarding/health", json=HEALTH)
    assert c.get("/api/plan").json()["meals"]


def test_a_health_answer_that_changes_no_target_keeps_the_week_s_meals(make_user, catalogue, db):  # noqa: F811
    u = with_plan(make_user, goal={"goal": "loseFat", "pace": "gentle"})  # 10%: already under the conservative 15%
    c = u.client
    before = c.get("/api/plan").json()
    c.put("/api/onboarding/health", json=HEALTH | {"heartCondition": True})
    after = c.get("/api/plan").json()
    assert after["conservative"] and after["version"] == 2 and after["meals"] == before["meals"]


def test_saving_the_same_answers_builds_nothing(onboarded):  # noqa: F811
    c = onboarded.client
    c.post("/api/plan")
    c.put("/api/onboarding/health", json=HEALTH)
    assert c.get("/api/plan").json()["version"] == 1


def test_a_plan_made_before_these_rules_is_fixed_when_it_is_opened(make_user, catalogue, db):  # noqa: F811
    """People already using the app: a kidney plan saved with meals loses them the next time the app is opened."""
    u = with_plan(make_user, health=KIDNEY)
    plan = current_plan(db, u.id)
    plan.inputs = {k: v for k, v in plan.inputs.items() if k != "safety"}
    db.commit()
    day = u.client.get("/api/meals/day/today").json()
    assert day["meals"] == [] and "noMeals" in day
    assert db.scalar(select(Plan.version).where(Plan.user_id == u.id, Plan.status == "active")) == 2
