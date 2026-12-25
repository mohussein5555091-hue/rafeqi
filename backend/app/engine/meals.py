"""The week's meals: pick a recipe and size it for every meal slot with an optimizer (scipy MILP / HiGHS).

Each meal is sized by two dials (engine/parts.py): the steps of its protein food and of its carb food, within each
food's limits; vegetables, sauces and spices stay as written. Calories are always 4/4/9 (engine/energy.py).

Hard limits (data/rules/nutrition.yaml `meals`):
- every day within ±calorie_tolerance_kcal of the calorie target (the model aims for ±aim_tolerance_kcal, so rounding
  the second food of a part stays inside), and at least the protein target;
- no recipe containing a disliked food or an allergen; only recipes that suit the slot (suhoor uses the breakfasts,
  iftar the lunches: slot_lists);
- while healing (Targets.fiber_min_g, recovery.yaml): at least that much fibre a day, kept as a heavily penalised shortfall so
  a day that cannot reach it comes as close as it can and the plan says so (recovery.nutrition.fibre_relaxed);
- only kind: meal, in any pass, even when meal times are eased (never a treat or a retired recipe);
- each day's cooking time within the cooking minutes answered (a batch-cooked recipe counts its time once per batch);
- with monthly amounts (Person.monthly_amounts, engine/amounts.py): never more chicken, meat, fish or eggs than the person
  can get. Protein then aims for its target but may fall short, as little as possible, down to protein_min_g_per_kg, and
  lunch and dinner recipes can stand in for each other;
- a recipe at most max_uses_per_week times a week (snacks: max_uses_per_week_snack) and once a day.
Minimised: distance from the carb and fat targets (and calories inside the band), plus recipes already eaten this week.
Solved one day at a time (each day is a small model), so a week takes well under a second.
If nothing fits, limits are eased one at a time (cooking → variety → meal times → protein → calories) and the plan says which.
There is no price or budget logic anywhere.
"""

import datetime as dt
from dataclasses import dataclass, field, replace

import numpy as np
from scipy.optimize import Bounds, LinearConstraint

from app.engine.amounts import bought, day_caps, fits as within, left_over, month_grams, used as amounts_used, week_counts, week_share
from app.engine.energy import kcal_of
from app.engine.parts import Dials, amounts, dial_part, dial_range, lead, limit_for, macros
from app.engine.solver import milp  # one solve at a time (HiGHS isn't safe across threads)
from app.engine.rules import explain, load_rules
from app.engine.types import AmountLimits, FoodInfo, Person, Reason, RecipeInfo, week_dates


OBJECTIVE_OFFSET = 100.0  # see _solve_day: makes the solver's relative gap an absolute one (about 2 cost units)
FIBRE_OBJECTIVE_OFFSET = 400.0
FIBRE_TIME_LIMIT = 2.0  # s: a fibre step that finds no day in this time counts as "doesn't fit" (see _solve_day)
MIP_REL_GAP = 0.02


class NoMealPlan(Exception):
    pass


@dataclass(frozen=True)
class MealChoice:
    date: dt.date
    slot: str
    time: str
    recipe_id: str
    amounts: tuple[tuple[str, float], ...]  # grams per food for this meal (the dials applied), in recipe order
    kcal: int
    protein: int
    carbs: int
    fat: int

    @property
    def amounts_dict(self) -> dict[str, float]:
        return dict(self.amounts)


def choice(date: dt.date, slot: str, time: str, r: RecipeInfo, a: dict[str, float], foods: dict[str, FoodInfo]) -> MealChoice:
    """A meal with its grams; its numbers are 4/4/9 of those grams, rounded."""
    mac = macros(a, foods)
    return MealChoice(date=date, slot=slot, time=time, recipe_id=r.id, amounts=tuple((f, a[f]) for f, _ in r.ingredients),
                      kcal=round(mac["kcal"]), protein=round(mac["protein"]), carbs=round(mac["carbs"]), fat=round(mac["fat"]))


@dataclass
class WeekMeals:
    meals: list[MealChoice]
    relaxed: list[str] = field(default_factory=list)
    reasons: list[Reason] = field(default_factory=list)

    def day(self, d: dt.date) -> list[MealChoice]:
        return [m for m in self.meals if m.date == d]

    def totals(self, d: dt.date) -> dict[str, int]:
        ms = self.day(d)
        return {k: sum(getattr(m, k) for m in ms) for k in ("kcal", "protein", "carbs", "fat")}


@dataclass(frozen=True)
class Targets:
    calories: int
    protein: int
    carbs: int
    fat: int
    fiber_min_g: float | None = None  # recovery (recovery.yaml nutrition): at least this much fibre on every day, if possible


def slot_list(slot: str) -> str:
    """Which recipes a meal time uses: suhoor the breakfasts, iftar the lunches, the rest their own."""
    return load_rules()["nutrition"]["meals"]["slot_lists"].get(slot, slot)


