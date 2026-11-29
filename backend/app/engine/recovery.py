"""Recovery mode (data/rules/recovery.yaml): the weeks after a lumbar microdiscectomy, stage by stage. Slice 1: path A
(the surgeon clears each stage), stages R0–R2.

- R0 Protect / R1 Gentle rehab: no gym. Every day of the week has one short session of the stage's gentle exercises
  (`rehab`, `rehab_dose`, no weights) and a daily walk that grows by a fixed step each whole week in the stage.
- R2 Rebuild: the normal program (engine/training.py `build_program`) with the stage's back limits added to the
  recovery's injury (as "recovering", so loads on the back are lighter) and the lifting limit on every exercise. A day
  that loses every exercise gets the gentle R1 list. The daily walk stays.
- The surgeon's / physio's numbers (`limits`: kg, sitting minutes, walking minutes) replace the stage's numbers, lower
  or higher. They never bring back a movement the stage leaves out: only moving to the next stage does.
- A warning sign (`hold`): urgent → walking only; emergency → nothing at all until a doctor has seen them.
- Path A never moves on by itself: the next stage waits for the surgeon's clearance (R3 is "coming soon" in slice 1).
Every decision keeps its reason (EN + AR), named after its stage's rule (recovery.stages.R0, recovery.stages.R0.walking,
…) or the limits rule (recovery.limits.max_lift_kg, …).
"""

import datetime as dt
from dataclasses import replace

from app.engine.cardio import WEEK, CardioPlan, CardioSession
from app.engine.injuries import allowed, paused_by
from app.engine.rules import load_rules
from app.engine.training import (Adjustments, PlannedDay, PlannedExercise, ProgramPlan, build_program, fits_cap, lifting_minutes,
                                  start_weight)
from app.engine.types import ExerciseInfo, InjuryInfo, Person, Reason, RecoveryInfo
from app.vocab import get_vocab

WALK = "ex_brisk_walk"  # walking needs nothing and loads no part of the back (exercises.yaml)
ORDER = ("R0", "R1", "R2", "R3", "R4")
SLICE_1 = ("R0", "R1", "R2")  # stages with rules so far; R3 and R4 come in the next update
NUMBER_LIMITS = ("max_lift_kg", "max_sitting_min")
SPINE_PROTOCOLS = ("lumbar_microdiscectomy",)
SPINE_REGIONS = ("lowerBack", "upperBack")
REGION_OF = {"lumbar_microdiscectomy": "lowerBack"}


def _rules() -> dict:
    return load_rules()["recovery"]


def _num(x: float) -> str:
    return f"{x:g}"


def _r(rule: str, section: dict, template: dict, **values) -> Reason:
    """A reason from a recovery.yaml template; {en, ar} values are filled in per language."""
    en = {k: (v["en"] if isinstance(v, dict) else v) for k, v in values.items()}
    ar = {k: (v["ar"] if isinstance(v, dict) else v) for k, v in values.items()}
    return Reason(rule, template["en"].format(**en), template["ar"].format(**ar), section.get("source", ""))


def stage_for(r: RecoveryInfo, today: dt.date) -> str:
    """The recovery's stage. A planned recovery whose surgery date has come (start_date ≤ today) and whose stage was
    never set is at R0. Path A never changes stage by date: only a clearance does."""
    return r.stage or "R0"


def is_active(r: RecoveryInfo | None, today: dt.date) -> bool:
    """A recovery decides the plan from the surgery date until it is finished. A recovery with an open warning-sign
    hold always does, whatever its date or status, so the plan stays the hold plan (defence in depth: the API also
    refuses to edit or delete a held recovery)."""
    if r is None:
        return False
    return bool(r.hold) or (r.status != "finished" and r.start_date <= today)


def maintenance_hold(p: Person, today: dt.date) -> bool:
    """True while the person is healing in a stage that keeps calories at maintenance (recovery.yaml nutrition
    maintenance_stages), or while a warning sign is open (hold) in any stage."""
    rec = p.recovery
    if not is_active(rec, today):
        return False
    return bool(rec.hold) or stage_for(rec, today) in _rules()["nutrition"]["maintenance_stages"]


