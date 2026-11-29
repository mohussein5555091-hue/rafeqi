"""Daily calories and macros (data/rules/nutrition.yaml, bounded by data/rules/safety.yaml).

Order: resting burn (Mifflin-St Jeor) → maintenance (× activity) → goal adjustment (a % of maintenance) →
health-flag limits → pregnancy (no deficit) → maximum weekly loss → calorie floor → estimated body fat →
protein (from lean mass) → fat (a % of calories) → carbs from the remainder.
Every step that sets or changes a number adds a reason line.
"""

import datetime as dt
import math
from dataclasses import dataclass, field, replace

from app import clock
from app.engine.rules import explain, load_rules
from app.engine.types import Person, Reason

SEX = {"male": {"en": "man", "ar": "راجل"}, "female": {"en": "woman", "ar": "ست"}}
PACE = {"gentle": "gentle", "steady": "steady", "faster": "faster"}


@dataclass
class NutritionTargets:
    bmr: int
    maintenance: int
    calories: int
    protein_g: int
    fat_g: int
    carbs_g: int
    reasons: dict[str, list[Reason]] = field(default_factory=dict)

    @property
    def water_l(self) -> float:
        """The daily water guide in litres (advice only)."""
        return water_litres(self.calories)

    @property
    def expected_weekly_change_kg(self) -> float:
        """Weight change a week at these calories (negative = loss)."""
        return round((self.calories - self.maintenance) * 7 / load_rules()["nutrition"]["goal"]["kcal_per_kg"], 2)


def bmr_mifflin(sex: str, weight_kg: float, height_cm: float, age: int) -> float:
    return 10 * weight_kg + 6.25 * height_cm - 5 * age + (5 if sex == "male" else -161)


def body_fat_pct(sex: str, weight_kg: float, height_cm: float, age: int, waist_cm: float | None = None) -> float:
    """Estimated body fat %, kept within its limits (nutrition.yaml): from height and waist with Relative Fat Mass
    (Woolcott & Bergman 2018) when a waist is known, else from BMI, age and sex (Deurenberg et al. 1991)."""
    r = load_rules()["nutrition"]["body_fat"]
    if waist_cm:
        bf = 64 - 20 * height_cm / waist_cm + (12 if sex == "female" else 0)
    else:
        bmi = weight_kg / (height_cm / 100) ** 2
        bf = 1.20 * bmi + 0.23 * age - 10.8 * (1 if sex == "male" else 0) - 5.4
    return min(max(bf, r["min_pct"]), r["max_pct"])


def water_litres(calories: int) -> float:
    """About 1 ml of water per kcal of the day's target (book 2 p. 162), rounded to the nearest 0.25 L. Advice only."""
    w = load_rules()["nutrition"]["water"]
    step = w["round_to_l"]
    return round(round(calories * w["ml_per_kcal"] / 1000 / step) * step, 2)


def activity_level(p: Person) -> str:
    """sitting | onFeet | active: the answer, or the default for people who haven't answered yet."""
    return p.daily_activity or load_rules()["nutrition"]["activity"]["default_level"]


def nutrition_only(p: Person) -> bool:
    return p.plan_mode == "nutrition"


def activity_factor(p: Person) -> float:
    """The recomposition guide's Table 5B: the person's lifestyle row, from its low end at 3 training days a week to its
    high end at 6 (2 days use the low end). Nutrition only (no training): the standard factor for the day alone
    (nutrition.yaml activity_standard)."""
    if nutrition_only(p):
        return load_rules()["nutrition"]["activity_standard"]["levels"][activity_level(p)]
    a = load_rules()["nutrition"]["activity"]
    low, high = a["levels"][activity_level(p)]
    d0, d1 = a["days_range"]
    return round(slide(p.days_per_week, [d0, d1], [low, high]), 2)


def slide(x: float, x_range: list[float], y_range: list[float]) -> float:
    """A straight line from y_range[0] at x_range[0] to y_range[1] at x_range[1], flat outside the range (the book's
    Figures 8B and 8E)."""
    (x0, x1), (y0, y1) = x_range, y_range
    t = min(max((x - x0) / (x1 - x0), 0.0), 1.0)
    return y0 + t * (y1 - y0)


def _both(t: dict, **v) -> dict:
    """Fills an {en, ar} template where some values differ by language."""
    return {"en": t["en"].format(**{k: (x["en"] if isinstance(x, dict) else x) for k, x in v.items()}),
            "ar": t["ar"].format(**{k: (x["ar"] if isinstance(x, dict) else x) for k, x in v.items()})}


def _reason(section: dict, rule: str, template: dict | None = None, **values) -> Reason:
    filled = _both(template or section["explain"], **values)
    return Reason(rule=rule, en=filled["en"], ar=filled["ar"], source=section.get("source", ""))


def round_to(x: float, step: int) -> int:
    return int(step * round(x / step))