def suits(slot: str, r: RecipeInfo, shared: bool = False) -> bool:
    """Whether a recipe is for this meal time. `shared` (monthly amounts): lunches and dinners are interchangeable,
    because nearly every lunch is chicken, meat or fish."""
    main = {"lunch", "dinner"}
    return slot_list(slot) in r.slots or (shared and slot_list(slot) in main and bool(main & set(r.slots)))


def protein_floor(p: Person, t: "Targets") -> float:
    """The least protein a day aims for when the monthly amounts can't give the target: protein_min_g_per_kg. Healing
    after surgery and pregnancy keep the full target for as long as any other limit can give."""
    if t.fiber_min_g or p.health.pregnancy:
        return t.protein
    return min(t.protein, load_rules()["nutrition"]["amount_limits"]["protein_min_g_per_kg"] * p.weight_kg)


def is_ramadan(d: dt.date) -> bool:
    return any(r["start"] <= d <= r["end"] for r in load_rules()["nutrition"]["meals"]["ramadan"])


def day_slots(d: dt.date, p: Person) -> list[tuple[str, str]]:
    """[(slot, time)] for that day: Ramadan slots on Ramadan days for people who fast it; intermittent times otherwise."""
    m = load_rules()["nutrition"]["meals"]
    if "ramadan" in p.fasting and is_ramadan(d):
        return [(s, m["ramadan_times"][s]) for s in m["ramadan_slots_by_meals_per_day"][p.meals_per_day]]
    times = m["intermittent_times"] if "intermittent" in p.fasting else m["times"]
    return [(s, times[s]) for s in m["slots_by_meals_per_day"][p.meals_per_day]]


WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
ALL_WEEK = ("breakfast", "snack")  # quick meals: a simple week prefers the same ones on every day
COOKED = ("lunch", "dinner")  # cooked once per block of a simple week


def meal_blocks(week_start: dt.date, p: Person) -> list[list[dt.date]]:
    """The week's dates in groups that eat the same meals: one day each, or with "a few meals, repeated" the blocks of
    nutrition.yaml simple_week, split where the meal times change (the first or last day of Ramadan)."""
    dates = week_dates(week_start)
    if p.meal_variety != "simple":
        return [[d] for d in dates]
    of = {day: i for i, days in enumerate(load_rules()["nutrition"]["simple_week"]["blocks"]) for day in days}
    out: list[list[dt.date]] = []
    for d in dates:
        last = out[-1][-1] if out else None
        if last and of[WEEKDAYS[last.weekday()]] == of[WEEKDAYS[d.weekday()]] and day_slots(last, p) == day_slots(d, p):
            out[-1].append(d)
        else:
            out.append([d])
    return out


def eligible_recipes(recipes: list[RecipeInfo], p: Person, banned: frozenset[str] = frozenset()) -> list[RecipeInfo]:
    """Recipes the planner may use: never a treat (the book's cheat desserts), and none with disliked or allergy foods.
    A food the person removed with "I don't like it" / "Always" (p.disliked_foods) is left out of every recipe that has
    it, and a recipe it is essential to is left out entirely. The plan, meal swaps and the rebalancing snack all use this."""
    avoid, drop = p.avoided_food_tags, frozenset(p.disliked_foods)
    out = []
    for r in sorted(recipes, key=lambda r: r.id):
        if r.kind != "meal" or r.id in banned or r.tags & avoid or r.essential & drop:
            continue
        out.append(without_foods(r, drop) if drop & {f for f, _ in r.ingredients} else r)
    return out


def without_foods(r: RecipeInfo, drop: frozenset[str]) -> RecipeInfo:
    """The recipe minus some (non-essential) foods, with its calories and macros worked out again."""
    keep = [(ing, n) for ing, n in zip(r.ingredients, r.per100) if ing[0] not in drop]
    mac = {k: sum(n[j] * g / 100 for (_, g), n in keep) for j, k in enumerate(("kcal", "protein", "carbs", "fat"))}
    fibre = sum(f * g / 100 for ((fid, g), f) in zip(r.ingredients, r.fiber100) if fid not in drop) if r.fiber100 else r.fiber
    parts = tuple(pt for (fid, _), pt in zip(r.ingredients, r.parts) if fid not in drop) if r.parts else r.parts
    return replace(r, ingredients=tuple(i for i, _ in keep), per100=tuple(n for _, n in keep), fiber=fibre, parts=parts,
                   fiber100=tuple(f for (fid, _), f in zip(r.ingredients, r.fiber100) if fid not in drop), **mac)


