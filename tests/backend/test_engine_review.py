"""The weekly check-in answers (engine/checkin.py), the weekly review (engine/review.py), and session targets."""

import pytest

from app.engine.checkin import check_answers, red_flags
from app.engine.review import ReviewInput, review_week
from app.engine.types import InjuryInfo, Person
from app.progression import session_target
from app.workouts import ExerciseResult
from engine_fixtures import exercise_catalogue

CAT = exercise_catalogue()
SHOULDER = InjuryInfo(id="inj1", region="shoulderL", painful_movements=("overheadPress",))
GOOD = {"weight_kg": 87.4, "sessions_done": 4, "difficulty": 3, "soreness": 2, "sharp_pain": False, "swelling": False,
        "numbness": False, "adherence_pct": 85, "hunger": 3, "sleep": 4, "energy": 4, "stress": 2, "days_available": 4}
PROGRAM = ("ex_db_floor_press", "ex_cs_row", "ex_lat_pulldown", "ex_bb_squat")


def ask(**answers):
    return GOOD | answers


def trend(rate, *, days=35, every=1, start=88.0, wobble=0.0):
    """Weigh-ins since the calories started, as (day, kg): `rate` kg a week, up and down by `wobble` kg."""
    return tuple((d, start + rate * d / 7 + (wobble if i % 2 else -wobble)) for i, d in enumerate(range(0, days + 1, every)))


def review(answers=None, *, weigh_ins=trend(-0.5), expected=-0.5, effort=7.0, previous_pain=None, recipes=(),
           days_since=35, person_recovery=None):
    p = Person(sex="male", age=29, height_cm=180, weight_kg=88, goal="loseFat", pace="steady", experience="intermediate",
               days_per_week=4, session_minutes=60, location="gym", meals_per_day=4, cooking_minutes=30, injuries=(SHOULDER,), recovery=person_recovery)
    return review_week(ReviewInput(person=p, calories=2250, maintenance=2800, expected_weekly_change_kg=expected,
                                   weigh_ins=weigh_ins, answers=answers or GOOD, avg_effort=effort,
                                   program_exercise_ids=PROGRAM, previous_pain=previous_pain or {}, plan_recipe_ids=frozenset(recipes),
                                   sessions_planned=4, days_since_calorie_change=days_since), CAT)


# ── Check-in answers ──────────────────────────────────────────────────────────
def check(answers):
    return check_answers(answers, sessions_planned=4, injury_ids={"inj1"}, exercise_ids=set(PROGRAM), recipe_ids={"r_koshary"})


def test_good_answers_pass():
    full = ask(waist_cm=94, exercise_feedback=[{"exercise_id": "ex_cs_row", "feel": "tooEasy"}],
               injury_pain=[{"injury_id": "inj1", "pain": 2, "trend": "better"}], new_pain_regions=["kneeL"],
               meals_to_change=["r_koshary"], more_of=["fish"], obstacles=["work"], note="Busy week.")
    assert check(full) == []


@pytest.mark.parametrize("change,problem", [
    ({"weight_kg": 20}, "weight_kg: must be between 30 and 300"),
    ({"sessions_done": 5}, "sessions_done: must be a whole number between 0 and 4"),
    ({"difficulty": 2.5}, "difficulty: must be a whole number"),
    ({"sharp_pain": "no"}, "sharp_pain: must be true or false"),
    ({"note": "x" * 301}, "note: at most 300 characters"),
    ({"meals_to_change": ["r_pizza"]}, "meals_to_change: must be from"),
    ({"exercise_feedback": [{"exercise_id": "ex_ohp", "feel": "tooEasy"}]}, "exercise_feedback"),
    ({"injury_pain": [{"injury_id": "someone_else", "pain": 2, "trend": "same"}]}, "injury_pain"),
    ({"new_pain_regions": ["tail"]}, "unknown body area"),
    ({"chat": "hello coach"}, "chat: not a check-in question"),
])
def test_bad_answers_are_listed(change, problem):
    assert any(problem in p for p in check(ask(**change))), check(ask(**change))


def test_missing_required_answers():
    answers = dict(GOOD)
    del answers["adherence_pct"]
    assert "adherence_pct: required" in check(answers)


def test_red_flag_answers():
    assert red_flags(ask(swelling=True, numbness=True)) == ["swelling", "numbness"]
    assert red_flags(GOOD) == []


# ── Weekly review ─────────────────────────────────────────────────────────────
def test_on_track_week_changes_nothing():
    r = review()
    assert (r.status, r.red_flag, r.calories, r.changes) == ("onTrack", False, None, [])


