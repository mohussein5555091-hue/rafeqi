"""Calories and macros (engine/nutrition.py): one test per rule, with numbers worked out by hand."""

import pytest

from app.engine.nutrition import activity_factor, bmr_mifflin, body_fat_pct, compute_targets, slide, water_litres
from app.engine.rules import load_rules
from app.engine.types import Health, Person


def person(**kw) -> Person:
    base = dict(sex="male", age=29, height_cm=180, weight_kg=75, goal="loseFat", pace="steady", experience="intermediate",
                days_per_week=4, session_minutes=60, location="gym", meals_per_day=4, cooking_minutes=30)
    return Person(**(base | kw))


def rules(name):
    return load_rules()[name]


def test_mifflin_st_jeor():
    assert bmr_mifflin("male", 80, 180, 30) == 10 * 80 + 6.25 * 180 - 5 * 30 + 5 == 1780
    assert bmr_mifflin("female", 60, 165, 30) == 10 * 60 + 6.25 * 165 - 5 * 30 - 161 == 1320.25


@pytest.mark.parametrize("activity, factors", [
    ("sitting", {2: 1.4, 3: 1.4, 4: 1.4, 5: 1.4, 6: 1.5}),     # Table 5B sedentary + training: 1.2-1.5, never under EFSA's 1.4
    ("onFeet", {2: 1.6, 3: 1.6, 4: 1.6, 5: 1.7, 6: 1.8}),      # lightly active: 1.5-1.8, never under EFSA's 1.6
    ("active", {2: 1.8, 3: 1.8, 4: 1.87, 5: 1.93, 6: 2.0}),    # moderately active: 1.8-2.0
    (None, {2: 1.6, 3: 1.6, 4: 1.6, 5: 1.7, 6: 1.8}),          # not answered yet: counted as on their feet
])
def test_maintenance_is_bmr_times_the_activity_factor(activity, factors):
    for days, factor in factors.items():
        p = person(days_per_week=days, goal="strength", daily_activity=activity)
        assert activity_factor(p) == factor
        t = compute_targets(p)
        assert t.maintenance == round(bmr_mifflin("male", 75, 180, 29) * factor / 10) * 10
        assert ("Until you answer" in t.reasons["calories"][1].en) == (activity is None)


def test_body_fat_from_height_and_waist_when_a_waist_is_known():
    # Relative Fat Mass: 64 − 20 × 180 / 85 = 21.6% (man); a woman 165 cm, waist 80: 76 − 20 × 165 / 80 = 34.75%.
    assert body_fat_pct("male", 75, 180, 29, waist_cm=85) == pytest.approx(21.65, abs=0.01)
    assert body_fat_pct("female", 60, 165, 30, waist_cm=80) == pytest.approx(34.75, abs=0.01)
    t = compute_targets(person(waist_cm=85))
    assert [r.rule for r in t.reasons["protein"]] == ["nutrition.body_fat", "nutrition.protein"]
    assert "waist (85 cm)" in t.reasons["protein"][0].en


def test_body_fat_is_estimated_from_bmi_age_and_sex():
    # Deurenberg: 1.20 × BMI + 0.23 × age − 10.8 (men) − 5.4. 75 kg, 180 cm → BMI 23.15 → 27.78 + 6.67 − 10.8 − 5.4 = 18.25
    assert body_fat_pct("male", 75, 180, 29) == pytest.approx(18.25, abs=0.01)
    # 60 kg, 165 cm, 30 years, woman → BMI 22.04 → 26.45 + 6.9 − 5.4 = 27.95
    assert body_fat_pct("female", 60, 165, 30) == pytest.approx(27.95, abs=0.01)
    assert body_fat_pct("male", 50, 190, 18) == rules("nutrition")["body_fat"]["min_pct"]  # very lean: kept at the minimum


def test_slide_is_a_straight_line_flat_outside_its_range():
    assert slide(5, [5, 30], [1.6, 1.2]) == 1.6
    assert slide(17.5, [5, 30], [1.6, 1.2]) == pytest.approx(1.4)
    assert slide(45, [5, 30], [1.6, 1.2]) == 1.2 and slide(2, [5, 30], [1.6, 1.2]) == 1.6


