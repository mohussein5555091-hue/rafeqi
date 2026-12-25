"""The meal optimizer (engine/meals.py) and the grocery list (engine/grocery.py)."""

import datetime as dt
import math
import re

import pytest

from app.engine.catalogue import grocery_from_catalogue
from app.engine.grocery import CATEGORY_ORDER, as_text, build_grocery_list, item_grams
from app.engine.catalogue import foods_from_catalogue
from app.engine.energy import kcal_of
from app.engine.meals import Targets, day_slots, is_ramadan, plan_week
from app.engine.parts import limit_for, macros
from app.engine.nutrition import compute_targets
from app.engine.rules import load_rules
from app.engine.types import Person
from engine_fixtures import food_catalogue, recipe_infos

WEEK = dt.date(2026, 10, 3)
RECIPES = list(recipe_infos())
BY_ID = {r.id: r for r in RECIPES}
FOODS = foods_from_catalogue(food_catalogue())


def person(**kw) -> Person:
    base = dict(sex="male", age=29, height_cm=180, weight_kg=80, goal="loseFat", pace="steady", experience="intermediate",
                days_per_week=4, session_minutes=60, location="gym", meals_per_day=4, cooking_minutes=60)
    return Person(**(base | kw))


def week_for(p: Person, start=WEEK, banned=frozenset(), targets=None):
    t = compute_targets(p)
    tt = targets or Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g)
    return t, plan_week(start, p, tt, RECIPES, banned, foods=FOODS)


def kcal_of_day(w, d):
    """The day's calories from the stored grams, 4/4/9 (never the rounded meal numbers)."""
    tot = {"protein": 0.0, "carbs": 0.0, "fat": 0.0}
    for m in w.day(d):
        for k, v in macros(m.amounts_dict, FOODS).items():
            if k in tot:
                tot[k] += v
    return kcal_of(tot["protein"], tot["carbs"], tot["fat"]), tot["protein"]


def test_recipe_macros_come_from_the_ingredients():
    foods = {f["id"]: f for f in food_catalogue()["foods"]}
    r = next(r for r in RECIPES if r.id.startswith("b26_"))  # Greek yogurt, oats & pineapple
    p, c, f_ = (sum(foods[f][k] * g / 100 for f, g in r.ingredients) for k in ("protein", "carbs", "fat"))
    assert r.kcal == pytest.approx(4 * p + 4 * c + 9 * f_)  # 4/4/9, never the foods' USDA kcal
    assert r.tags == {"dairy", "lactose", "gluten"}


PERSONA_WEEKS = [(k, ramadan) for k in ("beginner_woman", "shoulder_man", "advanced_lifter", "health_flag", "ramadan_two_meals",
                                        "microdiscectomy_man") for ramadan in (False, True)]


@pytest.mark.parametrize("key,ramadan", PERSONA_WEEKS)
def test_every_persona_day_is_within_50_kcal_and_meets_protein(key, ramadan):
    from personas import PERSONAS, RAMADAN_WEEK

    if key not in PERSONAS:
        pytest.skip(f"no persona {key}")
    _, p, start = PERSONAS[key]
    t, w = week_for(p, RAMADAN_WEEK if ramadan else start)
    tol = load_rules()["nutrition"]["meals"]["calorie_tolerance_kcal"]
    for d in sorted({m.date for m in w.meals}):
        kcal, protein = kcal_of_day(w, d)
        if "calories" not in w.relaxed:
            assert abs(kcal - t.calories) <= tol, (key, d, kcal, t.calories)
        if "protein" not in w.relaxed:
            assert protein >= t.protein_g - 0.5, (key, d, protein, t.protein_g)


def test_meal_numbers_add_up_by_4_4_9():
    _, w = week_for(person(meals_per_day=5))
    for m in w.meals:
        assert abs(m.kcal - kcal_of(m.protein, m.carbs, m.fat)) <= 9, m
        exact = macros(m.amounts_dict, FOODS)
        assert exact["kcal"] == pytest.approx(kcal_of(exact["protein"], exact["carbs"], exact["fat"]))
        assert m.kcal == round(exact["kcal"]) and m.protein == round(exact["protein"])


def test_breakfast_lunch_dinner_have_all_three_parts():
    _, w = week_for(person(meals_per_day=5))
    for m in w.meals:
        r = BY_ID[m.recipe_id]
        if m.slot != "snack":
            parts = {part for (fid, _), part in zip(r.ingredients, r.parts) if m.amounts_dict.get(fid)}
            assert {"protein", "carb", "fibre"} <= parts, m.recipe_id