def _linear(r: RecipeInfo) -> tuple[np.ndarray, np.ndarray, np.ndarray, tuple[int, int], tuple[int, int]]:
    """The meal's (kcal, protein, carbs, fat, fibre) as const + per protein step × kp + per carb step × kc, with the
    followers of a part at their recipe ratio to its lead; and each dial's (min, max) steps ((0, 0) for no dial)."""
    const, per_p, per_c = np.zeros(5), np.zeros(5), np.zeros(5)
    pd, cd = dial_part(r)
    grams = dict(r.ingredients)
    lead_g = {part: grams[lead(r, part)] for part in (pd, cd) if part}
    step = {part: limit_for(lead(r, part)).step for part in (pd, cd) if part}
    for i, ((fid, g), part) in enumerate(zip(r.ingredients, r.parts or ("fixed",) * len(r.ingredients))):
        kcal, p_, c_, f_ = r.per100[i]
        v = np.array([kcal, p_, c_, f_, r.fiber100[i] if r.fiber100 else 0.0]) / 100
        if part == pd:
            per_p += v * g / lead_g[part] * step[part]
        elif part == cd:
            per_c += v * g / lead_g[part] * step[part]
        else:
            const += v * g
    rp = dial_range(r, pd) if pd else (0, 0)
    rc = dial_range(r, cd) if cd else (0, 0)
    return const, per_p, per_c, rp, rc


@dataclass(frozen=True)
class DayLimits:
    """One day's share of the monthly amounts: what it may take from each group, and the least protein it may have."""

    caps: dict[str, float]
    protein_floor: float
    foods: dict[str, FoodInfo]


def _takes(r: RecipeInfo, foods: dict[str, FoodInfo]) -> dict[str, tuple[float, float, float]]:
    """What a meal takes from each limited group (chicken, meat, fish, eggs), as const + per protein step + per carb
    step, like _linear."""
    pd, cd = dial_part(r)
    grams, out = dict(r.ingredients), {}
    for (fid, g), part in zip(r.ingredients, r.parts or ("fixed",) * len(r.ingredients)):
        if (b := bought(fid, g, foods)) is None:
            continue
        group, amount = b
        v = list(out.get(group, (0.0, 0.0, 0.0)))
        if part in (pd, cd) and part:
            lead_id = lead(r, part)
            v[1 if part == pd else 2] += amount / grams[lead_id] * limit_for(lead_id).step
        else:
            v[0] += amount
        out[group] = tuple(v)
    return out


