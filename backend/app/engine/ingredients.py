"""Removing (or replacing) an ingredient of a meal, and keeping the day on target afterwards.

Rules: data/rules/nutrition.yaml `ingredients` (food limits from `meal_parts`). Everything here is plain Python on the
engine's inputs, so it's tested without a database (tests/backend/test_engine_ingredients.py).

1. `replacements()`: 1–3 foods with the same role (eggs → cheese or yogurt), none the person avoids (dislike/allergy
   tags or foods they removed before), none already in the recipe, never the same food in another form (foods sharing
   a `base`: oat flour and oats), closest first. Each is sized to give about what the
   removed food gave (`replacement_grams()`): its protein for a protein, carbs for a carb, fat for a fat, the same grams
   for vegetables and fruit. Flavours (garlic, cumin, lemon…) have no replacement.
2. `effective()`: a recipe's ingredients after the person's changes; `per_serving()`: their calories and macros.
3. `rebalance_day()`: if the change left the day under its targets (protein ≥ target, calories within
   ±`meals.calorie_tolerance_kcal`; never asking for more than the day had before the change), the other meals' dials
   (their lead protein and lead carb grams) move by at most `max_dial_change` steps each, within their limits, as
   little as possible (a small MILP choosing among exactly worked-out settings); if that can't, calories may be within
   ±`meals.relax_calorie_kcal` instead (as the meal planner does). If it still can't, `snack_for()` suggests a snack,
   sized with its one dial, that closes the protein gap.
"""

from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import Bounds, LinearConstraint

from app.engine.amounts import fits, used
from app.engine.energy import kcal_of
from app.engine.parts import Dials, amounts, dial_part, dial_ranges, lead, limit_for, macros
from app.engine.rules import load_rules
from app.engine.solver import milp  # one solve at a time (HiGHS isn't safe across threads)
from app.engine.types import FoodInfo, Reason, RecipeInfo

MACROS = ("kcal", "protein", "carbs", "fat")


def _rules() -> dict:
    return load_rules()["nutrition"]["ingredients"]


def _source() -> str:
    return _rules()["source"]


def replacement_grams(removed: FoodInfo, grams: float, candidate: FoodInfo) -> float:
    """Grams of `candidate` that give about what `grams` of `removed` gave (by the removed food's role)."""
    r = _rules()
    key = r["match_by_role"][removed.role]
    if key == "none":
        return 0.0
    g = grams if key == "grams" else grams * getattr(removed, key) / max(getattr(candidate, key), 0.1)
    step = r["replacement_round_g"]
    g = min(g, grams * r["max_replacement_factor"])
    return float(max(step, round(g / step) * step))


def _distance(removed: FoodInfo, grams: float, cand: FoodInfo, cand_grams: float) -> float:
    """How different the replacement is, relative to what the removed food gave (calories and every macro)."""
    a = {k: getattr(removed, k) * grams / 100 for k in MACROS}
    b = {k: getattr(cand, k) * cand_grams / 100 for k in MACROS}
    return sum(abs(a[k] - b[k]) / max(a[k], 1 if k != "kcal" else 10) for k in MACROS)


def replacements(food_id: str, grams: float, recipe_foods: set[str], foods: dict[str, FoodInfo],
                 avoid_tags: set[str], disliked: set[str], left: dict[str, float] | None = None) -> list[tuple[FoodInfo, float]]:
    """Up to `max_replacements` (food, grams per serving) with the same role, closest first. `left`: what is left of the
    monthly amounts (engine/amounts.py) without the removed food; a replacement that doesn't fit isn't offered."""
    removed = foods[food_id]
    if _rules()["match_by_role"].get(removed.role, "none") == "none":
        return []
    out = []
    for c in foods.values():
        if (c.role != removed.role or c.base_food == removed.base_food or c.id in recipe_foods or c.id in disliked
                or c.tags & avoid_tags):
            continue
        g = sized_replacement(removed, grams, c)
        if not fits(used([{c.id: g}], foods), left):
            continue
        out.append((_distance(removed, grams, c, g), c.id, c, g))
    return [(c, g) for _, _, c, g in sorted(out)][: _rules()["max_replacements"]]


