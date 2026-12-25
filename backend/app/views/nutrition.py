"""This week's meals, meal swaps, recipes scaled to the person's portion, the grocery list and the pantry.
Shapes match frontend/src/types.ts (MealDay, MealWeekDay, Meal, Recipe, GroceryList, PantryItem). No prices anywhere."""

import datetime as dt

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.engine.amounts import month_grams, used, week_counts
from app.engine.catalogue import foods_from_db, recipes_from_db
from app.engine.meals import COOKED, MealChoice, Targets, meal_blocks, slot_list, swap_options
from app.engine.nutrition import healing_fibre_min_g
from app.engine.rules import load_rules
from app.meal_changes import changes_by_item, cooked, item_ingredients, leave_out_disliked, recipe_ingredients
from app.models import Food, GroceryItem, GroceryList, GroceryListItem, MealIngredientChange, MealPlanItem, PantryItem, Recipe, RecipeStep
from app.quick_meals import log_out, logs_on, positions
from app.plans import person_for, regenerate_grocery_list
from app.views.ingredients import ingredient_rows, recompute_day
from app.views.training import bi
from app.week import Week, weekday_of

PORTION_INGREDIENTS = 2  # the meal card names the biggest ingredients, with grams for this person's portion


def _foods(db: Session) -> dict[str, Food]:
    return {f.id: f for f in db.scalars(select(Food))}


PART_ORDER = ("protein", "carb", "fibre", "fixed")


def amount_text(food_id: str, grams: float, role: str) -> dict:
    """How an amount reads: whole or half pieces for counted foods ("2 eggs", "1½ loaves"), else grams: raw for
    rice, pasta, oats and potatoes weighed raw, cooked for meat, chicken and fish."""
    g = round(grams)
    c = (load_rules()["nutrition"]["meal_parts"].get("counted") or {}).get(food_id)
    if c and grams > 0:
        halves = grams / c["grams"] * 2
        if abs(halves - round(halves)) < 0.02:
            whole, half = divmod(round(halves), 2)
            num = (str(whole) if whole else "") + ("½" if half else "")
            many = round(halves) > 2
            return bi(f"{num} {c['en'][many]}", f"{num} {c['ar'][many]}")
    if food_id.endswith("_raw"):
        return bi(f"{g} g raw", f"{g} جم ني")
    if role == "protein":
        return bi(f"{g} g cooked", f"{g} جم مطبوخ")
    return bi(f"{g} g", f"{g} جم")


ROLE_PART = {"protein": "protein", "eggsDairy": "protein", "legume": "protein", "carb": "carb", "vegetable": "fibre", "fruit": "fibre"}


def part_of(ing, role: str, kind: str) -> str:
    """The ingredient's part. A recipe that left the catalogue (kind "retired", still on past weeks) has no parts saved,
    so its foods' roles stand in for them."""
    if kind == "retired" and ing.part == "fixed":
        return ROLE_PART.get(role, "fixed")
    return ing.part


def meal_parts(item: MealPlanItem, ctx: "MealContext") -> list[dict]:
    """The meal card: its protein and carb foods with their amounts (after any changes), then one line naming the
    fibre foods."""
    changes = {c.food_id: c for c in ctx.rows(item)}
    amounts = item.amounts or {}
    ings = ctx.ingredients.get(item.recipe_id, [])
    kind = ctx.recipes[item.recipe_id].kind
    out, fibre = [], []
    for part in ("protein", "carb", "fibre"):
        for ing in (i for i in ings if part_of(i, ctx.infos[i.food_id].role, kind) == part):
            c = changes.get(ing.food_id)
            if c is not None and not c.replacement_food_id:
                continue  # removed
            fid = c.replacement_food_id if c is not None else ing.food_id
            grams = (c.replacement_grams or 0) if c is not None else amounts.get(ing.food_id, ing.grams)
            f = ctx.infos[fid]
            if part == "fibre":
                fibre.append(f.name)
            else:
                out.append({"part": part, "foodId": fid, "name": f.name, "grams": round(grams), "amount": amount_text(fid, grams, f.role)})
    if fibre:
        out.append({"part": "fibre", "name": bi(" · ".join(n["en"] for n in fibre), " · ".join(n["ar"] for n in fibre))})
    return out