def _solve_day(slots: list[tuple[str, str]], recipes: list[RecipeInfo], t: Targets, p: Person, used: dict[str, int], *,
               aim: float, protein_pct: float, cooking: bool, max_uses: int, any_slot: bool = False,
               fibre: bool = True, limits: DayLimits | None = None, days: int = 1) -> list[tuple[int, RecipeInfo, Dials]] | None:
    """One day: [(slot index, recipe, dials)], or None if nothing fits these limits. Calories within ±aim kcal.
    With `limits` the day takes at most their caps, and protein may be under its target down to their floor (at a cost).
    `days`: how many days will eat it (a block of a simple week): its cooked meals keep that long."""
    m = load_rules()["nutrition"]["meals"]
    w = m["weights"]
    snack_max = max(max_uses, m["max_uses_per_week_snack"])
    simple = p.meal_variety == "simple"
    often = ALL_WEEK if simple else ("snack",)
    cells = [(j, r) for j, (slot, _) in enumerate(slots) for r in recipes
             if (any_slot or suits(slot, r, limits is not None))
             and used.get(r.id, 0) + days <= (snack_max if slot_list(slot) in often else max_uses)
             and (slot_list(slot) not in COOKED or r.fridge_days >= days - 1)]
    nc = len(cells)
    lin = [_linear(r) for _, r in cells]
    # Variables: x (choose) | kp (protein steps) | kc (carb steps) | deviations kcal± carbs± fat± | protein over target |
    # a constant 1 (see below)
    hard = bool(fibre and t.fiber_min_g)
    n = 3 * nc + 8 + (limits is not None)
    X, KP, KC, DEV = 0, nc, 2 * nc, 3 * nc
    OVER, SHORT = DEV + 6, DEV + 7  # SHORT: protein under target, only with limits
    rows, lo, hi = [], [], []

    def add(coefs: dict[int, float], low: float, high: float) -> None:
        row = np.zeros(n)
        for i, v in coefs.items():
            row[i] += v
        rows.append(row)
        lo.append(low)
        hi.append(high)

    def value(k: int) -> dict[int, float]:
        """The day's total of macro k (0 kcal, 1 protein, 2 carbs, 3 fat, 4 fibre) as coefficients."""
        out: dict[int, float] = {}
        for c, (const, per_p, per_c, _, _) in enumerate(lin):
            out[X + c], out[KP + c], out[KC + c] = const[k], per_p[k], per_c[k]
        return out

    for j in range(len(slots)):
        cs = [c for c, (j_, _) in enumerate(cells) if j_ == j]
        if not cs:
            return None
        add({X + c: 1 for c in cs}, 1, 1)  # one recipe per slot
    for c, (_, _, _, rp, rc) in enumerate(lin):
        for var, (kmin, kmax) in ((KP + c, rp), (KC + c, rc)):
            add({var: 1, X + c: -kmin}, 0, np.inf)   # k ≥ kmin·x
            add({var: 1, X + c: -kmax}, -np.inf, 0)  # k ≤ kmax·x
    add(value(0), t.calories - aim, t.calories + aim)
    if limits is None:
        add(value(1), t.protein * protein_pct / 100, np.inf)
    else:
        add({**value(1), SHORT: 1}, t.protein, np.inf)
        takes = [_takes(r, limits.foods) for _, r in cells]
        for group, cap in limits.caps.items():
            coefs = {}
            for c, tk in enumerate(takes):
                if group in tk:
                    coefs[X + c], coefs[KP + c], coefs[KC + c] = tk[group]
            if coefs:
                add(coefs, -np.inf, cap)
    add({**value(1), OVER: -1}, -np.inf, t.protein)  # over ≥ protein − target: protein above target costs (soft)
    for kind, macro, target in ((0, 0, t.calories), (1, 2, t.carbs), (2, 3, t.fat)):
        coefs = value(macro)
        coefs[DEV + 2 * kind] = -1
        coefs[DEV + 2 * kind + 1] = 1
        add(coefs, target, target)  # value − dev⁺ + dev⁻ = target
    for r in {r.id: r for _, r in cells}.values():
        same = [c for c, (_, rr) in enumerate(cells) if rr.id == r.id]
        if len(same) > 1:
            add({X + c: 1 for c in same}, -np.inf, 1)  # once a day
    if fibre and t.fiber_min_g:
        add(value(4), t.fiber_min_g, np.inf)  # at least the day's fibre minimum
    if cooking:
        add({X + c: (r.prep_min + r.cook_min) / r.batch for c, (_, r) in enumerate(cells)}, -np.inf, p.cooking_minutes)

    cost = np.zeros(n)
    for c, (j, r) in enumerate(cells):
        if simple and slot_list(slots[j][0]) in ALL_WEEK:
            cost[X + c] = 0 if r.id in used else load_rules()["nutrition"]["simple_week"]["repeat_weight"]
        else:
            cost[X + c] = w["variety"] * used.get(r.id, 0)  # prefer recipes not eaten yet this week
    for kind, target, weight in ((0, t.calories, w["kcal"]), (1, t.carbs, w["carbs"]), (2, t.fat, w["fat"])):
        cost[DEV + 2 * kind] = cost[DEV + 2 * kind + 1] = weight * 100 / max(target, 1)
    cost[OVER] = w["protein_over"] * 100 / max(t.protein, 1)  # without it, spare calories went to protein (+100 g a day)
    if limits is not None:
        cost[SHORT] = load_rules()["nutrition"]["amount_limits"]["shortfall_weight"] * 100 / max(t.protein, 1)
    # The constant: a variable fixed at 1 that adds OBJECTIVE_OFFSET to every plan's cost. HiGHS stops at a relative gap
    # (mip_rel_gap), and a near-perfect day has a cost close to 0, where a relative gap never closes: it then searched
    # until its time limit (10 s for one day, and a result that depends on the machine's speed). With the offset the gap
    # works as an absolute tolerance of about MIP_REL_GAP × OBJECTIVE_OFFSET (2 cost units: with the weights in nutrition.yaml
    # about 6 g of fat or 9 g of protein from their soft targets; calories and protein are hard limits), so every day ends in well under a second. The
    # two dials per meal give many near-equal days, so a smaller offset made each day take seconds to prove optimal.
    # With a fibre minimum the day is harder still, so the offset is larger.
    cost[n - 1] = FIBRE_OBJECTIVE_OFFSET if hard else OBJECTIVE_OFFSET
    integrality = np.zeros(n)
    integrality[: 3 * nc] = 1
    upper = np.full(n, np.inf)
    lower = np.zeros(n)
    upper[:nc] = 1
    for c, (_, _, _, rp, rc) in enumerate(lin):
        upper[KP + c], upper[KC + c] = rp[1], rc[1]
    upper[n - 1] = lower[n - 1] = 1
    seconds = FIBRE_TIME_LIMIT if hard else 10
    if limits is not None:
        upper[SHORT] = max(0.0, t.protein - limits.protein_floor)
        seconds = min(seconds, load_rules()["nutrition"]["amount_limits"]["time_limit_s"])
    # Proving that no day fits with a fibre minimum can take the solver many seconds (the dials give it a lot to rule
    # out), while a day that fits is found at once. The fibre minimum is the first limit dropped anyway, so a fibre step
    # gets FIBRE_TIME_LIMIT: no day found by then counts as "doesn't fit" and the ladder moves on.
    res = milp(cost, constraints=LinearConstraint(np.array(rows), lo, hi), integrality=integrality,
               bounds=Bounds(lower, upper), options={"time_limit": seconds, "mip_rel_gap": MIP_REL_GAP})
    if res.x is None:
        return None
    return [(j, r, Dials(round(res.x[KP + c]), round(res.x[KC + c]))) for c, (j, r) in enumerate(cells) if res.x[X + c] > 0.5]