def _within_limits(w):
    for m in w.meals:
        r = BY_ID[m.recipe_id]
        for (fid, _), part in zip(r.ingredients, r.parts):
            if part in ("protein", "carb"):
                lim = limit_for(fid)
                g = m.amounts_dict[fid]
                assert lim.min - 0.01 <= g <= lim.max + 0.01, (m.recipe_id, fid, g)


def test_amounts_never_exceed_limits():
    for n in (3, 4, 5):
        _within_limits(week_for(person(meals_per_day=n))[1])


def test_extreme_targets_stay_within_limits():
    """Review focus 2: 1,400 kcal for a small woman on 3 meals, 3,800 kcal for a large man bulking on 5."""
    small = person(sex="female", weight_kg=50, height_cm=152, age=45, meals_per_day=3)
    big = person(weight_kg=120, height_cm=195, goal="buildMuscle", meals_per_day=5)
    tol = load_rules()["nutrition"]["meals"]["calorie_tolerance_kcal"]
    for p, kcal in ((small, 1400), (big, 3800)):
        t = compute_targets(p)
        tt = Targets(kcal, t.protein_g, round((kcal - 4 * t.protein_g - 9 * t.fat_g) / 4), t.fat_g)
        _, w = week_for(p, targets=tt)
        assert len({m.date for m in w.meals}) == 7
        _within_limits(w)
        for d in {m.date for m in w.meals}:
            got, _ = kcal_of_day(w, d)
            assert abs(got - kcal) <= tol or "calories" in w.relaxed, (kcal, d, got)
            assert abs(got - kcal) <= load_rules()["nutrition"]["meals"]["relax_calorie_kcal"] + 0.5, (kcal, d, got)  # never past ±100


def test_few_meals_with_big_targets_add_a_snack_instead_of_failing():
    """Review: two or three meals can't always hold the day within each food's portion limits (an average man building
    muscle on 2 meals, 2 meals with no eggs, dairy or gluten, a 120 kg man on 3 meals at 3,800 kcal). The day gets a
    snack, with a reason, every food stays within its limits, and every day is within ±100 kcal: never an error."""
    m = load_rules()["nutrition"]["meals"]
    cases = [
        (person(weight_kg=80, height_cm=180, age=29, goal="buildMuscle", meals_per_day=2), None),
        (person(weight_kg=80, height_cm=180, age=29, dislikes=("eggs", "dairy"), allergies=("gluten",), meals_per_day=2), None),
        (person(weight_kg=120, height_cm=195, goal="buildMuscle", meals_per_day=3), 3800),
    ]
    for p, kcal in cases:
        t = compute_targets(p)
        kcal = kcal or t.calories
        tt = Targets(kcal, t.protein_g, round((kcal - 4 * t.protein_g - 9 * t.fat_g) / 4), t.fat_g)
        _, w = week_for(p, targets=tt)
        assert len({x.date for x in w.meals}) == 7
        _within_limits(w)
        expected = m["slots_by_meals_per_day"][p.meals_per_day]
        added = any(len(w.day(d)) > len(expected) for d in {x.date for x in w.meals})
        assert not added or "nutrition.meals.snack_added" in {r.rule for r in w.reasons}, p
        for d in {x.date for x in w.meals}:
            got, _ = kcal_of_day(w, d)
            assert abs(got - kcal) <= m["relax_calorie_kcal"] + 0.5, (p.meals_per_day, kcal, d, got)
            assert [x.slot for x in w.day(d)][: len(expected)] == expected or set(expected) <= {x.slot for x in w.day(d)}


def test_protein_above_target_costs_something(monkeypatch):
    """Review: with carbs at their portion limits the planner filled spare calories with protein. Protein above its
    target now costs like a carb or fat miss (weights.protein_over), so the same week has less protein than without
    that cost, and never less than the target. (How far it can come down depends on the carb limits: REVIEW N11.)"""
    import copy

    from app.engine import meals as meals_mod

    p = person(weight_kg=80, height_cm=180, age=29, goal="buildMuscle", meals_per_day=3)
    t = compute_targets(p)
    tt = Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g)

    def week_protein(weight: float) -> int:
        rules = copy.deepcopy(load_rules())
        rules["nutrition"]["meals"]["weights"]["protein_over"] = weight
        monkeypatch.setattr(meals_mod, "load_rules", lambda: rules)
        _, w = week_for(p, targets=tt)
        for d in {x.date for x in w.meals}:
            assert sum(x.protein for x in w.day(d)) >= tt.protein - 1
        return sum(x.protein for x in w.meals)

    assert week_protein(0.5) < week_protein(0.0)


