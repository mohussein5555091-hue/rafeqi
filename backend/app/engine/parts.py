"""Sizing a meal with two dials (spec 6.2, D7): the grams of its main protein food and of its main carb food.

A dial counts kitchen steps of the part's lead food (one egg, half a loaf, 25 g of chicken) between a min and a max for
one meal (data/rules/nutrition.yaml `meal_parts`). Other foods in the same part keep their ratio to the lead, rounded to
their own step and kept within their own limits. Fibre (vegetables, fruit) and fixed foods (sauces, spices, oil) never
move. A snack has one dial: its protein part's lead if it has one, else its carb part's (passed as Dials.protein).
"""

import math
from dataclasses import dataclass

from app.engine.energy import kcal_of
from app.engine.rules import load_rules
from app.engine.types import FoodInfo, RecipeInfo


@dataclass(frozen=True)
class Limit:
    step: float
    min: float
    max: float


@dataclass(frozen=True)
class Dials:
    protein: int
    carb: int


def _rules() -> dict:
    return load_rules()["nutrition"]["meal_parts"]


def limit_for(food_id: str, role: str | None = None) -> Limit:
    """The food's own limit, or the one for its role (KeyError when neither exists)."""
    r = _rules()
    v = r["foods"].get(food_id) or r["by_role"][role]
    return Limit(float(v["step"]), float(v["min"]), float(v["max"]))


def is_snack(r: RecipeInfo) -> bool:
    return r.slots == ("snack",)


def _part_foods(r: RecipeInfo, part: str) -> list[int]:
    return [i for i, p in enumerate(r.parts) if p == part]


def lead(r: RecipeInfo, part: str) -> str | None:
    """The ingredient of that part giving the most protein (protein part) or carbs (carb part); None if the part is empty."""
    k = 1 if part == "protein" else 2  # per100 = (kcal, protein, carbs, fat)
    idx = _part_foods(r, part)
    if not idx:
        return None
    best = max(idx, key=lambda i: (r.per100[i][k] * r.ingredients[i][1], -i))
    return r.ingredients[best][0]


def dial_part(r: RecipeInfo) -> tuple[str | None, str | None]:
    """Which part each dial moves: (protein dial, carb dial). A snack's single dial is its protein part, else its carb part."""
    if is_snack(r):
        if lead(r, "protein"):
            return "protein", None
        return ("carb" if lead(r, "carb") else None), None
    return ("protein" if lead(r, "protein") else None), ("carb" if lead(r, "carb") else None)


def dial_range(r: RecipeInfo, part: str) -> tuple[int, int]:
    """Smallest and largest steps of the part's lead food; (0, 0) when the part is empty."""
    fid = lead(r, part)
    if fid is None:
        return 0, 0
    lim = limit_for(fid)
    lo, hi = math.ceil(lim.min / lim.step - 1e-9), math.floor(lim.max / lim.step + 1e-9)
    # Stop where another food of the part (kept at its recipe ratio) would leave its own limits, so the meal's numbers
    # move in step with the dial: the planner models a meal as linear in its dials.
    base = dict(r.ingredients)
    for i in _part_foods(r, part):
        other, g = r.ingredients[i]
        if other == fid or not g:
            continue
        per_step = g / base[fid] * lim.step  # the follower's grams per lead step
        fl = limit_for(other)
        lo = max(lo, math.ceil((fl.min - fl.step / 2) / per_step - 1e-9))
        hi = min(hi, math.floor((fl.max + fl.step / 2) / per_step + 1e-9))
    return lo, max(lo, hi)


def _steps_near(r: RecipeInfo, part: str) -> int:
    fid = lead(r, part)
    lo, hi = dial_range(r, part)
    g = dict(r.ingredients)[fid]
    return min(hi, max(lo, round(g / limit_for(fid).step)))


def base_dials(r: RecipeInfo) -> Dials:
    """The steps closest to the recipe's own grams."""
    pd, cd = dial_part(r)
    return Dials(_steps_near(r, pd) if pd else 0, _steps_near(r, cd) if cd else 0)


def _snap(g: float, lim: Limit) -> float:
    steps = min(math.floor(lim.max / lim.step + 1e-9), max(math.ceil(lim.min / lim.step - 1e-9), round(g / lim.step)))
    return round(steps * lim.step, 2)


def dial_ranges(r: RecipeInfo) -> tuple[tuple[int, int], tuple[int, int]]:
    """Each dial's (min, max) steps; (0, 0) for a dial the meal doesn't have (a snack's second dial)."""
    pd, cd = dial_part(r)
    return (dial_range(r, pd) if pd else (0, 0)), (dial_range(r, cd) if cd else (0, 0))


def dials_of(r: RecipeInfo, a: dict[str, float]) -> Dials:
    """The dial steps closest to these grams (a meal's stored amounts → its dials)."""
    pd, cd = dial_part(r)
    out = []
    for part in (pd, cd):
        fid = lead(r, part) if part else None
        out.append(round(a.get(fid, dict(r.ingredients)[fid]) / limit_for(fid).step) if fid else 0)
    return Dials(*out)


def lead_foods(r: RecipeInfo) -> frozenset[str]:
    """The foods the dials move (the lead protein and lead carb): a meal can't be made without them, so they are
    essential: replaced by a food of the same role, never just dropped."""
    return frozenset(f for f in (lead(r, part) for part in dial_part(r) if part) if f)


def amounts(r: RecipeInfo, d: Dials) -> dict[str, float]:
    """Grams per food for these dials. The lead food is steps × step; others in its part keep their recipe ratio to it."""
    out = {fid: g for fid, g in r.ingredients}
    pd, cd = dial_part(r)
    for part, steps in ((pd, d.protein), (cd, d.carb)):
        if part is None:
            continue
        lead_id = lead(r, part)
        lead_lim = limit_for(lead_id)
        lead_g = round(steps * lead_lim.step, 2)
        ratio = lead_g / out[lead_id] if out[lead_id] else 1.0
        base = dict(r.ingredients)
        for i in _part_foods(r, part):
            fid = r.ingredients[i][0]
            out[fid] = lead_g if fid == lead_id else _snap(base[fid] * ratio, limit_for(fid))
    return out


def macros(a: dict[str, float], foods: dict[str, FoodInfo]) -> dict[str, float]:
    """Protein, carbs and fat summed over the amounts, and kcal = 4/4/9 of them."""
    m = {"protein": 0.0, "carbs": 0.0, "fat": 0.0}
    for fid, g in a.items():
        f = foods[fid]
        for k in m:
            m[k] += getattr(f, k) * g / 100
    return {**m, "kcal": kcal_of(m["protein"], m["carbs"], m["fat"])}