def _repair(chosen: list[tuple[int, RecipeInfo, Dials]], t: Targets, protein_floor: float, aim: float,
            foods: dict[str, FoodInfo], caps: dict[str, float] | None = None) -> list[tuple[int, RecipeInfo, Dials]]:
    """The solver treats a part's second food as exactly proportional to its lead, but it is rounded to its own step (an
    egg is 50 g), so the real day can land a little off. Move one dial by one step at a time, always the move that
    brings the day's real 4/4/9 calories closest to the target while keeping its protein, until it is within ±aim
    (at most 12 moves), never over `caps` (monthly amounts). Deterministic: ties go to the earlier meal and the protein dial."""
    cur = list(chosen)

    def totals(day: list[tuple[int, RecipeInfo, Dials]]) -> tuple[float, float]:
        p_ = c_ = f_ = 0.0
        for _, r, d in day:
            mac = macros(amounts(r, d), foods)
            p_, c_, f_ = p_ + mac["protein"], c_ + mac["carbs"], f_ + mac["fat"]
        return 4 * p_ + 4 * c_ + 9 * f_, p_

    kcal, protein = totals(cur)
    for _ in range(12):
        if abs(kcal - t.calories) <= aim and protein >= protein_floor:
            break
        best = None
        for i, (j, r, d) in enumerate(cur):
            pd, cd = dial_part(r)
            for which, part in ((0, pd), (1, cd)):
                if part is None:
                    continue
                lo, hi = dial_range(r, part)
                for delta in (-1, 1):
                    nd = Dials(d.protein + delta, d.carb) if which == 0 else Dials(d.protein, d.carb + delta)
                    if not lo <= (nd.protein if which == 0 else nd.carb) <= hi:
                        continue
                    trial = cur[:i] + [(j, r, nd)] + cur[i + 1:]
                    if caps and not within(amounts_used([amounts(r_, d_) for _, r_, d_ in trial], foods), caps):
                        continue
                    k, pr = totals(trial)
                    score = (max(0.0, protein_floor - pr), abs(k - t.calories))
                    if best is None or score < best[0]:
                        best = (score, trial, k, pr)
        if best is None or best[0] >= (max(0.0, protein_floor - protein), abs(kcal - t.calories)):
            break
        _, cur, kcal, protein = best
    return cur


def needs_a_dietitian(p: Person) -> bool:
    """Kidney disease: the recipes can't go as low in protein as a kidney diet needs, so no meals are planned
    (safety.yaml kidney)."""
    return p.health.kidney_disease