def portions_text(ingredients: list[tuple[str, float]], foods: dict[str, Food]) -> dict:
    """"Fava beans 200 g · Baladi bread 90 g": the main ingredients of this meal (its grams, after any changes)."""
    main = sorted(ingredients, key=lambda i: -i[1])[:PORTION_INGREDIENTS]
    parts = [(foods[f], round(g)) for f, g in main]
    return bi(" · ".join(f"{f.name_en} {g} g" for f, g in parts), " · ".join(f"{f.name_ar} {g} جم" for f, g in parts))


class MealContext:
    """What the meal cards need, loaded once per screen: recipes, foods, each recipe's ingredients, and the person's
    ingredient changes to these meals."""

    def __init__(self, db: Session, user_id: str, items: list[MealPlanItem]):
        self.recipes, self.foods, self.infos = _recipes(db), _foods(db), foods_from_db(db)
        self.ingredients = recipe_ingredients(db)
        self.changes = changes_by_item(db, user_id, [i.id for i in items])

    def rows(self, item: MealPlanItem) -> list[MealIngredientChange]:
        return self.changes.get(item.id, [])


def meal_out(item: MealPlanItem, ctx: MealContext) -> dict:
    r = ctx.recipes[item.recipe_id]
    out = {"id": item.id, "slot": item.slot, "time": item.time, "name": bi(r.name_en, r.name_ar),
           "parts": meal_parts(item, ctx),
           "kcal": item.kcal, "proteinG": item.protein_g, "carbsG": item.carbs_g, "fatG": item.fat_g, "recipeId": r.id, "visual": r.visual, "eaten": item.eaten,
           "ingredients": ingredient_rows(item, ctx.ingredients, ctx.rows(item), ctx.infos)}
    planned = item.planned_amounts or {}
    if planned and planned != (item.amounts or {}):
        out["changedFrom"] = {f: round(g) for f, g in planned.items() if round(g) != round((item.amounts or {}).get(f, 0))}
    return out


def _items(db: Session, week: Week, d: dt.date) -> list[MealPlanItem]:
    return list(db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == week.meal_plan.id, MealPlanItem.user_id == week.plan.user_id,
                                                      MealPlanItem.date == week.meal_date(d)).order_by(MealPlanItem.time)))


def meal_places(db: Session, week: Week, d: dt.date) -> set[tuple[str, int]]:
    """The day's meals as (meal time, place): what "I ate something else" can be logged for."""
    return set(positions(_items(db, week, d)).values())


def _recipes(db: Session) -> dict[str, Recipe]:
    return {r.id: r for r in db.scalars(select(Recipe))}


def no_meals_notice(week: Week) -> dict:
    """{"noMeals": why} when this plan has no meals on purpose (kidney disease: see a dietitian), else {}."""
    if ((week.plan.inputs or {}).get("safety") or {}).get("no_meals"):
        return {"noMeals": load_rules()["safety"]["kidney"]["explain_no_meals"]}
    return {}


def cook_ahead(db: Session, week: Week, d: dt.date) -> dict[str, dict]:
    """With "a few meals, repeated": {meal id: {"days": 3}} for a lunch or dinner to cook today for that many days, or
    {"cookedOn": "sat"} for one cooked earlier. Read from the meals as they are now, so a swapped meal is left out."""
    if (((week.plan.inputs or {}).get("person") or {}).get("meal_variety")) != "simple":
        return {}
    on = week.meal_date(d)
    block = next((b for b in meal_blocks(week.meal_plan.week_start, person_for(db, week.plan.user_id)) if on in b), [on])
    recipes, out = _recipes(db), {}
    rows = list(db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == week.meal_plan.id, MealPlanItem.user_id == week.plan.user_id,
                                                      MealPlanItem.date.in_(block))))
    for item in (i for i in rows if i.date == on and slot_list(i.slot) in COOKED):
        same = {i.date for i in rows if i.slot == item.slot and i.recipe_id == item.recipe_id}
        first = last = on
        while first - dt.timedelta(days=1) in same:
            first -= dt.timedelta(days=1)
        while last + dt.timedelta(days=1) in same:
            last += dt.timedelta(days=1)
        days = (last - first).days + 1
        if days > 1 and recipes[item.recipe_id].fridge_days >= days - 1:
            out[item.id] = {"days": days} if first == on else {"cookedOn": weekday_of(first)}
    return out


