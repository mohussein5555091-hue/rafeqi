"""Muscle focus (engine/focus.py, training.yaml `focus`): the extra work lands on the chosen muscle, the heavy lift comes
early, the session length is kept, other muscles never drop below maintenance, and a beginner, an injured area and a
recovery stage don't get it. Built on the sample programs (tests/backend/fixtures/programs/)."""

import datetime as dt
from dataclasses import replace

import pytest

from app.engine.focus import muscle_options, refusal
from app.engine.rules import load_rules
from app.engine.training import build_program
from app.engine.types import InjuryInfo, Person, RecoveryInfo
from engine_fixtures import exercise_catalogue

CAT = exercise_catalogue()
F = load_rules()["training"]["focus"]


def person(**kw) -> Person:
    base = dict(sex="male", age=29, height_cm=180, weight_kg=88, goal="buildMuscle", pace="steady", experience="intermediate",
                days_per_week=4, session_minutes=60, location="gym", meals_per_day=4, cooking_minutes=30, focus_muscle="shoulders")
    return Person(**(base | kw))


def weekly_sets(plan, patterns, regions) -> int:
    return sum(e.sets for d in plan.days for e in d.exercises
               if CAT[e.exercise_id].pattern in patterns and set(CAT[e.exercise_id].muscles) & set(regions))


def focus_exercises(plan):
    return [(d, e) for d in plan.days for e in d.exercises if e.swap_kind == "focus"]


def region_sets(plan) -> dict[str, int]:
    out: dict[str, int] = {}
    for d in plan.days:
        for e in d.exercises:
            for r in CAT[e.exercise_id].muscles:
                out[r] = out.get(r, 0) + e.sets
    return out


def test_the_extra_sets_land_on_the_chosen_muscle():
    base = build_program(person(focus_muscle=None, session_minutes=90), CAT)
    plan = build_program(person(session_minutes=90), CAT)
    m = muscle_options()["shoulders"]
    gained = weekly_sets(plan, m["patterns"], m["regions"]) - weekly_sets(base, m["patterns"], m["regions"])
    extra = [e for _, e in focus_exercises(plan)]
    assert gained == sum(e.sets for e in extra) == 8
    assert all(set(CAT[e.exercise_id].muscles) & set(m["regions"]) for e in extra)
    assert any(e.reps == F["strength"]["reps"] for e in extra) and any(e.reps == F["growth"]["reps"] for e in extra)
    # the heavy lift is on two days, the growth exercise on one
    assert len({d.day_index for d, e in focus_exercises(plan) if e.reps == F["strength"]["reps"]}) == 2
    assert len([1 for _, e in focus_exercises(plan) if e.reps == F["growth"]["reps"]]) == 1
    # one plan-level reason with the rule
    assert any(r.rule == "training.focus.week" for r in plan.reasons)
    # no focus: nothing changes
    assert not focus_exercises(base)


@pytest.mark.parametrize("muscle", sorted(muscle_options()))
def test_every_muscle_gets_extra_work_on_a_gym_plan(muscle):
    plan = build_program(person(focus_muscle=muscle, experience="advanced", days_per_week=5), CAT)
    m = muscle_options()[muscle]
    extra = focus_exercises(plan)
    assert extra, muscle
    assert all(set(CAT[e.exercise_id].muscles) & set(m["regions"]) for _, e in extra)


def test_when_nothing_can_give_up_sets_the_extra_exercise_is_left_out_and_says_so():
    plan = build_program(person(session_minutes=45), CAT)
    assert any(r.rule == "training.focus.dropped" for r in plan.reasons)
    assert len([1 for _, e in focus_exercises(plan) if e.reps == F["growth"]["reps"]]) == 0


def test_the_heavy_exercise_comes_early_in_the_session():
    plan = build_program(person(), CAT)
    heavy = [(d, e) for d, e in focus_exercises(plan) if e.reps == F["strength"]["reps"]]
    assert heavy
    assert all(e.position <= 2 for _, e in heavy)
    for d in plan.days:
        assert [e.position for e in d.exercises] == list(range(1, len(d.exercises) + 1))