def test_heavy_restrictions_still_plan_with_reasons():
    """Review focus 1: no eggs, no dairy, no gluten removes most breakfasts; the week still plans and says what it eased."""
    p = person(dislikes=("eggs", "dairy"), allergies=("gluten",), meals_per_day=4)
    _, w = week_for(p)
    assert len({m.date for m in w.meals}) == 7
    for m in w.meals:
        assert not BY_ID[m.recipe_id].tags & {"eggs", "dairy", "gluten"}, m.recipe_id
    assert {f"nutrition.meals.relaxed.{s}" for s in w.relaxed} <= {r.rule for r in w.reasons}


def test_ramadan_uses_breakfast_and_lunch_lists():
    p = person(meals_per_day=3, fasting=("ramadan",))
    _, w = week_for(p, start=dt.date(2027, 2, 13))
    assert {m.slot for m in w.meals} == {"suhoor", "iftar", "snack"}
    for m in w.meals:
        want = {"suhoor": "breakfast", "iftar": "lunch", "snack": "snack"}[m.slot]
        assert BY_ID[m.recipe_id].slots == (want,), m


def test_slots_follow_meals_per_day():
    for n in (2, 3, 4, 5):
        _, w = week_for(person(meals_per_day=n))
        expected = load_rules()["nutrition"]["meals"]["slots_by_meals_per_day"][n]
        for d in {m.date for m in w.meals}:
            assert [m.slot for m in w.day(d)] == expected


def test_dislikes_and_allergies_are_respected():
    _, w = week_for(person(dislikes=("fish", "beef"), allergies=("lactose",)))
    for m in w.meals:
        assert not (BY_ID[m.recipe_id].tags & {"fish", "beef", "lactose"}), m.recipe_id


@pytest.mark.parametrize("key", ["beginner_woman", "advanced_lifter", "health_flag"])
def test_every_day_is_solved_to_the_gap_not_stopped_by_the_time_limit(key, monkeypatch):
    """The objective offset in meals.py makes every day finish on the gap (status 0), so a week takes seconds and is the
    same on every machine."""
    import app.engine.meals as meals
    from personas import PERSONAS

    statuses = []
    real = meals.milp

    def spy(*a, **k):
        res = real(*a, **k)
        statuses.append(res.status)
        return res
    monkeypatch.setattr(meals, "milp", spy)
    _, p, start = PERSONAS[key]
    week_for(p, start)
    assert statuses and 1 not in statuses  # 1 = stopped by the time (or node) limit


def test_only_meals_are_ever_planned_even_when_meal_times_are_eased():
    from dataclasses import replace

    treats = [replace(r, id=f"t_{r.id}", kind="treat") for r in RECIPES if r.slots == ("snack",)]
    retired = [replace(r, id=f"x_{r.id}", kind="retired") for r in RECIPES if r.slots == ("snack",)]
    pool = RECIPES + treats + retired
    for p in (person(meals_per_day=5), person(meals_per_day=3, fasting=("ramadan",))):
        t = compute_targets(p)
        w = plan_week(WEEK, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), pool, foods=FOODS)
        assert all(BY_ID.get(m.recipe_id) for m in w.meals)


def test_a_meal_time_with_no_suitable_recipe_borrows_one_and_says_so():
    # Lactose allergy, and every snack without lactose banned (as a weekly review can do): snacks borrow another meal's.
    banned = frozenset(r.id for r in RECIPES if r.slots == ("snack",) and "lactose" not in r.tags)
    _, w = week_for(person(dislikes=("fish", "beef"), allergies=("lactose",)), banned=banned)
    assert "slots" in w.relaxed and any(r.rule == "nutrition.meals.relaxed.slots" for r in w.reasons)
    assert all(m.slot != "snack" or "snack" not in BY_ID[m.recipe_id].slots for m in w.meals)


def test_each_recipe_suits_its_slot():
    _, w = week_for(person(meals_per_day=5))
    for m in w.meals:
        assert m.slot in BY_ID[m.recipe_id].slots


def test_variety_limits():
    _, w = week_for(person())
    mr = load_rules()["nutrition"]["meals"]
    for r in RECIPES:
        uses = [m for m in w.meals if m.recipe_id == r.id]
        limit = mr["max_uses_per_week_snack"] if all(m.slot == "snack" for m in uses) else mr["max_uses_per_week"]
        assert len(uses) <= limit, r.id
    for d in {m.date for m in w.meals}:
        ids = [m.recipe_id for m in w.day(d)]
        assert len(ids) == len(set(ids))


