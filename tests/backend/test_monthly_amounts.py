"""How much chicken, meat, fish and eggs a person can get (spec 2026-12-25-monthly-amounts-design.md): the week's meals,
swaps, replacements, the day's rebalancing and the suggested snack never go over it."""

import datetime as dt

import pytest
from sqlalchemy import select

from app.engine.amounts import AmountLimits, group_of, used, week_share
from app.engine.ingredients import DayMeal, rebalance_day, replacements, totals
from app.engine.meals import Targets, plan_week, swap_options
from app.engine.parts import amounts, base_dials
from app.engine.rules import load_rules
from app.meal_changes import changes_by_item, item_ingredients
from app.models import MealPlan, MealPlanItem
from test_engine_meals import BY_ID, FOODS, RECIPES, kcal_of_day, person
from test_onboarding import FOOD
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)

WEEK = dt.date(2026, 12, 26)
OWNER = AmountLimits(chicken_kg=5, meat_kg=1, fish_kg=1, eggs_per_day=4)
TARGETS = Targets(2360, 175, 208, 92)


def limited(limits=OWNER, **kw):
    return person(**(dict(weight_kg=88, height_cm=178) | kw), monthly_amounts=limits)


def week(p, targets=TARGETS, **kw):
    return plan_week(WEEK, p, targets, RECIPES, foods=FOODS, **kw)


@pytest.fixture(scope="module")
def owner_week():
    return week(limited())


def bought(w):
    return used([m.amounts_dict for m in w.meals], FOODS)


def days(w):
    return sorted({m.date for m in w.meals})


# ── What counts as what ──

def test_every_protein_food_counts_towards_one_group():
    groups = load_rules()["nutrition"]["amount_limits"]["groups"]
    listed = [f for foods in groups.values() for f in foods]
    assert len(listed) == len(set(listed)) and set(listed) <= set(FOODS)
    assert {f.id for f in FOODS.values() if f.role == "protein"} <= set(listed), "a new meat must be put in a group"
    assert {f.id for f in FOODS.values() if "eggs" in f.tags} == set(groups["eggs"])


def test_amounts_are_as_bought_and_eggs_are_counted():
    u = used([{"chicken_breast": 100, "turkey_breast": 50, "egg": 100}, {"egg_white": 66, "tuna": 100, "tomato": 80}], FOODS)
    assert u == pytest.approx({"chicken": 100 * 1.35 + 50, "eggs": 4, "fish": 100})


def test_a_week_gets_its_share_of_the_month():
    share = week_share(OWNER)
    assert share["chicken"] == pytest.approx(5000 / 4.3) and share["meat"] == share["fish"] == pytest.approx(1000 / 4.3)
    assert "eggs" not in share  # eggs are a daily limit
    assert week_share(AmountLimits(meat_kg=0)) == {"meat": 0}  # empty = no limit, 0 = none


# ── The week ──

def test_the_week_stays_inside_the_amounts(owner_week):
    u, share = bought(owner_week), week_share(OWNER)
    for g in share:
        assert u.get(g, 0) <= share[g] + 0.5, g
    assert u["chicken"] > 0.8 * share["chicken"]  # and uses what there is
    for d in days(owner_week):
        assert used([m.amounts_dict for m in owner_week.day(d)], FOODS).get("eggs", 0) <= 4


def test_calories_stay_and_protein_drops_no_further_than_it_must(owner_week):
    assert len(days(owner_week)) == 7
    for d in days(owner_week):
        kcal, protein = kcal_of_day(owner_week, d)
        assert abs(kcal - 2360) <= 50 and protein >= 1.6 * 88 - 0.5, d
    assert sum(kcal_of_day(owner_week, d)[1] for d in days(owner_week)) / 7 >= 160


def test_lunch_and_dinner_are_real_lunches_and_dinners(owner_week):
    for m in owner_week.meals:
        if m.slot in ("lunch", "dinner"):
            assert {"lunch", "dinner"} & set(BY_ID[m.recipe_id].slots), m