def test_red_flag_skips_the_normal_review_and_pauses_the_area():
    r = review(ask(sharp_pain=True, adherence_pct=10, injury_pain=[{"injury_id": "inj1", "pain": 3, "trend": "same"}]))
    assert r.red_flag and r.status == "warning" and r.pause_injuries == ["inj1"]
    assert r.calories is None and all(c.kind == "injury" for c in r.changes)
    assert "doctor or physiotherapist" in r.changes[0].why["en"]


def test_worsening_pain_is_a_red_flag():
    r = review(ask(injury_pain=[{"injury_id": "inj1", "pain": 3, "trend": "worse"}]))
    assert r.red_flag and r.pause_injuries == ["inj1"]


# Steps follow the recomposition guide (ch. 6): 100-250 kcal down or 100-500 kcal up, sized by the gap between the
# planned and actual weekly change (1 kg a week ≈ 7,700 / 7 = 1,100 kcal a day).

def test_losing_too_fast_adds_calories():
    r = review(weigh_ins=trend(-1.4))  # −1.4 kg vs −0.5 planned: 0.9 kg gap = 990 kcal → the book's maximum, +500
    assert r.calories == 2750 and r.changes[0].kind == "calories"


def test_losing_too_slowly_removes_calories_when_meals_were_followed():
    r = review(weigh_ins=trend(0))  # 0 vs −0.5 planned: 550 kcal → the book's maximum, −250
    assert r.calories == 2000


def test_a_small_gap_still_moves_at_least_100_kcal(monkeypatch):
    from app.engine.rules import load_rules

    close = dict(weigh_ins=trend(0, days=56), expected=-0.06, days_since=56)  # 0 vs −0.06: 66 kcal
    assert review(**close).calories is None  # too close to call with real scales
    monkeypatch.setitem(load_rules()["nutrition"]["review"], "weigh_in_noise_kg", 0.1)
    assert review(**close).calories == 2150  # the book's minimum, −100


def test_calories_wait_two_weeks_between_changes():
    r = review(weigh_ins=trend(0, days=7), days_since=7)
    assert r.calories is None and r.status == "onTrack"
    assert "2 weeks" in r.changes[0].why["en"] and "7 days" in r.changes[0].why["en"]


# The trend (December 2026 review, data/REVIEW.md T5): one odd weigh-in must never move the calories.

def test_one_weigh_in_a_week_that_is_a_little_up_changes_nothing():
    r = review(weigh_ins=((0, 88.0), (7, 87.6), (14, 88.2)), days_since=14)  # it used to take 250 kcal off
    assert r.calories is None and "weigh-ins" in r.changes[0].why["en"] and "ميزان" in r.changes[0].why["ar"]


def test_no_weigh_ins_changes_nothing():
    for few in ((), ((0, 88.0),), ((0, 88.0), (30, 88.0))):
        assert review(weigh_ins=few).calories is None


def test_daily_weigh_ins_are_sure_sooner_than_weekly_ones():
    def first_day(every):
        return next(d for d in range(14, 90) if review(weigh_ins=trend(0, days=d, every=every), days_since=d).calories)
    assert 21 <= first_day(1) <= 30 < first_day(7) <= 49


def test_a_wobbly_weight_that_follows_the_plan_changes_nothing():
    assert review(weigh_ins=trend(-0.5, wobble=0.9)).calories is None


def test_the_first_week_s_water_loss_is_not_counted():
    water = tuple((d, kg + (1.5 - 1.5 * d / 7 if d < 7 else 0)) for d, kg in trend(-0.5))
    assert review(weigh_ins=water).calories is None and review(weigh_ins=water).changes == []


def test_only_the_last_eight_weeks_count():
    old_gain = tuple((d, 90.0) for d in range(0, 60)) + tuple((d, 90 - 0.5 * (d - 60) / 7) for d in range(60, 121))
    assert review(weigh_ins=old_gain, days_since=120).calories is None


def test_low_adherence_keeps_calories():
    r = review(ask(adherence_pct=50), weigh_ins=trend(0))
    assert r.calories is None and r.status == "attention" and "50%" in r.changes[0].why["en"]


def test_gaining_goal_works_the_other_way():
    r = review(weigh_ins=trend(0, days=49, start=70), expected=0.25, days_since=49)  # 0 vs +0.25 planned: 275 kcal → +280
    assert r.calories == 2530


def test_deload_when_sessions_were_too_hard():
    assert review(ask(difficulty=5, soreness=4)).deload
    assert review(ask(difficulty=5), effort=9.5).deload
    assert not review(ask(difficulty=5)).deload  # one signal isn't enough