def test_cooking_time_is_respected_unless_the_plan_says_otherwise():
    p = person(meals_per_day=3, cooking_minutes=30, sex="female", weight_kg=62, height_cm=165)
    _, w = week_for(p)
    if "cooking" not in w.relaxed:
        for d in {m.date for m in w.meals}:
            minutes = sum((BY_ID[m.recipe_id].prep_min + BY_ID[m.recipe_id].cook_min) / BY_ID[m.recipe_id].batch for m in w.day(d))
            assert minutes <= 30 + 1e-6
    else:
        assert any(r.rule == "nutrition.meals.relaxed.cooking" for r in w.reasons)


def test_impossible_limits_are_eased_in_order_and_explained():
    _, w = week_for(person(meals_per_day=5, cooking_minutes=5))
    assert w.relaxed[:1] == ["cooking"]
    assert {f"nutrition.meals.relaxed.{s}" for s in w.relaxed} <= {r.rule for r in w.reasons}


def test_ramadan_days_use_suhoor_and_iftar():
    p = person(meals_per_day=2, fasting=("ramadan",))
    ramadan_week = dt.date(2027, 2, 13)
    assert is_ramadan(ramadan_week) and not is_ramadan(WEEK)
    assert [s for s, _ in day_slots(ramadan_week, p)] == ["suhoor", "iftar"]
    assert [s for s, _ in day_slots(WEEK, p)] == ["breakfast", "dinner"]  # outside Ramadan: normal meals
    _, w = week_for(p, start=ramadan_week)
    for m in w.meals:
        assert m.slot in ("suhoor", "iftar") and m.time in ("03:30", "18:00")


def test_banned_recipes_are_left_out():
    first = week_for(person())[1]
    banned = frozenset(m.recipe_id for m in first.meals[:3])
    _, w = week_for(person(), banned=banned)
    assert not {m.recipe_id for m in w.meals} & banned


def test_same_answers_give_the_same_week():
    assert week_for(person())[1].meals == week_for(person())[1].meals


def test_portion_reasons_name_the_protein_and_carb_amounts():
    _, w = week_for(person())
    lines = [r for r in w.reasons if r.rule == "nutrition.meals.portions"]
    sized = [r for r in lines if "as the recipe says" not in r.en]
    assert sized and all(" g" in r.en and "جم" in r.ar for r in sized)
    assert all(str(compute_targets(person()).calories) in r.en for r in lines)


# ── Grocery list ──────────────────────────────────────────────────────────────
ITEMS, FOOD_MAP = grocery_from_catalogue(food_catalogue())
INGREDIENTS = {r.id: list(r.ingredients) for r in RECIPES}


def grocery(pantry=None):
    _, w = week_for(person())
    meals = [m.amounts_dict for m in w.meals]
    return meals, build_grocery_list(meals, FOOD_MAP, ITEMS, pantry)


def test_grocery_sums_amounts():
    item, ratio = FOOD_MAP["rice_raw"]
    assert ratio == 1
    assert item_grams([{"rice_raw": 75}, {"rice_raw": 50}], FOOD_MAP) == {item: 125}


def test_totals_match_the_meal_plan():
    meals, lines = grocery()
    expected: dict[str, float] = {}
    for amounts in meals:
        for food, grams in amounts.items():
            item, ratio = FOOD_MAP[food]
            expected[item] = expected.get(item, 0) + grams * ratio
    assert item_grams(meals, FOOD_MAP) == pytest.approx(expected)
    factor = load_rules()["nutrition"]["grocery"]["monthly_factor"]
    for line in lines:
        want = expected[line.item_id] * (1 if line.period == "week" else factor)
        assert line.grams_needed == pytest.approx(want, abs=0.1)
        # Rounded up to whole packs, never short.
        assert line.qty * ITEMS[line.item_id].grams_per_unit >= line.grams_needed - 0.1
        packs = line.qty / ITEMS[line.item_id].pack_size
        assert math.isclose(packs, round(packs)) and line.qty / ITEMS[line.item_id].pack_size - line.grams_needed / ITEMS[line.item_id].grams_per_unit / ITEMS[line.item_id].pack_size < 1


def test_monthly_staples_never_appear_in_the_weekly_list():
    _, lines = grocery()
    for line in lines:
        assert (line.period == "week") == (ITEMS[line.item_id].shelf_life == "weekly"), line.item_id
    assert any(line.period == "month" for line in lines) and any(line.period == "week" for line in lines)