def effective_limits(r: RecoveryInfo) -> dict:
    """The stage's numbers with the clinician's numbers on top, in both directions (5 kg in R2 → 5; 10 kg in R1 → 10).
    Fields the clinician left empty keep the stage's number; other clinician fields (dates, …) are passed through."""
    stage = _rules()["stages"][stage_for(r, r.start_date)]
    out = {k: stage[k] for k in NUMBER_LIMITS}
    out.update({k: v for k, v in (r.limits or {}).items() if v is not None})
    return out


def _given(r: RecoveryInfo, key: str) -> bool:
    return (r.limits or {}).get(key) is not None


def walking_minutes(r: RecoveryInfo, today: dt.date) -> int:
    """Minutes of walking a day: the clinician's number if given, else the stage's start plus one step per whole week
    in the stage, up to its maximum."""
    if _given(r, "walking_min_per_day"):
        return int(r.limits["walking_min_per_day"])
    w = _rules()["stages"][stage_for(r, today)]["walking"]
    weeks = max(0, (today - (r.stage_since or r.start_date)).days // 7)
    return min(w["max_min"], w["start_min"] + w["step_min_per_week"] * weeks)


def classify_symptoms(answers: dict[str, bool], protocol: str, region: str) -> str:
    """ok / urgent / emergency from the warning-sign answers (recovery.yaml `symptoms`). The spine questions count for
    the lumbar protocol and for a recovery of the back; unknown ids are ignored."""
    spine = protocol in SPINE_PROTOCOLS or region in SPINE_REGIONS
    yes = [s for s in _rules()["symptoms"] if answers.get(s["id"]) and ("all" in s["applies"] or (spine and "spine" in s["applies"]))]
    if any(s["urgency"] == "emergency" for s in yes):
        return "emergency"
    if any(s["urgency"] == "urgent" for s in yes):
        return "urgent"
    return "ok"


def next_stage(r: RecoveryInfo) -> tuple[str | None, str]:
    """(the next stage, what it waits for): "hold" while a warning sign is open, "coming_soon" past R2 in slice 1,
    else "clearance" (path A: the surgeon's say-so, never the calendar)."""
    if r.hold:
        return None, "hold"
    stage = stage_for(r, r.start_date)
    nxt = ORDER[ORDER.index(stage) + 1] if stage in ORDER[:-1] else None
    if nxt is None or nxt not in SLICE_1:
        return None, "coming_soon"
    return nxt, "clearance"


# ── Swaps during the week (the swap screen: training.alternatives, and the start weight of what was swapped in) ─────
def _on(r: RecoveryInfo | None, today: dt.date | None) -> bool:
    """Active on `today`; without a date, any recovery marked active counts (never less safe)."""
    if r is None:
        return False
    return is_active(r, today) if today is not None else r.status == "active"


def swap_limits(p: Person, today: dt.date | None) -> tuple[Person, float | None, list[str] | None]:
    """What a swap may offer during a recovery: (the person with the stage's back limits on the recovery's injury, the
    lifting limit, the only exercises allowed or None). R0/R1 or any hold: only the stage's gentle moves. R2: anything
    the limits allow. No active recovery: the person as is, no limit."""
    r = p.recovery
    if not _on(r, today):
        return p, None, None
    stage = _rules()["stages"][stage_for(r, today)]
    limited = _with_stage_limits(p, r, stage)
    if r.hold or not stage.get("gym"):
        return limited, effective_limits(r)["max_lift_kg"], list(stage["rehab"])
    return limited, effective_limits(r)["max_lift_kg"], None


def recovery_start_weight(ex: ExerciseInfo, p: Person, today: dt.date, load_factor: float = 1.0) -> float:
    """The starting weight of an exercise swapped in during the week: within the lifting limit while a recovery is
    active (0 when the exercise can't be done that light at all, e.g. a barbell under 20 kg), else the normal one."""
    r = p.recovery
    if not _on(r, today):
        return start_weight(ex, p, load_factor)
    limited, cap, _ = swap_limits(p, today)
    if not fits_cap(ex, cap):
        return 0.0
    return start_weight(ex, limited, load_factor, cap)


# ── The week ──────────────────────────────────────────────────────────────────────────────────────────────────────────
def _with_stage_limits(p: Person, r: RecoveryInfo, stage: dict) -> Person:
    """The person with the recovery's injury given the stage's restrictions (added to its own) and status recovering."""
    inj = next((i for i in p.injuries if i.id == r.injury_id), None)
    if inj is None:  # the injury row should always exist; never plan without the back limits
        inj = InjuryInfo(id=r.injury_id, region=REGION_OF.get(r.protocol, "lowerBack"))
    limited = replace(inj, restrictions=tuple(dict.fromkeys(inj.restrictions + tuple(stage["restrictions"]))), status="recovering")
    others = tuple(i for i in p.injuries if i.id != r.injury_id)
    return replace(p, injuries=others + (limited,))


def _stage_reasons(r: RecoveryInfo, key: str, stage: dict, limits: dict, walk: int) -> list[Reason]:
    out = [_r(f"recovery.stages.{key}", stage, stage["explain"], stage=key, name=stage["name"], walk_min=walk,
              lift_kg=_num(limits["max_lift_kg"]), sit_min=_num(limits["max_sitting_min"]))]
    lim = _rules()["limits"]
    for k in NUMBER_LIMITS:
        if _given(r, k):
            out.append(_r(f"recovery.limits.{k}", lim, lim["explain"][k], value=_num(limits[k]), stage=key, typical=_num(stage[k])))
    return out


def _walking(r: RecoveryInfo, key: str, stage: dict, today: dt.date, lifting_days: set[str]) -> CardioPlan:
    minutes = walking_minutes(r, today)
    text = _rules()["plan_text"]
    if _given(r, "walking_min_per_day"):
        lim = _rules()["limits"]
        why = [_r("recovery.limits.walking_min_per_day", lim, lim["explain"]["walking_min_per_day"], value=minutes, stage=key,
                  typical=stage["walking"]["start_min"]),
               _r(f"recovery.stages.{key}.walking", stage, text["walking_given"], minutes=minutes)]
    else:
        w = stage["walking"]
        why = [_r(f"recovery.stages.{key}.walking", stage, text["walking"], minutes=minutes, start=w["start_min"],
                  step=w["step_min_per_week"], max=w["max_min"])]
    sessions = [CardioSession(d, WALK, minutes, "easy", "afterLifting" if d in lifting_days else "restDay") for d in WEEK]
    return CardioPlan(sessions=sessions, steps_per_day=0, reasons=why)


def _rehab_day(index: int, weekday: str, ids: list[str], key: str, stage: dict, dose_stage: dict, p: Person,
               catalogue: dict[str, ExerciseInfo]) -> PlannedDay:
    """One short session of gentle exercises: `ids` at the dose of `dose_stage`, no weights."""
    text, dose = _rules()["plan_text"], dose_stage["rehab_dose"]
    vocab, regions = get_vocab(), load_rules()["safety"]["region_names"]
    exercises: list[PlannedExercise] = []
    day_reasons: list[Reason] = []
    for ex_id in ids:
        ex = catalogue.get(ex_id)
        if ex is None:
            continue
        if not allowed(ex, p.injuries, vocab):  # a paused or sore area (red flag, painful movement) still wins
            inj = paused_by(ex, p.injuries) or next(i for i in p.injuries if not allowed(ex, (i,), vocab))
            day_reasons.append(_r(f"recovery.stages.{key}.rehab", stage, text["rehab_left_out"], name=ex.name, area=regions[inj.region]))
            continue
        why = _r(f"recovery.stages.{key}.rehab", stage, text["rehab_exercise"], name=ex.name, sets=dose["sets"], reps=dose["reps"],
                 rest=dose["rest_sec"], stage=key)
        exercises.append(PlannedExercise(exercise_id=ex.id, position=len(exercises) + 1, sets=dose["sets"], reps=str(dose["reps"]),
                                         rest_sec=dose["rest_sec"], target_rpe=0, weight_step_kg=0, start_weight_kg=0,
                                         reasons=[why]))
    minutes = round(lifting_minutes(exercises))
    day_reasons.append(_r(f"recovery.stages.{key}.rehab", stage, text["rehab_day"], count=len(exercises), sets=dose["sets"],
                          reps=dose["reps"], rest=dose["rest_sec"], minutes=minutes))
    return PlannedDay(index, weekday, f"recovery_{key}", text["day_name"], minutes, 0, exercises, "full", {}, {}, day_reasons)


def recovery_program(p: Person, catalogue: dict[str, ExerciseInfo], weeks_done: int, today: dt.date,
                     adjust: Adjustments = Adjustments()) -> ProgramPlan:
    """The week's training while `p.recovery` is active: R0/R1 gentle exercises and walking every day, R2 the program
    within the back limits and the lifting limit. A warning-sign hold cuts it to walking (urgent) or nothing (emergency)."""
    r = p.recovery
    assert r is not None, "recovery_program needs a person with a recovery"
    key = stage_for(r, today)
    if key not in SLICE_1:  # the API refuses these until R3 and R4 have rules
        raise ValueError(f"recovery stage {key}: {load_rules()['recovery']['messages']['coming_soon']['en']}")
    rules = _rules()
    stage, text = rules["stages"][key], rules["plan_text"]
    limits = effective_limits(r)
    walk = walking_minutes(r, today)
    limited = _with_stage_limits(p, r, stage)
    name = {lang: text["program_name"][lang].format(name=stage["name"][lang]) for lang in ("en", "ar")}
    reasons = _stage_reasons(r, key, stage, limits, walk)

    def plan(days: list[PlannedDay], cardio: CardioPlan | None, template_id: str = f"recovery_{key}", **kw) -> ProgramPlan:
        base = dict(template_id=template_id, name=name, days_per_week=len(days), total_weeks=1, deload_week=None, days=days,
                    reasons=reasons, cardio=cardio, week=1)
        return ProgramPlan(**(base | kw))

    # Under a hold only the hold's own line is shown, never the stage's prescription (walk N min, lift up to X kg):
    # urgent keeps its walking (the cardio plan's own line), an emergency has nothing to do at all.
    if r.hold == "emergency":
        return plan([], None, reasons=[_r(f"recovery.stages.{key}.hold", stage, text["emergency"])])
    if r.hold == "urgent":
        return plan([], _walking(r, key, stage, today, set()), reasons=[_r(f"recovery.stages.{key}.hold", stage, text["urgent"])])

    if not stage.get("gym"):  # R0, R1: gentle exercises every day of the week
        days = [_rehab_day(i, d, stage["rehab"], key, stage, stage, limited, catalogue) for i, d in enumerate(WEEK)]
        return plan(days, _walking(r, key, stage, today, set()))

    # R2: the program within the stage's back limits and the lifting limit.
    # R0-R2 ignore a program the person chose ("Choose your split"): the R2 week is Rafeqi's own pick within the limits.
    program = build_program(replace(limited, program_choice=None, program_choice_on=None), catalogue, adjust=replace(adjust, max_load_kg=limits["max_lift_kg"]), weeks_done=weeks_done)
    gentle = rules["stages"]["R1"]
    for i, d in enumerate(program.days):
        if not d.exercises:
            day = _rehab_day(d.day_index, d.weekday, gentle["rehab"], "R2", stage, gentle, limited, catalogue)
            day.reasons.insert(0, _r("recovery.stages.R2.empty_day", stage, text["empty_day"], day=d.name, kg=_num(limits["max_lift_kg"])))
            day.key, day.name, day.kind = d.key, d.name, d.kind
            program.days[i] = day
    return replace(program, reasons=reasons + program.reasons, cardio=_walking(r, key, stage, today, {d.weekday for d in program.days}))