def sized_replacement(removed: FoodInfo, grams: float, candidate: FoodInfo) -> float:
    """The grams of a replacement as offered and as saved: matched to the removed food, then held to the candidate's
    own portion limit for one meal."""
    return _within_limit(candidate, replacement_grams(removed, grams, candidate))


def _within_limit(food: FoodInfo, grams: float) -> float:
    """A protein or carb replacement stays within that food's own limits for one meal (meal_parts), like the dials."""
    try:
        lim = limit_for(food.id)  # only a food with its own limit (the by-role ones are for sizing a meal's own foods)
    except KeyError:
        return grams
    return min(lim.max, max(lim.min, grams))


@dataclass(frozen=True)
class Change:
    food_id: str
    replacement_id: str | None = None
    replacement_grams: float | None = None


def effective(ingredients: tuple[tuple[str, float], ...], changes: list[Change]) -> list[tuple[str, float]]:
    """The meal's (food, grams) after the person's changes: removed foods out, replacements in."""
    by_food = {c.food_id: c for c in changes}
    out = []
    for food, grams in ingredients:
        c = by_food.get(food)
        if c is None:
            out.append((food, grams))
        elif c.replacement_id:
            out.append((c.replacement_id, float(c.replacement_grams or 0)))
    return out


def per_serving(ingredients: list[tuple[str, float]], foods: dict[str, FoodInfo]) -> dict[str, float]:
    return {k: sum(getattr(foods[f], k) * g / 100 for f, g in ingredients) for k in MACROS}


@dataclass
class DayMeal:
    """One meal of the day: its recipe, the planned dials and grams (before any change), and the person's changes."""

    id: str
    name: dict
    recipe: RecipeInfo
    planned: Dials
    amounts: dict[str, float]  # the planned grams: used as they are while the dials don't move
    changes: tuple[Change, ...] = ()
    locked: bool = False  # already eaten: its dials don't move

    def base(self, d: Dials) -> dict[str, float]:
        """Grams per recipe food at these dials (before the person's changes)."""
        return dict(self.amounts) if d == self.planned else amounts(self.recipe, d)

    def grams(self, d: Dials) -> list[tuple[str, float]]:
        """What the meal is really made of at these dials, after the person's changes."""
        return effective(tuple(self.base(d).items()), list(self.changes))


@dataclass
class Rebalance:
    dials: dict[str, Dials]
    reasons: list[Reason] = field(default_factory=list)
    snack: dict | None = None  # {recipeId, name, food, grams, kcal, protein}
    on_target: bool = True


def totals(meals: list[DayMeal], dials: dict[str, Dials], foods: dict[str, FoodInfo]) -> dict[str, float]:
    """The day's protein, carbs, fat and kcal (4/4/9) at these dials."""
    out = {"protein": 0.0, "carbs": 0.0, "fat": 0.0}
    for x in meals:
        for k, v in macros(dict(_merge(x.grams(dials[x.id]))), foods).items():
            if k in out:
                out[k] += v
    return {**out, "kcal": kcal_of(out["protein"], out["carbs"], out["fat"])}


def _merge(grams: list[tuple[str, float]]) -> dict[str, float]:
    out: dict[str, float] = {}
    for f, g in grams:
        out[f] = out.get(f, 0.0) + g
    return out


def _ok(t: dict[str, float], floor_protein: float, band: tuple[float, float]) -> bool:
    return t["protein"] >= floor_protein - 0.5 and band[0] - 0.5 <= t["kcal"] <= band[1] + 0.5