def test_pantry_items_are_marked_and_left_out_of_the_text():
    _, plain = grocery()
    monthly = next(line.item_id for line in plain if line.period == "month")  # any pantry item this week's plan needs
    weekly = next(line.item_id for line in plain if line.period == "week")
    _, lines = grocery(pantry={monthly: "plenty", weekly: "low"})
    by_id = {line.item_id: line for line in lines}
    assert by_id[monthly].have_it and not by_id[weekly].have_it
    month = as_text(lines, ITEMS, "month")
    assert not re.search(rf"^- {re.escape(ITEMS[monthly].name['en'])}$", month, re.M)
    assert ITEMS[weekly].name["en"] in as_text(lines, ITEMS, "week")


def test_text_is_grouped_by_category_with_generic_names_and_no_prices_or_brands():
    _, lines = grocery()
    for period in ("week", "month"):
        for lang in ("en", "ar"):
            text = as_text(lines, ITEMS, period, lang)
            assert not re.search(r"EGP|L\.E|£|\$|price|cost|budget|جنيه|سعر|ميزانية", text, re.I), text
    en = as_text(lines, ITEMS, "week")
    headings = [h for h in ("Vegetables & fruit", "Meat, chicken & fish", "Dairy & eggs", "Bread & bakery") if h in en]
    assert [en.index(h) for h in headings] == sorted(en.index(h) for h in headings)
    assert re.search(r"- Chicken breast · \d+(\.\d+)? kg", en)
    assert set(CATEGORY_ORDER) == {i.category for i in ITEMS.values()}


BRANDS = ("juhayna", "almarai", "domty", "panda", "beyti", "koki", "president", "lamar", "nestle", "heinz", "americana")


def test_grocery_catalogue_has_no_brands_and_no_prices():
    for item in ITEMS.values():
        assert not any(b in (item.name["en"] + item.name["ar"]).lower() for b in BRANDS), item.id
        assert "®" not in item.name["en"] and "™" not in item.name["en"]
    from app.food_catalogue import validate_food_catalogue
    data = food_catalogue()
    bad_item = dict(data["grocery_items"][0], price_egp=30)
    assert any("no prices or brands" in p for p in validate_food_catalogue(data["foods"], [bad_item, *data["grocery_items"][1:]], data["recipes"]))


def test_every_food_has_a_source_and_every_food_maps_to_a_generic_grocery_item():
    from app.food_catalogue import food_source_text, validate_food_catalogue
    data = food_catalogue()
    assert validate_food_catalogue(data["foods"], data["grocery_items"], data["recipes"]) == []
    item_ids = {i["id"] for i in data["grocery_items"]}
    for f in data["foods"]:
        s = f["source"]
        assert (s.get("db") and s.get("id") and s.get("name")) or (s.get("book") and s.get("page")), f["id"]
        assert f["grocery"]["item"] in item_ids and food_source_text(s), f["id"]


def test_a_food_without_a_source_is_rejected():
    from app.food_catalogue import validate_food_catalogue
    data = food_catalogue()
    foods = [dict(data["foods"][0]), *data["foods"][1:]]
    del foods[0]["source"]
    assert any("needs a source" in p for p in validate_food_catalogue(foods, data["grocery_items"], data["recipes"]))
    for bad in ({"db": "USDA FDC", "id": 1}, {"book": "Encyclopedia of Foods"}, "somewhere"):
        foods[0]["source"] = bad
        assert any("source" in p for p in validate_food_catalogue(foods, data["grocery_items"], data["recipes"])), bad
    foods[0]["source"] = {"book": "Encyclopedia of Foods", "page": "168"}
    assert validate_food_catalogue(foods, data["grocery_items"], data["recipes"]) == []


def test_a_food_with_a_price_or_brand_is_rejected():
    from app.food_catalogue import validate_food_catalogue
    data = food_catalogue()
    for key in ("price_egp", "brand"):
        foods = [dict(data["foods"][0], **{key: "x"}), *data["foods"][1:]]
        assert any("no prices or brands" in p for p in validate_food_catalogue(foods, data["grocery_items"], data["recipes"])), key


def test_every_meal_has_an_essential_ingredient_and_known_foods():
    data = food_catalogue()
    foods = {f["id"] for f in data["foods"]}
    for r in data["recipes"]:
        assert any(i.get("essential") for i in r["ingredients"]), r["id"]
        assert all(i["food"] in foods for i in r["ingredients"]), r["id"]