def plan_week(week_start: dt.date, p: Person, t: Targets, recipes: list[RecipeInfo], banned: frozenset[str] = frozenset(), *,
              foods: dict[str, FoodInfo]) -> WeekMeals:
    if needs_a_dietitian(p):  # no meals at all: the plan says who to ask instead
        kidney = load_rules()["safety"]["kidney"]
        return WeekMeals(meals=[], reasons=[explain(kidney, "safety.kidney", kidney["explain_no_meals"])])
    rules = load_rules()["nutrition"]
    m = rules["meals"]
    dates = week_dates(week_start)
    blocks = meal_blocks(week_start, p)
    pool = eligible_recipes(recipes, p, banned)
    tol, aim, wide = m["calorie_tolerance_kcal"], m["aim_tolerance_kcal"], m["relax_calorie_kcal"]
    uses = m["max_uses_per_week"]
    lim = p.monthly_amounts or None  # an empty answer is no limit
    left = week_share(lim)
    low = protein_floor(p, t)  # a day that can't even reach this is planned last, and the plan says so
    ladder = [  # eased one at a time, in this order; calories and protein last. (step, solver limits, allowed kcal off)
        ("", dict(aim=aim, protein_pct=100, cooking=True, max_uses=uses), tol),
        ("cooking", dict(aim=aim, protein_pct=100, cooking=False, max_uses=uses), tol),
        ("variety", dict(aim=aim, protein_pct=100, cooking=False, max_uses=7), tol),
        ("slots", dict(aim=aim, protein_pct=100, cooking=False, max_uses=7, any_slot=True), tol),
        ("protein", dict(aim=aim, protein_pct=m["relax_protein_pct"], cooking=False, max_uses=7, any_slot=True), tol),
        ("calories", dict(aim=wide - (tol - aim), protein_pct=m["relax_protein_pct"], cooking=False, max_uses=7, any_slot=True), wide),
    ]
    names = [s for s, _, _ in ladder]
    relaxed: list[str] = []
    used: dict[str, int] = {}
    meals: list[MealChoice] = []
    fibre_relaxed = False
    # No day can hold more fibre than the densest recipe has per kcal times the day's most calories: a minimum above that
    # is impossible, so it is dropped at once instead of running every step of the ladder to find that out.
    densest = max((r.fiber / r.kcal for r in pool if r.kcal > 0), default=0)
    possible = bool(t.fiber_min_g) and densest * (t.calories + tol) >= t.fiber_min_g
    # The fibre minimum is a hard limit only through the "slots" step: if no step up to there fits with it, it is dropped
    # (fibre_relaxed) and the ladder starts again without it. Protein and calories are eased only without the minimum,
    # so fibre can never push a day below its protein target (recovery's healing protein floor outranks fibre).
    fibre_steps = ladder[: names.index("slots") + 1]
    attempts = ([(True, fibre_steps)] if possible else []) + [(False, ladder)]

    def day_of(d: dt.date, slots, chosen) -> list[MealChoice]:
        return [choice(d, slots[j][0], slots[j][1], r, amounts(r, dials), foods) for j, r, dials in sorted(chosen, key=lambda x: x[0])]

    def least(protein_pct: float) -> float:
        """The least protein a day may have at this step of the ladder."""
        if lim is None:
            return t.protein * protein_pct / 100
        return low if protein_pct == 100 else 0.0

    def fits(day: list[MealChoice], allowed: float, protein_pct: float, caps: dict[str, float]) -> bool:
        tot = {"protein": 0.0, "carbs": 0.0, "fat": 0.0}
        for x in day:
            for k, v in macros(x.amounts_dict, foods).items():
                if k in tot:
                    tot[k] += v
        kcal = 4 * tot["protein"] + 4 * tot["carbs"] + 9 * tot["fat"]
        return (abs(kcal - t.calories) <= allowed and tot["protein"] >= least(protein_pct) - 0.5
                and within(amounts_used([x.amounts_dict for x in day], foods), caps))

    def search(d: dt.date, slots: list[tuple[str, str]], days: int) -> tuple[list[MealChoice], str, bool] | None:
        """The day at the first step of the ladder that fits, or None. `days`: how many days in a row will eat it."""
        caps = day_caps(lim, left, 7 - dates.index(d))
        caps = {g: v if g == "eggs" else min(v, left[g] / days) for g, v in caps.items()}
        for with_fibre, steps in attempts:
            for step, kwargs, allowed in steps:
                floor = least(kwargs["protein_pct"])
                limits = DayLimits(caps, floor, foods) if lim else None
                chosen = _solve_day(slots, pool, t, p, used, **kwargs, fibre=with_fibre, limits=limits, days=days)
                if chosen is None:
                    continue
                day = day_of(d, slots, _repair(chosen, t, floor, kwargs["aim"], foods, caps))
                # Rounding the second food of a part can move a day a few kcal: aim tighter (and a little more protein)
                # and solve again, at most twice; then keep the closest and say the calories were eased.
                for tighter in (1, 2):
                    if fits(day, allowed, kwargs["protein_pct"], caps):
                        break
                    if lim:  # rounding a second food can also pass an amount: leave it that much more room
                        over = amounts_used([x.amounts_dict for x in day], foods)
                        limits = replace(limits, caps={g: max(0.0, c - max(0.0, over.get(g, 0.0) - caps[g])) for g, c in limits.caps.items()})
                    tt = replace(t, protein=t.protein + 3 * tighter)
                    again = _solve_day(slots, pool, tt, p, used, **{**kwargs, "aim": max(5, kwargs["aim"] - 10 * tighter)}, fibre=with_fibre, limits=limits, days=days)
                    if again is not None:
                        day = day_of(d, slots, _repair(again, t, floor, kwargs["aim"], foods, caps))
                if not within(amounts_used([x.amounts_dict for x in day], foods), caps):
                    continue  # the amounts are never eased
                if not fits(day, allowed, kwargs["protein_pct"], caps) and "calories" not in relaxed:
                    relaxed.append("calories")
                return day, step, with_fibre
        return None

    snack_days: list[dt.date] = []
    while blocks:
        block = blocks.pop(0)
        d, n = block[0], len(block)
        slots = day_slots(d, p)
        found = search(d, slots, n)
        snack_time = (m["ramadan_times"] if any(s == "suhoor" for s, _ in slots) else
                      m["intermittent_times"] if "intermittent" in p.fasting else m["times"])["snack"]
        # Too few meals to hold the day within each food's portion limits (2 meals for a big target): add a snack, then two.
        for extra in (1, 2):
            if found is not None:
                break
            more = sorted(slots + [("snack", snack_time)] * extra, key=lambda st: st[1])
            found = search(d, more, n)
            if found is not None:
                snack_days += block
        if found is None and n > 1:  # nothing fits for all these days together: plan them one by one
            blocks[:0] = [[each] for each in block]
            continue
        if found is None:
            raise NoMealPlan(f"no combination of the available recipes fits these targets on {d}")
        day, step, with_fibre = found
        if t.fiber_min_g and not with_fibre:
            fibre_relaxed = True
        for name in names[1: names.index(step) + 1]:
            if name not in relaxed:
                relaxed.append(name)
        for x in day:
            used[x.recipe_id] = used.get(x.recipe_id, 0) + n
        meals += [replace(x, date=each) for each in block for x in day]
        gone = amounts_used([x.amounts_dict for x in day], foods)
        left = {g: max(0.0, v - n * gone.get(g, 0.0)) for g, v in left.items()}
    relaxed.sort(key=names.index)
    src = m["source"]
    v = dict(meals=p.meals_per_day, tol=tol, calories=t.calories, protein=t.protein)
    reasons = [Reason("nutrition.meals", m["explain"]["en"].format(**v), m["explain"]["ar"].format(**v), src)]
    if p.meal_variety == "simple":
        reasons.append(explain(rules["simple_week"], "nutrition.simple_week", n=len({x.recipe_id for x in meals})))
    if snack_days:
        sa = m["snack_added"]
        v2 = dict(meals=p.meals_per_day, calories=t.calories, days=len(snack_days))
        reasons.append(Reason("nutrition.meals.snack_added", sa["en"].format(**v2), sa["ar"].format(**v2), src))
    ramadan_days = sorted({x.date for x in meals if x.slot in ("suhoor", "iftar")})
    if ramadan_days:  # Ramadan moves the meal times only; the day's targets stay the same
        rr = load_rules()["nutrition"]["ramadan"]
        v = {"days": len(ramadan_days), "suhoor": m["ramadan_times"]["suhoor"], "iftar": m["ramadan_times"]["iftar"]}
        reasons.append(Reason("nutrition.ramadan", rr["explain"]["en"].format(**v), rr["explain"]["ar"].format(**v), rr["source"]))
        if p.health.diabetes:  # fasting with diabetes needs a doctor's plan first (WHO EMRO; IDF-DAR 2021)
            reasons.append(Reason("nutrition.ramadan.diabetes", rr["explain_diabetes"]["en"], rr["explain_diabetes"]["ar"], rr["source"]))
    if fibre_relaxed:
        rec = load_rules()["recovery"]["nutrition"]
        v = {"fibre_g": f"{t.fiber_min_g:g}"}
        reasons.append(Reason("recovery.nutrition.fibre_relaxed", rec["explain_fibre_relaxed"]["en"].format(**v),
                              rec["explain_fibre_relaxed"]["ar"].format(**v), rec["source"]))
    if lim:
        reasons += amount_reasons(lim, meals, t.protein, low, foods)
    for step in relaxed:
        if lim and step == "protein":
            continue  # amount_reasons says by how much, and why
        text = m["relaxed"][step]
        v = {"protein": {"pct": m["relax_protein_pct"]}, "calories": {"wide": wide, "tol": tol}}.get(step, {})
        reasons.append(Reason(f"nutrition.meals.relaxed.{step}", text["en"].format(**v), text["ar"].format(**v), src))
    e = rules["energy"]  # how every calorie number is worked out (4/4/9), once per plan
    reasons.append(Reason("nutrition.energy", e["explain"]["en"], e["explain"]["ar"], e["source"]))
    mp_ = rules["meal_parts"]  # how each meal's protein and carb are sized, and their limits for one meal (spec 6.6)
    reasons.append(Reason("nutrition.meal_parts", mp_["explain"]["en"], mp_["explain"]["ar"], mp_["source"]))
    by_id = {r.id: r for r in pool}
    reasons += portion_reasons(meals, by_id, foods, t.calories)
    return WeekMeals(meals=meals, relaxed=relaxed, reasons=reasons)