def rebalance_day(meals: list[DayMeal], calories: int, protein: int, before: dict[str, float],
                  snacks: list[RecipeInfo] = (), foods: dict[str, FoodInfo] = {},  # noqa: B006 (never mutated)
                  caps: dict[str, float] | None = None) -> Rebalance:
    """Dials for the day after an ingredient change. `before`: the day's totals as planned (the original recipes), so the
    day is never asked for more than it had (a plan that was already a little off stays as it was). Returns the planned
    dials when the day is still on target. `caps`: the most chicken, meat, fish (g as bought) and eggs this day may take
    (monthly amounts); a day that already takes more is only kept from growing."""
    m = load_rules()["nutrition"]["meals"]
    tol, wide = m["calorie_tolerance_kcal"], m["relax_calorie_kcal"]
    floor_protein = min(protein, before["protein"])
    band = (min(calories - tol, before["kcal"]), max(calories + tol, before["kcal"]))
    planned = {x.id: x.planned for x in meals}
    t = _rules()["explain"]
    now = totals(meals, planned, foods)
    taken = used([_merge(x.grams(x.planned)) for x in meals], foods)
    caps = {g: max(c, taken.get(g, 0.0)) for g, c in (caps or {}).items()}
    if _ok(now, floor_protein, band):
        v = {"kcal": round(now["kcal"]), "protein": round(now["protein"])}
        return Rebalance(planned, [Reason("nutrition.ingredients.on_target", t["on_target"]["en"].format(**v),
                                          t["on_target"]["ar"].format(**v), _source())])
    dials = _solve(meals, calories, floor_protein, band, foods, caps)
    if dials is None:  # as the meal planner does: calories may then be within relax_calorie_kcal (protein never gives)
        band = (min(calories - wide, before["kcal"]), max(calories + wide, before["kcal"]))
        dials = _solve(meals, calories, floor_protein, band, foods, caps)
    if dials is not None:
        return Rebalance(dials, _moved(meals, dials, foods, t))
    short = max(0, round(floor_protein - now["protein"]))
    snack = snack_for(snacks, now, floor_protein, band, foods, {g: c - taken.get(g, 0.0) for g, c in caps.items()})
    if snack:
        v = {"short": short, "grams": snack["grams"], "kcal": snack["kcal"], "protein": snack["protein"]}
        reason = Reason("nutrition.ingredients.snack",
                        t["snack"]["en"].format(name=snack["name"]["en"], food=snack["food"]["en"], **v),
                        t["snack"]["ar"].format(name=snack["name"]["ar"], food=snack["food"]["ar"], **v), _source())
    else:
        reason = Reason("nutrition.ingredients.short", t["short"]["en"].format(short=short), t["short"]["ar"].format(short=short), _source())
    return Rebalance(planned, [reason], snack, on_target=False)


def _moved(meals: list[DayMeal], dials: dict[str, Dials], foods: dict[str, FoodInfo], t: dict) -> list[Reason]:
    """"Lentil soup: chicken 100 g → 125 g", for each lead food a dial moved."""
    out = []
    for x in meals:
        if dials[x.id] == x.planned:
            continue
        a, b = x.base(x.planned), x.base(dials[x.id])
        for fid in (lead(x.recipe, part) for part in dial_part(x.recipe) if part):
            if fid and round(a.get(fid, 0)) != round(b.get(fid, 0)):
                v = {"from": round(a[fid]), "to": round(b[fid])}
                out.append(Reason("nutrition.ingredients.rebalanced",
                                  t["rebalanced"]["en"].format(meal=x.name["en"], food=foods[fid].name["en"], **v),
                                  t["rebalanced"]["ar"].format(meal=x.name["ar"], food=foods[fid].name["ar"], **v), _source()))
    return out


def _settings(x: DayMeal, most: int) -> list[Dials]:
    """The dial settings a meal may take: the planned ones, and each dial up to `most` steps either way."""
    if x.locked:
        return [x.planned]
    (p0, p1), (c0, c1) = dial_ranges(x.recipe)
    ps = [k for k in range(x.planned.protein - most, x.planned.protein + most + 1) if p0 <= k <= p1] or [x.planned.protein]
    cs = [k for k in range(x.planned.carb - most, x.planned.carb + most + 1) if c0 <= k <= c1] or [x.planned.carb]
    out = [Dials(p, c) for p in ps for c in cs]
    return out if x.planned in out else [x.planned] + out