def test_a_recipe_with_a_bad_kind_source_or_base_amount_is_rejected():
    from app.food_catalogue import validate_food_catalogue
    data = food_catalogue()
    good = data["recipes"][0]
    ing = dict(good["ingredients"][0])
    for bad, message in ((dict(good, kind="dessert"), "kind must be meal or treat"),
                         (dict(good, kind="retired"), "kind must be meal or treat"),
                         (dict(good, source="a website"), "source must be"),
                         (dict(good, source={"book": "Diet & Cheat Book 1"}), "source must be"),
                         ({k: v for k, v in good.items() if k != "source"}, "source must be"),
                         (dict(good, video_url="youtube.com/x"), "video_url"),
                         (dict(good, ingredients=[dict(ing, base_amount="book"), *good["ingredients"][1:]]), "base_amount must be rafeqi"),
                         (dict(good, ingredients=[ing, ing, *good["ingredients"][1:]]), "listed twice"),
                         (dict(good, ingredients=[dict(i, essential=False) for i in good["ingredients"]]), "essential"),
                         (dict(good, ingredients=[dict(ing, food="unicorn")]), "doesn't exist")):
        assert any(message in p for p in validate_food_catalogue(data["foods"], data["grocery_items"], [bad, *data["recipes"][1:]])), message
    foods = [dict(data["foods"][0], base="nope"), *data["foods"][1:]]
    assert any("base nope" in p for p in validate_food_catalogue(foods, data["grocery_items"], data["recipes"]))


# ── Swapping one meal (engine/meals.py swap_options) ──

def _swaps(p, t, week):
    """Every swap option of every meal of the week: (day, index, option)."""
    from app.engine.meals import swap_options

    targets = Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g)
    for d in sorted({m.date for m in week.meals}):
        day = week.day(d)
        for i in range(len(day)):
            for o in swap_options(day, i, targets, p, RECIPES, FOODS):
                yield day, i, o


def _day_with(day, i, o):
    tot = {"protein": 0.0, "carbs": 0.0, "fat": 0.0}
    for m in day[:i] + [o] + day[i + 1:]:
        for k, v in macros(m.amounts_dict, FOODS).items():
            if k in tot:
                tot[k] += v
    return kcal_of(tot["protein"], tot["carbs"], tot["fat"]), tot["protein"]


def test_swap_options_keep_the_day_within_50_kcal():
    """Each option is sized (protein and carb dials) so the day stays within ±50 kcal with the protein target; only
    when a recipe can't, its closest size within ±100 is offered, after the ones that can."""
    m = load_rules()["nutrition"]["meals"]
    p = person()
    t, week = week_for(p)
    offs: dict = {}  # (date, meal) → each option's kcal off, in the order offered
    for day, i, o in _swaps(p, t, week):
        kcal, protein = _day_with(day, i, o)
        assert abs(kcal - t.calories) <= m["relax_calorie_kcal"] + 0.5
        assert protein >= t.protein_g - 0.5
        offs.setdefault((day[0].date, i), []).append(abs(kcal - t.calories))
        assert o.slot == day[i].slot and o.recipe_id not in {x.recipe_id for x in day}
    ok = m["calorie_tolerance_kcal"] + 0.5
    first = [x for o in offs.values() for x in o[:4]]  # the list the Swap sheet opens with
    assert first and sum(x <= ok for x in first) >= len(first) * 0.9
    for key, o in offs.items():  # the options within ±50 come first; the closest ±100 ones only after them
        assert o == sorted(o, key=lambda x: x > ok) or all(x > ok for x in o), (key, o)
    # Almost every meal has a swap within ±50 (with protein kept at target, a day with no spare protein may not).
    assert sum(o[0] <= ok for o in offs.values()) >= len(offs) * 0.9


def test_swap_options_are_within_limits_and_add_up():
    p = person()
    t, week = week_for(p)
    options = [o for _, _, o in _swaps(p, t, week)]
    assert options
    for o in options:
        r = BY_ID[o.recipe_id]
        assert [f for f, _ in o.amounts] == [f for f, _ in r.ingredients]
        for (fid, _), part in zip(r.ingredients, r.parts):
            if part in ("protein", "carb"):
                lim = limit_for(fid)
                assert lim.min - 0.01 <= o.amounts_dict[fid] <= lim.max + 0.01, (o.recipe_id, fid)
        mac = macros(o.amounts_dict, FOODS)
        assert (o.protein, o.carbs, o.fat) == (round(mac["protein"]), round(mac["carbs"]), round(mac["fat"]))
        assert o.kcal == round(kcal_of(mac["protein"], mac["carbs"], mac["fat"]))


def test_swap_options_are_every_meal_that_fits():
    """The Swap sheet shows four at a time and "Show other options" the next four, so all of them are returned."""
    from app.engine.meals import swap_options

    p = person()
    t, week = week_for(p)
    day = week.day(WEEK)
    targets = Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g)
    lists = [[o.recipe_id for o in swap_options(day, i, targets, p, RECIPES, FOODS)] for i in range(len(day))]
    assert max(map(len, lists)) > 8
    assert all(len(ids) == len(set(ids)) for ids in lists)


