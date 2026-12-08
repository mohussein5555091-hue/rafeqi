"""Foods, generic grocery items and recipes (data/catalogue/foods.yaml, grocery_items.yaml, recipes.yaml).

Checked before loading: every link points at something that exists, names are in both languages, every food
has a source (a USDA FoodData Central entry, or a book and page), every recipe a source (a book and page, or the owner's
choice) and a kind (meal; treat and retired are never put on a plan), every ingredient a part (protein, carb, fibre or
fixed) and every breakfast, lunch and dinner at least one protein, one carb and one fibre part; tags come from the questionnaire's
dislike/allergy lists, and nothing has a price or a brand. If anything is wrong,
nothing is written and every problem is listed. Recipe calories and macros are worked out from the ingredients.
Shared sides (recipes.yaml `sides:`) are written once and added to each meal that lists them (expand_sides).
"""

from pathlib import Path

import yaml
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.engine.catalogue import recipes_from_catalogue
from app.catalogue import CatalogueError, _bilingual
from app.models import Food, FoodGroceryItem, GroceryItem, Recipe, RecipeIngredient, RecipeStep
from app.schemas.onboarding import ALLERGIES, FOODS

FOOD_TAGS = set(FOODS) | (set(ALLERGIES) - {"none"})
CATEGORIES = {"produce", "meat", "dairy", "bakery", "pantry", "spices"}
SHELF_LIVES = {"weekly", "monthly"}
UNITS = {"kg", "g", "L", "pcs", "cups", "jars"}
SLOTS = {"breakfast", "lunch", "snack", "dinner"}  # suhoor and iftar use the breakfast and lunch meals (the planner maps them)
NUTRIENTS = ("kcal", "protein", "carbs", "fat", "fiber")
ROLES = {"protein", "eggsDairy", "legume", "carb", "fat", "vegetable", "fruit", "flavour"}
FORBIDDEN_KEYS = {"price", "cost", "brand", "budget"}
MEAL_FAMILIES = {"chicken_rice", "molokhia", "ful", "egg_pan", "fish", "oats", "yogurt", "pasta", "tagine", "wrap", "toast", "salad",
                 "soup", "stuffed", "eggs", "pancakes", "steak", "shrimp", "pizza", "fruit_nuts", "shake", "rice_cakes",
                 "sambousek"}  # the meal illustration (frontend MealArt), one of 23 dish families
RECIPE_KINDS = {"meal", "treat", "retired"}  # only a meal is planned; retired = no longer in recipes.yaml (old plans still open)
PARTS = {"protein", "carb", "fibre", "fixed"}  # fixed: sauces, spices, oil, dressings (never scaled)
BASE_AMOUNTS = {"rafeqi"}  # the book leaves the amount to "your diet plan"; Rafeqi chose a base serving


def recipe_source_text(source: object) -> str:
    """One line for the recipes table's `source` column: "Diet & Cheat Book 1, p. 12", or "Owner's choice"."""
    if isinstance(source, dict) and source.get("owner") is True:
        return "Owner's choice"
    if isinstance(source, dict):
        return f"{source.get('book', '')}, p. {source.get('page', '')}"[:200]
    return str(source or "")[:200]


def _recipe_source_problems(where: str, source: object) -> list[str]:
    if isinstance(source, dict) and source.get("owner") is True:
        return []
    if isinstance(source, dict) and str(source.get("book", "")).strip() and str(source.get("page", "")).strip():
        return []
    return [f"{where}: source must be {{book, page}} or {{owner: true}} (ful medames and shakshuka, the owner's choice)"]


def expand_sides(recipe: dict, sides: dict[str, dict]) -> dict:
    """The recipe with each listed side's ingredients added after its own (a food already there is added up in one line)
    and the side's steps after its own. Raises KeyError for an unknown side id. The input is not changed."""
    r = {k: v for k, v in recipe.items() if k != "sides"}
    ings = [dict(i) for i in recipe.get("ingredients") or []]
    steps = list(recipe.get("steps") or [])
    for sid in recipe.get("sides") or []:
        side = sides[sid]
        for i in side.get("ingredients") or []:
            same = next((x for x in ings if x.get("food") == i.get("food")), None)
            if same is None:
                ings.append(dict(i))
            else:
                same["grams"] = same["grams"] + i["grams"]
                same["en"], same["ar"] = f"{same['en']} + {i['en']}", f"{same['ar']} + {i['ar']}"
        name = side.get("name") or {}
        for s in side.get("steps") or []:  # "Yellow basmati rice: boil the rice…", so a side's steps read on their own
            steps.append({**s, "en": f"{name.get('en', sid)}: {s['en'][:1].lower()}{s['en'][1:]}",
                          "ar": f"{name.get('ar', sid)}: {s['ar']}"})
    r["ingredients"], r["steps"] = ings, steps
    return r


