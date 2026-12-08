"""The recipe catalogue's format (spec 6.1): ingredient parts, meal families, shared sides, sources, retired recipes."""

import copy

import pytest
from sqlalchemy import select

from functools import lru_cache


@lru_cache
def food_catalogue() -> dict:
    """Foods and grocery items only: these tests bring their own recipes."""
    from app.config import get_settings
    from app.food_catalogue import _load

    folder = get_settings().catalogue_dir
    return {"foods": _load(folder / "foods.yaml", "foods")[0], "grocery_items": _load(folder / "grocery_items.yaml", "grocery_items")[0]}


def ing(food, grams, part, essential=False):
    return {"food": food, "grams": grams, "part": part, "en": f"{grams} g", "ar": f"{grams} جم", "essential": essential}


def meal(**over):
    r = {"id": "l99_test_plate", "kind": "meal", "family": "chicken_rice", "slots": ["lunch"],
         "name": {"en": "Test plate", "ar": "طبق تجربة"}, "source": {"book": "Diet & Cheat Book 1", "page": 7},
         "storage": {"en": "Fridge", "ar": "التلاجة"}, "reheating": {"en": "Microwave", "ar": "ميكروويف"},
         "prep_min": 5, "cook_min": 20, "fridge_days": 3, "batch": 1,
         "ingredients": [ing("chicken_breast", 150, "protein", True), ing("rice_raw", 75, "carb"), ing("tomato", 100, "fibre"),
                         ing("olive_oil", 5, "fixed")],
         "steps": [{"en": "Cook it.", "ar": "اطبخه."}]}
    r.update(over)
    return r


SIDES = {"S-YR": {"name": {"en": "Yellow basmati rice", "ar": "رز بسمتي أصفر"},
                  "source": {"book": "Diet & Cheat Book 1", "page": 34},
                  "ingredients": [ing("basmati_raw", 75, "carb"), ing("turmeric", 1, "fixed")],
                  "steps": [{"en": "Boil the rice with turmeric.", "ar": "اسلق الرز بالكركم."}]}}


def problems(*recipes, sides=None):
    from app.food_catalogue import expand_sides, validate_food_catalogue

    data = food_catalogue()
    return validate_food_catalogue(data["foods"], data["grocery_items"], [expand_sides(r, sides or SIDES) for r in recipes])


def test_a_good_meal_passes():
    assert problems(meal()) == []


def test_parts_and_families_are_validated():
    r = meal()
    r["ingredients"][3] = dict(r["ingredients"][3], part="sauce")
    assert any("part" in p for p in problems(r))
    assert any("family" in p for p in problems(meal(family="dessert")))
    assert any("slots" in p for p in problems(meal(slots=["brunch"])))


def test_meals_need_protein_carb_and_fibre():
    no_carb = meal(ingredients=[i for i in meal()["ingredients"] if i["part"] != "carb"])
    assert any("needs protein, carb and fibre" in p for p in problems(no_carb))
    assert problems(dict(no_carb, slots=["snack"])) == []
    assert problems(dict(no_carb, sides=["S-YR"])) == []  # the side brings the carb


def test_sides_are_expanded_into_the_meal():
    from app.food_catalogue import expand_sides

    own = meal(ingredients=[i for i in meal()["ingredients"] if i["part"] != "carb"], sides=["S-YR"])
    r = expand_sides(own, SIDES)
    assert [i["food"] for i in r["ingredients"]] == ["chicken_breast", "tomato", "olive_oil", "basmati_raw", "turmeric"]
    assert [i["part"] for i in r["ingredients"]][-2:] == ["carb", "fixed"]
    assert [s["en"] for s in r["steps"]] == ["Cook it.", "Yellow basmati rice: boil the rice with turmeric."]
    assert r["steps"][-1]["ar"] == "رز بسمتي أصفر: اسلق الرز بالكركم."
    assert own["ingredients"][-1]["food"] == "olive_oil"  # the input is not changed
    with pytest.raises(KeyError):
        expand_sides(meal(sides=["S-NOPE"]), SIDES)


def test_a_side_food_already_in_the_meal_is_added_up_in_one_line():
    from app.food_catalogue import expand_sides

    sides = {"S-X": dict(SIDES["S-YR"], ingredients=[ing("olive_oil", 5, "fixed"), ing("rice_raw", 25, "carb")])}
    r = expand_sides(meal(sides=["S-X"]), sides)
    oil = [i for i in r["ingredients"] if i["food"] == "olive_oil"]
    rice = [i for i in r["ingredients"] if i["food"] == "rice_raw"]
    assert len(oil) == 1 and oil[0]["grams"] == 10 and len(rice) == 1 and rice[0]["grams"] == 100


def test_source_is_a_book_page_or_owner():
    assert problems(meal(source={"owner": True})) == []
    assert any("source" in p for p in problems(meal(source="Rafeqi")))
    assert any("source" in p for p in problems(meal(source={"book": "Diet & Cheat Book 1"})))


def test_seed_marks_missing_recipes_retired(db):
    from app.food_catalogue import seed_food_catalogue
    from app.models import Recipe, RecipeIngredient

    data = food_catalogue()
    old = meal(id="r_old_dish", family="chicken_rice")
    new = meal(id="l98_new_dish")
    seed_food_catalogue(db, {"foods": data["foods"], "grocery_items": data["grocery_items"], "recipes": [copy.deepcopy(old)]})
    db.commit()
    seed_food_catalogue(db, {"foods": data["foods"], "grocery_items": data["grocery_items"], "recipes": [new], "sides": SIDES})
    db.commit()
    assert db.get(Recipe, "r_old_dish").kind == "retired"
    assert db.get(Recipe, "l98_new_dish").kind == "meal"
    assert db.scalars(select(RecipeIngredient).where(RecipeIngredient.recipe_id == "r_old_dish")).all()
    parts = {i.food_id: i.part for i in db.scalars(select(RecipeIngredient).where(RecipeIngredient.recipe_id == "l98_new_dish"))}
    assert parts == {"chicken_breast": "protein", "rice_raw": "carb", "tomato": "fibre", "olive_oil": "fixed"}
