"""The meal optimizer (engine/meals.py) and the grocery list (engine/grocery.py)."""

import datetime as dt
import math
import re

import pytest

from app.engine.catalogue import grocery_from_catalogue
from app.engine.grocery import CATEGORY_ORDER, as_text, build_grocery_list, item_grams
from app.engine.meals import Targets, day_slots, is_ramadan, plan_week
from app.engine.nutrition import compute_targets
from app.engine.rules import load_rules
from app.engine.types import Person
from engine_fixtures import food_catalogue, recipe_infos

WEEK = dt.date(2026, 10, 3)
RECIPES = list(recipe_infos())
BY_ID = {r.id: r for r in RECIPES}


def person(**kw) -> Person:
    base = dict(sex="male", age=29, height_cm=180, weight_kg=80, goal="loseFat", pace="steady", experience="intermediate",
                days_per_week=4, session_minutes=60, location="gym", meals_per_day=4, cooking_minutes=60)
    return Person(**(base | kw))


def week_for(p: Person, start=WEEK, banned=frozenset()):
    t = compute_targets(p)
    return t, plan_week(start, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), RECIPES, banned)


def test_recipe_macros_come_from_the_ingredients():
    foods = {f["id"]: f for f in food_catalogue()["foods"]}
    r = BY_ID["r_zabadi_oats"]
    p, c, f_ = (sum(foods[f][k] * g / 100 for f, g in r.ingredients) for k in ("protein", "carbs", "fat"))
    assert r.kcal == pytest.approx(4 * p + 4 * c + 9 * f_)  # 4/4/9, never the foods' USDA kcal
    assert r.tags == {"dairy", "lactose", "gluten"}


def test_every_day_hits_calories_within_5_percent_and_protein():
    t, w = week_for(person())
    tol = load_rules()["nutrition"]["meals"]["calorie_tolerance_pct"] / 100
    assert w.relaxed == []
    for d in {m.date for m in w.meals}:
        tot = w.totals(d)
        assert abs(tot["kcal"] - t.calories) <= t.calories * tol + 4, d  # + rounding of each meal
        assert tot["protein"] >= t.protein_g - 2, d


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
    """With the recipe book (55 recipes) a near-perfect first day used to run into the solver's 10 s limit (a relative
    gap never closes around 0); the objective offset in meals.py makes every day finish on the gap (status 0), so a
    week takes seconds and is the same on every machine."""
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


def test_a_treat_is_never_put_on_a_plan_even_when_meal_times_are_eased():
    treats = {r.id for r in RECIPES if r.kind == "treat"}
    assert len(treats) == 7 and all(BY_ID[t].slots for t in treats)
    # "slots" eased (any recipe at any meal time) and only treats left at snack time: still no treat.
    for p in (person(meals_per_day=5), person(dislikes=("fish", "beef"), allergies=("lactose",), meals_per_day=5),
              person(meals_per_day=3, fasting=("ramadan",))):
        _, w = week_for(p)
        assert not {m.recipe_id for m in w.meals} & treats
    _, w = week_for(person(meals_per_day=5), start=dt.date(2027, 2, 13))  # Ramadan week: snacks after iftar
    assert not {m.recipe_id for m in w.meals} & treats
    from app.engine.meals import eligible_recipes, swap_options
    assert not {r.id for r in eligible_recipes(RECIPES, person())} & treats  # swaps and the rebalancing snack use this
    t, w = week_for(person(meals_per_day=5))
    day = w.day(WEEK)
    snack = next(i for i, m in enumerate(day) if m.slot == "snack")
    assert not {o.recipe_id for o in swap_options(day, snack, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), person(meals_per_day=5),
                                                  RECIPES, limit=50)} & treats


def test_a_meal_time_with_no_suitable_recipe_borrows_one_and_says_so():
    # Every snack left has dairy (the two dairy-free ones are banned, as a weekly review can do), and no treat is borrowed.
    _, w = week_for(person(dislikes=("fish", "beef"), allergies=("lactose",)), banned=frozenset({"r_oven_fries", "r_chickpea_soup"}))
    assert "slots" in w.relaxed and any(r.rule == "nutrition.meals.relaxed.slots" for r in w.reasons)
    assert all(m.slot != "snack" or "snack" not in BY_ID[m.recipe_id].slots for m in w.meals)


def test_each_recipe_suits_its_slot_and_portions_are_quarters_within_bounds():
    _, w = week_for(person(meals_per_day=5))
    mr = load_rules()["nutrition"]["meals"]
    for m in w.meals:
        assert m.slot in BY_ID[m.recipe_id].slots
        assert mr["portion_min"] <= m.portion <= mr["portion_max"] and (m.portion * 4).is_integer()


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
    _, w = week_for(person(meals_per_day=5, cooking_minutes=15))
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
    _, w = week_for(person(), banned=frozenset({"r_koshary", "r_ful_eggs"}))
    assert not {m.recipe_id for m in w.meals} & {"r_koshary", "r_ful_eggs"}