def food_source_text(source: object) -> str:
    """One line for the foods table's `source` column, e.g. "USDA FDC 172421: Lentils, mature seeds, cooked…"."""
    if not isinstance(source, dict):
        return str(source or "")
    if source.get("db"):
        text = f"{source['db']} {source.get('id', '')}: {source.get('name', '')}".strip()
    else:
        text = f"{source.get('book', '')}, p. {source.get('page', '')}"
    return text[:200]


def _source_problems(where: str, source: object) -> list[str]:
    """A food's source must say where the numbers came from: {db, id, name} or {book, page}."""
    if not isinstance(source, dict) or not source:
        return [f"{where}: needs a source ({{db, id, name}} for a database entry, or {{book, page}})"]
    if source.get("db"):
        if not (str(source.get("id", "")).strip() and str(source.get("name", "")).strip()):
            return [f"{where}: a database source needs id and name"]
    elif not (str(source.get("book", "")).strip() and str(source.get("page", "")).strip()):
        return [f"{where}: a book source needs book and page"]
    return []


def _load(path: Path, key: str) -> tuple[list[dict], str]:
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get(key) or [], data.get("source", "")


def read_food_catalogue(folder: Path) -> dict:
    foods, _ = _load(folder / "foods.yaml", "foods")
    items, _ = _load(folder / "grocery_items.yaml", "grocery_items")
    recipes, _ = _load(folder / "recipes.yaml", "recipes")
    with open(folder / "recipes.yaml", encoding="utf-8") as f:
        sides = (yaml.safe_load(f) or {}).get("sides") or {}
    problems: list[str] = []
    expanded = []
    for r in recipes:
        if missing := [s for s in r.get("sides") or [] if s not in sides]:
            problems.append(f"recipe {r.get('id')}: unknown sides {missing}")
            continue
        expanded.append(expand_sides(r, sides))
    problems += validate_food_catalogue(foods, items, expanded)
    if problems:
        raise CatalogueError(problems)
    return {"foods": foods, "grocery_items": items, "recipes": expanded, "sides": sides}


def _forbidden(where: str, obj: object, problems: list[str]) -> None:
    if isinstance(obj, dict):
        for k, v in obj.items():
            if any(bad in str(k).lower() for bad in FORBIDDEN_KEYS):
                problems.append(f"{where}: '{k}' is not allowed (no prices or brands anywhere)")
            _forbidden(where, v, problems)
    elif isinstance(obj, list):
        for v in obj:
            _forbidden(where, v, problems)


