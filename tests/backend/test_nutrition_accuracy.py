"""The accuracy problems found in the December 2026 review (data/REVIEW.md Part T):

- T4 training never lowers the activity factor under the no-training one.
- T5 the weekly review follows a weight trend (tests of the rule itself are in test_engine_review.py).
- T6 the meal planner stays closer to the protein and fat targets.
- T7 the pace labels in the questionnaire are the engine's real numbers.
- T8 "Regenerate my plan" keeps what the reviews learned, and uses the newest weight.
"""

import datetime as dt
import json
from dataclasses import replace
from pathlib import Path
from statistics import mean

import pytest
from sqlalchemy import select

from app import clock as app_clock
from app.engine.meals import Targets, plan_week
from app.engine.nutrition import activity_factor, compute_targets
from app.engine.rules import load_rules
from app.models import WeightLog
from app.plans import calories_since, current_plan, run_weekly_review
from test_engine_meals import FOODS, RECIPES
from test_engine_nutrition import person
from test_onboarding import ABOUT, ALL, HEALTH
from test_plans import BASE, catalogue, checkin, onboarded  # noqa: F401 (fixtures)

I18N = Path(__file__).resolve().parents[2] / "frontend/src/i18n"


# ── T4: activity ──

@pytest.mark.parametrize("activity", ["sitting", "onFeet", "active"])
def test_training_never_lowers_the_activity_factor(activity):
    alone = activity_factor(replace(person(daily_activity=activity), plan_mode="nutrition"))
    factors = [activity_factor(person(daily_activity=activity, days_per_week=d)) for d in range(2, 7)]
    assert min(factors) >= alone and factors == sorted(factors)


def test_the_reason_says_when_the_no_training_level_is_used():
    low = compute_targets(person(daily_activity="sitting", days_per_week=3)).reasons["calories"][1]
    assert "× 1.4" in low.en and "without training" in low.en and "من غير تمرين" in low.ar
    book = compute_targets(person(daily_activity="sitting", days_per_week=6)).reasons["calories"][1]
    assert "× 1.5" in book.en and "without training" not in book.en


# ── T6: meals closer to the macros ──

@pytest.mark.parametrize("who, protein_max, fat_min", [
    (dict(goal="loseFat", weight_kg=88, waist_cm=96), 1.06, 0.72),
    (dict(goal="loseFat", sex="female", height_cm=163, weight_kg=72, meals_per_day=3), 1.08, 0.72),
])
def test_a_week_s_protein_and_fat_are_close_to_the_targets(who, protein_max, fat_min):
    p = person(**who)
    t = compute_targets(p)
    week = plan_week(dt.date(2026, 9, 26), p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), RECIPES, foods=FOODS)
    days = {}
    for m in week.meals:
        days.setdefault(m.date, []).append(m)
    assert mean(sum(m.protein for m in d) for d in days.values()) <= protein_max * t.protein_g
    assert mean(sum(m.fat for m in d) for d in days.values()) >= fat_min * t.fat_g
    assert not week.relaxed


# ── T7: pace labels ──

@pytest.mark.parametrize("lang", ["en", "ar"])
def test_the_pace_labels_are_the_engine_s_numbers(lang):
    lf = load_rules()["nutrition"]["goal"]["loseFat"]
    goal = json.loads((I18N / f"{lang}.json").read_text(encoding="utf-8"))["onboarding"]["goal"]
    shown = {p: goal["paceRate"][p].translate(str.maketrans("٠١٢٣٤٥٦٧٨٩٪", "0123456789%")) for p in ("gentle", "steady", "faster")}
    assert f"{lf['deficit_pct']['gentle']}%" in shown["gentle"] and f"{lf['deficit_pct']['steady']}%" in shown["steady"]
    assert str(lf["deficit_pct"]["faster"]) in shown["faster"] and f"{lf['faster_high_body_fat_pct']}%" in shown["faster"]
    assert "8" not in goal["paceHint"] and not any("kg" in v or "كجم" in v or "كيلو" in v for v in goal["paceRate"].values())


# ── T5 + T8: what the reviews learn ──

def weigh(db, user_id: str, rate: float, days: int, start_kg: float = 88.0) -> None:
    """A weigh-in every morning for the last `days` days, changing by `rate` kg a week."""
    today, now = app_clock.today(), app_clock.now()
    for i in range(days):
        d = today - dt.timedelta(days=days - 1 - i)
        row = db.scalar(select(WeightLog).where(WeightLog.user_id == user_id, WeightLog.date == d))
        if row is None:
            db.add(WeightLog(user_id=user_id, date=d, weight_kg=round(start_kg + rate * i / 7, 1), source="daily", created_at=now, updated_at=now))
        else:
            row.weight_kg = round(start_kg + rate * i / 7, 1)
    db.commit()


@pytest.fixture
def learned(onboarded, db, clock):  # noqa: F811
    """A person whose weight didn't move for 5 weeks on a fat-loss plan: the review took calories off."""
    onboarded.client.post("/api/plan")
    first = current_plan(db, onboarded.id)
    clock.advance(days=35)
    weigh(db, onboarded.id, 0, 35)
    ci = checkin(db, onboarded.id, BASE, weights_last=(), weights_this=())
    run_weekly_review(db, onboarded.id, ci.id)
    db.commit()
    # Five weeks later the session has expired.
    assert onboarded.client.post("/api/auth/login", json={"email": onboarded.email, "password": onboarded.password}).status_code == 200
    return onboarded, first


