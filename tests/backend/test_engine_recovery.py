"""Recovery mode (engine/recovery.py): the R0–R2 weeks after a lumbar microdiscectomy, the surgeon's limits, the
lifting cap on the gym program (engine/training.py) and the warning-sign levels."""

import datetime as dt
import re
from dataclasses import replace

import pytest

from app.engine.recovery import (WALK, classify_symptoms, effective_limits, is_active, next_stage, recovery_program, stage_for,
                                 walking_minutes)
from app.engine.rules import load_rules
from app.engine.training import Adjustments, lifted_kg
from app.engine.types import InjuryInfo, Person, RecoveryInfo
from app.views.why import rule_section
from engine_fixtures import exercise_catalogue

CAT = exercise_catalogue()
REC = load_rules()["recovery"]
STAGES = REC["stages"]
SURGERY = dt.date(2026, 11, 28)  # a Saturday
BACK = InjuryInfo(id="back", region="lowerBack", severity=3)
SPINE_LOADS = {"flexionLoaded", "rotation", "axialLoad", "extensionLoaded"}
WEEK = ("sat", "sun", "mon", "tue", "wed", "thu", "fri")


def person(**kw) -> Person:
    base = dict(sex="male", age=34, height_cm=178, weight_kg=92, goal="loseFat", pace="steady", experience="intermediate",
                days_per_week=4, session_minutes=60, location="gym", meals_per_day=4, cooking_minutes=30, injuries=(BACK,))
    return Person(**(base | kw))


def recovery(stage: str | None = "R0", since: dt.date = SURGERY, limits: dict | None = None, hold: str | None = None,
             status: str = "active", start: dt.date = SURGERY) -> RecoveryInfo:
    return RecoveryInfo(id="r1", injury_id="back", protocol="lumbar_microdiscectomy", path="A", stage=stage, stage_since=since,
                        start_date=start, limits=limits or {}, hold=hold, status=status)


def plan_for(r: RecoveryInfo, today: dt.date = SURGERY, p: Person | None = None, catalogue=None):
    p = p or person()
    return recovery_program(Person(**{**p.__dict__, "recovery": r}), catalogue or CAT, 0, today, Adjustments())


def exercises(plan):
    return [e for d in plan.days for e in d.exercises]


def all_reasons(plan) -> list:
    out = list(plan.reasons) + (plan.cardio.reasons if plan.cardio else [])
    for d in plan.days:
        out += d.reasons + [x for e in d.exercises for x in e.reasons]
    return out


# ── R0 and R1: daily walking and gentle exercises, no gym ─────────────────────────────────────────────────────────────
def test_r0_week_is_daily_walk_and_rehab_no_gym():
    plan = plan_for(recovery("R0"))
    assert plan.template_id == "recovery_R0" and plan.days_per_week == 7
    assert [d.weekday for d in plan.days] == list(WEEK)  # the weekday keys the normal schedule uses
    dose = STAGES["R0"]["rehab_dose"]
    for d in plan.days:
        assert [e.exercise_id for e in d.exercises] == STAGES["R0"]["rehab"]
        for e in d.exercises:
            assert (e.sets, e.reps, e.rest_sec) == (dose["sets"], dose["reps"], dose["rest_sec"]) == (2, "10", 30)
            assert e.start_weight_kg == 0 and e.weight_step_kg == 0
            assert CAT[e.exercise_id].type == "mobility"
        assert d.est_minutes > 0
    assert len(plan.cardio.sessions) == 7 and plan.cardio.steps_per_day == 0
    assert {s.weekday for s in plan.cardio.sessions} == set(WEEK)
    assert all(s.exercise_id == WALK == "ex_brisk_walk" and s.intensity == "easy" for s in plan.cardio.sessions)
    assert CAT[WALK].pattern == "walking"
    # R1: its own list, same shape.
    r1 = plan_for(recovery("R1"))
    assert r1.template_id == "recovery_R1"
    assert all([e.exercise_id for e in d.exercises] == STAGES["R1"]["rehab"] for d in r1.days)