@pytest.mark.parametrize("pace, pct", [("gentle", 10), ("steady", 20), ("faster", 20)])
def test_fat_loss_is_a_percentage_under_maintenance(pace, pct):
    t = compute_targets(person(pace=pace, weight_kg=90))  # about 26% body fat: not "high" for the faster pace
    assert t.calories == pytest.approx(t.maintenance * (1 - pct / 100), abs=10)
    assert f"{pct}% under maintenance" in t.reasons["calories"][-1].en


def test_the_faster_pace_goes_to_25_percent_only_with_high_body_fat():
    # 120 kg at 180 cm, 29 years → about 35% body fat (≥ 25% for men): 25% under maintenance (Table 5A, exception 2).
    t = compute_targets(person(pace="faster", weight_kg=120))
    assert t.calories == pytest.approx(t.maintenance * 0.75, abs=10)


def test_build_muscle_and_strength_are_a_percentage_over_maintenance_by_experience():
    # 70 kg at 180 cm, 29 years: about 16% body fat, inside the moderate range for a man (12-18%).
    for goal in ("buildMuscle", "strength"):
        # Beginners 20%, not the book's 25%: Iraki et al. 2019 advise ~10-20% (data/REVIEW.md S8).
        for exp, pct in (("beginner", 20), ("intermediate", 15), ("advanced", 10)):
            t = compute_targets(person(goal=goal, experience=exp, weight_kg=70))
            assert t.calories == pytest.approx(t.maintenance * (1 + pct / 100), abs=10), (goal, exp)
            assert t.reasons["calories"][-1].rule == f"nutrition.goal.{goal}"
            assert "over maintenance" in t.reasons["calories"][-1].en


@pytest.mark.parametrize("sex, weight, bf_above", [("male", 80, 18), ("female", 70, 28)])
@pytest.mark.parametrize("goal", ["buildMuscle", "strength"])
def test_above_the_moderate_body_fat_range_muscle_goals_eat_at_maintenance(goal, sex, weight, bf_above):
    # Book 2 p. 59: a surplus is for lean and moderate people; above 18% (men) / 28% (women) stay near maintenance.
    p = person(goal=goal, sex=sex, weight_kg=weight, height_cm=180 if sex == "male" else 165, experience="beginner")
    assert body_fat_pct(p.sex, p.weight_kg, p.height_cm, p.age) > bf_above
    t = compute_targets(p)
    assert abs(t.calories - t.maintenance) <= 10
    line = t.reasons["calories"][-1]
    assert line.rule == f"nutrition.goal.{goal}" and "maintenance" in line.en and "body fat" in line.en
    assert "سعرات الثبات" in line.ar and "دهون" in line.ar and "{" not in line.en + line.ar


def test_the_body_fat_limit_for_a_surplus_comes_from_the_rule_file():
    g = rules("nutrition")["goal"]
    assert g["surplus_max_body_fat_pct"] == {"male": 18, "female": 28}
    # right at the limit still gets the surplus, just above does not (waist 18% via Relative Fat Mass: 64 - 20 * h / w)
    h, w_at = 180, 20 * 180 / (64 - 18)
    at = compute_targets(person(goal="buildMuscle", experience="beginner", weight_kg=70, waist_cm=w_at))
    assert at.calories > at.maintenance + 100
    above = compute_targets(person(goal="buildMuscle", experience="beginner", weight_kg=70, waist_cm=w_at + 2))
    assert abs(above.calories - above.maintenance) <= 10


def test_recomp_is_maintenance():
    t = compute_targets(person(goal="recomp"))
    assert abs(t.calories - t.maintenance) <= 10


def test_calorie_floor():
    # 48 kg woman, 150 cm, 60 years, 2 days: maintenance about 1435, 20% under = 1148 → raised to the 1,400 floor.
    t = compute_targets(person(sex="female", age=60, height_cm=150, weight_kg=48, days_per_week=2, pace="faster"))
    assert t.calories == rules("safety")["calorie_floor"]["kcal"]["female"] == 1400
    assert any(r.rule == "safety.calorie_floor" for r in t.reasons["calories"])