@pytest.mark.parametrize("minutes", [45, 60, 75, 90])
def test_the_session_length_is_kept(minutes):
    base = build_program(person(focus_muscle=None, session_minutes=minutes), CAT)
    plan = build_program(person(session_minutes=minutes), CAT)
    for b, d in zip(base.days, plan.days):
        assert d.est_minutes <= max(minutes, b.est_minutes), (d.name, d.est_minutes)


def test_other_muscles_never_drop_below_maintenance():
    base = build_program(person(focus_muscle=None, session_minutes=45), CAT)
    plan = build_program(person(session_minutes=45), CAT)
    floor, least = F["maintenance_sets"], F["min_sets_per_exercise"]
    was, now = region_sets(base), region_sets(plan)
    m = muscle_options()["shoulders"]
    trimmed = [e for d in plan.days for e in d.exercises if any(r.rule == "training.focus.trimmed" for r in e.reasons)]
    assert trimmed, "a 45-minute session has to give up sets for the extra work"
    for region, after in now.items():
        if region not in m["regions"] and after < was[region]:
            assert after >= floor, region
    assert all(e.sets >= least for e in trimmed)
    # trimmed sets are explained
    assert all(r.en and r.ar for e in trimmed for r in e.reasons)


def test_the_weekly_ceiling_is_respected():
    plan = build_program(person(), CAT)
    m = muscle_options()["shoulders"]
    assert weekly_sets(plan, m["patterns"], m["regions"]) <= F["max_weekly_sets"]


def test_a_beginner_is_refused_with_the_reason():
    p = person(experience="beginner")
    assert refusal(p) == "beginner"
    plan = build_program(p, CAT)
    assert not focus_exercises(plan)
    r = next(r for r in plan.reasons if r.rule == "training.focus.refused")
    assert "intermediate and advanced" in r.en and r.ar


def test_an_injured_area_refuses_the_focus_with_the_reason():
    shoulder = InjuryInfo(id="i1", region="shoulderR", status="active")
    p = person(injuries=(shoulder,))
    assert refusal(p) == "injury"
    plan = build_program(p, CAT)
    assert not focus_exercises(plan)
    assert any(r.rule == "training.focus.refused" and "right shoulder" in r.en for r in plan.reasons)
    # a resolved injury doesn't
    assert refusal(person(injuries=(replace(shoulder, status="resolved"),))) is None


def test_other_injuries_filter_the_focus_exercises():
    knee = InjuryInfo(id="i2", region="kneeL", status="active", restrictions=("limitRange",))
    plan = build_program(person(focus_muscle="chest", injuries=(knee,)), CAT)
    assert focus_exercises(plan)  # chest isn't the injured area


def test_the_focus_is_paused_in_recovery_stages():
    rec = RecoveryInfo(id="r", injury_id="i", protocol="lumbar_microdiscectomy", path="A", stage="R1", stage_since=dt.date(2026, 10, 1),
                       start_date=dt.date(2026, 9, 1), status="active")
    p = person(recovery=rec)
    assert refusal(p) == "recovery"
    plan = build_program(p, CAT)
    assert not focus_exercises(plan)
    assert any(r.rule == "training.focus.refused" for r in plan.reasons)


def test_the_block_ends_after_its_last_week():
    last = F["block_weeks"]["max"]
    assert refusal(person(focus_week=last - 1)) is None
    assert refusal(person(focus_week=last)) == "ended"
    assert not focus_exercises(build_program(person(focus_week=last), CAT))


def test_it_works_with_a_full_body_split_and_without_a_gym():
    plan = build_program(person(days_per_week=3, location="homeDumbbells"), CAT)
    assert all(CAT[e.exercise_id].equipment and set(CAT[e.exercise_id].equipment) <= {"dumbbells", "bench", "bodyweight", "bands"}
               for _, e in focus_exercises(plan))


def test_each_focus_exercise_explains_itself_in_both_languages():
    plan = build_program(person(), CAT)
    for _, e in focus_exercises(plan):
        rules = [r for r in e.reasons if r.rule.startswith("training.focus")]
        assert rules and all(r.en and r.ar and r.source for r in rules)