def _solve(meals: list[DayMeal], calories: int, floor_protein: float, band: tuple[float, float],
           foods: dict[str, FoodInfo], caps: dict[str, float] | None = None) -> dict[str, Dials] | None:
    """One dial setting per meal (each dial within ±max_dial_change steps of the plan) that meets the protein floor and
    the calorie band, moving as few steps as possible, then staying close to the calorie target. Every setting's numbers
    are worked out exactly (4/4/9 of its grams), so the solver only chooses."""
    most = _rules()["max_dial_change"]
    options = [(i, d) for i, x in enumerate(meals) for d in _settings(x, most)]
    n_o = len(options)
    n = n_o + 2  # one 0/1 per setting | kcal⁺ kcal⁻
    rows, lo, hi = [], [], []

    def add(coefs: dict[int, float], low: float, high: float) -> None:
        row = np.zeros(n)
        for j, v in coefs.items():
            row[j] = v
        rows.append(row)
        lo.append(low)
        hi.append(high)

    num = []
    for i, d in options:
        mac = macros(_merge(meals[i].grams(d)), foods)
        num.append(mac)
    for i in range(len(meals)):
        add({j: 1 for j, (k, _) in enumerate(options) if k == i}, 1, 1)
    add({j: num[j]["protein"] for j in range(n_o)}, floor_protein, np.inf)
    # The day's kcal is 4/4/9 of the summed macros, which is the sum of each meal's 4/4/9.
    add({j: num[j]["kcal"] for j in range(n_o)}, band[0], band[1])
    add({**{j: num[j]["kcal"] for j in range(n_o)}, n_o: -1, n_o + 1: 1}, calories, calories)
    if caps:
        takes = [used([_merge(meals[i].grams(d))], foods) for i, d in options]
        for g, c in caps.items():
            add({j: tk[g] for j, tk in enumerate(takes) if g in tk}, -np.inf, c + 0.01)
    cost = np.zeros(n)
    for j, (i, d) in enumerate(options):
        cost[j] = 100 * (abs(d.protein - meals[i].planned.protein) + abs(d.carb - meals[i].planned.carb))
    cost[n_o:] = 1 / max(calories, 1)
    integrality = np.zeros(n)
    integrality[:n_o] = 1
    lower, upper = np.zeros(n), np.concatenate([np.ones(n_o), np.full(2, np.inf)])
    res = milp(cost, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=integrality, bounds=Bounds(lower, upper))
    if res.status != 0 or res.x is None:
        return None
    out = {}
    for j, (i, d) in enumerate(options):
        if res.x[j] > 0.5:
            out[meals[i].id] = d
    return out


def snack_for(snacks: list[RecipeInfo], now: dict[str, float], floor_protein: float, band: tuple[float, float],
              foods: dict[str, FoodInfo], left: dict[str, float] | None = None) -> dict | None:
    """The snack (sized with its one dial, smallest first) that brings protein up to the floor without going over the
    calorie band, or over what is `left` of the monthly amounts; fewest calories first."""
    best = None
    for r in snacks:
        (lo_, hi_), _ = dial_ranges(r)
        fid = lead(r, dial_part(r)[0]) if dial_part(r)[0] else None
        for k in range(lo_, hi_ + 1):
            a = amounts(r, Dials(k, 0)) if fid else dict(r.ingredients)
            if not fits(used([a], foods), left):
                break  # a bigger size won't fit either
            mac = macros(a, foods)
            if now["protein"] + mac["protein"] >= floor_protein - 0.5 and now["kcal"] + mac["kcal"] <= band[1] + 0.5:
                cand = {"recipeId": r.id, "name": r.name, "food": foods[fid].name if fid else r.name,
                        "grams": round(a[fid]) if fid else round(sum(a.values())),
                        "amounts": a, "kcal": round(mac["kcal"]), "protein": round(mac["protein"])}
                if best is None or (cand["kcal"], cand["recipeId"]) < (best["kcal"], best["recipeId"]):
                    best = cand
                break
            if not fid:
                break
    return best