def meal_day(db: Session, week: Week, d: dt.date) -> dict:
    items = _items(db, week, d)
    cook = cook_ahead(db, week, d)
    ctx = MealContext(db, week.plan.user_id, items)
    p = week.plan
    at, logged = positions(items), logs_on(db, week.plan.user_id, d)
    out = {"date": d.isoformat(), "day": weekday_of(d), "isTrainingDay": week.day_on(d) is not None, "canLog": d <= week.today,
           "meals": [{**meal_out(i, ctx), "position": at[i.id][1], **({"cook": cook[i.id]} if i.id in cook else {}),
                      **({"ate": log_out(logged[at[i.id]])} if at[i.id] in logged else {})} for i in items],
           "totals": {"kcal": sum(i.kcal for i in items), "proteinG": sum(i.protein_g for i in items),
                      "carbsG": sum(i.carbs_g for i in items), "fatG": sum(i.fat_g for i in items)},
           "targets": {"kcal": p.calories, "proteinG": p.protein_g, "carbsG": p.carbs_g, "fatG": p.fat_g}}
    if any(at[i.id] in logged for i in items):  # what the day really came to: the planned meals, and what replaced them
        out["eaten"] = {k: sum((m.get("ate") or m)[k] for m in out["meals"]) for k in ("kcal", "proteinG", "carbsG", "fatG")}
    if note := (week.meal_plan.day_notes or {}).get(week.meal_date(d).isoformat()):
        out["note"] = note  # what the engine changed after an ingredient was removed
    out |= no_meals_notice(week)
    if any(i.slot in ("suhoor", "iftar") for i in items):  # a Ramadan day: the water tip, and the diabetes warning
        rr = load_rules()["nutrition"]["ramadan"]
        health = (((week.plan.inputs or {}).get("person") or {}).get("health") or {})
        out["ramadanTip"] = rr["tip"]
        if health.get("diabetes") is True:
            out["ramadanWarning"] = rr["explain_diabetes"]
    return out


def meal_week(db: Session, week: Week) -> list[dict]:
    recipes = _recipes(db)
    out = []
    for d in week.dates:
        items = _items(db, week, d)
        main = max(items, key=lambda i: i.kcal) if items else None
        name = lambda i: recipes[i.recipe_id]  # noqa: E731
        out.append({"date": d.isoformat(), "day": weekday_of(d), "kcal": sum(i.kcal for i in items),
                    "main": bi(name(main).name_en, name(main).name_ar) if main else bi("", ""),
                    "others": bi(" · ".join(name(i).name_en for i in items if i is not main),
                                 " · ".join(name(i).name_ar for i in items if i is not main))})
    return out


def _choice(i: MealPlanItem) -> MealChoice:
    return MealChoice(date=i.date, slot=i.slot, time=i.time, recipe_id=i.recipe_id, amounts=tuple((i.amounts or {}).items()), kcal=i.kcal,
                      protein=i.protein_g, carbs=i.carbs_g, fat=i.fat_g)