def test_the_plan_says_what_the_limits_did(owner_week):
    rules = {r.rule: r for r in owner_week.reasons}
    r = rules["nutrition.amount_limits"]
    assert "5 kg" in r.en and "chicken" in r.en and "4 eggs" in r.en and "فراخ" in r.ar
    low = [d for d in days(owner_week) if kcal_of_day(owner_week, d)[1] < 175 - 3]
    assert ("nutrition.amount_limits.protein" in rules) == bool(low)
    assert "nutrition.meals.relaxed.protein" not in rules


def test_no_limits_change_nothing():
    a, b = week(limited(None)), week(limited(AmountLimits()))
    assert a.meals == b.meals and a.reasons == b.reasons


def test_a_limit_of_zero_means_none():
    w = week(limited(AmountLimits(chicken_kg=0, meat_kg=0, fish_kg=0)))
    assert not {"chicken", "meat", "fish"} & {g for g, v in bought(w).items() if v}
    assert len(days(w)) == 7


def test_nothing_at_all_still_gives_a_week_and_says_protein_is_low():
    w = week(limited(AmountLimits(0, 0, 0, 0, 0, 0)))
    assert not {g for g, v in bought(w).items() if v}
    assert len(days(w)) == 7
    if any(kcal_of_day(w, d)[1] < 1.6 * 88 - 1 for d in days(w)):
        assert "nutrition.amount_limits.protein_low" in {r.rule for r in w.reasons}


# ── Swaps ──

def test_every_swap_stays_inside_what_is_left_and_most_meals_have_one(owner_week):
    share, can = week_share(OWNER), 0
    for m in owner_week.meals:
        day = owner_week.day(m.date)
        others = [x.amounts_dict for x in owner_week.meals if x is not m]
        base, rest = used(others, FOODS), [x for x in day if x is not m]
        options = swap_options(day, day.index(m), TARGETS, limited(), RECIPES, FOODS, week_meals=others)
        can += bool(options)
        for o in options:
            u = used([o.amounts_dict], FOODS)
            assert all(base.get(g, 0) + u.get(g, 0) <= share[g] + 0.5 for g in share), (m.recipe_id, o.recipe_id)
            assert used([x.amounts_dict for x in rest] + [o.amounts_dict], FOODS).get("eggs", 0) <= 4
            assert sum(x.protein for x in rest) + o.protein >= 1.6 * 88 - 3
    assert can >= 0.85 * len(owner_week.meals)


def test_the_amounts_read_naturally():
    texts = {r.rule: r for r in week(limited(AmountLimits(chicken_kg=2.5, meat_kg=0, eggs_per_day=1))).reasons}
    en = texts["nutrition.amount_limits"].en
    assert "2.5 kg of chicken a month" in en and "no meat" in en and "1 egg a day" in en and "0 kg" not in en


# ── Ingredient changes ──

def test_replacements_leave_out_what_does_not_fit():
    free = {f.id for f, _ in replacements("beef_lean", 150, {"beef_lean"}, FOODS, set(), set())}
    assert free
    left = {"chicken": 0, "fish": 0, "meat": 0}
    assert not replacements("beef_lean", 150, {"beef_lean"}, FOODS, set(), set(), left=left)
    only_fish = replacements("beef_lean", 150, {"beef_lean"}, FOODS, set(), set(), left={"chicken": 0, "meat": 0})
    assert only_fish and all(used([{f.id: g}], FOODS).keys() == {"fish"} for f, g in only_fish)


def test_rebalancing_the_day_never_goes_over():
    ids = ["b10_scrambled_eggs_tomato", "l02_cajun_chicken_peppers", "d25_italian_balsamic_chicken"]
    meals = [DayMeal(r, BY_ID[r].name, BY_ID[r], base_dials(BY_ID[r]), amounts(BY_ID[r], base_dials(BY_ID[r]))) for r in ids]
    planned = {m.id: m.planned for m in meals}
    now = totals(meals, planned, FOODS)
    want = {"kcal": now["kcal"] + 90, "protein": now["protein"] + 14}
    grams = [dict(m.amounts) for m in meals]
    free = rebalance_day(meals, round(want["kcal"]), round(want["protein"]), want, [], FOODS)
    assert free.dials != planned  # with no limit a portion grows
    cap = used(grams, FOODS)
    held = rebalance_day(meals, round(want["kcal"]), round(want["protein"]), want, [], FOODS, caps=cap)
    after = used([dict(m.grams(held.dials[m.id])) for m in meals], FOODS)
    assert all(after.get(g, 0) <= cap[g] + 0.5 for g in cap)