def test_the_weekly_loss_cap_is_the_lower_of_0_9_kg_and_1_percent_of_body_weight():
    # 60 kg woman, 160 cm, 30 years, 6 days, faster: 1% = 0.6 kg a week, lower than 0.9 kg.
    t = compute_targets(person(sex="female", age=30, height_cm=160, weight_kg=60, days_per_week=6, pace="faster",
                               daily_activity="active"))
    assert t.expected_weekly_change_kg >= -0.6 - 0.01


def test_never_lose_more_than_the_maximum_weekly_rate():
    # 160 kg man, 190 cm, 25 years, 6 days: maintenance about 4800; 25% under (high body fat) would be 1200 kcal a day
    # = 1.09 kg a week, more than the 0.9 kg cap.
    t = compute_targets(person(age=25, height_cm=190, weight_kg=160, days_per_week=6, pace="faster"))
    assert t.expected_weekly_change_kg >= -rules("safety")["max_weekly_loss"]["max_kg_per_week"] - 0.01
    assert any(r.rule == "safety.max_weekly_loss" for r in t.reasons["calories"])


def test_health_flag_keeps_the_deficit_small():
    t = compute_targets(person(pace="faster", weight_kg=100, health=Health(diabetes=True)))
    assert t.calories >= t.maintenance * (1 - rules("safety")["conservative"]["max_deficit_pct"] / 100) - 10
    assert any(r.rule == "safety.conservative" for r in t.reasons["calories"])
    surplus = compute_targets(person(goal="buildMuscle", experience="beginner", weight_kg=70, health=Health(heart_condition=True)))
    assert surplus.calories - surplus.maintenance <= rules("safety")["conservative"]["max_surplus_kcal"] + 10


# ── Pregnancy and breastfeeding: EFSA 2013's extra energy for each stage (data/REVIEW.md S2) ──

@pytest.mark.parametrize("stage, extra", [("first", 70), ("second", 260), ("third", 500), ("breastfeeding", 500), ("postpartum", 0)])
@pytest.mark.parametrize("goal", ["loseFat", "buildMuscle"])
def test_pregnancy_and_breastfeeding_get_maintenance_plus_the_stage_extra(stage, extra, goal):
    # Whatever the goal: no deficit, no bigger surplus, just maintenance + EFSA's extra; the doctor or midwife first.
    t = compute_targets(person(sex="female", height_cm=165, weight_kg=70, goal=goal, experience="beginner",
                               health=Health(pregnancy=True, pregnancy_stage=stage)))
    assert abs(t.calories - (t.maintenance + extra)) <= 10
    [line] = [r for r in t.reasons["calories"] if r.rule == "safety.pregnancy"]
    assert "doctor or midwife" in line.en and "دكتورك" in line.ar and str(t.calories) in line.en
    assert (f"plus {extra} kcal" in line.en) == (extra > 0)
    assert "{" not in line.en + line.ar


def test_pregnancy_without_a_stage_stays_at_maintenance_and_asks_for_it():
    # People who said "pregnant" before the stage question existed.
    t = compute_targets(person(sex="female", height_cm=165, weight_kg=70, health=Health(pregnancy=True)))
    assert abs(t.calories - t.maintenance) <= 10
    [line] = [r for r in t.reasons["calories"] if r.rule == "safety.pregnancy"]
    assert "Tell us your stage" in line.en and "مرحلتك" in line.ar


def test_pregnancy_stage_is_ignored_without_pregnancy():
    t = compute_targets(person(sex="female", height_cm=165, weight_kg=70, health=Health(pregnancy_stage="third")))
    assert not any(r.rule == "safety.pregnancy" for r in t.reasons["calories"]) and t.calories < t.maintenance


# ── Kidney disease: protein never raised (KDIGO 2024: 0.8 g/kg; data/REVIEW.md S5) ──

def test_kidney_disease_keeps_protein_at_0_8_g_per_kg_and_sends_you_to_a_doctor():
    t = compute_targets(person(weight_kg=75, health=Health(kidney_disease=True)))
    assert t.protein_g == round(0.8 * 75) == 60
    [line] = [r for r in t.reasons["protein"] if r.rule == "safety.kidney"]
    assert "kidney" in line.en and "doctor" in line.en and "الكلى" in line.ar and "60 g" in line.en
    assert Health(kidney_disease=True).yes() == ["kidney_disease"]
    assert person(health=Health(kidney_disease=True)).conservative  # any health yes
    assert abs(4 * t.protein_g + 4 * t.carbs_g + 9 * t.fat_g - t.calories) <= 15


