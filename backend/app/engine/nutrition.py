"""Daily calories and macros (data/rules/nutrition.yaml, bounded by data/rules/safety.yaml).

Order: resting burn (Mifflin-St Jeor) → maintenance (× activity) → goal adjustment (a % of maintenance) →
health-flag limits → pregnancy (maintenance + the stage's extra) → underweight (no deficit) → maximum weekly loss → calorie floor (never above
maintenance) → estimated body fat → protein (from lean mass; at most 2.2 g/kg outside a deficit; at most 0.8 g/kg with
kidney disease) → fat (a % of calories) → carbs from the remainder (at least 130 g: fat, then protein, make room).
The external checks behind S1-S11 are in data/REVIEW.md Part S and docs/research/2026-11-30-nutrition-sources.md.
Every step that sets or changes a number adds a reason line.
"""

import datetime as dt
import math
from dataclasses import dataclass, field, replace

from app import clock
from app.engine.health import easing_only, health_limits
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
    sex: str | None = None  # for the water guide's minimum

    @property
    def water_l(self) -> float:
        """The daily water guide in litres (advice only)."""
        return water_litres(self.calories, self.sex)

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
        bf = 1.20 * bmi(weight_kg, height_cm) + 0.23 * age - 10.8 * (1 if sex == "male" else 0) - 5.4
    return min(max(bf, r["min_pct"]), r["max_pct"])


def bmi(weight_kg: float, height_cm: float) -> float:
    return weight_kg / (height_cm / 100) ** 2


def is_underweight(p: Person) -> bool:
    """A BMI under the limit (safety.yaml underweight): never a calorie deficit."""
    return bmi(p.weight_kg, p.height_cm) < load_rules()["safety"]["underweight"]["min_bmi"]


def water_litres(calories: int, sex: str | None = None) -> float:
    """About 1 ml of water per kcal of the day's target (book 2 p. 162), rounded to the nearest 0.25 L, and never under
    the minimum for the person's sex (EFSA: 2.0 L women, 2.5 L men). Advice only."""
    w = load_rules()["nutrition"]["water"]
    step = w["round_to_l"]
    litres = round(round(calories * w["ml_per_kcal"] / 1000 / step) * step, 2)
    return max(litres, w["min_l"][sex]) if sex in w["min_l"] else litres


def water_at_minimum(calories: int, sex: str | None) -> bool:
    w = load_rules()["nutrition"]["water"]
    return sex in w["min_l"] and water_litres(calories) < w["min_l"][sex]


def activity_level(p: Person) -> str:
    """sitting | onFeet | active: the answer, or the default for people who haven't answered yet."""
    return p.daily_activity or load_rules()["nutrition"]["activity"]["default_level"]


def nutrition_only(p: Person) -> bool:
    return p.plan_mode == "nutrition"


def activity_factor(p: Person) -> float:
    """The recomposition guide's Table 5B: the person's lifestyle row, from its low end at 3 training days a week to its
    high end at 6 (2 days use the low end), but never under the standard factor for the day alone, which is also the one
    without training (nutrition.yaml activity_standard): training never lowers what someone burns."""
    alone = load_rules()["nutrition"]["activity_standard"]["levels"][activity_level(p)]
    return alone if nutrition_only(p) else max(alone, book_activity_factor(p))


def book_activity_factor(p: Person) -> float:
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


def choice_limit_pct(p: Person) -> float:
    """How far under maintenance the person may choose to eat (nutrition.yaml calorie_choice)."""
    pct = load_rules()["nutrition"]["calorie_choice"]["max_deficit_pct"]
    return pct.get(p.goal, pct["other"])


def calorie_lock(p: Person, today: dt.date) -> str | None:
    """Why this person can't choose to eat less: kidney | pregnancy | underweight | recovery, or None."""
    from app.engine.recovery import maintenance_hold

    if p.health.kidney_disease:
        return "kidney"
    if p.health.pregnancy:
        return "pregnancy"
    if is_underweight(p):
        return "underweight"
    return "recovery" if maintenance_hold(p, today) else None


@dataclass(frozen=True)
class CalorieOption:
    calories: int
    protein_g: int
    carbs_g: int
    fat_g: int
    weekly_change_kg: float
    needs_doctor: bool  # below the health answers' limit: only with "my doctor agreed"


