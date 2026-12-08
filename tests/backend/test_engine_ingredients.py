"""Removing an ingredient (app/engine/ingredients.py): same-role replacements, sized to what they replace; the day kept
on target afterwards; and later meal plans never using a food the person removed for good (app/engine/meals.py)."""

import re
from dataclasses import replace

import pytest

from app.engine.catalogue import foods_from_catalogue
from app.engine.ingredients import Change, DayMeal, effective, per_serving, rebalance_day, replacement_grams, replacements, totals
from app.engine.meals import Targets, eligible_recipes, plan_week
from app.engine.nutrition import compute_targets
from app.engine.parts import amounts, base_dials, limit_for
from app.engine.rules import load_rules
from engine_fixtures import food_catalogue, recipe_infos
from personas import PERSONAS

FOODS = foods_from_catalogue(food_catalogue())
RECIPES = {r.id: r for r in recipe_infos()}


# ── Replacements ──

def ids(opts):
    return [f.id for f, _ in opts]


def test_eggs_are_replaced_by_cheese_or_yogurt_never_meat_or_bread():
    opts = replacements("egg", 100, {f for f, _ in RECIPES["b31_ful_medames"].ingredients}, FOODS, set(), set())
    assert 1 <= len(opts) <= 3
    assert all(FOODS[i].role == "eggsDairy" for i in ids(opts))
    # Any dairy food of the bigger foods table is fine, or egg whites (a different food from whole eggs).
    assert set(ids(opts)) <= {"egg_white", "white_cheese", "cottage_cheese", "yogurt", "yogurt_low_fat", "greek_yogurt", "milk", "skim_milk",
                              "light_cheese", "light_cheese_slices", "mozzarella"}


def test_a_replacement_gives_about_the_same_protein_carbs_or_fat():
    for food, cand, key in (("egg", "cottage_cheese", "protein"), ("chicken_breast", "fish_fillet", "protein"),
                            ("rice", "potato", "carbs"), ("olive_oil", "tahini", "fat")):
        g = replacement_grams(FOODS[food], 100, FOODS[cand])
        removed, added = getattr(FOODS[food], key) * 100 / 100, getattr(FOODS[cand], key) * g / 100
        cap = 100 * load_rules()["nutrition"]["ingredients"]["max_replacement_factor"]
        assert g % 5 == 0 and (abs(added - removed) <= max(0.15 * removed, 1.5) or g == cap), (food, cand, g)
    assert replacement_grams(FOODS["tomato"], 60, FOODS["cucumber"]) == 60  # vegetables: the same grams


def test_flavours_have_no_replacement():
    assert replacements("cumin", 1, set(), FOODS, set(), set()) == []
    assert replacements("garlic", 5, set(), FOODS, set(), set()) == []


def test_replacements_respect_allergies_dislikes_and_whats_already_there():
    opts = replacements("egg", 100, {"egg", "egg_white"}, FOODS, {"lactose", "dairy"}, set())
    assert opts == []  # every other eggs/dairy food has lactose
    gone = {f for f in FOODS if f.startswith("beef_")} | {"pigeon", "turkey_breast"}  # beef_mince, beef_lean, beef_liver…
    opts = replacements("chicken_breast", 150, {"chicken_breast"}, FOODS, {"fish", "shellfish"}, gone)
    assert ids(opts) == []  # fish and shellfish are allergy tags here and the rest was removed for good: nothing else has this role
    opts = replacements("chicken_breast", 150, {"chicken_breast", "fish_fillet"}, FOODS, {"shellfish"}, set())
    assert 1 <= len(opts) <= 3 and all(FOODS[i].role == "protein" and i not in ("chicken_breast", "fish_fillet", "shrimp") for i in ids(opts))


def test_the_same_food_in_another_form_is_never_its_replacement():
    """Oat flour is oats ground (`base: oats`), chocolate peanut butter is peanut butter: neither replaces the other."""
    assert FOODS["oat_flour"].base == "oats" and FOODS["chocolate_peanut_butter"].base == "peanut_butter"
    assert "oats" not in ids(replacements("oat_flour", 50, {"oat_flour"}, FOODS, set(), set()))
    assert "oat_flour" not in ids(replacements("oats", 50, {"oats"}, FOODS, set(), set()))
    assert "peanut_butter" not in ids(replacements("chocolate_peanut_butter", 16, set(), FOODS, set(), set()))
    assert "chocolate_peanut_butter" not in ids(replacements("peanut_butter", 16, set(), FOODS, set(), set()))
    # Foods that only share a role are still offered (rice for oat flour, tahini for peanut butter).
    assert replacements("oat_flour", 50, {"oat_flour"}, FOODS, set(), set())
    # Supplements and milk substitutes are no swap in either direction (whey for eggs, almond milk for eggs).
    for food in ("whey_protein", "almond_milk"):
        assert replacements(food, 30, set(), FOODS, set(), set()) == []
    assert not {"whey_protein", "almond_milk"} & set(ids(replacements("egg", 100, {"egg"}, FOODS, set(), set())))


def test_effective_ingredients_and_their_macros():
    r = RECIPES["b31_ful_medames"]
    out = effective(r.ingredients, [Change("egg"), Change("olive_oil", "tahini", 10)])
    assert "egg" not in dict(out) and dict(out)["tahini"] == 10 and len(out) == len(r.ingredients) - 1
    full, less = per_serving(list(r.ingredients), FOODS), per_serving(out, FOODS)
    assert less["protein"] < full["protein"] and full["kcal"] == pytest.approx(r.kcal)