def _options(db: Session, week: Week, item: MealPlanItem) -> list[MealChoice]:
    day = list(db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == item.meal_plan_id, MealPlanItem.date == item.date)
                          .order_by(MealPlanItem.time)))
    p = week.plan
    banned = frozenset(((p.inputs or {}).get("adjustments") or {}).get("banned_recipes") or ())
    person = person_for(db, p.user_id)
    targets = Targets(p.calories, p.protein_g, p.carbs_g, p.fat_g, healing_fibre_min_g(person, week.today))
    others = [g for i, g in cooked(db, p.user_id, item.meal_plan_id) if i.id != item.id] if person.monthly_amounts else []
    return swap_options([_choice(i) for i in day], [i.id for i in day].index(item.id), targets, person, recipes_from_db(db), foods_from_db(db), banned,
                        week_meals=others)


def meal_item(db: Session, week: Week, item_id: str) -> MealPlanItem | None:
    """One meal of the current plan (None for someone else's, or an old plan's)."""
    return db.scalar(select(MealPlanItem).where(MealPlanItem.id == item_id, MealPlanItem.user_id == week.plan.user_id,
                                                MealPlanItem.meal_plan_id == week.meal_plan.id))


def swap_options_out(db: Session, week: Week, item: MealPlanItem) -> list[dict]:
    recipes, foods = _recipes(db), _foods(db)
    p = person_for(db, week.plan.user_id)
    out = []
    for c in _options(db, week, item):
        r = recipes[c.recipe_id]
        made_of = [(f, g) for f, g in c.amounts if f not in p.disliked_foods]
        out.append({"id": c.recipe_id, "slot": c.slot, "time": item.time, "name": bi(r.name_en, r.name_ar),
                    "portions": portions_text(made_of, foods), "kcal": c.kcal, "proteinG": c.protein,
                    "carbsG": c.carbs, "fatG": c.fat, "recipeId": r.id})
    return out


class NotAnOption(Exception):
    pass


def swap_meal(db: Session, week: Week, item: MealPlanItem, recipe_id: str) -> None:
    """Replaces one meal with one of its swap options (its grams from the engine's dials), then rebuilds the grocery list."""
    choice = next((c for c in _options(db, week, item) if c.recipe_id == recipe_id), None)
    if choice is None:
        raise NotAnOption
    recipes = _recipes(db)
    old, new = recipes[item.recipe_id], recipes[recipe_id]
    item.replaced_recipe_id = item.replaced_recipe_id or item.recipe_id
    item.recipe_id, item.amounts, item.planned_amounts = choice.recipe_id, choice.amounts_dict, None
    # The old recipe's ingredient changes go with it; foods removed for good stay out of the new one.
    db.execute(delete(MealIngredientChange).where(MealIngredientChange.meal_plan_item_id == item.id, MealIngredientChange.user_id == item.user_id))
    db.flush()
    leave_out_disliked(db, item.user_id, [item], person_for(db, item.user_id).disliked_foods)
    item.kcal, item.protein_g, item.carbs_g, item.fat_g = choice.kcal, choice.protein, choice.carbs, choice.fat
    tol = load_rules()["nutrition"]["meals"]["calorie_tolerance_kcal"]
    item.reason = {"rule": "nutrition.meals.swap", "source": load_rules()["nutrition"]["meals"]["source"],
                   "en": f"You swapped {old.name_en} for {new.name_en}; the day stays within {tol} kcal of your calories with enough protein.",
                   "ar": f"بدّلت {old.name_ar} بـ{new.name_ar}؛ اليوم لسه في حدود {tol} سعر من سعراتك وفيه بروتين كفاية."}
    db.flush()
    recompute_day(db, week, item.date)
    note = bi(f"Updated: you swapped {old.name_en} for {new.name_en}.", f"اتحدّثت: بدّلت {old.name_ar} بـ{new.name_ar}.")
    rebuild_grocery_list(db, week, note)


def latest_grocery_list(db: Session, week: Week) -> GroceryList | None:
    return db.scalars(select(GroceryList).where(GroceryList.meal_plan_id == week.meal_plan.id, GroceryList.user_id == week.plan.user_id)
                      .order_by(GroceryList.created_at.desc())).first()