@dataclass(frozen=True)
class CalorieOptions:
    recommended: int
    maintenance: int
    options: list[CalorieOption]  # from the recommended calories down to the lowest allowed
    locked: str | None  # calorie_lock


def calorie_options(p: Person, today: dt.date | None = None, maintenance_offset: int = 0) -> CalorieOptions:
    """The "Your calories" step: every number the person may choose, each worked out exactly as the plan would be."""
    today = today or clock.today()

    def targets(choice: int | None, doctor: bool = False) -> NutritionTargets:
        return compute_targets(replace(p, calorie_choice=choice, calorie_doctor_ok=doctor), today=today, maintenance_offset=maintenance_offset)

    base, lock = targets(None), calorie_lock(p, today)
    low, low_doctor = (base.calories,) * 2 if lock else (targets(1).calories, targets(1, True).calories)
    step = load_rules()["nutrition"]["calorie_choice"]["step_kcal"]
    kcal = [*range(base.calories, low_doctor, -step), low_doctor] if low_doctor < base.calories else [base.calories]
    per_kg = load_rules()["nutrition"]["goal"]["kcal_per_kg"]
    out = []
    for k in kcal:
        doctor = k < low
        t = targets(k if k < base.calories else None, doctor)
        out.append(CalorieOption(t.calories, t.protein_g, t.carbs_g, t.fat_g, round((t.calories - t.maintenance) * 7 / per_kg, 2), doctor))
    return CalorieOptions(base.calories, base.maintenance, out, lock)