def test_same_answers_give_the_same_week():
    assert week_for(person())[1].meals == week_for(person())[1].meals


# ── Grocery list ──────────────────────────────────────────────────────────────
ITEMS, FOOD_MAP = grocery_from_catalogue(food_catalogue())
INGREDIENTS = {r.id: list(r.ingredients) for r in RECIPES}


def grocery(pantry=None):
    _, w = week_for(person())
    meals = [(m.recipe_id, m.portion) for m in w.meals]
    return meals, build_grocery_list(meals, INGREDIENTS, FOOD_MAP, ITEMS, pantry)


def test_totals_match_the_meal_plan():
    meals, lines = grocery()
    expected: dict[str, float] = {}
    for rid, portion in meals:
        for food, grams in BY_ID[rid].ingredients:
            item, ratio = FOOD_MAP[food]
            expected[item] = expected.get(item, 0) + grams * portion * ratio
    assert item_grams(meals, INGREDIENTS, FOOD_MAP) == pytest.approx(expected)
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


def test_the_recipe_book_is_loaded_with_kinds_sources_and_essential_ingredients():
    data = food_catalogue()
    recipes, foods = data["recipes"], {f["id"] for f in data["foods"]}
    book = [r for r in recipes if r["source"] != "Rafeqi"]
    assert len(book) == 49 and sum(r["kind"] == "treat" for r in recipes) == 7
    assert all(r["source"]["book"] == "Diet & Cheat Book 1" and 4 <= int(r["source"]["page"]) <= 40 for r in book)
    assert {r["id"] for r in recipes if r["source"] == "Rafeqi"} == {"r_ful_eggs", "r_koshary", "r_lentil_soup_chicken", "r_shakshuka",
                                                                     "r_cheese_sandwich", "r_zabadi_oats"}
    for r in recipes:
        assert any(i.get("essential") for i in r["ingredients"]), r["id"]
        assert all(i["food"] in foods for i in r["ingredients"]), r["id"]
    planned = [i for r in recipes for i in r["ingredients"] if i.get("base_amount")]
    assert planned and all(i["base_amount"] == "rafeqi" for i in planned)
    # Treats never carry "kind: meal" by accident: they're the book's desserts section (pp. 24-30).
    assert {int(r["source"]["page"]) for r in recipes if r["kind"] == "treat"} == set(range(24, 31))


def test_a_recipe_with_a_bad_kind_source_or_base_amount_is_rejected():
    from app.food_catalogue import validate_food_catalogue
    data = food_catalogue()
    good = data["recipes"][0]
    ing = dict(good["ingredients"][0])
    for bad, message in ((dict(good, kind="dessert"), "kind must be meal or treat"),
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

def test_swap_options_keep_the_day_within_limits():
    from app.engine.meals import swap_options

    p = person()
    t, week = week_for(p)
    tol = load_rules()["nutrition"]["meals"]["calorie_tolerance_pct"]
    step = load_rules()["nutrition"]["meals"]["portion_step"]
    found = 0
    for d in sorted({m.date for m in week.meals}):
        day = week.day(d)
        for i, current in enumerate(day):
            for o in swap_options(day, i, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), p, RECIPES):
                found += 1
                rest = [m for j, m in enumerate(day) if j != i]
                assert abs(sum(m.kcal for m in rest) + o.kcal - t.calories) <= t.calories * tol / 100
                assert sum(m.protein for m in rest) + o.protein >= t.protein_g
                assert o.slot == current.slot and o.slot in BY_ID[o.recipe_id].slots
                assert o.recipe_id not in {m.recipe_id for m in day}
                assert (o.portion / step).is_integer()
    assert found > 0


def test_swap_options_respect_dislikes_and_bans():
    from app.engine.meals import swap_options

    p = person(dislikes=("fish",), allergies=("eggs",))
    t, week = week_for(p)
    day = week.day(WEEK)
    targets = Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g)
    for i in range(len(day)):
        options = swap_options(day, i, targets, p, RECIPES)
        assert not any(BY_ID[o.recipe_id].tags & {"fish", "eggs"} for o in options)
        if options:
            banned = frozenset(o.recipe_id for o in options)
            assert not {o.recipe_id for o in swap_options(day, i, targets, p, RECIPES, banned)} & banned


# ── Recovery: the fibre minimum ──────────────────────────────────────────────
def day_fibre(week, d):
    return sum(BY_ID[m.recipe_id].fiber * m.portion for m in week.day(d))


def test_recipe_fibre_comes_from_its_foods():
    foods = {f["id"]: f for f in food_catalogue()["foods"]}
    r = BY_ID["r_koshary"]
    assert r.fiber == pytest.approx(sum(foods[f]["fiber"] * g / 100 for f, g in r.ingredients))
    assert any(x.fiber > 0 for x in RECIPES)