def test_swap_options_respect_dislikes_and_bans():
    from app.engine.meals import swap_options

    p = person(dislikes=("fish",), allergies=("eggs",))
    t, week = week_for(p)
    day = week.day(WEEK)
    targets = Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g)
    seen = 0
    for i in range(len(day)):
        options = swap_options(day, i, targets, p, RECIPES, FOODS)
        seen += len(options)
        assert not any(BY_ID[o.recipe_id].tags & {"fish", "eggs"} for o in options)
        assert all(BY_ID[o.recipe_id].kind == "meal" for o in options)
        if options:
            banned = frozenset(o.recipe_id for o in options)
            assert not {o.recipe_id for o in swap_options(day, i, targets, p, RECIPES, FOODS, banned)} & banned
    assert seen > 0


# ── Recovery: the fibre minimum ──────────────────────────────────────────────
def day_fibre(week, d):
    total = 0.0
    for m in week.day(d):
        r = BY_ID.get(m.recipe_id)
        per100 = dict(zip((f for f, _ in r.ingredients), r.fiber100))
        total += sum(per100[f] * g / 100 for f, g in m.amounts)
    return total


def plain_targets(p, **kw):
    t = compute_targets(p)
    return Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g, **kw)


def test_recipe_fibre_comes_from_its_foods():
    foods = {f["id"]: f for f in food_catalogue()["foods"]}
    r = next(r for r in RECIPES if r.id.startswith("d06_"))  # lentil soup
    assert r.fiber == pytest.approx(sum(foods[f]["fiber"] * g / 100 for f, g in r.ingredients))
    assert any(x.fiber > 0 for x in RECIPES)


def test_fibre_minimum_met_when_feasible_and_relaxed_with_reason_when_not():
    p = person()
    plain = plan_week(WEEK, p, plain_targets(p), RECIPES, foods=FOODS)
    wanted = 30
    ok = plan_week(WEEK, p, plain_targets(p, fiber_min_g=wanted), RECIPES, foods=FOODS)
    assert all(day_fibre(ok, d) >= wanted - 0.5 for d in {m.date for m in ok.meals})
    assert not any(r.rule == "recovery.nutrition.fibre_relaxed" for r in ok.reasons)
    # nobody can eat 400 g of fibre: the minimum is dropped for the days that cannot meet it, and the plan says so
    hard = plan_week(WEEK, p, plain_targets(p, fiber_min_g=400), RECIPES, foods=FOODS)
    lines = [r for r in hard.reasons if r.rule == "recovery.nutrition.fibre_relaxed"]
    assert len(lines) == 1 and lines[0].en and lines[0].ar and lines[0].source and "400" in lines[0].en
    assert len(hard.meals) == len(plain.meals)


def test_the_fibre_minimum_never_pushes_protein_below_its_target():
    """Fibre and protein compete: beans give the fibre but little protein, chicken the protein but no fibre. 30 g of
    fibre fits only by easing protein (and calories), so the fibre minimum is dropped first (fibre_relaxed) and every
    day keeps its full protein and calorie limits: the healing protein floor outranks fibre."""
    from app.engine.types import FoodInfo, RecipeInfo

    slots = ("breakfast", "lunch", "snack", "dinner")
    foods = {}

    def r(rid, protein, fiber):
        carbs = (500 - 4 * protein - 9 * 15) / 4  # 500 kcal by 4/4/9
        foods[rid] = FoodInfo(id=rid, name={"en": rid, "ar": rid}, role="flavour", tags=frozenset(), kcal=500, protein=protein,
                              carbs=carbs, fat=15)
        return RecipeInfo(id=rid, name={"en": rid, "ar": rid}, slots=slots, prep_min=5, cook_min=5, batch=1, tags=frozenset(),
                          kcal=500, protein=protein, carbs=carbs, fat=15, ingredients=((rid, 100),), fiber=fiber,
                          per100=((500, protein, carbs, 15),), fiber100=(fiber,), parts=("fixed",))
    pool = [r("beans_a", 10, 15), r("beans_b", 10, 15), r("chicken_a", 56, 0), r("chicken_b", 56, 0), r("chicken_c", 56, 0)]
    t = Targets(2000, 150, 200, 60, fiber_min_g=30)
    w = plan_week(WEEK, person(), t, pool, foods=foods)
    days = sorted({m.date for m in w.meals})
    assert len(days) == 7
    for d in days:
        assert sum(m.protein for m in w.day(d)) >= t.protein, d
        assert abs(sum(m.kcal for m in w.day(d)) - t.calories) <= 50, d
    assert "protein" not in w.relaxed and "calories" not in w.relaxed
    assert any(x.rule == "recovery.nutrition.fibre_relaxed" for x in w.reasons)


