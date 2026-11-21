"""Removing an ingredient from a meal through the API: reasons, replacements, "Just this meal" / "Always", the day
rebalanced, the grocery list, essential ingredients, Undo, and later plans (regenerate, weekly review) never bringing
a removed food back.

Each test works on the first day from today (Monday 2026-09-28 on the test clock) that has the recipes it needs, so the
tests don't depend on which day the optimizer puts a meal on. Worcestershire sauce is only in the Worcestershire chicken
strips, which are on several days.
"""

from sqlalchemy import select

from app.models import GroceryItem, GroceryList, GroceryListItem, MealIngredientChange, MealPlan, Profile
from app.plans import current_plan
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)
from test_screens_api import checkin_body, planned  # noqa: F401 (fixtures)

MONDAY = "2026-09-28"


def day(c, d=MONDAY):
    return c.get(f"/api/meals/day/{d}").json()


def first_day(c, *recipes):
    """The first day from today whose meals include every one of these recipes."""
    dates = sorted(w["date"] for w in c.get("/api/meals/week").json() if w["date"] >= MONDAY)
    return next(d for d in dates if set(recipes) <= {m["recipeId"] for m in day(c, d)["meals"]})


def meal(c, recipe, d=None):
    return next(m for m in day(c, d or first_day(c, recipe))["meals"] if m["recipeId"] == recipe)


def ingredient(m, food):
    return next(i for i in m["ingredients"] if i["foodId"] == food)


def remove(c, m, food, reason="unavailable", scope="meal", replacement=None, status=200):
    r = c.post(f"/api/meals/{m['id']}/ingredients/{food}/remove", json={"reason": reason, "scope": scope, "replacementFoodId": replacement})
    assert r.status_code == status, r.text
    return r.json()


def totals(d):
    return {k: sum(m[k] for m in d["meals"]) for k in ("kcal", "proteinG")}


def all_week(c):
    return [m for w in c.get("/api/meals/week").json() for m in day(c, w["date"])["meals"]]


def grocery_grams(db, user_id, item):
    """Grams of a grocery item on the current list (the newest one; older plan versions keep theirs)."""
    db.expire_all()
    mp = db.scalar(select(MealPlan).where(MealPlan.plan_id == current_plan(db, user_id).id))
    latest = db.scalar(select(GroceryList).where(GroceryList.meal_plan_id == mp.id))  # only the latest list is kept per meal plan
    rows = db.scalars(select(GroceryListItem).where(GroceryListItem.grocery_list_id == latest.id, GroceryListItem.grocery_item_id == item))
    return sum(r.grams_needed for r in rows)


def test_every_meal_lists_its_ingredients_with_the_essential_ones_marked(planned):  # noqa: F811
    kofta = meal(planned.client, "r_chicken_kofta_oats")
    assert ingredient(kofta, "chicken_breast")["essential"] and not ingredient(kofta, "onion")["essential"]
    assert all(i["status"] == "kept" and i["name"]["en"] and i["name"]["ar"] for i in kofta["ingredients"])


def test_removing_protein_rebalances_the_day_and_keeps_protein_at_or_above_target(planned):  # noqa: F811
    c = planned.client
    plan = c.get("/api/plan").json()
    d = first_day(c, "r_ful_eggs")
    other = next(w["date"] for w in c.get("/api/meals/week").json() if w["date"] != d)
    before, untouched = totals(day(c, d)), day(c, other)
    ful = meal(c, "r_ful_eggs", d)
    after = remove(c, ful, "egg")  # no eggs at home today
    new = next(m for m in after["meals"] if m["id"] == ful["id"])
    assert ingredient(new, "egg")["status"] == "removed"
    # The meal has less protein at the same portion; the rebalance may then enlarge this meal too (shown as portionChange).
    portion = new.get("portionChange", {}).get("to", 1) / new.get("portionChange", {}).get("from", 1)
    assert new["proteinG"] / portion < ful["proteinG"]
    t = totals(after)
    assert t["proteinG"] >= min(plan["proteinG"], before["proteinG"]) - 1, (t, plan["proteinG"])
    assert abs(t["kcal"] - plan["calories"]) <= plan["calories"] * 0.08
    note = after["note"]
    assert note["onTarget"] and note["lines"][0]["en"] == "Egg removed from Ful medames, eggs & baladi bread."
    # Either other portions moved to keep the day on target (shown on the meals that moved), or the day had enough
    # protein left and nothing else moved. Both cases are tested on exact numbers in test_engine_ingredients.py.
    rebalanced = any(line["en"].startswith("To keep the day on target") for line in note["lines"])
    assert rebalanced == any("portionChange" in m for m in after["meals"])
    if not rebalanced:
        assert any(line["en"].startswith("The day is still on target") for line in note["lines"])
        assert t["proteinG"] >= plan["proteinG"]
    assert t["proteinG"] < before["proteinG"] + 15  # small moves, not a new menu
    # Other days are untouched.
    assert day(c, other) == untouched