def rebuild_grocery_list(db: Session, week: Week, note: dict | None) -> GroceryList:
    """A new list after the meals changed; ticks and "I already have this" carry over for items still on it."""
    before = latest_grocery_list(db, week)
    kept = {}
    if before is not None:
        kept = {(i.grocery_item_id, i.period): (i.checked, i.have_it)
                for i in db.scalars(select(GroceryListItem).where(GroceryListItem.grocery_list_id == before.id))}
    if before is not None:
        db.execute(delete(GroceryListItem).where(GroceryListItem.grocery_list_id == before.id))
        db.delete(before)  # only the latest list is ever shown
        db.flush()
    gl = regenerate_grocery_list(db, week.plan.user_id, week.meal_plan, change_note=note)
    for i in db.scalars(select(GroceryListItem).where(GroceryListItem.grocery_list_id == gl.id)):
        if (i.grocery_item_id, i.period) in kept:
            i.checked, have_it = kept[(i.grocery_item_id, i.period)]
            i.have_it = i.have_it or have_it
    db.flush()
    return gl


def amounts_out(db: Session, week: Week) -> list[dict]:
    """What the plan uses of the amounts the person can get: kg a month for chicken, meat and fish, the eggs of the
    day that has the most, and cups of Greek yogurt and scoops of whey a week. Empty without limits."""
    limits = person_for(db, week.plan.user_id).monthly_amounts
    if limits is None:
        return []
    foods, meals = foods_from_db(db), cooked(db, week.plan.user_id, week.meal_plan.id)
    took, factor = used([g for _, g in meals], foods), load_rules()["nutrition"]["grocery"]["monthly_factor"]
    out = [{"group": g, "used": round(took.get(g, 0) * factor / 1000, 1), "limit": v / 1000} for g, v in month_grams(limits).items()]
    if limits.eggs_per_day is not None:
        per_day = [used([g for i, g in meals if i.date == d], foods).get("eggs", 0) for d in {i.date for i, _ in meals}]
        out.append({"group": "eggs", "used": round(max(per_day, default=0), 1), "limit": limits.eggs_per_day})
    units = load_rules()["nutrition"]["amount_limits"]["week_units"]
    out += [{"group": g, "used": round(took.get(g, 0) / units[g], 1), "limit": n} for g, n in week_counts(limits).items()]
    return out


def grocery_out(db: Session, week: Week) -> dict:
    gl = latest_grocery_list(db, week)
    out = {"weekNumber": week.number, "start": week.start.isoformat(), "end": week.end.isoformat(), "items": [], **no_meals_notice(week)}
    if gl is None:
        return out
    if gl.change_note:
        out["changeNote"] = gl.change_note
    if amounts := amounts_out(db, week):
        out["amounts"] = amounts
    items = {g.id: g for g in db.scalars(select(GroceryItem))}
    for i in db.scalars(select(GroceryListItem).where(GroceryListItem.grocery_list_id == gl.id)):
        g = items[i.grocery_item_id]
        out["items"].append({"id": i.id, "name": bi(g.name_en, g.name_ar), "category": g.category, "qty": i.qty, "unit": i.unit,
                             "period": i.period, "checked": i.checked, "haveIt": i.have_it})
    out["items"].sort(key=lambda x: x["name"]["en"])
    return out


def grocery_line(db: Session, week: Week, line_id: str) -> GroceryListItem | None:
    gl = latest_grocery_list(db, week)
    if gl is None:
        return None
    return db.scalar(select(GroceryListItem).where(GroceryListItem.id == line_id, GroceryListItem.user_id == week.plan.user_id,
                                                   GroceryListItem.grocery_list_id == gl.id))


def pantry_out(db: Session, user_id: str) -> list[dict]:
    items = {g.id: g for g in db.scalars(select(GroceryItem))}
    rows = db.scalars(select(PantryItem).where(PantryItem.user_id == user_id))
    return sorted(({"id": p.id, "name": bi(items[p.grocery_item_id].name_en, items[p.grocery_item_id].name_ar), "level": p.level}
                   for p in rows), key=lambda x: x["name"]["en"])


