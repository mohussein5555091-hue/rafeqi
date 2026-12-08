"""Removing an ingredient from a meal through the API: reasons, replacements, "Just this meal" / "Always", the day
rebalanced with the dials, the grocery list, essential (lead) foods, Undo, and later plans (regenerate, weekly review)
never bringing a removed food back.

The optimizer decides which meals are on the plan, so each test finds a meal by what it has (a protein food that
isn't the lead, a food in several meals, a lead food) instead of by name, from Monday 2026-09-28 on the test clock.
"""

import re

from sqlalchemy import select

from app.engine.catalogue import foods_from_db, recipes_from_db
from app.engine.energy import kcal_of
from app.engine.parts import lead_foods
from app.models import FoodGroceryItem, GroceryList, GroceryListItem, MealIngredientChange, MealPlan, Profile, RecipeIngredient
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


def week_days(c):
    return sorted(w["date"] for w in c.get("/api/meals/week").json() if w["date"] >= MONDAY)


def find(c, db, want):
    """(date, meal, food) for the first meal from Monday with an ingredient `want(row, recipe ingredient)` accepts."""
    rows = {(i.recipe_id, i.food_id): i for i in db.scalars(select(RecipeIngredient))}
    for d in week_days(c):
        for m in day(c, d)["meals"]:
            for i in m["ingredients"]:
                if i["status"] == "kept" and want(i, rows[(m["recipeId"], i["foodId"])]):
                    return d, m, i["foodId"]
    raise AssertionError("no meal on this plan has such an ingredient")


def protein_follower(c, db):
    """(date, meal, food): the food that isn't essential and gives the most protein of any meal from Monday (a protein
    food beside the lead, or yogurt in a sauce), so removing it is what most often leaves the day short."""
    foods = foods_from_db(db)
    best = max(((foods[f].protein * g / 100, d, m["id"], f) for d, m, f, g in _removable(c, db)), default=None)
    assert best, "no meal on this plan has a removable food"
    _, d, mid, f = best
    return d, next(m for m in day(c, d)["meals"] if m["id"] == mid), f


def _removable(c, db):
    rows = {(i.recipe_id, i.food_id): i for i in db.scalars(select(RecipeIngredient))}
    for d in week_days(c):
        for m in day(c, d)["meals"]:
            for i in m["ingredients"]:
                if i["status"] == "kept" and not rows[(m["recipeId"], i["foodId"])].essential:
                    yield d, m, i["foodId"], i["grams"]


def item_of(db, food):
    return db.scalar(select(FoodGroceryItem.grocery_item_id).where(FoodGroceryItem.food_id == food))


def shared_food(c, db):
    """A food that isn't essential anywhere, in two or more meals of the week, and the only food of its grocery item."""
    essential = {i.food_id for i in db.scalars(select(RecipeIngredient).where(RecipeIngredient.essential.is_(True)))}
    meals_with: dict[str, set] = {}
    for m in all_week(c):
        for i in m["ingredients"]:
            meals_with.setdefault(i["foodId"], set()).add(m["id"])
    by_item: dict[str, set] = {}
    for f in meals_with:
        by_item.setdefault(item_of(db, f), set()).add(f)
    for f, ms in sorted(meals_with.items(), key=lambda x: (-len(x[1]), x[0])):
        if len(ms) >= 2 and f not in essential and by_item[item_of(db, f)] == {f}:
            return f
    raise AssertionError("no food is in two meals")


def meal_with(c, food, d=None):
    return next(m for x in ([d] if d else week_days(c)) for m in day(c, x)["meals"]
                if any(i["foodId"] == food and i["status"] == "kept" for i in m["ingredients"]))


def test_every_meal_lists_its_ingredients_with_the_lead_foods_essential(planned, db):  # noqa: F811
    recipes = {r.id: r for r in recipes_from_db(db)}
    for m in day(planned.client)["meals"]:
        leads = lead_foods(recipes[m["recipeId"]])
        assert leads or m["slot"] == "snack", m["recipeId"]  # a fruit snack has no dial
        assert all(ingredient(m, f)["essential"] for f in leads), m["recipeId"]
        assert all(i["name"]["en"] and i["name"]["ar"] and i["grams"] >= 0 for i in m["ingredients"])  # cooking spray rounds to 0 g