def test_walking_builds_each_week_and_clinician_minutes_win():
    w = STAGES["R0"]["walking"]
    r = recovery("R0")
    assert walking_minutes(r, SURGERY) == w["start_min"] == 10
    assert walking_minutes(r, SURGERY + dt.timedelta(days=6)) == 10      # whole weeks only
    assert walking_minutes(r, SURGERY + dt.timedelta(days=7)) == 10 + w["step_min_per_week"]
    assert walking_minutes(r, SURGERY + dt.timedelta(days=14)) == 20
    assert walking_minutes(r, SURGERY + dt.timedelta(days=70)) == w["max_min"] == 20
    # R1 counts from the day the stage started, not from the surgery.
    r1 = recovery("R1", since=SURGERY + dt.timedelta(days=14))
    assert walking_minutes(r1, SURGERY + dt.timedelta(days=14)) == STAGES["R1"]["walking"]["start_min"]
    assert walking_minutes(r1, SURGERY + dt.timedelta(days=28)) == STAGES["R1"]["walking"]["start_min"] + 10
    # The clinician's minutes win, lower or higher, from day one.
    for given in (5, 40):
        r = recovery("R0", limits={"walking_min_per_day": given})
        assert walking_minutes(r, SURGERY) == walking_minutes(r, SURGERY + dt.timedelta(days=30)) == given
        plan = plan_for(r)
        assert {s.minutes for s in plan.cardio.sessions} == {given}
        assert any(x.rule == "recovery.limits.walking_min_per_day" and str(given) in x.en for x in plan.cardio.reasons)
    plan = plan_for(recovery("R0"), SURGERY + dt.timedelta(days=7))
    assert {s.minutes for s in plan.cardio.sessions} == {15}
    assert any(x.rule == "recovery.stages.R0.walking" for x in plan.cardio.reasons)


# ── R2: the gym program with the back limits and the lifting cap ──────────────────────────────────────────────────────
def test_r2_excludes_loaded_bending_twisting_axial_and_keeps_leg_press():
    plan = plan_for(recovery("R2"))
    ids = [e.exercise_id for e in exercises(plan)]
    assert plan.template_id.startswith("sample_") and ids
    for e in exercises(plan):
        ex = CAT[e.exercise_id]
        assert not set(ex.spine_loads) & SPINE_LOADS, ex.id
        assert ex.pattern not in ("jump", "locomotion"), ex.id
        assert lifted_kg(ex, e.start_weight_kg) <= STAGES["R2"]["max_lift_kg"], (ex.id, e.start_weight_kg)
    assert not {"ex_bb_squat", "ex_bb_deadlift", "ex_ohp", "ex_db_rdl"} & set(ids)
    assert "ex_leg_press" in ids                                      # no spine load: it stays, under the cap
    # The recovery's injury is "recovering": loads on the back are lighter, with the reason.
    assert any(x.rule == "training.injury_load" for e in exercises(plan) for x in e.reasons)
    assert any(r.rule == "recovery.stages.R2" for r in plan.reasons)
    # R2 walks every day too.
    assert len(plan.cardio.sessions) == 7 and all(s.exercise_id == WALK for s in plan.cardio.sessions)


def test_surgeon_kg_limit_replaces_stage_default_both_ways():
    assert effective_limits(recovery("R2"))["max_lift_kg"] == 10
    assert effective_limits(recovery("R2", limits={"max_lift_kg": 5}))["max_lift_kg"] == 5     # lower than the stage
    assert effective_limits(recovery("R1", limits={"max_lift_kg": 10}))["max_lift_kg"] == 10   # higher than the stage
    assert effective_limits(recovery("R1", limits={"max_sitting_min": 45}))["max_sitting_min"] == 45
    assert effective_limits(recovery("R1", limits={"max_lift_kg": None}))["max_lift_kg"] == STAGES["R1"]["max_lift_kg"]
    plan = plan_for(recovery("R2", limits={"max_lift_kg": 5}))
    for e in exercises(plan):
        assert lifted_kg(CAT[e.exercise_id], e.start_weight_kg) <= 5, e.exercise_id
    stage = next(r for r in plan.reasons if r.rule == "recovery.stages.R2")
    assert "5 kg" in stage.en and "5 كجم" in stage.ar
    assert any(r.rule == "recovery.limits.max_lift_kg" and "5 kg" in r.en for r in plan.reasons)
    r1 = plan_for(recovery("R1", limits={"max_lift_kg": 10}))
    assert any(r.rule == "recovery.stages.R1" and "10 kg" in r.en for r in r1.reasons)