def test_the_suggested_snack_fits_too():
    r = BY_ID["b10_scrambled_eggs_tomato"]
    meal = DayMeal("a", r.name, r, base_dials(r), amounts(r, base_dials(r)), locked=True)
    now = totals([meal], {"a": meal.planned}, FOODS)
    want = {"kcal": now["kcal"] + 300, "protein": now["protein"] + 12}
    snacks = [x for x in RECIPES if x.slots == ("snack",) and any(f in ("egg", "egg_white") for f, _ in x.ingredients)]
    args = ([meal], round(want["kcal"]), round(want["protein"]), want, snacks, FOODS)
    assert rebalance_day(*args).snack is not None
    assert rebalance_day(*args, caps={"eggs": used([meal.amounts], FOODS)["eggs"]}).snack is None


# ── Saved answers, and every screen that changes meals ──

MINE = {"chickenKg": 5, "meatKg": 1, "fishKg": 1, "eggsPerDay": 4, "yogurtCupsPerWeek": None, "wheyScoopsPerWeek": None}
EMPTY = dict.fromkeys(MINE)


def meals_of(db, user_id):
    mp = db.scalar(select(MealPlan).where(MealPlan.user_id == user_id).order_by(MealPlan.created_at.desc()))
    items = list(db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == mp.id)))
    changes = changes_by_item(db, user_id, [i.id for i in items])
    return items, {i.id: dict(item_ingredients(i, changes.get(i.id, []))) for i in items}


def assert_inside(db, user_id):
    db.expire_all()
    items, grams = meals_of(db, user_id)
    u, share = used(list(grams.values()), FOODS), week_share(OWNER)
    assert all(u.get(g, 0) <= share[g] + 0.5 for g in share), u
    for d in {i.date for i in items}:
        assert used([grams[i.id] for i in items if i.date == d], FOODS).get("eggs", 0) <= 4
    return items


@pytest.fixture
def planned(onboarded):  # noqa: F811
    c = onboarded.client
    assert c.put("/api/onboarding/food", json=FOOD | {"monthlyAmounts": MINE}).status_code == 200
    assert c.post("/api/plan").status_code == 200
    return onboarded


def test_the_answer_is_saved_and_optional(onboarded):  # noqa: F811
    c = onboarded.client
    assert c.get("/api/onboarding").json()["food"]["monthlyAmounts"] == EMPTY
    assert c.put("/api/onboarding/food", json=FOOD | {"monthlyAmounts": MINE}).json()["food"]["monthlyAmounts"] == MINE
    assert c.put("/api/onboarding/food", json=FOOD).json()["food"]["monthlyAmounts"] == MINE  # left out: kept
    assert c.put("/api/onboarding/food", json=FOOD | {"monthlyAmounts": {"meatKg": 0.5}}).json()["food"]["monthlyAmounts"] == EMPTY | {"meatKg": 0.5}


@pytest.mark.parametrize("bad", [{"chickenKg": -1}, {"fishKg": 31}, {"eggsPerDay": 13}, {"eggsPerDay": 1.5}, {"yogurtCupsPerWeek": 31}, {"wheyScoopsPerWeek": -1}, {"price": 3}])
def test_impossible_amounts_are_refused(onboarded, bad):  # noqa: F811
    assert onboarded.client.put("/api/onboarding/food", json=FOOD | {"monthlyAmounts": bad}).status_code == 422


def test_the_plan_groceries_and_why_page_follow_the_amounts(planned, db):
    assert_inside(db, planned.id)
    c = planned.client
    rows = {r["group"]: r for r in c.get("/api/groceries").json()["amounts"]}
    assert set(rows) == {"chicken", "meat", "fish", "eggs"}
    assert rows["chicken"]["limit"] == 5 and 0 < rows["chicken"]["used"] <= 5
    assert rows["eggs"]["limit"] == 4 and rows["eggs"]["used"] <= 4
    why = c.get("/api/plan/why").json()
    assert "nutrition.amount_limits" in str(why) and "5 kg of chicken a month" in str(why)