def amount_reasons(limits: AmountLimits, meals: list[MealChoice], target: int, floor: float,
                   foods: dict[str, FoodInfo]) -> list[Reason]:
    """The amounts the week was planned with, and the days whose protein is lower because of them."""
    r = load_rules()["nutrition"]["amount_limits"]
    eggs = limits.eggs_per_day
    parts = {lang: [r["kg_a_month" if g else "none_of"][lang].format(kg=f"{g / 1000:g}", name=r["names"][k][lang])
                    for k, g in month_grams(limits).items()]
             + ([r["eggs_a_day"][lang][min(eggs, 2)].format(n=eggs)] if eggs is not None else [])
             + [r["a_week"][g][lang][min(n, 2)].format(n=n) for g, n in week_counts(limits).items()] for lang in ("en", "ar")}
    out = [Reason("nutrition.amount_limits", r["explain"]["en"].format(list=", ".join(parts["en"])),
                  r["explain"]["ar"].format(list="، ".join(parts["ar"])), r["source"])]
    protein: dict[dt.date, float] = {}
    for m in meals:
        protein[m.date] = protein.get(m.date, 0.0) + macros(m.amounts_dict, foods)["protein"]
    short = [v for v in protein.values() if v < target - 3]  # 3 g: rounding, not worth a line
    if short:
        key = "explain_protein" if min(short) >= floor - 0.5 else "explain_protein_low"
        v = dict(days=len(short), target=target, low=round(min(short)), floor=round(floor), per_kg=r["protein_min_g_per_kg"])
        out.append(Reason("nutrition.amount_limits." + key.removeprefix("explain_"), r[key]["en"].format(**v), r[key]["ar"].format(**v), r["source"]))
    return out