def test_higher_kg_limit_never_unlocks_an_excluded_movement():
    plan = plan_for(recovery("R2", limits={"max_lift_kg": 200}))
    for e in exercises(plan):
        assert not set(CAT[e.exercise_id].spine_loads) & SPINE_LOADS, e.exercise_id
    assert not {"ex_bb_squat", "ex_bb_deadlift", "ex_ohp"} & {e.exercise_id for e in exercises(plan)}
    # A high limit in R1 still means no gym: only the gentle list.
    r1 = plan_for(recovery("R1", limits={"max_lift_kg": 50}))
    assert {e.exercise_id for e in exercises(r1)} == set(STAGES["R1"]["rehab"])


def test_r2_day_never_empty_under_a_tiny_kg_cap():
    # 1 kg: lighter than any weight step, so every loaded exercise is swapped for a bodyweight one or left out.
    plan = plan_for(recovery("R2", limits={"max_lift_kg": 1}))
    assert plan.days
    for d in plan.days:
        assert d.exercises, d.weekday
        for e in d.exercises:
            assert e.start_weight_kg == 0 and e.weight_step_kg == 0, e.exercise_id
    assert any(x.rule == "training.recovery.kg_cap" for x in all_reasons(plan))
    # With every strength move needing dumbbells (2 kg each at least), nothing fits: the days get the gentle (R1) list.
    lean = {k: (replace(v, equipment=("dumbbells",)) if v.type == "strength" else v) for k, v in CAT.items()}
    plan = plan_for(recovery("R2", limits={"max_lift_kg": 1}), catalogue=lean)
    assert plan.days
    for d in plan.days:
        assert [e.exercise_id for e in d.exercises] == STAGES["R1"]["rehab"], d.weekday
        assert any(x.rule == "recovery.stages.R2.empty_day" for x in d.reasons)


# ── Warning signs ─────────────────────────────────────────────────────────────────────────────────────────────────────
def test_urgent_hold_is_walking_only_and_emergency_is_nothing():
    for stage in ("R0", "R1", "R2"):
        urgent = plan_for(recovery(stage, hold="urgent"))
        assert urgent.days == [] and len(urgent.cardio.sessions) == 7, stage
        assert all(s.exercise_id == WALK for s in urgent.cardio.sessions)
        assert any(r.rule == f"recovery.stages.{stage}.hold" for r in urgent.reasons)
        emergency = plan_for(recovery(stage, hold="emergency"))
        assert emergency.days == [] and emergency.cardio is None, stage
        hold = next(r for r in emergency.reasons if r.rule == f"recovery.stages.{stage}.hold")
        assert "123" in hold.en and "١٢٣" in hold.ar


def test_a_hold_gives_only_the_hold_line_and_emergency_says_nothing_to_do():
    """Under a hold the stage's prescription (walk N min, lift up to X kg, sit up to N min) is not shown: only the hold's
    own line. Urgent keeps the walking line (walking only); an emergency has nothing to do at all."""
    limits = {"max_lift_kg": 5, "max_sitting_min": 30, "walking_min_per_day": 25}
    for stage in ("R0", "R1", "R2"):
        for hold in ("urgent", "emergency"):
            got = plan_for(recovery(stage, limits=limits, hold=hold))
            assert [r.rule for r in got.reasons] == [f"recovery.stages.{stage}.hold"], (stage, hold)
            if hold == "emergency":
                assert got.cardio is None and all_reasons(got) == got.reasons, stage
            else:
                assert {r.rule for r in got.cardio.reasons} <= {f"recovery.stages.{stage}.walking", "recovery.limits.walking_min_per_day"}
                assert any(r.rule == f"recovery.stages.{stage}.walking" for r in got.cardio.reasons), stage


SPINE = [s["id"] for s in REC["symptoms"] if "spine" in s["applies"]]


