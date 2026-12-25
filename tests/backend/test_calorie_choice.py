"""The "Your calories" step: see the plan's calories before it is built, and lower them inside the safety limits."""

import datetime as dt
from dataclasses import replace

import pytest

from app.engine.nutrition import calorie_options, compute_targets
from app.engine.types import Health
from personas import PERSONAS, with_recovery
from test_onboarding import ALL, HEALTH, answer_all
from test_plans import catalogue  # noqa: F401 (a fixture)

TODAY = dt.date(2026, 9, 28)
MAN = PERSONAS["shoulder_man"][1]                # loses fat at the steady pace: 20% under maintenance
SURGERY = replace(MAN, pace="steady", health=Health(recent_surgery=True))  # any "yes": at most 15% under


def lowest(p, **kw):
    return calorie_options(p, TODAY, **kw).options[-1]


def test_choices_go_down_from_the_recommended_calories_in_steps_of_50():
    o = calorie_options(MAN, TODAY)
    kcal = [x.calories for x in o.options]
    assert kcal[0] == o.recommended == compute_targets(MAN, today=TODAY).calories
    assert all(a - b == 50 for a, b in zip(kcal, kcal[1:-1])) and 0 < kcal[-2] - kcal[-1] <= 50
    assert o.locked is None and not any(x.needs_doctor for x in o.options)


@pytest.mark.parametrize("key", ["shoulder_man", "beginner_woman", "advanced_lifter", "health_flag"])
def test_every_choice_is_exactly_what_the_plan_would_get(key):
    p = PERSONAS[key][1]
    for x in calorie_options(p, TODAY).options:
        t = compute_targets(replace(p, calorie_choice=x.calories, calorie_doctor_ok=x.needs_doctor), today=TODAY)
        assert (t.calories, t.protein_g, t.carbs_g, t.fat_g) == (x.calories, x.protein_g, x.carbs_g, x.fat_g)


def test_losing_fat_goes_to_25_percent_under_maintenance_other_goals_to_10():
    m = compute_targets(MAN, today=TODAY).maintenance
    assert lowest(MAN).calories == pytest.approx(m * 0.75, abs=10)
    recomp = replace(MAN, goal="recomp")
    assert lowest(recomp).calories == pytest.approx(m * 0.90, abs=10)


def test_never_under_the_calorie_floor():
    small = replace(PERSONAS["beginner_woman"][1], weight_kg=56, height_cm=155)
    assert lowest(small).calories >= 1400
    assert compute_targets(replace(small, calorie_choice=900), today=TODAY).calories >= 1400


def test_a_health_answer_needs_the_doctors_ok_below_15_percent():
    m = compute_targets(SURGERY, today=TODAY).maintenance
    o = calorie_options(SURGERY, TODAY)
    assert o.recommended == pytest.approx(m * 0.85, abs=10)
    assert [x.needs_doctor for x in o.options] == [False] + [True] * (len(o.options) - 1)
    wanted = o.options[-1].calories
    assert compute_targets(replace(SURGERY, calorie_choice=wanted), today=TODAY).calories == o.recommended  # no tick: the limit holds
    t = compute_targets(replace(SURGERY, calorie_choice=wanted, calorie_doctor_ok=True), today=TODAY)
    assert t.calories == wanted == pytest.approx(m * 0.75, abs=10)


@pytest.mark.parametrize("p, why", [
    (replace(MAN, health=Health(pregnancy=True)), "pregnancy"),
    (replace(MAN, health=Health(kidney_disease=True)), "kidney"),
    (replace(MAN, weight_kg=55), "underweight"),
    (with_recovery(PERSONAS["microdiscectomy_man"][1], "R0", since=dt.date(2026, 9, 25)), "recovery"),
])
def test_some_people_cannot_lower_their_calories(p, why):
    if why == "recovery":
        p = replace(p, recovery=replace(p.recovery, start_date=dt.date(2026, 9, 25)))
    o = calorie_options(p, TODAY)
    assert o.locked == why and [x.calories for x in o.options] == [o.recommended]
    assert compute_targets(replace(p, calorie_choice=1500, calorie_doctor_ok=True), today=TODAY).calories == o.recommended


def test_the_plan_says_who_chose_the_number_and_what_was_recommended():
    chosen = calorie_options(MAN, TODAY).options[2].calories
    lines = compute_targets(replace(MAN, calorie_choice=chosen), today=TODAY).reasons["calories"]
    line = next(r for r in lines if r.rule == "nutrition.calorie_choice")
    rec = str(compute_targets(MAN, today=TODAY).calories)
    assert str(chosen) in line.en and rec in line.en and str(chosen) in line.ar and rec in line.ar