def test_exercise_feedback():
    r = review(ask(exercise_feedback=[{"exercise_id": "ex_cs_row", "feel": "tooEasy"}, {"exercise_id": "ex_bb_squat", "feel": "tooHard"},
                                      {"exercise_id": "ex_lat_pulldown", "feel": "uncomfortable"}]))
    assert r.weight_offsets == {"ex_cs_row": 2, "ex_bb_squat": -2.5}
    assert r.avoid_exercises == {"ex_lat_pulldown"}


def test_pain_going_up_lightens_the_area():
    r = review(ask(injury_pain=[{"injury_id": "inj1", "pain": 4, "trend": "same"}]), previous_pain={"inj1": 2})
    assert r.injury_factors == {"inj1": 0.9} and r.status == "attention" and not r.red_flag


def test_meals_to_change_are_replaced():
    r = review(ask(meals_to_change=["r_koshary"]), recipes=("r_koshary", "r_ful_eggs"))
    assert r.ban_recipes == {"r_koshary"} and r.changes[-1].kind == "meals"


def test_few_sessions_needs_attention():
    assert review(ask(sessions_done=1)).status == "attention"


# ── Targets across plan versions ──────────────────────────────────────────────
def test_first_session_ever_uses_the_start_weight():
    t = session_target(3, "8–10", 2, 20, None, last_in_this_program=False, weight_offset_kg=2)
    assert (t.reps, t.weight_kg) == (8, 22)


def test_a_new_version_applies_its_changes_once():
    last = ExerciseResult(sets=3, reps=10, weight_kg=40, struggled=False)
    # Last time hit the top of 8–10 → progression says 42.5 kg; pain went up so this version is at 90%:
    # 42.5 × 0.9 = 38.25 → rounded down to the 2.5 kg step = 37.5 kg, once.
    first = session_target(3, "8–10", 2.5, 30, last, last_in_this_program=False, load_ratio=0.9)
    assert (first.reps, first.weight_kg) == (8, 37.5)
    # After a session in this version, progression continues from the log; the 90% isn't applied again.
    logged = ExerciseResult(sets=3, reps=8, weight_kg=37.5, struggled=False)
    assert session_target(3, "8–10", 2.5, 30, logged, last_in_this_program=True, load_ratio=0.9).weight_kg == 37.5
    # "Too easy" last week: one step more for the next session only.
    assert session_target(3, "8–10", 2.5, 30, logged, last_in_this_program=False, weight_offset_kg=2.5).weight_kg == 40.0
    # Nothing changed in the new version: plain progression.
    assert session_target(3, "8–10", 2.5, 30, logged, last_in_this_program=False).weight_kg == 37.5


def test_review_never_moves_calories_in_r0_r1():
    import datetime as dt

    from app.engine.types import RecoveryInfo

    # weight is falling far faster than planned: outside recovery that moves the calories up
    fast = dict(weigh_ins=trend(-2), expected=-0.5)
    assert review(**fast).calories is not None
    for stage in ("R0", "R1"):
        rec = RecoveryInfo(id="r1", injury_id="inj1", protocol="lumbar_microdiscectomy", path="A", stage=stage,
                           stage_since=dt.date(2020, 1, 1), start_date=dt.date(2020, 1, 1))
        res = review(person_recovery=rec, **fast)
        assert res.calories is None
        line = [c for c in res.changes if c.rule == "recovery.nutrition.review"]
        assert len(line) == 1 and "2250" in line[0].what["en"] and line[0].why["en"] and line[0].why["ar"] and line[0].source
        assert not any(c.kind == "calories" and c.rule == "nutrition.review" for c in res.changes)


def test_maintain_moves_calories_back_against_a_clear_drift():
    """Nutrition only, goal "maintain": the plan expects no change, so a clear weekly drift moves calories back."""
    from dataclasses import replace as _replace
    base = _maintain_input()
    gaining = review_week(_replace(base, weigh_ins=trend(0.8, start=80)), {})
    assert gaining.calories is not None and gaining.calories < base.calories
    assert "keep your weight" in gaining.changes[0].why["en"] and gaining.changes[0].why["ar"]
    losing = review_week(_replace(base, weigh_ins=trend(-0.8, start=80)), {})
    assert losing.calories is not None and losing.calories > base.calories
    steady = review_week(_replace(base, weigh_ins=trend(0.2, start=80)), {})
    assert steady.calories is None


def _maintain_input():
    from app.engine.types import Person
    p = Person(sex="male", age=30, height_cm=178, weight_kg=80, goal="maintain", pace="steady", experience=None, days_per_week=None,
               session_minutes=None, location=None, meals_per_day=4, cooking_minutes=30, plan_mode="nutrition")
    return ReviewInput(person=p, calories=2400, maintenance=2400, expected_weekly_change_kg=0.0, weigh_ins=trend(0, start=80),
                       answers={"adherence_pct": 90}, avg_effort=None, program_exercise_ids=(),
                       previous_pain={})