@pytest.mark.parametrize("item", REC["symptoms"], ids=lambda s: s["id"])
@pytest.mark.parametrize("protocol,region,spine", [("lumbar_microdiscectomy", "lowerBack", True), ("generic", "kneeL", False)])
def test_classify_symptoms_each_item(item, protocol, region, spine):
    answers = {s["id"]: s["id"] == item["id"] for s in REC["symptoms"]}
    expected = item["urgency"] if ("all" in item["applies"] or spine) else "ok"
    assert classify_symptoms(answers, protocol, region) == expected
    assert classify_symptoms({k: False for k in answers}, protocol, region) == "ok"


def test_classify_symptoms_levels():
    assert len(REC["symptoms"]) == 10
    assert classify_symptoms({}, "lumbar_microdiscectomy", "lowerBack") == "ok"
    assert classify_symptoms({"calf": True, "chest_or_breath": True}, "generic", "kneeL") == "emergency"   # the worse one wins
    assert classify_symptoms({"saddle_numbness": True}, "generic", "upperBack") == "emergency"           # a back recovery
    assert classify_symptoms({"saddle_numbness": True}, "generic", "kneeL") == "ok"                      # not a spine question there
    assert classify_symptoms({"calf": True, "unknown_question": True}, "generic", "kneeL") == "urgent"


# ── Stages: path A moves only on the surgeon's clearance ──────────────────────────────────────────────────────────────
def test_path_a_never_advances_without_clearance():
    a_year_on = SURGERY + dt.timedelta(days=365)
    for stage, nxt in (("R0", "R1"), ("R1", "R2")):
        r = recovery(stage)
        assert stage_for(r, a_year_on) == stage
        assert plan_for(r, a_year_on).template_id == f"recovery_{stage}"
        assert next_stage(r) == (nxt, "clearance")
    assert next_stage(recovery("R2")) == (None, "coming_soon")
    assert next_stage(recovery("R0", hold="urgent")) == (None, "hold")
    assert next_stage(recovery("R1", hold="emergency")) == (None, "hold")


def test_planned_recovery_starts_at_r0_on_the_surgery_date():
    planned = recovery(None, status="planned")
    assert not is_active(planned, SURGERY - dt.timedelta(days=1))
    assert is_active(planned, SURGERY) and stage_for(planned, SURGERY) == "R0"
    assert not is_active(recovery("R1", status="finished"), SURGERY)
    assert not is_active(None, SURGERY)
    assert plan_for(planned, SURGERY).template_id == "recovery_R0"


def test_an_open_hold_keeps_the_recovery_active_whatever_its_date_or_status():
    """Defence in depth: a recovery with a warning-sign hold always decides the plan (the hold plan), even if its date
    were moved ahead or its status changed."""
    for hold in ("urgent", "emergency"):
        early = recovery("R0", status="planned", hold=hold)
        assert is_active(early, SURGERY - dt.timedelta(days=30))
        assert is_active(recovery("R1", status="finished", hold=hold), SURGERY)
    assert plan_for(recovery("R0", status="planned", hold="emergency"), SURGERY - dt.timedelta(days=30)).days == []


# ── Reasons ───────────────────────────────────────────────────────────────────────────────────────────────────────────
ARABIC = re.compile(r"[؀-ۿ]")


def test_every_recovery_reason_has_en_and_ar_and_a_rule():
    cases = [recovery("R0"), recovery("R1", limits={"max_lift_kg": 10, "max_sitting_min": 45, "walking_min_per_day": 25}),
             recovery("R2"), recovery("R2", limits={"max_lift_kg": 1}), recovery("R1", hold="urgent"),
             recovery("R2", hold="emergency")]
    seen = set()
    for r in cases:
        for x in all_reasons(plan_for(r)):
            assert x.en and x.ar and ARABIC.search(x.ar), x
            assert "{" not in x.en + x.ar, x
            section, _ = rule_section(x.rule)
            assert section["source"] == x.source, x.rule
            seen.add(x.rule)
    recovery_rules = {s for s in seen if s.startswith("recovery.")}
    assert {"recovery.stages.R0", "recovery.stages.R0.walking", "recovery.stages.R0.rehab", "recovery.stages.R1",
            "recovery.limits.max_lift_kg", "recovery.limits.max_sitting_min", "recovery.limits.walking_min_per_day",
            "recovery.stages.R1.hold", "recovery.stages.R2.hold", "recovery.stages.R2"} <= recovery_rules
    assert "training.recovery.kg_cap" in seen