# ── Rebalancing the day ──

def day_from(recipe_ids, locked=False):
    out = []
    for i, rid in enumerate(recipe_ids):
        r = RECIPES[rid]
        d = base_dials(r)
        out.append(DayMeal(f"m{i}", r.name, r, d, amounts(r, d), (), locked))
    return out


def test_rebalance_moves_other_meals_by_at_most_two_steps():
    meals = day_from(["b31_ful_medames", "l01_tandoori_chicken_biryani", "s05_greek_yogurt_strawberries", "l13_molokhia_chicken_rice"])
    planned = {m.id: m.planned for m in meals}
    before = totals(meals, planned, FOODS)
    calories, protein = round(before["kcal"]), round(before["protein"]) - 2  # the plan was on target
    meals[0] = replace(meals[0], changes=(Change("fava_beans"),))  # a follower of the protein part, gone today
    assert totals(meals, planned, FOODS)["protein"] < protein  # the day fell short
    rb = rebalance_day(meals, calories, protein, before, foods=FOODS)
    after = totals(meals, rb.dials, FOODS)
    tol = load_rules()["nutrition"]["meals"]["calorie_tolerance_kcal"]
    assert rb.on_target and after["protein"] >= protein - 0.5 and abs(after["kcal"] - calories) <= tol + 0.5
    most = load_rules()["nutrition"]["ingredients"]["max_dial_change"]
    assert most == 2
    for m in meals:
        d = rb.dials[m.id]
        assert abs(d.protein - m.planned.protein) <= most and abs(d.carb - m.planned.carb) <= most
    changed = [r for r in rb.reasons if r.rule == "nutrition.ingredients.rebalanced"]
    assert changed and all(re.fullmatch(r".+: .+ \d+ g → \d+ g", r.en) for r in changed), [r.en for r in changed]


def test_a_day_still_on_target_keeps_its_dials():
    meals = day_from(["b31_ful_medames", "l01_tandoori_chicken_biryani"])
    planned = {m.id: m.planned for m in meals}
    before = totals(meals, planned, FOODS)
    rb = rebalance_day(meals, round(before["kcal"]), round(before["protein"]), before, foods=FOODS)
    assert rb.dials == planned and rb.reasons[0].rule == "nutrition.ingredients.on_target"


def test_eaten_meals_never_move_and_a_snack_is_suggested_when_dials_cant_close_the_gap():
    meals = day_from(["b31_ful_medames", "l01_tandoori_chicken_biryani"], locked=True)
    planned = {m.id: m.planned for m in meals}
    before = totals(meals, planned, FOODS)
    snacks = [r for r in recipe_infos() if r.slots == ("snack",) and r.kind == "meal"]
    rb = rebalance_day(meals, round(before["kcal"]) + 300, round(before["protein"]) + 15,
                       before | {"protein": before["protein"] + 15}, snacks, FOODS)
    assert rb.dials == planned and not rb.on_target
    assert rb.snack and rb.snack["protein"] >= 14 and rb.reasons[0].rule == "nutrition.ingredients.snack"
    assert rb.reasons[0].en.startswith("Still 15 g protein short: add ") and f"{rb.snack['grams']} g" in rb.reasons[0].en


def test_eaten_meals_never_move():
    meals = day_from(["b31_ful_medames", "l01_tandoori_chicken_biryani", "l13_molokhia_chicken_rice"])
    meals[1] = replace(meals[1], locked=True)
    planned = {m.id: m.planned for m in meals}
    before = totals(meals, planned, FOODS)
    meals[0] = replace(meals[0], changes=(Change("fava_beans"),))
    rb = rebalance_day(meals, round(before["kcal"]), round(before["protein"]), before, foods=FOODS)
    assert rb.dials["m1"] == planned["m1"]


def test_replacement_is_sized_to_the_same_role_and_within_its_limit():
    opts = dict((f.id, g) for f, g in replacements("chicken_breast", 150, {"chicken_breast"}, FOODS, set(), set()))
    assert opts and all(FOODS[f].role == "protein" for f in opts)
    for f, g in opts.items():
        try:
            lim = limit_for(f)
        except KeyError:
            continue
        assert lim.min <= g <= lim.max, (f, g)


# ── Later plans never bring a removed food back ──

def test_a_disliked_food_is_left_out_and_recipes_it_is_essential_to_are_dropped():
    p = replace(PERSONAS["beginner_woman"][1], disliked_foods=("egg", "cucumber"))
    pool = {r.id: r for r in eligible_recipes(list(recipe_infos()), p)}
    assert "b32_shakshuka" not in pool and "b31_ful_medames" not in pool  # eggs are their lead protein
    biryani = pool["l01_tandoori_chicken_biryani"]
    full = RECIPES["l01_tandoori_chicken_biryani"].protein
    assert "cucumber" not in dict(biryani.ingredients) and full - 1 < biryani.protein < full  # cucumber has a little protein


@pytest.mark.parametrize("key", sorted(PERSONAS))
def test_a_regenerated_week_never_uses_a_disliked_food(key):
    _, p, start = PERSONAS[key]
    p = replace(p, disliked_foods=("egg", "tomato"))
    t = compute_targets(p)
    week = plan_week(start, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), list(recipe_infos()), foods=FOODS)
    for m in week.meals:
        assert not {"egg", "tomato"} & set(m.amounts_dict), (key, m.recipe_id)