def portion_reasons(meals: list[MealChoice], recipes: dict[str, RecipeInfo], foods: dict[str, FoodInfo],
                    calories: int) -> list[Reason]:
    """One line per recipe chosen this week: how often, at which meals, and how much of its protein and carb food (the
    "Why this plan" page's meal choices and portions). Rule: nutrition.meals.portions."""
    m = load_rules()["nutrition"]["meals"]
    t, names = m["explain_portions"], m["slot_names"]
    out = []
    for rid in dict.fromkeys(x.recipe_id for x in meals):
        r, mine = recipes[rid], [x for x in meals if x.recipe_id == rid]

        def span(vals: list[float]) -> str:
            lo, hi = min(vals), max(vals)
            return f"{lo:g}" if lo == hi else f"{lo:g}–{hi:g}"
        sized = {"en": [], "ar": []}
        for part in dial_part(r):
            fid = lead(r, part) if part else None
            if fid:
                g = span([x.amounts_dict[fid] for x in mine])
                sized["en"].append(f"{foods[fid].name['en']} {g} g")
                sized["ar"].append(f"{foods[fid].name['ar']} {g} جم")
        slots = list(dict.fromkeys(x.slot for x in mine))
        v = dict(times=len(mine), calories=calories, minutes=r.prep_min + r.cook_min, tol=m["calorie_tolerance_kcal"])
        en_sized = " and ".join(sized["en"]) or t["as_written"]["en"]
        ar_sized = " و".join(sized["ar"]) or t["as_written"]["ar"]
        out.append(Reason("nutrition.meals.portions",
                          t["en"].format(name=r.name["en"], slots=", ".join(names[s]["en"] for s in slots), sized=en_sized, **v),
                          t["ar"].format(name=r.name["ar"], slots="، ".join(names[s]["ar"] for s in slots), sized=ar_sized, **v),
                          m["source"]))
    return out


def swap_options(day: list[MealChoice], index: int, t: Targets, p: Person, recipes: list[RecipeInfo],
                 foods: dict[str, FoodInfo], banned: frozenset[str] = frozenset(), *,
                 week_meals: list[dict[str, float]] = ()) -> list[MealChoice]:
    """Every other recipe that fits one meal of a day, best first, each sized with its protein and carb dials. The
    "Swap" sheet shows four at a time ("Show other options" is the next four).

    For each recipe the planner could use at that meal time (same slot list, no disliked foods or allergens, not
    already on that day, within the cooking minutes) every dial setting is tried. The kept size puts the day within
    ±calorie_tolerance_kcal of the calories with at least the protein target, closest to the replaced meal's calories;
    when no size can, the size closest to the calories, if within ±relax_calorie_kcal (protein still met). Options that
    keep the day within ±calorie_tolerance_kcal come first, closest to the replaced meal first.
    With monthly amounts, only sizes inside what is left are offered (`week_meals`: the grams of every other meal of the
    week, this day's too), and protein may go down to protein_floor, the closest to the target first.
    """
    m = load_rules()["nutrition"]["meals"]
    tol, wide = m["calorie_tolerance_kcal"], m["relax_calorie_kcal"]
    current = day[index]
    rest = {"protein": 0.0, "carbs": 0.0, "fat": 0.0}
    for i, x in enumerate(day):
        if i != index:
            for k, v in macros(x.amounts_dict, foods).items():
                if k in rest:
                    rest[k] += v
    taken = {x.recipe_id for x in day}
    lim = p.monthly_amounts or None
    left = left_over(lim, list(week_meals), [x.amounts_dict for i, x in enumerate(day) if i != index], foods)
    floor = protein_floor(p, t) if lim else t.protein
    found: list[tuple[tuple, MealChoice]] = []
    for r in eligible_recipes(recipes, p, banned):
        if r.id in taken or not suits(current.slot, r, lim is not None) or (r.prep_min + r.cook_min) / r.batch > p.cooking_minutes:
            continue
        _, _, _, rp, rc = _linear(r)
        best: tuple[tuple, dict[str, float]] | None = None
        for kp in range(rp[0], rp[1] + 1):
            for kc in range(rc[0], rc[1] + 1):
                a = amounts(r, Dials(kp, kc))
                mac = macros(a, foods)
                protein = rest["protein"] + mac["protein"]
                off = abs(kcal_of(protein, rest["carbs"] + mac["carbs"], rest["fat"] + mac["fat"]) - t.calories)
                if protein < floor - 0.5 or off > wide or not within(amounts_used([a], foods), left):
                    continue
                short = max(0, t.protein - protein) // 10  # only with monthly amounts: whole 10 g under the target
                key = (0, short, abs(mac["kcal"] - current.kcal)) if off <= tol else (1, short, off)
                if best is None or key < best[0]:
                    best = (key, a)
        if best is not None:
            found.append((best[0], choice(current.date, current.slot, current.time, r, best[1], foods)))
    return [c for _, c in sorted(found, key=lambda x: (x[0], x[1].recipe_id))]
