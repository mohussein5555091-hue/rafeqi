"""A simple week (spec 2026-12-25-five-enhancements-design.md, 3): a few meals, repeated in blocks of days, so you cook
once for two or three days."""

import datetime as dt
from dataclasses import replace

import pytest

from app.engine.amounts import AmountLimits, used, week_share
from app.engine.meals import Targets, day_slots, meal_blocks, plan_week
from app.engine.rules import load_rules
from test_engine_meals import BY_ID, FOODS, RECIPES, kcal_of_day, person
from test_onboarding import FOOD
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)

WEEK = dt.date(2026, 10, 3)  # a Saturday
TARGETS = Targets(2080, 176, 160, 81)
LIMITS = AmountLimits(chicken_kg=5, meat_kg=1, fish_kg=1, eggs_per_day=4, yogurt_cups_per_week=2, whey_scoops_per_week=8)
SIZES = [2, 2, 3]


def week(start=WEEK, targets=TARGETS, **kw):
    p = person(**(dict(weight_kg=100, meal_variety="simple") | kw))
    return p, plan_week(start, p, targets, RECIPES, foods=FOODS)


@pytest.fixture(scope="module")
def simple():
    return week()[1]


@pytest.fixture(scope="module")
def limited():
    return week(monthly_amounts=LIMITS)[1]


def menu(w, d):
    return [(m.slot, m.time, m.recipe_id, m.amounts) for m in w.day(d)]


def days_of(w):
    return sorted({m.date for m in w.meals})


@pytest.mark.parametrize("which", ["simple", "limited"])
def test_the_week_is_three_blocks_of_identical_days(which, request):
    w = request.getfixturevalue(which)
    days = days_of(w)
    assert len(days) == 7
    at = 0
    for n in SIZES:
        assert all(menu(w, d) == menu(w, days[at]) for d in days[at: at + n])
        at += n


@pytest.mark.parametrize("which", ["simple", "limited"])
def test_every_day_still_lands_on_the_calories(which, request):
    w = request.getfixturevalue(which)
    for d in days_of(w):
        assert abs(kcal_of_day(w, d)[0] - TARGETS.calories) <= load_rules()["nutrition"]["meals"]["relax_calorie_kcal"]


def test_a_simple_week_has_far_fewer_different_meals(simple):
    varied = week(meal_variety="varied")[1]
    assert len({m.recipe_id for m in simple.meals}) < len({m.recipe_id for m in varied.meals})
    assert len({m.recipe_id for m in simple.meals}) <= 9


def test_breakfasts_and_snacks_repeat_over_the_week(simple):
    assert len({m.recipe_id for m in simple.meals if m.slot == "breakfast"}) <= 2
    assert len({m.recipe_id for m in simple.meals if m.slot == "snack"}) <= 2


@pytest.mark.parametrize("which", ["simple", "limited"])
def test_food_cooked_for_several_days_keeps_that_long(which, request):
    w = request.getfixturevalue(which)
    days = days_of(w)
    for at, n in ((0, 2), (2, 2), (4, 3)):
        for m in w.day(days[at]):
            if m.slot in ("lunch", "dinner"):
                assert BY_ID[m.recipe_id].fridge_days >= n - 1, m.recipe_id


def test_the_amounts_are_kept_over_the_whole_week(limited):
    u, share = used([m.amounts_dict for m in limited.meals], FOODS), week_share(LIMITS)
    assert all(u.get(g, 0) <= share[g] + 0.5 for g in share), (u, share)
    for d in days_of(limited):
        assert used([m.amounts_dict for m in limited.day(d)], FOODS).get("eggs", 0) <= 4