def test_just_this_meal_changes_only_that_meal(planned, db):  # noqa: F811
    c = planned.client
    strips = meal(c, "r_chicken_strips_worcestershire_mustard")
    remove(c, strips, "worcestershire")
    week = all_week(c)
    changed = [m for m in week if any(i["foodId"] == "worcestershire" and i["status"] != "kept" for i in m["ingredients"])]
    assert [m["id"] for m in changed] == [strips["id"]]
    assert db.get(Profile, planned.id).disliked_foods == []  # "Not available" + "Just this meal": not a dislike
    assert grocery_grams(db, planned.id, "gi_worcestershire") > 0  # the other meals with these strips still need it


def test_always_changes_every_meal_and_the_grocery_list(planned, db):  # noqa: F811
    c = planned.client
    before = grocery_grams(db, planned.id, "gi_worcestershire")
    assert before > 0
    remove(c, meal(c, "r_chicken_strips_worcestershire_mustard"), "worcestershire", reason="dislike", scope="always")
    week = all_week(c)
    assert all(i["status"] == "removed" for m in week for i in m["ingredients"] if i["foodId"] == "worcestershire")
    assert db.get(Profile, planned.id).disliked_foods == ["worcestershire"]
    assert grocery_grams(db, planned.id, "gi_worcestershire") == 0  # no other meal needs it: off this week's list
    names = [i["name"]["en"] for i in c.get("/api/groceries").json()["items"]]
    assert db.get(GroceryItem, "gi_worcestershire").name_en not in names
    assert c.get("/api/groceries").json()["changeNote"]["en"] == "Updated: Worcestershire sauce removed from your meals."


def test_a_replacement_is_added_to_the_grocery_list(planned, db):  # noqa: F811
    c = planned.client
    sandwich = meal(c, "r_cheese_sandwich")
    opts = c.get(f"/api/meals/{sandwich['id']}/ingredients/white_cheese/replacements").json()
    assert not opts["essential"] and 1 <= len(opts["options"]) <= 3
    pick = opts["options"][0]
    item_of = {"yogurt": "gi_yogurt", "egg": "gi_eggs", "mozzarella": "gi_mozzarella", "light_cheese": "gi_light_cheese",
               "cottage_cheese": "gi_cottage_cheese", "milk": "gi_milk", "skim_milk": "gi_skim_milk",
               "yogurt_low_fat": "gi_low_fat_yogurt", "greek_yogurt": "gi_greek_yogurt"}  # the eggs/dairy foods the sandwich doesn't have
    assert pick["foodId"] in item_of
    cheese, extra = grocery_grams(db, planned.id, "gi_white_cheese"), grocery_grams(db, planned.id, item_of[pick["foodId"]])
    after = remove(c, sandwich, "white_cheese", replacement=pick["foodId"])
    row = ingredient(next(m for m in after["meals"] if m["id"] == sandwich["id"]), "white_cheese")
    assert row["status"] == "replaced" and row["replacement"]["foodId"] == pick["foodId"] and row["replacement"]["grams"] == pick["grams"]
    assert grocery_grams(db, planned.id, "gi_white_cheese") < cheese  # this meal no longer needs it
    assert grocery_grams(db, planned.id, item_of[pick["foodId"]]) > extra  # the replacement is bought instead
    # Only the replacements offered are accepted.
    remove(c, meal(c, "r_ful_eggs"), "olive_oil", replacement="chicken_breast", status=422)