def test_fibre_minimum_met_when_feasible_and_relaxed_with_reason_when_not():
    p = person()
    t = compute_targets(p)
    plain = plan_week(WEEK, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), RECIPES)
    wanted = 30
    ok = plan_week(WEEK, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g, fiber_min_g=wanted), RECIPES)
    assert all(day_fibre(ok, d) >= wanted - 0.5 for d in {m.date for m in ok.meals})
    assert not any(r.rule == "recovery.nutrition.fibre_relaxed" for r in ok.reasons)
    assert not any(BY_ID[m.recipe_id].kind == "treat" for m in ok.meals)
    # nobody can eat 400 g of fibre: the minimum is dropped for the days that cannot meet it, and the plan says so
    hard = plan_week(WEEK, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g, fiber_min_g=400), RECIPES)
    lines = [r for r in hard.reasons if r.rule == "recovery.nutrition.fibre_relaxed"]
    assert len(lines) == 1 and lines[0].en and lines[0].ar and lines[0].source and "400" in lines[0].en
    assert len(hard.meals) == len(plain.meals)


def test_the_fibre_minimum_never_pushes_protein_below_its_target():
    """Fibre and protein compete: beans give the fibre but little protein, chicken the protein but no fibre. 30 g of
    fibre fits only by easing protein (and calories), so the fibre minimum is dropped first (fibre_relaxed) and every
    day keeps its full protein and calorie limits: the healing protein floor outranks fibre."""
    from app.engine.types import RecipeInfo

    slots = ("breakfast", "lunch", "snack", "dinner")

    def r(rid, protein, fiber):
        return RecipeInfo(id=rid, name={"en": rid, "ar": rid}, slots=slots, prep_min=5, cook_min=5, batch=1, tags=frozenset(),
                          kcal=500, protein=protein, carbs=50, fat=15, ingredients=(("x", 100),), fiber=fiber)
    pool = [r("beans_a", 10, 15), r("beans_b", 10, 15), r("chicken_a", 56, 0), r("chicken_b", 56, 0), r("chicken_c", 56, 0)]
    t = Targets(2000, 150, 200, 60, fiber_min_g=30)
    w = plan_week(WEEK, person(), t, pool)
    days = sorted({m.date for m in w.meals})
    assert len(days) == 7
    for d in days:
        assert sum(m.protein for m in w.day(d)) >= t.protein, d
        assert abs(sum(m.kcal for m in w.day(d)) - t.calories) <= t.calories * 0.05, d
    assert "protein" not in w.relaxed and "calories" not in w.relaxed
    assert any(x.rule == "recovery.nutrition.fibre_relaxed" for x in w.reasons)


PERSONA_KEYS = ["beginner_woman", "shoulder_man", "advanced_lifter", "health_flag", "ramadan_two_meals"]


def _spy_statuses(monkeypatch):
    import app.engine.meals as meals

    statuses, real = [], meals.milp

    def spy(*a, **k):
        res = real(*a, **k)
        statuses.append(res.status)
        return res
    monkeypatch.setattr(meals, "milp", spy)
    return statuses


@pytest.mark.parametrize("key", PERSONA_KEYS)
def test_every_persona_meets_a_30_g_fibre_minimum_every_day(key):
    from personas import PERSONAS

    _, p, start = PERSONAS[key]
    t = compute_targets(p)
    w = plan_week(start, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g, fiber_min_g=30), RECIPES)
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
    t = compute_targets(p)
    plain = Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g)
    t0 = time.perf_counter()
    plan_week(start, p, plain, RECIPES)
    base = time.perf_counter() - t0
    statuses = _spy_statuses(monkeypatch)
    t0 = time.perf_counter()
    plan_week(start, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g, fiber_min_g=fibre), RECIPES)
    took = time.perf_counter() - t0
    assert statuses and 1 not in statuses  # 1 = stopped by the time (or node) limit
    assert took <= 3 * base + 1.5, (took, base)


def test_every_recipe_has_a_valid_visual_and_a_bad_one_is_rejected():
    from app.food_catalogue import RECIPE_VISUALS, validate_food_catalogue
    data = food_catalogue()
    assert validate_food_catalogue(data["foods"], data["grocery_items"], data["recipes"]) == []
    assert {r["visual"] for r in data["recipes"]} <= RECIPE_VISUALS
    assert len(RECIPE_VISUALS) >= 10 and "plate" in RECIPE_VISUALS
    for bad in ("chiken", None, ""):
        recipes = [dict(data["recipes"][0], visual=bad), *data["recipes"][1:]]
        if bad is None:
            del recipes[0]["visual"]
        assert any("visual" in p for p in validate_food_catalogue(data["foods"], data["grocery_items"], recipes)), bad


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