def test_a_calorie_change_also_corrects_the_maintenance(learned, db):
    u, first = learned
    after = current_plan(db, u.id)
    step = first.calories - after.calories
    assert step == 250
    # The plan still expects the same loss a week as before, not a faster one.
    assert first.maintenance_calories - after.maintenance_calories == step
    assert after.inputs["adjustments"]["maintenance_offset"] == -step
    assert any("weigh-ins" in r["en"] and str(after.maintenance_calories) in r["en"] for r in after.reasons["calories"])


def test_regenerate_keeps_the_calories_the_reviews_learned(learned, db):
    u, _ = learned
    after = u.client.get("/api/plan").json()
    again = u.client.post("/api/plan").json()
    assert again["version"] == after["version"] + 1
    assert (again["calories"], again["maintenanceCalories"]) == (after["calories"], after["maintenanceCalories"])
    # and so does a second time
    assert u.client.post("/api/plan").json()["calories"] == after["calories"]


def test_a_new_goal_starts_from_the_learned_maintenance(learned, db):
    u, first = learned
    before = current_plan(db, u.id)
    u.client.put("/api/onboarding/goal", json={"goal": "recomp", "pace": "steady"})
    plan = u.client.post("/api/plan").json()
    assert plan["calories"] == plan["maintenanceCalories"] == before.maintenance_calories < first.maintenance_calories


def test_a_health_change_starts_from_the_learned_maintenance(learned, db):
    u, _ = learned
    before = current_plan(db, u.id)
    u.client.put("/api/onboarding/health", json=HEALTH | {"diabetes": True})
    plan = u.client.get("/api/plan").json()
    assert plan["trigger"] == "health" and plan["maintenanceCalories"] == before.maintenance_calories
    assert plan["calories"] == round(before.maintenance_calories * 0.85 / 10) * 10  # conservative: at most 15% under


def test_regenerate_keeps_the_meals_and_exercises_the_person_changed(onboarded, db):  # noqa: F811
    onboarded.client.post("/api/plan")
    meal = current_plan(db, onboarded.id) and onboarded.client.get("/api/plan").json()["meals"][0]["recipeId"]
    ci = checkin(db, onboarded.id, BASE | {"meals_to_change": [meal], "exercise_feedback": [{"exercise_id": "ex_cs_row", "feel": "uncomfortable"}]})
    run_weekly_review(db, onboarded.id, ci.id)
    db.commit()
    plan = onboarded.client.post("/api/plan").json()
    assert meal not in {m["recipeId"] for m in plan["meals"]}
    assert "ex_cs_row" not in {e["exerciseId"] for d in plan["program"]["days"] for e in d["exercises"]}


def test_a_review_restarts_the_two_weeks_only_when_calories_change(learned, db, clock):
    u, _ = learned
    changed_on = current_plan(db, u.id).created_at.date()
    clock.advance(days=3)
    u.client.post("/api/plan")
    db.expire_all()
    assert calories_since(db, u.id, current_plan(db, u.id)) == changed_on


def test_the_learned_maintenance_stays_within_its_limit():
    p = person()
    pct = load_rules()["nutrition"]["review"]["max_learned_pct"]
    plain = compute_targets(p).maintenance
    assert compute_targets(p, maintenance_offset=-3000).maintenance == pytest.approx(plain * (1 - pct / 100), abs=10)
    assert compute_targets(p, maintenance_offset=3000).maintenance == pytest.approx(plain * (1 + pct / 100), abs=10)


def test_regenerate_uses_the_newest_weight(onboarded, db, clock):  # noqa: F811
    first = onboarded.client.post("/api/plan").json()
    clock.advance(days=20)
    onboarded.client.post("/api/weights", json={"weightKg": 80})
    again = onboarded.client.post("/api/plan").json()
    assert first["maintenanceCalories"] - again["maintenanceCalories"] == pytest.approx(8 * 10 * 1.6, abs=10)
    assert current_plan(db, onboarded.id).inputs["person"]["weight_kg"] == 80


def test_a_swap_never_moves_the_calories_or_the_meals(onboarded, db, clock):  # noqa: F811
    c = onboarded.client
    first = c.post("/api/plan").json()
    c.post("/api/weights", json={"weightKg": 84})
    c.put("/api/me/equipment", json={"missing": ["barbell"]})
    after = c.get("/api/plan").json()
    assert after["version"] == 2 and after["calories"] == first["calories"] and after["meals"] == first["meals"]


def test_a_new_weight_in_profile_is_logged_for_today(onboarded, db, clock):  # noqa: F811
    c = onboarded.client
    c.post("/api/plan")
    clock.advance(days=3)
    c.post("/api/weights", json={"weightKg": 87})
    clock.advance(days=1)
    c.put("/api/onboarding/about", json=ABOUT | {"age": 30})  # another answer: no weight is logged
    assert [w["weightKg"] for w in c.get("/api/weights").json()] == [88, 87]
    c.put("/api/onboarding/about", json=ABOUT | {"weightKg": 85.5})
    assert [w["weightKg"] for w in c.get("/api/weights").json()] == [88, 87, 85.5]
    assert ALL["about"]["weightKg"] == 88