def test_a_ramadan_day_and_an_ordinary_day_never_share_a_block():
    start, end = dt.date(2027, 2, 6), dt.date(2027, 3, 6)  # the weeks Ramadan 2027 starts (a Monday) and ends (a Tuesday)
    p = person(meal_variety="simple", fasting=("ramadan",))
    for s in (start, end):
        blocks = meal_blocks(s, p)
        assert sum(blocks, []) == [s + dt.timedelta(days=i) for i in range(7)]
        assert all(len({tuple(day_slots(d, p)) for d in b}) == 1 for b in blocks)
    odd = dt.date(2028, 2, 26)  # the last day of Ramadan is a Saturday: Sat | Sun | Mon–Tue | Wed–Fri
    assert [len(b) for b in meal_blocks(odd, p)] == [1, 1, 2, 3]


def test_when_nothing_keeps_for_three_days_those_days_are_planned_one_by_one():
    fresh = [replace(r, fridge_days=1) for r in RECIPES]
    w = plan_week(WEEK, person(meal_variety="simple", weight_kg=100), TARGETS, fresh, foods=FOODS)
    days = days_of(w)
    assert len(days) == 7 and menu(w, days[0]) == menu(w, days[1])  # two days still work
    assert not menu(w, days[4]) == menu(w, days[5]) == menu(w, days[6])


def test_a_varied_week_has_no_blocks():
    assert [len(b) for b in meal_blocks(WEEK, person())] == [1] * 7


def test_the_plan_says_the_week_repeats(simple):
    r = next(r for r in simple.reasons if r.rule == "nutrition.simple_week")
    n = len({m.recipe_id for m in simple.meals})
    assert str(n) in r.en and str(n) in r.ar and r.source


# ── Saved in the food step, shown on the meals ──

@pytest.fixture
def cooking_once(onboarded):  # noqa: F811
    c = onboarded.client
    assert c.get("/api/onboarding").json()["food"]["mealVariety"] == "varied"  # everyone stays on variety until they choose
    assert c.put("/api/onboarding/food", json=FOOD | {"mealVariety": "simple"}).json()["food"]["mealVariety"] == "simple"
    assert c.put("/api/onboarding/food", json=FOOD).json()["food"]["mealVariety"] == "simple"  # left out: kept
    assert c.post("/api/plan").status_code == 200
    return c


def test_the_cards_say_when_to_cook(cooking_once):
    c = cooking_once
    days = [c.get(f"/api/meals/day/{d['date']}").json() for d in c.get("/api/meals/week").json()]
    main = [{m["slot"]: m for m in d["meals"]}["lunch"] for d in days]
    assert [m.get("cook") for m in main] == [
        {"days": 2}, {"cookedOn": "sat"}, {"days": 2}, {"cookedOn": "mon"}, {"days": 3}, {"cookedOn": "wed"}, {"cookedOn": "wed"}]
    assert all("cook" not in m for d in days for m in d["meals"] if m["slot"] in ("breakfast", "snack"))
    assert "nutrition.simple_week" in str(c.get("/api/plan/why").json())


def test_a_swapped_meal_is_no_longer_already_cooked(cooking_once):
    c = cooking_once
    sunday = c.get("/api/meals/week").json()[1]["date"]
    lunch = next(m for m in c.get(f"/api/meals/day/{sunday}").json()["meals"] if m["slot"] == "lunch")
    options = c.get(f"/api/meals/{lunch['id']}/swap-options").json()
    day = c.post(f"/api/meals/{lunch['id']}/swap", json={"recipeId": options[0]["recipeId"]}).json()
    assert "cook" not in next(m for m in day["meals"] if m["slot"] == "lunch")
    saturday = c.get("/api/meals/week").json()[0]["date"]
    assert "cook" not in next(m for m in c.get(f"/api/meals/day/{saturday}").json()["meals"] if m["slot"] == "lunch")


def test_with_variety_no_card_talks_about_cooking_ahead(onboarded):  # noqa: F811
    c = onboarded.client
    assert c.post("/api/plan").status_code == 200
    for d in c.get("/api/meals/week").json():
        assert all("cook" not in m for m in c.get(f"/api/meals/day/{d['date']}").json()["meals"])


def test_an_unknown_answer_is_refused(onboarded):  # noqa: F811
    assert onboarded.client.put("/api/onboarding/food", json=FOOD | {"mealVariety": "same"}).status_code == 422