def validate_food_catalogue(foods: list[dict], items: list[dict], recipes: list[dict]) -> list[str]:
    problems: list[str] = []
    item_ids = [i.get("id") for i in items]
    food_ids = [f.get("id") for f in foods]
    for kind, ids in (("grocery item", item_ids), ("food", food_ids), ("recipe", [r.get("id") for r in recipes])):
        for dup in {x for x in ids if ids.count(x) > 1}:
            problems.append(f"{kind} {dup}: duplicate id")
    for i in items:
        where = f"grocery item {i.get('id')}"
        _forbidden(where, i, problems)
        if not (str(i.get("en", "")).strip() and str(i.get("ar", "")).strip()):
            problems.append(f"{where}: needs en and ar names")
        if i.get("category") not in CATEGORIES:
            problems.append(f"{where}: category must be one of {sorted(CATEGORIES)}")
        if i.get("shelf_life") not in SHELF_LIVES:
            problems.append(f"{where}: shelf_life must be weekly or monthly")
        if i.get("buying_unit") not in UNITS:
            problems.append(f"{where}: buying_unit must be one of {sorted(UNITS)}")
        for k in ("pack_size", "grams_per_unit"):
            if not isinstance(i.get(k), (int, float)) or i[k] <= 0:
                problems.append(f"{where}: {k} must be a positive number")
    for f in foods:
        where = f"food {f.get('id')}"
        _forbidden(where, f, problems)
        if not (str(f.get("en", "")).strip() and str(f.get("ar", "")).strip()):
            problems.append(f"{where}: needs en and ar names")
        for n in NUTRIENTS:
            if not isinstance(f.get(n), (int, float)) or f[n] < 0:
                problems.append(f"{where}: {n} per 100 g must be a number ≥ 0")
        problems += _source_problems(where, f.get("source"))
        if all(isinstance(f.get(n), (int, float)) for n in ("kcal", "protein", "carbs", "fat")):
            # Carbs include fibre, which gives little energy: allow anything between "fibre counts" and "fibre counts for nothing".
            high = 4 * f["protein"] + 4 * f["carbs"] + 9 * f["fat"]
            low = high - 4 * min(f.get("fiber") or 0, f["carbs"]) if isinstance(f.get("fiber"), (int, float)) else high
            slack = max(25, (0.3 if (f.get("fiber") or 0) >= 15 else 0.2) * f["kcal"])
            if not low - slack <= f["kcal"] <= high + slack:
                problems.append(f"{where}: kcal {f['kcal']} doesn't match its macros (~{low:.0f}–{high:.0f})")
        if f.get("base") is not None and (f["base"] not in food_ids or f["base"] == f.get("id")):
            problems.append(f"{where}: base {f['base']} must be another food's id")
        if f.get("role") not in ROLES:
            problems.append(f"{where}: role must be one of {sorted(ROLES)}")
        if bad := set(f.get("tags") or []) - FOOD_TAGS:
            problems.append(f"{where}: unknown tags {sorted(bad)}; allowed: {sorted(FOOD_TAGS)}")
        g = f.get("grocery") or {}
        if g.get("item") not in item_ids:
            problems.append(f"{where}: grocery item {g.get('item')} doesn't exist")
        if not isinstance(g.get("ratio"), (int, float)) or g["ratio"] <= 0:
            problems.append(f"{where}: grocery ratio must be a positive number")
    grams_only = {f.get("id"): f.get("amount_in_grams") is True for f in foods}  # amounts written as "40 g" only
    for f in foods:
        if f.get("amount_in_grams", False) not in (True, False):
            problems.append(f"food {f.get('id')}: amount_in_grams must be true or false")
    for r in recipes:
        where = f"recipe {r.get('id')}"
        _forbidden(where, r, problems)
        for field in ("name", "storage", "reheating"):
            if not _bilingual(r.get(field)):
                problems.append(f"{where}: {field} needs en and ar")
        if r.get("kind", "meal") not in RECIPE_KINDS - {"retired"}:
            problems.append(f"{where}: kind must be meal or treat")
        if r.get("family") not in MEAL_FAMILIES:
            problems.append(f"{where}: family must be one of {sorted(MEAL_FAMILIES)}")
        problems += _recipe_source_problems(where, r.get("source"))
        if r.get("video_url") is not None and not str(r["video_url"]).startswith("https://"):
            problems.append(f"{where}: video_url must be an https:// link")
        if not r.get("slots") or set(r["slots"]) - SLOTS:
            problems.append(f"{where}: slots must be some of {sorted(SLOTS)}")
        for k in ("prep_min", "cook_min", "fridge_days", "batch"):
            if not isinstance(r.get(k), int) or r[k] < 0 or (k == "batch" and r[k] < 1):
                problems.append(f"{where}: {k} must be a whole number{' ≥ 1' if k == 'batch' else ' ≥ 0'}")
        ings = r.get("ingredients") or []
        if not ings:
            problems.append(f"{where}: needs ingredients")
        elif not any(i.get("essential") is True for i in ings):
            problems.append(f"{where}: mark at least one ingredient essential: true (what makes the dish)")
        for ing in ings:
            if ing.get("food") not in food_ids:
                problems.append(f"{where}: ingredient food {ing.get('food')} doesn't exist")
            if not isinstance(ing.get("grams"), (int, float)) or ing["grams"] <= 0:
                problems.append(f"{where}: ingredient {ing.get('food')} needs grams > 0")
            if ing.get("essential", False) not in (True, False):
                problems.append(f"{where}: ingredient {ing.get('food')}: essential must be true or false")
            if not (ing.get("en") and ing.get("ar")):
                problems.append(f"{where}: ingredient {ing.get('food')} needs an en and ar amount")
            if grams_only.get(ing.get("food")) and isinstance(ing.get("grams"), (int, float)) and (ing.get("en"), ing.get("ar")) != (
                    f"{round(ing['grams'])} g", f"{round(ing['grams'])} جم"):
                # Owner, 2026-11-30: cheese is shown in grams, never "1 piece" or "2 slices".
                problems.append(f"{where}: ingredient {ing.get('food')} must be written in grams: en '{round(ing['grams'])} g', ar '{round(ing['grams'])} جم'")
            if ing.get("base_amount") is not None and ing["base_amount"] not in BASE_AMOUNTS:
                problems.append(f"{where}: ingredient {ing.get('food')}: base_amount must be rafeqi")
        for ing in ings:
            if ing.get("part") not in PARTS:
                problems.append(f"{where}: ingredient {ing.get('food')}: part must be one of {sorted(PARTS)}")
        if r.get("kind", "meal") == "meal" and set(r.get("slots") or []) - {"snack"}:
            if not {"protein", "carb", "fibre"} <= {i.get("part") for i in ings}:
                problems.append(f"{where}: a breakfast, lunch or dinner needs protein, carb and fibre parts")
        foods_in = [i.get("food") for i in ings]
        for dup in {x for x in foods_in if foods_in.count(x) > 1}:
            problems.append(f"{where}: ingredient {dup} is listed twice (add the grams up in one line)")
        steps = r.get("steps") or []
        if not steps or not all(_bilingual(s) for s in steps):
            problems.append(f"{where}: steps must be a non-empty list of {{en, ar}}")
    return problems