# ── Protein at most 2.2 g/kg outside a deficit (ISSN 2017, Morton 2018; data/REVIEW.md S4) ──

@pytest.mark.parametrize("goal", ["buildMuscle", "strength", "recomp"])
def test_protein_is_at_most_2_2_g_per_kg_when_not_in_a_deficit(goal):
    # A lean 75 kg man (about 10% body fat at 190 cm): the book's slide would give about 3 g/kg.
    t = compute_targets(person(goal=goal, weight_kg=75, height_cm=190, experience="beginner"))
    assert t.calories >= t.maintenance and t.protein_g == round(2.2 * 75) == 165
    line = next(r for r in t.reasons["protein"] if r.rule == "nutrition.protein")
    assert "2.2 g per kg" in line.en and "165" in line.en and "165" in line.ar and "{" not in line.ar


def test_protein_in_a_deficit_keeps_the_book_slide():
    t = compute_targets(person(goal="loseFat", weight_kg=75, height_cm=190))
    assert t.calories < t.maintenance and t.protein_g > round(2.2 * 75)


def test_protein_slides_from_1_6_to_1_2_g_per_pound_of_lean_mass():
    # 75 kg man at about 18.25% body fat: 1.6 − (18.25 − 5) / 25 × 0.4 = 1.39 g per lb of lean mass;
    # lean mass 75 × 0.8175 = 61.3 kg = 135.2 lb → 188 g.
    t = compute_targets(person(weight_kg=75))
    assert t.protein_g == 188
    assert [r.rule for r in t.reasons["protein"]] == ["nutrition.body_fat_bmi", "nutrition.protein"]
    # Above 30% body fat (men) it's 1.2 g: 120 kg, about 35% body fat → lean 78.1 kg = 172.1 lb → 207 g.
    heavy = compute_targets(person(weight_kg=120))
    bf = body_fat_pct("male", 120, 180, 29)
    assert heavy.protein_g == round(1.2 * 120 * (1 - bf / 100) / 0.4536)


def test_fat_is_20_to_35_percent_of_calories_by_body_fat():
    # 75 kg man at about 18.25% body fat: 20 + (18.25 − 5) / 20 × 15 = 29.9 → 30% of calories.
    t = compute_targets(person(weight_kg=75))
    assert t.fat_g == round(0.30 * t.calories / 9)
    lean = compute_targets(person(weight_kg=58, height_cm=185))  # about 9.7% body fat → 23.5% → 24%
    assert lean.fat_g == round(0.24 * lean.calories / 9)
    heavy = compute_targets(person(weight_kg=120))  # above 25% body fat (men): 35%
    assert heavy.fat_g == round(0.35 * heavy.calories / 9)


# ── Carbs at least 130 g, the adult RDA (data/REVIEW.md S3): fat, then protein, make room ──

def test_carbs_never_go_under_130_g_fat_then_protein_make_room():
    # 68 kg woman, 165 cm, 35 years, on about 1,450 kcal: the book macros would leave under 130 g of carbs.
    t = compute_targets(person(sex="female", age=35, height_cm=165, weight_kg=68), calories_override=1400)
    assert t.calories <= 1450 and t.carbs_g == 130  # the weekly-loss cap keeps it at 1,450
    assert t.fat_g >= round(0.20 * t.calories / 9)        # fat never under 20% of calories
    assert t.protein_g >= round(1.6 * 68)                 # protein never trimmed under 1.6 g/kg
    assert 4 * t.protein_g + 4 * t.carbs_g + 9 * t.fat_g <= t.calories + 10
    [carb] = t.reasons["carbs"]
    assert "130 g" in carb.en and "١٣٠" in carb.ar