def compute_targets(p: Person, calories_override: int | None = None, today: dt.date | None = None) -> NutritionTargets:
    """`calories_override` is used by the weekly review: the new calories still go through every safety bound.
    `today` (default: the app's date) decides whether a recovery is under way (recovery.yaml nutrition): then calories
    stay at maintenance for a mostly sitting day (stages R0-R1 or an open warning sign) and protein is at least the floor."""
    from app.engine.recovery import is_active, maintenance_hold

    today = today or clock.today()
    healing = maintenance_hold(p, today)
    rec = load_rules()["recovery"]["nutrition"]
    if healing:
        p = replace(p, daily_activity=rec["activity_level"])
    n, s = load_rules()["nutrition"], load_rules()["safety"]
    cal_lines: list[Reason] = []

    bmr = bmr_mifflin(p.sex, p.weight_kg, p.height_cm, p.age)
    cal_lines.append(_reason(n["bmr"], "nutrition.bmr", bmr=round(bmr), sex=SEX[p.sex], age=p.age,
                             height=round(p.height_cm), weight=round(p.weight_kg, 1)))
    factor = activity_factor(p)
    tdee = bmr * factor
    maintenance = round_to(tdee, 10)
    level = activity_level(p)
    section, rule = (n["activity_standard"], "nutrition.activity_standard") if nutrition_only(p) else (n["activity"], "nutrition.activity")
    template = section["explain"] if p.daily_activity else section["explain_default"]
    cal_lines.append(_reason(section, rule, template, tdee=maintenance, factor=f"{factor:g}", days=p.days_per_week,
                             level=n["activity"]["level_names"][level]))

    goal = n["goal"]
    bf = body_fat_pct(p.sex, p.weight_kg, p.height_cm, p.age, p.waist_cm)
    if healing:
        calories = tdee  # no diet, whatever the goal
        cal_lines.append(_reason(rec, "recovery.nutrition.maintenance", calories=round_to(calories, 10),
                                 protein_g=round(rec["protein_floor_g_per_kg"] * p.weight_kg)))
    elif calories_override is not None:
        calories = float(calories_override)
    elif p.goal == "loseFat":
        lf = goal["loseFat"]
        pct = lf["deficit_pct"][p.pace]
        if p.pace == "faster" and bf >= lf["high_body_fat"][p.sex]:
            pct = lf["faster_high_body_fat_pct"]
        deficit = tdee * pct / 100
        calories = tdee - deficit
        cal_lines.append(explain(goal, "nutrition.goal.loseFat", goal["explain"]["loseFat"], calories=round_to(calories, 10),
                                 pct=pct, deficit=round_to(deficit, 10), rate=round(deficit * 7 / goal["kcal_per_kg"], 2),
                                 pace=p.pace))
    elif p.goal == "maintain":  # nutrition only: keep the weight
        calories = tdee
        cal_lines.append(explain(goal, "nutrition.goal.maintain", goal["explain"]["maintain"], calories=round_to(calories, 10)))
    elif p.goal == "recomp":
        pct = goal["recomp"]["deficit_pct"]
        calories = tdee * (1 - pct / 100)
        cal_lines.append(explain(goal, "nutrition.goal.recomp", goal["explain"]["recomp"], calories=round_to(calories, 10), pct=pct))
    else:
        limit = goal["surplus_max_body_fat_pct"][p.sex]
        if bf > limit:
            # Above the book's "moderate" body fat range a surplus only adds fat: stay at maintenance (p. 59).
            calories = tdee
            cal_lines.append(_reason(goal, f"nutrition.goal.{p.goal}", goal["explain"]["surplus_skipped"],
                                     calories=round_to(calories, 10), bf=round(bf), limit=limit))
        else:
            pct = goal[p.goal]["surplus_pct"][p.experience]
            surplus = tdee * pct / 100
            calories = tdee + surplus
            cal_lines.append(_reason(goal, f"nutrition.goal.{p.goal}", goal["explain"][p.goal], calories=round_to(calories, 10),
                                     pct=pct, surplus=round_to(surplus, 10), level=goal["experience_names"][p.experience]))

    # Health flag: smaller deficit or surplus.
    if p.conservative and not healing:
        c = s["conservative"]
        lowest, highest = tdee * (1 - c["max_deficit_pct"] / 100), tdee + c["max_surplus_kcal"]
        bounded = min(max(calories, lowest), highest)
        detail = {"en": f"deficit at most {c['max_deficit_pct']}%, surplus at most {c['max_surplus_kcal']} kcal",
                  "ar": f"النقص {c['max_deficit_pct']}% بالأكتر، والزيادة {c['max_surplus_kcal']} سعرة بالأكتر"}
        cal_lines.append(_reason(c, "safety.conservative", detail=detail))
        calories = bounded

    # Pregnant or recently gave birth: no deficit.
    if p.health.pregnancy and calories < tdee:
        calories = tdee
        cal_lines.append(explain(s["pregnancy"], "safety.pregnancy", calories=round_to(calories, 10)))

    # Never lose faster than the maximum weekly rate.
    mx = s["max_weekly_loss"]
    max_kg = round(min(mx["max_kg_per_week"], mx["max_pct_of_body_weight"] / 100 * p.weight_kg), 2)
    lowest = tdee - max_kg * goal["kcal_per_kg"] / 7
    if calories < lowest:
        calories = lowest
        cal_lines.append(explain(mx, "safety.max_weekly_loss", calories=round_to(calories, 10), max_kg=max_kg))

    # Never below the calorie floor.
    floor = s["calorie_floor"]["kcal"][p.sex]
    if calories < floor:
        calories = floor
        cal_lines.append(explain(s["calorie_floor"], "safety.calorie_floor", floor=floor))

    calories_i = round_to(calories, 10)
    if any(r.rule.startswith("safety.") for r in cal_lines) or (calories_override is not None and not healing):
        cal_lines.append(explain(goal, "nutrition.goal.final", goal["explain"]["final"], calories=calories_i))

    # Estimated body fat → protein from lean mass (Figure 8B) and fat as a share of calories (Figure 8E).
    bmi = p.weight_kg / (p.height_cm / 100) ** 2
    if p.waist_cm:
        bf_line = explain(n["body_fat"], "nutrition.body_fat", bf=round(bf), waist=round(p.waist_cm), height=round(p.height_cm))
    else:
        bf_line = explain(n["body_fat_bmi"], "nutrition.body_fat_bmi", bf=round(bf), bmi=round(bmi, 1))

    pr = n["protein"]
    g = pr["g_per_lb_lean_mass"]
    per_lb = round(slide(bf, pr["body_fat_range"][p.sex], [g["lean"], g["high_fat"]]), 2)
    lean_kg = p.weight_kg * (1 - bf / 100)
    protein = round(per_lb * lean_kg / pr["kg_per_lb"])
    protein_extra: list[Reason] = []
    if is_active(p.recovery, today):  # healing needs protein: never below the floor, at any stage of the recovery
        floor_g = round(rec["protein_floor_g_per_kg"] * p.weight_kg)
        if protein < floor_g:
            protein = floor_g
            protein_extra.append(Reason(rule="recovery.nutrition.protein",
                                        en=rec["explain_protein"]["en"].format(protein_g=floor_g, per_kg=rec["protein_floor_g_per_kg"]),
                                        ar=rec["explain_protein"]["ar"].format(protein_g=floor_g, per_kg=rec["protein_floor_g_per_kg"]),
                                        source=rec["source"]))

    fr = n["fat"]
    fat_pct = max(fr["min_pct_of_calories"], round(slide(bf, fr["body_fat_range"][p.sex], fr["pct_range"])))
    fat = round(fat_pct / 100 * calories_i / 9)
    fat_min = round(fr["min_pct_of_calories"] / 100 * calories_i / 9)

    cr = n["carbs"]
    carbs = math.floor((calories_i - 4 * protein - 9 * fat) / 4)
    carb_lines = []
    if carbs < cr["min_g"]:
        # Not enough room: keep the carb minimum and trim fat (never below 20% of calories).
        carbs = cr["min_g"]
        fat = max(fat_min, math.floor((calories_i - 4 * protein - 4 * carbs) / 9))
        fat_pct = round(fat * 9 / calories_i * 100)
    carb_lines.append(explain(cr, "nutrition.carbs", carbs=carbs))

    return NutritionTargets(
        bmr=round(bmr), maintenance=maintenance, calories=calories_i, protein_g=protein, fat_g=fat, carbs_g=carbs,
        reasons={
            "calories": cal_lines,
            "protein": [bf_line, explain(pr, "nutrition.protein", protein=protein, per_lb=per_lb, lean=round(lean_kg, 1),
                                         bf=round(bf)),
                        *protein_extra],
            "fat": [explain(fr, "nutrition.fat", fat=fat, pct=fat_pct, bf=round(bf))],
            "carbs": carb_lines,
            "water": [explain(n["water"], "nutrition.water", litres=f"{water_litres(calories_i):g}", calories=calories_i)],
        },
    )


def healing_fibre_min_g(p: Person, today: dt.date | None = None) -> float | None:
    """The day's fibre minimum for the meal planner (Targets.fiber_min_g) while healing in a maintenance stage (R0-R1,
    or an open warning sign); None otherwise."""
    from app.engine.recovery import maintenance_hold

    if not maintenance_hold(p, today or clock.today()):
        return None
    return float(load_rules()["recovery"]["nutrition"]["fibre_min_g"])


def add_cardio_reason(targets: NutritionTargets, p: Person, sessions: int, minutes: int) -> None:
    """Cardio is part of the activity level, never added on top: the calorie reasons say so (nutrition.yaml cardio_counted)."""
    if sessions <= 0:
        return
    n = load_rules()["nutrition"]
    factor = activity_factor(p)
    targets.reasons["calories"].insert(2, explain(n["cardio_counted"], "nutrition.cardio_counted", sessions=sessions, minutes=minutes, factor=factor))