def test_the_list_never_rounds_a_limited_food_up_to_a_big_pack(planned):
    lines = [i for i in planned.client.get("/api/groceries").json()["items"] if i["category"] == "meat" and i["unit"] == "kg"]
    bought = {r["group"]: r["used"] for r in planned.client.get("/api/groceries").json()["amounts"]}
    assert lines
    # Weekly kg on the list × 4.3 is what the plan uses, plus at most 50 g a week for each line.
    assert sum(i["qty"] for i in lines) * 4.3 <= sum(bought[g] for g in ("chicken", "meat", "fish")) + 0.05 * 4.3 * len(lines) + 0.2


def test_no_amounts_no_line_in_groceries(onboarded):  # noqa: F811
    assert onboarded.client.post("/api/plan").status_code == 200
    assert "amounts" not in onboarded.client.get("/api/groceries").json()


def test_swapping_and_replacing_stay_inside(planned, db):
    c = planned.client
    swapped = replaced = 0
    for i in assert_inside(db, planned.id)[:12]:
        opts = c.get(f"/api/meals/{i.id}/swap-options").json()
        if opts and swapped < 4:
            assert c.post(f"/api/meals/{i.id}/swap", json={"recipeId": opts[-1]["recipeId"]}).status_code == 200
            swapped += 1
            assert_inside(db, planned.id)
    items, grams = meals_of(db, planned.id)
    for i in items:
        food = next((f for f in grams[i.id] if group_of(f) and grams[i.id][f] > 0), None)
        if food is None or replaced >= 4:
            continue
        r = c.get(f"/api/meals/{i.id}/ingredients/{food}/replacements")
        for o in (r.json()["options"] if r.status_code == 200 else [])[:1]:
            body = {"reason": "unavailable", "scope": "always" if replaced % 2 else "meal", "replacementFoodId": o["foodId"]}
            assert c.post(f"/api/meals/{i.id}/ingredients/{food}/remove", json=body).status_code == 200
            replaced += 1
            assert_inside(db, planned.id)
    assert swapped and replaced


# ── Greek yogurt and whey: a number of cups and scoops a week ──

CUTTING = Targets(2080, 176, 160, 81)  # the owner's day: a lot of protein in few calories


@pytest.mark.parametrize("cups, scoops", [(0, 8), (3, 0), (2, 4)])
def test_the_week_never_goes_over_the_yogurt_and_whey(cups, scoops):
    limits = AmountLimits(chicken_kg=5, meat_kg=1, fish_kg=1, eggs_per_day=4, yogurt_cups_per_week=cups, whey_scoops_per_week=scoops)
    r = week(limited(limits, weight_kg=100), CUTTING)
    u = used([dict(m.amounts) for m in r.meals], FOODS)
    assert u.get("yogurt", 0) <= cups * 180 + 0.5 and u.get("whey", 0) <= scoops * 30 + 0.5
    assert {m.date for m in r.meals} == {WEEK + dt.timedelta(days=d) for d in range(7)}


def test_no_yogurt_is_not_the_same_as_no_limit():
    share = week_share(AmountLimits(yogurt_cups_per_week=0))
    assert share == {"yogurt": 0} and week_share(AmountLimits()) == {}


def test_groceries_and_why_show_the_yogurt_and_whey(onboarded):  # noqa: F811
    c = onboarded.client
    c.put("/api/onboarding/food", json=FOOD | {"monthlyAmounts": MINE | {"yogurtCupsPerWeek": 2, "wheyScoopsPerWeek": 5}})
    assert c.post("/api/plan").status_code == 200
    rows = {r["group"]: r for r in c.get("/api/groceries").json()["amounts"]}
    assert rows["yogurt"]["limit"] == 2 and rows["yogurt"]["used"] <= 2
    assert rows["whey"]["limit"] == 5 and rows["whey"]["used"] <= 5
    why = str(c.get("/api/plan/why").json())
    assert "2 cups of Greek yogurt a week" in why and "5 scoops of whey a week" in why