def test_protein_is_trimmed_only_as_far_as_1_6_g_per_kg(monkeypatch):
    monkeypatch.setitem(rules("nutrition")["carbs"], "min_g", 200)  # no room even after trimming
    t = compute_targets(person(sex="female", age=35, height_cm=165, weight_kg=68), calories_override=1400)
    assert t.protein_g == round(1.6 * 68) and t.fat_g == round(0.20 * t.calories / 9)
    assert t.carbs_g < 200 and "dietitian" in t.reasons["carbs"][0].en
    assert any(r.rule == "nutrition.protein" and "lowered" in r.en for r in t.reasons["protein"])


def test_carbs_are_the_remainder_and_macros_add_up():
    for kw in ({}, {"goal": "buildMuscle"}, {"sex": "female", "weight_kg": 55, "height_cm": 160}):
        t = compute_targets(person(**kw))
        assert abs(4 * t.protein_g + 4 * t.carbs_g + 9 * t.fat_g - t.calories) <= 15
        assert t.carbs_g >= rules("nutrition")["carbs"]["min_g"]


def test_every_number_has_a_reason_in_both_languages():
    t = compute_targets(person(health=Health(diabetes=True)))
    for key in ("calories", "protein", "fat", "carbs"):
        assert t.reasons[key], key
        for r in t.reasons[key]:
            assert r.en and r.ar and r.source and r.rule


def test_review_calories_still_go_through_the_safety_bounds():
    t = compute_targets(person(sex="female", weight_kg=55, height_cm=160), calories_override=900)
    assert t.calories >= rules("safety")["calorie_floor"]["kcal"]["female"]
    assert t.expected_weekly_change_kg >= -0.9 - 0.01
    assert {"safety.max_weekly_loss", "safety.calorie_floor"} & {r.rule for r in t.reasons["calories"]}
    assert t.reasons["calories"][-1].rule == "nutrition.goal.final"


# ── Water guide (book 2 p. 162: about 1 ml per kcal; advice only) ──

@pytest.mark.parametrize("kcal, litres", [(2500, 2.5), (2130, 2.25), (2000, 2.0), (1400, 1.5), (1380, 1.5), (3060, 3.0), (2990, 3.0)])
def test_water_guide_is_one_ml_per_kcal_rounded_to_a_quarter_litre(kcal, litres):
    assert water_litres(kcal) == litres


@pytest.mark.parametrize("kcal, sex, litres", [(1400, "female", 2.0), (1400, "male", 2.5), (2130, "female", 2.25),
                                               (2130, "male", 2.5), (3000, "male", 3.0)])
def test_water_guide_never_goes_under_2_l_for_women_or_2_5_l_for_men(kcal, sex, litres):
    # EFSA's adequate intakes (data/REVIEW.md S9): small eaters aren't told 1.5 L.
    assert water_litres(kcal, sex) == litres


def test_water_guide_at_the_minimum_says_so():
    t = compute_targets(person(sex="female", weight_kg=55, height_cm=160), calories_override=900)  # the 1,400 floor
    assert t.water_l == 2.0
    [line] = t.reasons["water"]
    assert "2 L" in line.en and "least adults need" in line.en and "{" not in line.ar


def test_water_guide_has_a_reason_in_both_languages():
    t = compute_targets(person(goal="buildMuscle", weight_kg=70))
    assert t.water_l == water_litres(t.calories, "male")
    [line] = t.reasons["water"]
    assert line.rule == "nutrition.water" and line.source
    assert f"{t.water_l:g} L" in line.en and f"{t.calories} kcal" in line.en and "advice" in line.en.lower()
    assert "لتر" in line.ar and str(t.calories) in line.ar and "{" not in line.en + line.ar
    assert rules("nutrition")["water"]["ref"]["page"] == "162"


# ── Recovery: healing nutrition (recovery.yaml nutrition) ─────────────────────
import datetime as dt  # noqa: E402

from app.engine.types import RecoveryInfo  # noqa: E402

TODAY = dt.date(2026, 12, 1)


def healing(stage="R0", hold=None, status="active", start=dt.date(2026, 11, 28)) -> RecoveryInfo:
    return RecoveryInfo(id="r1", injury_id="back", protocol="lumbar_microdiscectomy", path="A", stage=stage, stage_since=start,
                        start_date=start, hold=hold, status=status)