def test_removing_protein_rebalances_the_day_and_keeps_protein_at_or_above_target(planned, db):  # noqa: F811
    c = planned.client
    plan = c.get("/api/plan").json()
    d, m, food = protein_follower(c, db)
    other = next(x for x in week_days(c) if x != d)
    start, untouched = day(c, d), day(c, other)
    before = totals(start)
    after = remove(c, m, food)
    new = next(x for x in after["meals"] if x["id"] == m["id"])
    assert ingredient(new, food)["status"] == "removed"
    t = totals(after)
    note = after["note"]
    name = foods_from_db(db)[food].name["en"]
    assert note["lines"][0]["en"] == f"{name} removed from {m['name']['en']}."
    if note["onTarget"]:
        assert t["proteinG"] >= min(plan["proteinG"], before["proteinG"]) - len(after["meals"]), (t, plan["proteinG"])
        assert abs(t["kcal"] - plan["calories"]) <= max(abs(before["kcal"] - plan["calories"]), 100) + len(after["meals"])
    else:
        assert note["snack"] or any("protein under your target" in line["en"] for line in note["lines"])
    moved = [x["id"] for x, y in zip(start["meals"], after["meals"])
             if [(i["foodId"], i["grams"]) for i in x["ingredients"] if i["foodId"] != food]
             != [(i["foodId"], i["grams"]) for i in y["ingredients"] if i["foodId"] != food]]
    lines = [line["en"] for line in note["lines"][1:] if " → " in line["en"]]
    assert bool(moved) == bool(lines) and all(re.fullmatch(r".+: .+ \d+ g → \d+ g", x) for x in lines)
    assert day(c, other) == untouched  # other days are untouched


def test_just_this_meal_changes_only_that_meal(planned, db):  # noqa: F811
    c = planned.client
    food = shared_food(c, db)
    m = meal_with(c, food)
    remove(c, m, food)
    changed = [x for x in all_week(c) if any(i["foodId"] == food and i["status"] != "kept" for i in x["ingredients"])]
    assert [x["id"] for x in changed] == [m["id"]]
    assert db.get(Profile, planned.id).disliked_foods == []  # "Not available" + "Just this meal": not a dislike
    assert grocery_grams(db, planned.id, item_of(db, food)) > 0  # the other meals with it still need it


def test_always_changes_every_meal_and_the_grocery_list(planned, db):  # noqa: F811
    c = planned.client
    food = shared_food(c, db)
    assert grocery_grams(db, planned.id, item_of(db, food)) > 0
    remove(c, meal_with(c, food), food, reason="dislike", scope="always")
    assert all(i["status"] == "removed" for m in all_week(c) for i in m["ingredients"] if i["foodId"] == food)
    assert db.get(Profile, planned.id).disliked_foods == [food]
    assert grocery_grams(db, planned.id, item_of(db, food)) == 0  # no meal needs it: off this week's list
    name = foods_from_db(db)[food].name["en"]
    assert c.get("/api/groceries").json()["changeNote"]["en"] == f"Updated: {name} removed from your meals."


def test_a_replacement_is_added_to_the_grocery_list(planned, db):  # noqa: F811
    c = planned.client
    for d in week_days(c):
        for m in day(c, d)["meals"]:
            for i in m["ingredients"]:
                opts = c.get(f"/api/meals/{m['id']}/ingredients/{i['foodId']}/replacements").json()
                if not opts["essential"] and opts["options"]:
                    break
            else:
                continue
            break
        else:
            continue
        break
    food, pick = i["foodId"], opts["options"][0]
    assert 1 <= len(opts["options"]) <= 3
    old_item, new_item = item_of(db, food), item_of(db, pick["foodId"])
    had, extra = grocery_grams(db, planned.id, old_item), grocery_grams(db, planned.id, new_item)
    after = remove(c, m, food, replacement=pick["foodId"])
    row = ingredient(next(x for x in after["meals"] if x["id"] == m["id"]), food)
    assert row["status"] == "replaced" and row["replacement"]["foodId"] == pick["foodId"] and row["replacement"]["grams"] == pick["grams"]
    if old_item != new_item:
        assert grocery_grams(db, planned.id, old_item) < had  # this meal no longer needs it
        assert grocery_grams(db, planned.id, new_item) > extra  # the replacement is bought instead
    # Only the replacements offered are accepted (salt is never one).
    d2, m2, f2 = find(c, db, lambda i, ing: not ing.essential and i["foodId"] != "salt")
    remove(c, m2, f2, replacement="salt", status=422)