def test_stages_past_r2_are_not_planned_yet():
    with pytest.raises(ValueError, match="Coming in the next update"):
        plan_for(recovery("R3"))


# ── Swapping an exercise during the week (the swap screen: training.alternatives) ─────────────────────────────────────
def _with(r: RecoveryInfo) -> Person:
    return Person(**{**person().__dict__, "recovery": r})


def test_swap_in_r0_offers_only_rehab_moves():
    from app.engine.training import alternatives

    for stage, hold in (("R0", None), ("R1", None), ("R2", "urgent"), ("R2", "emergency")):
        p = _with(recovery(stage, hold=hold))
        rehab = STAGES[stage]["rehab"]
        alts = alternatives(CAT[rehab[0]], p, CAT, taken={rehab[1]}, today=SURGERY)
        assert alts, (stage, hold)
        assert {a.id for a in alts} <= set(rehab) - {rehab[0], rehab[1]}, (stage, hold)
        assert all(CAT[a.id].type == "mobility" for a in alts)
        # Even from a strength exercise (a stale session), only the stage's gentle moves are offered.
        assert {a.id for a in alternatives(CAT["ex_bb_squat"], p, CAT, today=SURGERY)} <= set(rehab)
    # Before the surgery date the normal swaps apply.
    planned = _with(recovery(None, status="planned"))
    assert any(CAT[a.id].type == "strength" for a in alternatives(CAT["ex_leg_press"], planned, CAT, today=SURGERY - dt.timedelta(days=1)))


def test_swap_in_r2_never_offers_excluded_or_over_cap_lifts():
    from app.engine.training import alternatives, lightest_load

    for limits, cap in (({}, 10), ({"max_lift_kg": 5}, 5), ({"max_lift_kg": 200}, 200)):
        p = _with(recovery("R2", limits=limits))
        offered = set()
        for ex in CAT.values():
            if ex.type != "strength":
                continue
            for a in alternatives(ex, p, CAT, today=SURGERY):
                offered.add(a.id)
                assert not set(a.spine_loads) & SPINE_LOADS, (ex.id, a.id)
                assert a.pattern not in ("jump", "locomotion"), (ex.id, a.id)
                assert lightest_load(a) <= cap, (ex.id, a.id, cap)
        assert offered and not {"ex_bb_squat", "ex_bb_deadlift", "ex_ohp"} & offered
    # 10 kg: no barbell lift (the empty bar alone is 20 kg).
    p = _with(recovery("R2"))
    assert not any("barbell" in CAT[a.id].equipment for ex in ("ex_bb_bench_press", "ex_db_bench_press", "ex_leg_press")
                   for a in alternatives(CAT[ex], p, CAT, today=SURGERY))


def test_swap_start_weight_respects_the_cap():
    from app.engine.recovery import recovery_start_weight
    from app.engine.training import start_weight

    for limits, cap in (({}, 10), ({"max_lift_kg": 5}, 5)):
        p = _with(recovery("R2", limits=limits))
        for ex_id in ("ex_db_bench_press", "ex_leg_press", "ex_lat_pulldown", "ex_cs_row"):
            ex = CAT[ex_id]
            kg = recovery_start_weight(ex, p, SURGERY)
            assert 0 < lifted_kg(ex, kg) <= cap < lifted_kg(ex, start_weight(ex, p, 1.0)), (ex_id, kg)
        assert recovery_start_weight(CAT["ex_bb_bench_press"], p, SURGERY) == 0  # can't be done within the limit at all
    assert recovery_start_weight(CAT["ex_leg_press"], _with(recovery("R0")), SURGERY) == 0  # no loaded lifts in R0
    normal = person()
    assert recovery_start_weight(CAT["ex_leg_press"], normal, SURGERY) == start_weight(CAT["ex_leg_press"], normal, 1.0)
    assert recovery_start_weight(CAT["ex_leg_press"], _with(recovery("R2", status="finished")), SURGERY) == \
        start_weight(CAT["ex_leg_press"], normal, 1.0)