def seed_food_catalogue(db: Session, data: dict) -> tuple[int, int, int]:
    for i in data["grocery_items"]:
        db.merge(GroceryItem(id=i["id"], name_en=i["en"], name_ar=i["ar"], category=i["category"], shelf_life=i["shelf_life"],
                             buying_unit=i["buying_unit"], pack_size=i["pack_size"], grams_per_unit=i["grams_per_unit"]))
    db.flush()
    for f in data["foods"]:
        db.merge(Food(id=f["id"], name_en=f["en"], name_ar=f["ar"], kcal_100g=f["kcal"], protein_100g=f["protein"],
                      carbs_100g=f["carbs"], fat_100g=f["fat"], fiber_100g=f["fiber"], units=f.get("units") or [],
                      tags=f.get("tags") or [], role=f["role"], source=food_source_text(f["source"]), base=f.get("base")))
    db.flush()
    db.execute(delete(FoodGroceryItem).where(FoodGroceryItem.food_id.in_([f["id"] for f in data["foods"]])))
    for f in data["foods"]:
        db.add(FoodGroceryItem(food_id=f["id"], grocery_item_id=f["grocery"]["item"], raw_grams_per_gram=f["grocery"]["ratio"]))
    tags = {f["id"]: set(f.get("tags") or []) for f in data["foods"]}
    recipes = [expand_sides(r, data.get("sides") or {}) for r in data["recipes"]]
    keep = {r["id"] for r in recipes}
    essential = {r.id: r.essential for r in recipes_from_catalogue(data)}  # the YAML's, plus each meal's lead foods
    for old in db.scalars(select(Recipe).where(Recipe.id.not_in(keep))):
        old.kind = "retired"  # past plans still open; the planner never picks it again
    for r in recipes:
        db.merge(Recipe(id=r["id"], name_en=r["name"]["en"], name_ar=r["name"]["ar"], slots=r["slots"], prep_min=r["prep_min"],
                        cook_min=r["cook_min"], fridge_days=r["fridge_days"], servings=r["batch"],
                        storage_en=r["storage"]["en"], storage_ar=r["storage"]["ar"],
                        reheating_en=r["reheating"]["en"], reheating_ar=r["reheating"]["ar"],
                        tags=sorted(set().union(*(tags[i["food"]] for i in r["ingredients"]))), source=recipe_source_text(r["source"]),
                        kind=r.get("kind", "meal"), visual=r["family"], video_url=r.get("video_url")))
        db.flush()
        db.execute(delete(RecipeIngredient).where(RecipeIngredient.recipe_id == r["id"]))
        db.execute(delete(RecipeStep).where(RecipeStep.recipe_id == r["id"]))
        for ing in r["ingredients"]:
            db.add(RecipeIngredient(recipe_id=r["id"], food_id=ing["food"], grams=ing["grams"], amount_en=ing["en"], amount_ar=ing["ar"],
                                    essential=ing["food"] in essential.get(r["id"], ()), base_amount=ing.get("base_amount"), part=ing.get("part", "fixed")))
        for n, s in enumerate(r["steps"], 1):
            db.add(RecipeStep(recipe_id=r["id"], position=n, text_en=s["en"], text_ar=s["ar"], timer_sec=s.get("timer_sec")))
    db.flush()
    return len(data["foods"]), len(data["grocery_items"]), len(data["recipes"])