def test_lead_food_cannot_be_dropped_only_replaced_or_swapped(planned, db):  # noqa: F811
    c = planned.client
    foods = foods_from_db(db)
    d, m, food = find(c, db, lambda i, ing: ing.essential and ing.part == "protein")
    opts = c.get(f"/api/meals/{m['id']}/ingredients/{food}/replacements").json()
    assert opts["essential"] is True and opts["options"]
    assert all(foods[o["foodId"]].role == foods[food].role for o in opts["options"])
    r = c.post(f"/api/meals/{m['id']}/ingredients/{food}/remove", json={"reason": "dislike", "scope": "meal"})
    assert r.status_code == 409 and r.json()["detail"] == "essential_ingredient"
    assert c.get(f"/api/meals/{m['id']}/swap-options").status_code == 200  # what the screen offers instead
    # Replacing it is fine: sized to the same role, and the meal's numbers are 4/4/9 of its new grams.
    pick = opts["options"][0]
    after = remove(c, m, food, replacement=pick["foodId"])
    new = next(x for x in after["meals"] if x["id"] == m["id"])
    grams = [(i["replacement"]["foodId"], i["replacement"]["grams"]) if i["status"] == "replaced" else (i["foodId"], i["grams"])
             for i in new["ingredients"] if i["status"] != "removed"]
    mac = {k: sum(getattr(foods[f], k) * g / 100 for f, g in grams) for k in ("protein", "carbs", "fat")}
    assert abs(new["kcal"] - kcal_of(mac["protein"], mac["carbs"], mac["fat"])) <= len(grams)
    assert c.get(f"/api/meals/{m['id']}/ingredients/not_in_it/replacements").status_code == 404


def test_undo_restores_planned_amounts(planned, db):  # noqa: F811
    c = planned.client
    d, m, food = protein_follower(c, db)
    shared = shared_food(c, db)
    start, grams = day(c, d), grocery_grams(db, planned.id, item_of(db, shared))
    remove(c, m, food)
    other = meal_with(c, shared)
    remove(c, other, shared, reason="dislike", scope="always")
    c.delete(f"/api/meals/{m['id']}/ingredients/{food}")
    after = c.delete(f"/api/meals/{other['id']}/ingredients/{shared}").json()
    after_d = day(c, d)
    assert [(x["id"], x["kcal"], x["proteinG"], [(i["foodId"], i["grams"]) for i in x["ingredients"]]) for x in after_d["meals"]] == \
           [(x["id"], x["kcal"], x["proteinG"], [(i["foodId"], i["grams"]) for i in x["ingredients"]]) for x in start["meals"]]
    assert "note" not in after and "note" not in after_d and all(i["status"] == "kept" for x in all_week(c) for i in x["ingredients"])
    assert db.get(Profile, planned.id).disliked_foods == []
    assert grocery_grams(db, planned.id, item_of(db, shared)) == grams
    assert db.scalars(select(MealIngredientChange).where(MealIngredientChange.user_id == planned.id)).first() is None
    assert c.delete(f"/api/meals/{other['id']}/ingredients/{shared}").status_code == 404  # nothing left to undo


def test_always_never_comes_back_in_a_regenerated_plan(planned, db):  # noqa: F811
    c = planned.client
    food = shared_food(c, db)
    remove(c, meal_with(c, food), food, reason="dislike", scope="always")
    assert c.post("/api/plan").status_code == 200  # "regenerate my plan"
    rows = [i for m in all_week(c) for i in m["ingredients"] if i["foodId"] == food]
    assert all(i["status"] == "removed" and i["change"]["reason"] == "dislike" for i in rows)
    assert grocery_grams(db, planned.id, item_of(db, food)) == 0