PERSONA_KEYS = ["beginner_woman", "shoulder_man", "advanced_lifter", "health_flag", "ramadan_two_meals"]


def _spy_statuses(monkeypatch):
    import app.engine.meals as meals

    statuses, real = [], meals.milp

    def spy(*a, **k):
        res = real(*a, **k)
        if res.x is not None:  # a fibre step with no day found in FIBRE_TIME_LIMIT is "doesn't fit", never a plan
            statuses.append(res.status)
        return res
    monkeypatch.setattr(meals, "milp", spy)
    return statuses


@pytest.mark.parametrize("key", PERSONA_KEYS)
def test_every_persona_meets_a_30_g_fibre_minimum_every_day(key):
    from personas import PERSONAS

    _, p, start = PERSONAS[key]
    w = plan_week(start, p, plain_targets(p, fiber_min_g=30), RECIPES, foods=FOODS)
    days = sorted({m.date for m in w.meals})
    assert len(days) == 7
    assert all(day_fibre(w, d) >= 30 - 1e-6 for d in days), [round(day_fibre(w, d), 1) for d in days]
    assert not any(r.rule == "recovery.nutrition.fibre_relaxed" for r in w.reasons)


@pytest.mark.parametrize("key,fibre", [("beginner_woman", 30), ("advanced_lifter", 30), ("health_flag", 30), ("beginner_woman", 400)])
def test_a_fibre_constrained_week_still_solves_to_the_gap_and_as_fast(key, fibre, monkeypatch):
    """The fibre minimum (even an impossible one) must not bring back solves that stop at the time limit, and a week
    takes about as long as one without it: measured 1.3-2.7x here (fibre solves are a little heavier), so the bound is
    3x plus 1.5 s of slack for a slow or busy machine."""
    import time

    from personas import PERSONAS

    _, p, start = PERSONAS[key]
    t0 = time.perf_counter()
    plan_week(start, p, plain_targets(p), RECIPES, foods=FOODS)
    base = time.perf_counter() - t0
    statuses = _spy_statuses(monkeypatch)
    t0 = time.perf_counter()
    plan_week(start, p, plain_targets(p, fiber_min_g=fibre), RECIPES, foods=FOODS)
    took = time.perf_counter() - t0
    assert statuses and 1 not in statuses  # 1 = stopped by the time (or node) limit
    assert took <= 3 * base + 1.5, (took, base)


def test_every_recipe_has_a_known_family_and_a_bad_one_is_rejected():
    from app.food_catalogue import MEAL_FAMILIES, validate_food_catalogue
    data = food_catalogue()
    assert validate_food_catalogue(data["foods"], data["grocery_items"], data["recipes"]) == []
    assert {r["family"] for r in data["recipes"]} <= MEAL_FAMILIES and len(MEAL_FAMILIES) == 23
    for bad in ("chiken", None, ""):
        recipes = [dict(data["recipes"][0], family=bad), *data["recipes"][1:]]
        if bad is None:
            del recipes[0]["family"]
        assert any("family" in p for p in validate_food_catalogue(data["foods"], data["grocery_items"], recipes)), bad


CHEESES = {"white_cheese", "cottage_cheese", "light_cheese", "light_cheese_slices", "mozzarella"}


def test_cheese_is_always_written_in_grams():
    """Owner, 2026-11-30: cheese in a recipe shows grams ("40 g"), never a piece or a slice."""
    from app.food_catalogue import validate_food_catalogue
    data = food_catalogue()
    assert {f["id"] for f in data["foods"] if f.get("amount_in_grams")} == CHEESES
    lines = [(r["id"], i) for r in data["recipes"] for i in r["ingredients"] if i["food"] in CHEESES]
    assert lines, "the recipes use cheese"
    for rid, i in lines:
        g = round(i["grams"])
        assert (i["en"], i["ar"]) == (f"{g} g", f"{g} جم"), rid
    # The loader refuses a cheese in pieces.
    recipes = [dict(r, ingredients=[dict(i, en="1 piece", ar="حتة") if i["food"] in CHEESES else i for i in r["ingredients"]])
               for r in data["recipes"]]
    problems = validate_food_catalogue(data["foods"], data["grocery_items"], recipes)
    assert any("must be written in grams" in p for p in problems)