def test_r0_fat_loss_goal_gets_maintenance_at_sitting_level():
    r = rules("recovery")["nutrition"]
    plain = person(goal="loseFat", daily_activity="active", days_per_week=6)
    t = compute_targets(person(goal="loseFat", daily_activity="active", days_per_week=6, recovery=healing("R0")), today=TODAY)
    sitting = compute_targets(person(goal="recomp", daily_activity=r["activity_level"], days_per_week=6), today=TODAY)
    assert t.calories == t.maintenance < compute_targets(plain).maintenance
    # the same days a week at the "sitting" level; the deficit is gone
    assert t.maintenance == sitting.maintenance and t.expected_weekly_change_kg == 0
    first = t.reasons["calories"]
    maint = [x for x in first if x.rule == "recovery.nutrition.maintenance"]
    assert len(maint) == 1 and str(t.calories) in maint[0].en and str(t.calories) in maint[0].ar and maint[0].source
    assert not any(x.rule.startswith("nutrition.goal") for x in first)
    # R1 and an open warning sign in R2 hold it too; R2 without one gives the goal back, a finished recovery never held it
    r1 = compute_targets(person(recovery=healing("R1")), today=TODAY)
    assert r1.calories == r1.maintenance
    held = compute_targets(person(recovery=healing("R2", hold="urgent")), today=TODAY)
    assert held.calories == held.maintenance
    r2 = compute_targets(person(recovery=healing("R2")), today=TODAY)
    assert r2.calories < r2.maintenance
    done = compute_targets(person(recovery=healing("R0", status="finished")), today=TODAY)
    assert done.calories < done.maintenance
    not_yet = compute_targets(person(recovery=healing("R0", start=TODAY + dt.timedelta(days=3), status="planned")), today=TODAY)
    assert not_yet.calories < not_yet.maintenance


def test_recovery_protein_floor(monkeypatch):
    r = rules("recovery")["nutrition"]
    # Normal protein (from lean mass) is already above 1.5 g/kg for most people: nothing changes, and there is no extra reason.
    # (Recomposition: maintenance both with and without the recovery, so the 2.2 g/kg cap applies to both alike.)
    p = dict(weight_kg=80, height_cm=180, goal="recomp")
    base = compute_targets(person(**p))
    same = compute_targets(person(**p, recovery=healing("R0")), today=TODAY)
    assert base.protein_g >= round(r["protein_floor_g_per_kg"] * 80) and same.protein_g == base.protein_g
    assert not any(x.rule == "recovery.nutrition.protein" for x in same.reasons["protein"])
    # A higher floor (set here to show the rule) lifts it, with a reason in both languages; it also holds in R2 and not when finished.
    monkeypatch.setitem(r, "protein_floor_g_per_kg", 3.0)
    floor = round(3.0 * 80)
    assert base.protein_g < floor
    for stage in ("R0", "R2"):
        t = compute_targets(person(**p, recovery=healing(stage)), today=TODAY)
        assert t.protein_g == floor
        line = [x for x in t.reasons["protein"] if x.rule == "recovery.nutrition.protein"]
        assert len(line) == 1 and str(floor) in line[0].en and str(floor) in line[0].ar and line[0].source
    assert 4 * t.protein_g + 4 * t.carbs_g + 9 * t.fat_g <= t.calories + 40
    done = compute_targets(person(**p, recovery=healing("R0", status="finished")), today=TODAY)
    assert done.protein_g == base.protein_g


def test_healing_fibre_minimum_only_in_maintenance_stages():
    from app.engine.nutrition import healing_fibre_min_g

    assert healing_fibre_min_g(person(recovery=healing("R0")), TODAY) == rules("recovery")["nutrition"]["fibre_min_g"]
    assert healing_fibre_min_g(person(recovery=healing("R2")), TODAY) is None
    assert healing_fibre_min_g(person(), TODAY) is None


# ── Nutrition only: no training, a standard activity factor from the day alone ──

def nutrition_only(**kw) -> Person:
    return person(**({"plan_mode": "nutrition", "experience": None, "days_per_week": None, "session_minutes": None,
                      "location": None, "goal": "maintain"} | kw))