def test_the_weekly_review_keeps_disliked_foods_out(planned, db, clock):  # noqa: F811
    c = planned.client
    food = shared_food(c, db)
    remove(c, meal_with(c, food), food, reason="dislike", scope="meal")  # "I don't like it": for good
    clock.advance(days=3)
    _, body = checkin_body(c)
    assert c.post("/api/checkins", json=body).status_code == 201
    assert c.get("/api/plan").json()["version"] == 2
    assert not any(i["foodId"] == food and i["status"] == "kept" for m in all_week(c) for i in m["ingredients"])


def test_ingredient_changes_survive_a_rebuild_that_keeps_the_meals(planned, db):  # noqa: F811
    """A "from now on" exercise swap makes a new plan version with the same meals: the removed food stays removed."""
    from test_screens_api import today_session
    from test_swaps_api import alt, swap

    c = planned.client
    d, m, food = protein_follower(c, db)
    after = remove(c, m, food)
    s = today_session(c)
    ex = s["exercises"][0]["exerciseId"]
    swap(c, s, ex, alt(c, s, ex)[0]["exerciseId"], scope="always")
    assert c.get("/api/plan").json()["version"] == 2
    again = day(c, d)
    assert ingredient(next(x for x in again["meals"] if x["recipeId"] == m["recipeId"]), food)["status"] == "removed"
    assert totals(again) == totals(after) and again["note"] == after["note"]


def test_the_replacement_saved_is_the_one_offered(planned, db):
    """Review: a replacement is offered within its own portion limit (fish 250 g for 250 g chicken); the saved change
    must be that same amount, not the unclamped one (295 g)."""
    from app.engine.ingredients import replacement_grams

    c, foods = planned.client, foods_from_db(db)
    for d in week_days(c):
        for m in day(c, d)["meals"]:
            for i in m["ingredients"]:
                if i["status"] != "kept":
                    continue
                opts = c.get(f"/api/meals/{m['id']}/ingredients/{i['foodId']}/replacements").json()["options"]
                for o in opts:
                    raw = replacement_grams(foods[i["foodId"]], i["grams"], foods[o["foodId"]])
                    if round(raw) != o["grams"]:  # the offer was held to the food's limit
                        remove(c, m, i["foodId"], replacement=o["foodId"])
                        db.expire_all()
                        row = db.scalar(select(MealIngredientChange).where(MealIngredientChange.meal_plan_item_id == m["id"]))
                        assert round(row.replacement_grams) == o["grams"], (i["foodId"], o, row.replacement_grams)
                        shown = ingredient(meal_by_id(c, d, m["id"]), i["foodId"])
                        assert shown["status"] == "replaced" and shown["replacement"]["grams"] == o["grams"]
                        return
    raise AssertionError("no offer on this plan was held to a limit")


def meal_by_id(c, d, mid):
    return next(m for m in day(c, d)["meals"] if m["id"] == mid)


def test_undoing_a_food_the_plan_left_out_puts_its_grams_back(planned, db):  # noqa: F811
    """Review: a new plan leaves a disliked food out of the meals' grams. Undo on one of those rows must bring the food
    back into the meal's grams, so the row, the calories and the grocery list agree."""
    from app.models import MealPlanItem

    c = planned.client
    food = shared_food(c, db)
    remove(c, meal_with(c, food), food, reason="dislike", scope="always")
    assert c.post("/api/plan").status_code == 200  # the new plan leaves it out for good
    m = next(x for x in all_week(c) for i in x["ingredients"] if i["foodId"] == food and i["status"] == "removed")
    assert c.delete(f"/api/meals/{m['id']}/ingredients/{food}").status_code == 200
    db.expire_all()
    item = db.get(MealPlanItem, m["id"])
    d = item.date.isoformat()
    row = ingredient(meal_by_id(c, d, m["id"]), food)
    assert row["status"] == "kept" and item.amounts.get(food, 0) > 0
    assert round(item.amounts[food]) == row["grams"]
    foods = foods_from_db(db)
    mac = {k: sum(getattr(foods[f], k) * g / 100 for f, g in item.amounts.items()) for k in ("protein", "carbs", "fat")}
    assert abs(item.kcal - kcal_of(mac["protein"], mac["carbs"], mac["fat"])) <= len(item.amounts)
    assert grocery_grams(db, planned.id, item_of(db, food)) > 0