def compute_targets(p: Person, calories_override: int | None = None, today: dt.date | None = None,
                    maintenance_offset: int = 0) -> NutritionTargets:
    """`calories_override` is used by the weekly review: the new calories still go through every safety bound.
    `maintenance_offset` is what the reviews learned from the weigh-ins: kcal to add to the formula's maintenance.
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
    # "Your calories": only a number under the recommended one counts, and never where a deficit isn't safe.
    chosen = p.calorie_choice if calories_override is None and calorie_lock(p, today) is None else None
    recommended = None
    if chosen is not None:
        recommended = compute_targets(replace(p, calorie_choice=None), today=today, maintenance_offset=maintenance_offset).calories
        chosen = chosen if chosen < recommended else None

    bmr = bmr_mifflin(p.sex, p.weight_kg, p.height_cm, p.age)
    cal_lines.append(_reason(n["bmr"], "nutrition.bmr", bmr=round(bmr), sex=SEX[p.sex], age=p.age,
                             height=round(p.height_cm), weight=round(p.weight_kg, 1)))
    factor = activity_factor(p)
    tdee = bmr * factor
    maintenance = round_to(tdee, 10)
    level = activity_level(p)
    section, rule = (n["activity_standard"], "nutrition.activity_standard") if nutrition_only(p) else (n["activity"], "nutrition.activity")
    template = section["explain"] if p.daily_activity else section["explain_default"]
    if p.daily_activity and not nutrition_only(p) and factor > book_activity_factor(p):
        template = section["explain_floor"]
    cal_lines.append(_reason(section, rule, template, tdee=maintenance, factor=f"{factor:g}", days=p.days_per_week,
                             level=n["activity"]["level_names"][level]))

    if maintenance_offset:
        rv = n["review"]
        most = rv["max_learned_pct"] / 100 * tdee
        learned = min(max(maintenance_offset, -most), most)
        tdee += learned
        maintenance = round_to(tdee, 10)
        cal_lines.append(_reason(rv, "nutrition.review", rv["explain"]["learned_lower" if learned < 0 else "learned_higher"],
                                 tdee=maintenance, diff=round_to(abs(learned), 10)))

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

    if chosen is not None:
        calories = max(float(chosen), tdee * (1 - choice_limit_pct(p) / 100))
        cal_lines.append(explain(n["calorie_choice"], "nutrition.calorie_choice", calories=round_to(calories, 10), recommended=recommended))

    # Health flag: smaller deficit or surplus (safety.yaml conservative; after a surgery it eases off, surgery).
    if p.conservative and not healing:
        c, easing = health_limits(p), easing_only(p)
        lowest, highest = tdee * (1 - c["max_deficit_pct"] / 100), tdee + c["max_surplus_kcal"]
        doctor_ok = p.calorie_doctor_ok and p.calorie_choice is not None and calorie_lock(p, today) is None and round_to(calories, 10) < round_to(lowest, 10)
        if doctor_ok:  # the doctor agreed to less than the usual limit, but never to less than the page offers
            lowest = tdee * (1 - choice_limit_pct(p) / 100)
        bounded = min(max(calories, lowest), highest)
        detail = {"en": f"deficit at most {c['max_deficit_pct']}%, surplus at most {c['max_surplus_kcal']} kcal",
                  "ar": f"النقص {c['max_deficit_pct']}% بالأكتر، والزيادة {c['max_surplus_kcal']} سعرة بالأكتر"}
        if doctor_ok:
            cal_lines.append(_reason(s["conservative"], "safety.conservative", s["conservative"]["explain_doctor_ok"], pct=c["max_deficit_pct"]))
        elif easing:
            cal_lines.append(_reason(s["surgery"], "safety.surgery", detail=detail))
        else:
            cal_lines.append(_reason(c, "safety.conservative", detail=detail))
        calories = bounded

    # Pregnant or gave birth in the last 6 months: no deficit, whatever the goal, plus EFSA's extra for the stage; the
    # plan always says to follow the doctor or midwife. Without a stage: maintenance, and the plan asks for it.
    if p.health.pregnancy:
        pg = s["pregnancy"]
        stage = p.health.pregnancy_stage if p.health.pregnancy_stage in pg["extra_kcal"] else None
        extra = pg["extra_kcal"][stage] if stage else 0
        calories = tdee + extra
        if stage is None:
            cal_lines.append(_reason(pg, "safety.pregnancy", pg["explain_no_stage"], calories=round_to(calories, 10)))
        else:
            cal_lines.append(_reason(pg, "safety.pregnancy", pg["explain"] if extra else pg["explain_no_extra"],
                                     calories=round_to(calories, 10), extra=extra, stage=pg["stage_names"][stage]))

    # Already underweight: no deficit, whatever the goal or the weekly review asks for.
    if is_underweight(p) and calories < tdee:
        uw = s["underweight"]
        calories = tdee
        cal_lines.append(explain(uw, "safety.underweight", calories=round_to(calories, 10), bmi=round(bmi(p.weight_kg, p.height_cm), 1), limit=uw["min_bmi"]))

    # Never lose faster than the maximum weekly rate.
    mx = s["max_weekly_loss"]
    max_kg = round(min(mx["max_kg_per_week"], mx["max_pct_of_body_weight"] / 100 * p.weight_kg), 2)
    lowest = tdee - max_kg * goal["kcal_per_kg"] / 7
    if calories < lowest:
        calories = lowest
        cal_lines.append(explain(mx, "safety.max_weekly_loss", calories=round_to(calories, 10), max_kg=max_kg))

    # Never below the calorie floor, but the floor is never above maintenance: when maintenance itself is under the
    # floor, a deficit isn't safe without a dietitian, so calories stay at maintenance (safety.yaml calorie_floor).
    cf = s["calorie_floor"]
    floor = cf["kcal"][p.sex]
    if calories < floor:
        if tdee < floor:
            if calories < tdee:
                calories = tdee
                cal_lines.append(_reason(cf, "safety.calorie_floor", cf["explain_cap"], calories=round_to(calories, 10), floor=floor))
        else:
            calories = floor
            cal_lines.append(explain(cf, "safety.calorie_floor", floor=floor))

    calories_i = round_to(calories, 10)
    if any(r.rule.startswith("safety.") for r in cal_lines) or (calories_override is not None and not healing):
        cal_lines.append(explain(goal, "nutrition.goal.final", goal["explain"]["final"], calories=calories_i))

    # Estimated body fat → protein from lean mass (Figure 8B) and fat as a share of calories (Figure 8E).
    if p.waist_cm:
        bf_line = explain(n["body_fat"], "nutrition.body_fat", bf=round(bf), waist=round(p.waist_cm), height=round(p.height_cm))
    else:
        bf_line = explain(n["body_fat_bmi"], "nutrition.body_fat_bmi", bf=round(bf), bmi=round(bmi(p.weight_kg, p.height_cm), 1))

    pr = n["protein"]
    g = pr["g_per_lb_lean_mass"]
    per_lb = round(slide(bf, pr["body_fat_range"][p.sex], [g["lean"], g["high_fat"]]), 2)
    lean_kg = p.weight_kg * (1 - bf / 100)
    protein = round(per_lb * lean_kg / pr["kg_per_lb"])
    protein_line = explain(pr, "nutrition.protein", protein=protein, per_lb=per_lb, lean=round(lean_kg, 1), bf=round(bf))
    # Not eating under maintenance: at most 2.2 g per kg of body weight (ISSN 2017, Morton et al. 2018).
    cap_g = round(pr["max_g_per_kg_outside_deficit"] * p.weight_kg)
    if calories_i >= maintenance and protein > cap_g:
        protein_line = explain(pr, "nutrition.protein", pr["explain_capped"], protein=cap_g,
                               per_kg=f"{pr['max_g_per_kg_outside_deficit']:g}", from_book=protein)
        protein = cap_g
    protein_extra: list[Reason] = []
    if is_active(p.recovery, today):  # healing needs protein: never below the floor, at any stage of the recovery
        floor_g = round(rec["protein_floor_g_per_kg"] * p.weight_kg)
        if protein < floor_g:
            protein = floor_g
            protein_extra.append(Reason(rule="recovery.nutrition.protein",
                                        en=rec["explain_protein"]["en"].format(protein_g=floor_g, per_kg=rec["protein_floor_g_per_kg"]),
                                        ar=rec["explain_protein"]["ar"].format(protein_g=floor_g, per_kg=rec["protein_floor_g_per_kg"]),
                                        source=rec["source"]))
    # Kidney disease: protein is never raised (at most 0.8 g/kg, KDIGO 2024); this wins over the recovery floor.
    kidney = p.health.kidney_disease
    if kidney:
        kd = s["kidney"]
        protein = min(protein, round(kd["max_protein_g_per_kg"] * p.weight_kg))
        protein_extra.append(explain(kd, "safety.kidney", protein=protein, per_kg=f"{kd['max_protein_g_per_kg']:g}"))

    fr = n["fat"]
    fat_pct = max(fr["min_pct_of_calories"], round(slide(bf, fr["body_fat_range"][p.sex], fr["pct_range"])))
    fat = round(fat_pct / 100 * calories_i / 9)
    fat_min = round(fr["min_pct_of_calories"] / 100 * calories_i / 9)

    cr = n["carbs"]
    carbs = math.floor((calories_i - 4 * protein - 9 * fat) / 4)
    carb_template = cr["explain"]
    if carbs < cr["min_g"]:
        # Not enough room for the adult minimum (130 g): trim fat first (never below 20% of calories), then protein
        # (never below protein_min_g_per_kg; never with kidney disease, where it is already low).
        carbs = cr["min_g"]
        fat = max(fat_min, math.floor((calories_i - 4 * protein - 4 * carbs) / 9))
        if 4 * protein + 9 * fat + 4 * carbs > calories_i and not kidney:
            lowest_g = round(cr["protein_min_g_per_kg"] * p.weight_kg)
            trimmed = max(lowest_g, math.floor((calories_i - 9 * fat - 4 * carbs) / 4))
            if trimmed < protein:
                protein = trimmed
                protein_extra.append(explain(pr, "nutrition.protein", pr["explain_trimmed"], protein=protein,
                                             per_kg=f"{protein / p.weight_kg:.1f}"))
        carb_template = cr["explain_min"]
        if 4 * protein + 9 * fat + 4 * carbs > calories_i:  # still no room: the carbs are what's left
            carbs = max(0, math.floor((calories_i - 4 * protein - 9 * fat) / 4))
            carb_template = cr["explain_short"]
        fat_pct = round(fat * 9 / calories_i * 100)
    carb_lines = [explain(cr, "nutrition.carbs", carb_template, carbs=carbs)]

    w = n["water"]
    water_template = w["explain_min"] if water_at_minimum(calories_i, p.sex) else w["explain"]
    return NutritionTargets(
        bmr=round(bmr), maintenance=maintenance, calories=calories_i, protein_g=protein, fat_g=fat, carbs_g=carbs, sex=p.sex,
        reasons={
            "calories": cal_lines,
            "protein": [bf_line, protein_line, *protein_extra],
            "fat": [explain(fr, "nutrition.fat", fat=fat, pct=fat_pct, bf=round(bf))],
            "carbs": carb_lines,
            "water": [explain(w, "nutrition.water", water_template, litres=f"{water_litres(calories_i, p.sex):g}", calories=calories_i)],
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