# EFSA 2013's activity levels (data/REVIEW.md S1; it was 1.2 / 1.375 / 1.55).
@pytest.mark.parametrize("activity, factor", [("sitting", 1.4), ("onFeet", 1.6), ("active", 1.8), (None, 1.6)])
def test_nutrition_only_uses_the_standard_activity_factor(activity, factor):
    p = nutrition_only(daily_activity=activity)
    assert activity_factor(p) == factor
    t = compute_targets(p)
    assert t.maintenance == round(bmr_mifflin("male", 75, 180, 29) * factor / 10) * 10
    line = t.reasons["calories"][1]
    assert line.rule == "nutrition.activity_standard" and f"{factor:g}" in line.en and f"{factor:g}" in line.ar
    assert "lifting" not in line.en  # no training days in the reason
    assert ("Until you answer" in line.en) == (activity is None)


def test_the_standard_factor_is_a_standard_formula_from_efsa_with_its_why_fields():
    s = rules("nutrition")["activity_standard"]
    assert s["kind"] == "formula" and s["placeholder"] is False and "EFSA" in s["source"]  # shown as "Standard formula"
    assert s["levels"] == {"sitting": 1.4, "onFeet": 1.6, "active": 1.8}
    assert "1.4, 1.6, 1.8" in s["ref"]["quote"]["en"] and s["ref"]["quote"]["ar"]
    assert [x["supports"] for x in s["sources"]] == ["exact", "range"]  # EFSA's own steps; inside FAO/WHO/UNU's bands
    assert s["uses"] == ["daily_activity"] and s["summary"]["en"] and s["summary"]["ar"]


def test_maintain_eats_at_maintenance():
    t = compute_targets(nutrition_only(daily_activity="sitting"))
    assert t.calories == t.maintenance
    goal = next(r for r in t.reasons["calories"] if r.rule.startswith("nutrition.goal"))
    assert goal.rule == "nutrition.goal.maintain" and str(t.calories) in goal.en and str(t.calories) in goal.ar


def test_nutrition_only_lose_fat_keeps_the_deficit_and_the_safety_limits():
    p = nutrition_only(goal="loseFat", pace="steady", daily_activity="onFeet")
    t = compute_targets(p)
    assert t.calories == round(t.maintenance * 0.8 / 10) * 10 or t.calories >= rules("safety")["calorie_floor"]["kcal"]["male"]
    assert t.protein_g > 0 and t.carbs_g >= rules("nutrition")["carbs"]["min_g"]


# ── The calorie floor is never above maintenance (data/REVIEW.md S6) ──

def test_the_calorie_floor_is_capped_at_maintenance_for_small_mostly_sitting_people():
    # 50 kg, 150 cm, 60 years, mostly sitting, nutrition only: resting burn 10×50 + 6.25×150 − 5×60 − 161 = 976.5,
    # × 1.4 = 1,367 → maintenance 1,370, under the 1,400 floor. "Lose fat" stays at maintenance, never a surplus.
    p = nutrition_only(sex="female", age=60, height_cm=150, weight_kg=50, goal="loseFat", pace="steady", daily_activity="sitting")
    t = compute_targets(p)
    assert t.maintenance == 1370 and t.calories == 1370
    [line] = [r for r in t.reasons["calories"] if r.rule == "safety.calorie_floor"]
    assert "dietitian" in line.en and "أخصائي تغذية" in line.ar and "1370" in line.en and "1400" in line.en
    # Maintaining at that maintenance is left alone (no floor line, no surplus).
    keep = compute_targets(nutrition_only(sex="female", age=60, height_cm=150, weight_kg=50, daily_activity="sitting"))
    assert keep.calories == keep.maintenance == 1370
    assert not any(r.rule == "safety.calorie_floor" for r in keep.reasons["calories"])


def test_the_calorie_floor_still_applies_when_maintenance_is_above_it():
    t = compute_targets(person(sex="female", weight_kg=55, height_cm=160), calories_override=900)
    assert t.calories == rules("safety")["calorie_floor"]["kcal"]["female"] == 1400
    assert t.maintenance > 1400


def test_kidney_disease_wins_over_the_recovery_protein_floor():
    t = compute_targets(person(weight_kg=80, height_cm=180, goal="recomp", recovery=healing("R0"),
                               health=Health(kidney_disease=True)), today=TODAY)
    assert t.protein_g == round(0.8 * 80)