def test_an_essential_ingredient_suggests_swapping_the_meal(planned):  # noqa: F811
    c = planned.client
    soup = meal(c, "r_chicken_kofta_oats")
    opts = c.get(f"/api/meals/{soup['id']}/ingredients/chicken_breast/replacements").json()
    assert opts["essential"] is True and opts["options"] == []
    r = c.post(f"/api/meals/{soup['id']}/ingredients/chicken_breast/remove", json={"reason": "dislike", "scope": "meal"})
    assert r.status_code == 409 and r.json()["detail"] == "essential_ingredient"
    assert c.get(f"/api/meals/{soup['id']}/swap-options").json()  # what the screen offers instead
    assert c.get(f"/api/meals/{soup['id']}/ingredients/not_in_it/replacements").status_code == 404


def test_undo_puts_everything_back(planned, db):  # noqa: F811
    c = planned.client
    d = first_day(c, "r_ful_eggs", "r_chicken_strips_worcestershire_mustard")
    start, grams = day(c, d), grocery_grams(db, planned.id, "gi_worcestershire")
    strips = meal(c, "r_chicken_strips_worcestershire_mustard", d)
    remove(c, meal(c, "r_ful_eggs", d), "egg")
    remove(c, strips, "worcestershire", reason="dislike", scope="always")
    c.delete(f"/api/meals/{meal(c, 'r_ful_eggs', d)['id']}/ingredients/egg")
    after = c.delete(f"/api/meals/{strips['id']}/ingredients/worcestershire").json()
    assert [(m["id"], m["kcal"], m["proteinG"]) for m in after["meals"]] == [(m["id"], m["kcal"], m["proteinG"]) for m in start["meals"]]
    assert "note" not in after and all(i["status"] == "kept" for m in all_week(c) for i in m["ingredients"])
    assert db.get(Profile, planned.id).disliked_foods == []
    assert grocery_grams(db, planned.id, "gi_worcestershire") == grams
    assert db.scalars(select(MealIngredientChange).where(MealIngredientChange.user_id == planned.id)).first() is None
    assert c.delete(f"/api/meals/{strips['id']}/ingredients/worcestershire").status_code == 404  # nothing left to undo


def test_always_never_comes_back_in_a_regenerated_plan(planned, db):  # noqa: F811
    c = planned.client
    remove(c, meal(c, "r_ful_eggs"), "egg", reason="dislike", scope="always")
    assert c.post("/api/plan").status_code == 200  # "regenerate my plan"
    week = all_week(c)
    assert not any(i["foodId"] == "egg" and i["status"] == "kept" for m in week for i in m["ingredients"])
    assert "r_shakshuka" not in {m["recipeId"] for m in week}  # eggs make shakshuka: it's left out
    # Eggs are still bought for the egg whites only (1 g of egg white needs 1.75 g of whole egg).
    whites = sum(round(ing[1]) for m in week for ing in [(i["foodId"], i["grams"]) for i in m["ingredients"]] if ing[0] == "egg_white")
    assert abs(grocery_grams(db, planned.id, "gi_eggs") - whites * 1.75) <= 0.01 * whites * 1.75 + 5
    egg_rows = [i for m in week for i in m["ingredients"] if i["foodId"] == "egg"]
    assert all(i["status"] == "removed" and i["change"]["reason"] == "dislike" for i in egg_rows)


def test_the_weekly_review_keeps_disliked_foods_out(planned, clock):  # noqa: F811
    c = planned.client
    remove(c, meal(c, "r_chicken_strips_worcestershire_mustard"), "mustard", reason="dislike", scope="meal")  # "I don't like it": for good
    clock.advance(days=3)
    _, body = checkin_body(c)
    assert c.post("/api/checkins", json=body).status_code == 201
    assert c.get("/api/plan").json()["version"] == 2
    week = all_week(c)
    assert not any(i["foodId"] == "mustard" and i["status"] == "kept" for m in week for i in m["ingredients"])


def test_ingredient_changes_survive_a_rebuild_that_keeps_the_meals(planned):  # noqa: F811
    """A "from now on" exercise swap makes a new plan version with the same meals: the removed egg stays removed."""
    from test_screens_api import today_session
    from test_swaps_api import alt, swap

    c = planned.client
    d = first_day(c, "r_ful_eggs")
    after = remove(c, meal(c, "r_ful_eggs", d), "egg")
    s = today_session(c)
    ex = s["exercises"][0]["exerciseId"]
    swap(c, s, ex, alt(c, s, ex)[0]["exerciseId"], scope="always")
    assert c.get("/api/plan").json()["version"] == 2
    again = day(c, d)
    assert ingredient(meal(c, "r_ful_eggs", d), "egg")["status"] == "removed"
    assert totals(again) == totals(after) and again["note"] == after["note"]