def test_a_choice_above_the_recommended_calories_changes_nothing():
    a, b = compute_targets(MAN, today=TODAY), compute_targets(replace(MAN, calorie_choice=9000), today=TODAY)
    assert a.calories == b.calories and not any(r.rule == "nutrition.calorie_choice" for r in b.reasons["calories"])


def test_the_weekly_review_can_still_move_the_calories():
    p = replace(MAN, calorie_choice=lowest(MAN).calories)
    assert compute_targets(p, calories_override=lowest(MAN).calories + 200, today=TODAY).calories == lowest(MAN).calories + 200


# ── The step itself ──
def options_of(c):
    return c.get("/api/onboarding/calories").json()


def test_the_step_comes_after_food_and_is_optional(make_user, catalogue):
    c = make_user().client
    assert c.get("/api/onboarding/calories").status_code == 409  # the calories come from the other answers
    s = answer_all(c)
    assert s["step"] == "calories" and s["missing"] == [] and s["calories"] == {"calorieChoice": None, "doctorOk": False}
    o = options_of(c)
    assert o["choice"] is None and o["options"][0]["calories"] == o["recommended"] and o["options"][0]["weeklyChangeKg"] < 0
    s = c.put("/api/onboarding/calories", json={"calorieChoice": None}).json()
    assert s["step"] == "review"


def test_the_chosen_calories_are_the_plans_calories(make_user, catalogue):
    c = make_user().client
    answer_all(c)
    pick = options_of(c)["options"][3]
    assert c.put("/api/onboarding/calories", json={"calorieChoice": pick["calories"]}).status_code == 200
    c.post("/api/onboarding/complete")
    plan = c.post("/api/plan").json()
    assert (plan["calories"], plan["proteinG"], plan["carbsG"], plan["fatG"]) == tuple(pick[k] for k in ("calories", "proteinG", "carbsG", "fatG"))
    assert any(r["rule"] == "nutrition.calorie_choice" for r in plan["reasons"]["calories"])
    assert options_of(c)["choice"] == pick["calories"]


def test_changing_it_later_rebuilds_the_plan_at_once_and_back(make_user, catalogue):
    c = make_user().client
    answer_all(c)
    c.post("/api/onboarding/complete")
    rec = c.post("/api/plan").json()
    pick = options_of(c)["options"][2]["calories"]
    c.put("/api/onboarding/calories", json={"calorieChoice": pick})
    now = c.get("/api/plan").json()
    assert now["calories"] == pick and now["version"] == rec["version"] + 1 and now["trigger"] == "calories"
    c.put("/api/onboarding/calories", json={"calorieChoice": pick})  # the same again: nothing to build
    assert c.get("/api/plan").json()["version"] == now["version"]
    c.put("/api/onboarding/calories", json={"calorieChoice": None})
    assert c.get("/api/plan").json()["calories"] == rec["calories"]


def test_refuses_too_low_and_below_the_health_limit_without_the_doctor(make_user, catalogue):
    c = make_user().client
    answer_all(c, health=HEALTH | {"recentSurgery": True})
    o = options_of(c)
    low = o["options"][-1]["calories"]
    r = c.put("/api/onboarding/calories", json={"calorieChoice": low - 60, "doctorOk": True})
    assert (r.status_code, r.json()["detail"]) == (422, "calories_too_low")
    r = c.put("/api/onboarding/calories", json={"calorieChoice": low})
    assert (r.status_code, r.json()["detail"]) == (422, "needs_doctor_ok")
    assert c.put("/api/onboarding/calories", json={"calorieChoice": low, "doctorOk": True}).status_code == 200


def test_changing_the_health_answers_clears_the_doctors_ok(make_user, catalogue):
    c = make_user().client
    answer_all(c, health=HEALTH | {"recentSurgery": True})
    low = options_of(c)["options"][-1]["calories"]
    c.put("/api/onboarding/calories", json={"calorieChoice": low, "doctorOk": True})
    c.put("/api/onboarding/health", json=HEALTH | {"recentSurgery": True})  # the same answers: it stays
    assert c.get("/api/onboarding").json()["calories"]["doctorOk"] is True
    s = c.put("/api/onboarding/health", json=HEALTH | {"recentSurgery": True, "heartCondition": True}).json()
    assert s["calories"]["doctorOk"] is False


def test_locked_people_cannot_save_a_lower_number(make_user, catalogue):
    c = make_user().client
    answer_all(c, health=HEALTH | {"pregnancy": True, "pregnancyStage": "second"})
    o = options_of(c)
    assert o["locked"] == "pregnancy" and len(o["options"]) == 1
    assert c.put("/api/onboarding/calories", json={"calorieChoice": 1500, "doctorOk": True}).status_code == 422


def test_all_steps_covers_the_questionnaire():
    assert "calories" not in ALL  # it's optional: answering everything else is enough to build a plan