def recipe_groups(rows: list[dict], ings: list, infos: dict, kind: str = "meal") -> list[dict]:
    """The recipe's ingredients by part (protein, carb, fibre, then the rest), each with this meal's grams and how it
    reads, and the recipe's everyday measure ("1 cup")."""
    by_food = {i.food_id: i for i in ings}
    groups = []
    for part in PART_ORDER:
        items = []
        for row in rows:
            ing = by_food[row["foodId"]]
            if part_of(ing, infos[row["foodId"]].role, kind) != part:
                continue
            amount = amount_text(row["foodId"], row["grams"], infos[row["foodId"]].role) if part in ("protein", "carb") else row["amount"]
            items.append({**row, "amount": amount,
                          "everyday": bi(ing.amount_en, ing.amount_ar or ing.amount_en) if ing.amount_en else None})
        if items:
            groups.append({"part": part, "items": items})
    return groups


def recipe_out(db: Session, recipe_id: str, week: Week | None, meal_id: str | None = None) -> dict | None:
    """Ingredient amounts are scaled to the person's portion of this recipe in the current plan (1 when it isn't in it):
    the meal `meal_id` when given (the meal card's Recipe button), else the next time it's on the plan. With a meal,
    each ingredient says whether the person removed or replaced it (and can Remove / Undo it here)."""
    r = db.get(Recipe, recipe_id)
    if r is None:
        return None
    item = None
    if week is not None:
        items = list(db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == week.meal_plan.id, MealPlanItem.user_id == week.plan.user_id,
                                                           MealPlanItem.recipe_id == r.id)))
        # The next time it's on the plan (today first), as the plan's week repeats.
        upcoming = sorted(items, key=lambda i: ((i.date - week.meal_date(week.today)).days % 7, i.time))
        item = next((i for i in items if i.id == meal_id), None) if meal_id else (upcoming[0] if upcoming else None)
    infos = foods_from_db(db)
    ctx_ings = recipe_ingredients(db)
    ings = ctx_ings.get(r.id, [])
    if item is not None:
        rows = changes_by_item(db, item.user_id, [item.id]).get(item.id, [])
        ingredients = ingredient_rows(item, ctx_ings, rows, infos)
        total = {"kcal": item.kcal, "protein": item.protein_g, "carbs": item.carbs_g, "fat": item.fat_g}
    else:
        ingredients = [{"foodId": i.food_id, "name": infos[i.food_id].name, "grams": round(i.grams), "essential": i.essential, "status": "kept",
                        "amount": bi(i.amount_en, i.amount_ar or i.amount_en) if i.amount_en else bi(f"{round(i.grams)} g", f"{round(i.grams)} جم")}
                       for i in ings]
        total = {k: sum(getattr(infos[i.food_id], k) * i.grams / 100 for i in ings) for k in ("kcal", "protein", "carbs", "fat")}

    out = {
        "id": r.id, "visual": r.visual, "name": bi(r.name_en, r.name_ar), "prepMin": r.prep_min, "cookMin": r.cook_min, "fridgeDays": r.fridge_days,
        "kcal": round(total["kcal"]), "proteinG": round(total["protein"]), "carbsG": round(total["carbs"]), "fatG": round(total["fat"]),
        "ingredients": ingredients,
        "steps": [{"text": bi(s.text_en, s.text_ar), **({"timerSec": s.timer_sec} if s.timer_sec else {})}
                  for s in db.scalars(select(RecipeStep).where(RecipeStep.recipe_id == r.id).order_by(RecipeStep.position))],
        "storage": bi(r.storage_en, r.storage_ar), "reheating": bi(r.reheating_en, r.reheating_ar),
        "source": r.source,  # "Diet & Cheat Book 1, p. 34" or "Rafeqi"
    }
    out["groups"] = recipe_groups(ingredients, ings, infos, r.kind)
    if r.video_url:
        out["videoUrl"] = r.video_url
    if item is not None:
        out["mealId"] = item.id
        out["mealDate"] = next(d for d in week.dates if week.meal_date(d) == item.date).isoformat()
    return out
