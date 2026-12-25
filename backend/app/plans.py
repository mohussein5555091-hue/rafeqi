"""Plans in the database: build one from the questionnaire, and update it after each weekly check-in.

A plan is never edited in place. Every change makes version n+1 (status "active") and marks the old one "superseded".
Each version holds: the targets and their reasons (plans), the training program (training_programs, program_days,
program_exercises), the week's meals (meal_plans, meal_plan_items) and the grocery list (grocery_lists, grocery_list_items).
All numbers come from app/engine; this module only reads the inputs and saves the results.
"""

import datetime as dt
from dataclasses import asdict, replace

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app import clock
from app.engine.amounts import group_of, limited_groups
from app.engine.catalogue import exercises_from_db, foods_from_db, grocery_from_db, recipes_from_db
from app.engine.grocery import build_grocery_list
from app.engine.health import surgery_step
from app.engine.meals import NoMealPlan, Targets, needs_a_dietitian, plan_week
from app.engine.nutrition import add_cardio_reason, compute_targets, healing_fibre_min_g, is_underweight
from app.engine.recovery import effective_limits, is_active, recovery_program, stage_for, walking_minutes
from app.engine.review import ReviewInput, as_reasons, review_week
from app.quick_meals import followed_pct
from app.engine.rules import load_rules, rules_version
from app.engine.training import Adjustments, build_program, choice_starts
from app.engine.types import AmountLimits, Health, InjuryInfo, Person, Reason, RecoveryInfo
from app.meal_changes import changes_by_item, copy_changes, item_ingredients, leave_out_disliked
from app.models import (
    CheckIn, CheckInAnswer, ExerciseSwap, GroceryList, GroceryListItem, Injury, MealPlan, MealPlanItem, PainLog, PantryItem, Plan, Profile, Recovery,
    ProgramDay, ProgramExercise, TrainingProgram, WeeklyReview, WeightLog, WorkoutLog,
)
from app.weights import current_weight


class NotReady(Exception):
    """Onboarding isn't complete yet."""


def week_start(day: dt.date) -> dt.date:
    """The Saturday on or before `day` (the Egyptian week starts on Saturday)."""
    return day - dt.timedelta(days=(day.weekday() - 5) % 7)


def unfinished_recovery(db: Session, user_id: str) -> Recovery | None:
    """The person's recovery that isn't finished (planned or active). The API allows only one at a time."""
    return db.scalar(select(Recovery).where(Recovery.user_id == user_id, Recovery.status != "finished")
                     .order_by(Recovery.created_at.desc()).limit(1))


def recovery_info(r: Recovery | None) -> RecoveryInfo | None:
    """A recovery row as the engine sees it (engine/types.py RecoveryInfo)."""
    if r is None:
        return None
    return RecoveryInfo(id=r.id, injury_id=r.injury_id, protocol=r.protocol, path=r.path, stage=r.stage, stage_since=r.stage_since,
                        start_date=r.start_date, limits=dict(r.limits or {}), hold=r.hold, status=r.status)


def choice_in_force(p: Profile | None, start: dt.date) -> tuple[str | None, dt.date | None]:
    """The program the person chose ("Choose your split") for the week that starts on `start`, and the day they chose it.
    A choice starts the week after the one it was made in, so the current week never changes under them."""
    if p is not None and p.program_choice and p.program_choice_since and choice_starts(p.program_choice_since) <= start:
        return p.program_choice, p.program_choice_since
    return None, None


def choice_pending(p: Profile | None, start: dt.date) -> bool:
    """A choice (or "back to Rafeqi's pick") made but not yet in force for the week that starts on `start`."""
    return p is not None and p.program_choice_since is not None and choice_starts(p.program_choice_since) > start


def program_origin(db: Session, user_id: str, start: dt.date) -> dt.date | None:
    """The day the program the person follows in the week of `start` began: the first plan, or the week a changed
    choice (a program or back to Rafeqi's pick) came into force, so a new program starts at its week 1."""
    p = db.get(Profile, user_id)
    if p is not None and p.program_choice_since and choice_starts(p.program_choice_since) <= start:
        return choice_starts(p.program_choice_since)
    return db.scalar(select(func.min(TrainingProgram.start_date)).where(TrainingProgram.user_id == user_id))


def person_for(db: Session, user_id: str, weight_kg: float | None = None, start: dt.date | None = None, *, draft: bool = False) -> Person:
    """The engine's view of the person. `start` is the week being planned: a program they chose is passed to the
    engine only once it is in force for that week (default: this week). The weight is the newest one logged (the
    questionnaire's is only the first), unless `weight_kg` says otherwise. `draft`: during the questionnaire, before it
    is completed (the "Your calories" step); the caller checks that the earlier steps are answered."""
    p = db.get(Profile, user_id)
    if p is None or (p.completed_at is None and not draft):
        raise NotReady
    # Nutrition only: no program, so the training answers (kept for switching back) and the injuries (they only change
    # exercises) aren't the engine's inputs. A recovery still is: its nutrition rules apply (recovery.yaml nutrition).
    nutrition = p.plan_mode == "nutrition"
    injuries = [] if nutrition else db.scalars(select(Injury).where(Injury.user_id == user_id, Injury.status != "resolved").order_by(Injury.created_at))
    return Person(
        sex=p.sex, age=p.age, height_cm=p.height_cm, weight_kg=weight_kg or current_weight(db, user_id) or p.weight_kg, goal=p.goal, pace=p.pace,
        experience=None if nutrition else p.experience, days_per_week=None if nutrition else p.days_per_week,
        session_minutes=None if nutrition else p.session_minutes, location=None if nutrition else p.location,
        plan_mode=p.plan_mode or "full",
        meals_per_day=p.meals_per_day, cooking_minutes=p.cooking_minutes,
        health=Health(p.heart_condition or False, p.diabetes or False, p.pregnancy or False, p.recent_surgery or False,
                      p.exercise_medication or False, kidney_disease=p.kidney_disease or False,
                      pregnancy_stage=p.pregnancy_stage if p.pregnancy else None,
                      surgery_step=surgery_step_of(db, p)),
        dislikes=tuple(p.dislikes or ()), allergies=tuple(p.allergies or ()), fasting=tuple(p.fasting or ()),
        injuries=tuple(InjuryInfo(id=i.id, region=i.region, status=i.status, severity=i.severity,
                                  painful_movements=tuple(i.painful_movements), restrictions=tuple(i.restrictions),
                                  paused=i.paused_at is not None) for i in injuries),
        missing_equipment=tuple(p.missing_equipment or ()), disliked_foods=tuple(p.disliked_foods or ()),
        monthly_amounts=AmountLimits(**(p.monthly_amounts or {})) or None,
        calorie_choice=p.calorie_choice, calorie_doctor_ok=p.calorie_doctor_ok or False, meal_variety=p.meal_variety or "varied",
        daily_activity=p.daily_activity, waist_cm=latest_waist(db, user_id, p),
        recovery=recovery_info(unfinished_recovery(db, user_id)),
        **dict(zip(("program_choice", "program_choice_on"), choice_in_force(p, start or week_start(clock.today())))),
        focus_muscle=p.focus_muscle,
        focus_week=max(0, ((start or week_start(clock.today())) - p.focus_since).days // 7) if p.focus_muscle and p.focus_since else 0,
    )


def surgery_step_of(db: Session, p: Profile) -> str | None:
    """How far the limits after a surgery have eased today (engine/health.py). Without a date in the health step, the
    surgery date of the recovery plan is used."""
    if not p.recent_surgery:
        return None
    r = unfinished_recovery(db, p.user_id)
    return surgery_step(p.surgery_date or (r.start_date if r is not None and r.path == "A" else None), p.surgery_cleared or False, clock.today())


def weeks_done(db: Session, user_id: str, start: dt.date) -> int:
    """Whole weeks since the person's first program started (0 for the first plan): picks the program's week."""
    first = program_origin(db, user_id, start)
    return max(0, (start - first).days // 7) if first else 0


def calories_since(db: Session, user_id: str, plan: Plan) -> dt.date:
    """The day the current calorie target started: the oldest of the newest plan versions that all have these calories
    and the same learned maintenance (the weekly review changes calories at most every 2 weeks, nutrition.yaml review)."""
    def key(p: Plan) -> tuple[int, int]:
        return p.calories, learned_offset(p)

    since = plan.created_at
    for older in db.scalars(select(Plan).where(Plan.user_id == user_id, Plan.version < plan.version).order_by(Plan.version.desc())):
        if key(older) != key(plan):
            break
        since = older.created_at
    return since.date()


def learned_offset(plan: Plan | None) -> int:
    """What the weekly reviews learned from the weigh-ins: kcal to add to the formula's maintenance (0 = nothing yet)."""
    return (((plan.inputs or {}) if plan else {}).get("adjustments") or {}).get("maintenance_offset") or 0


# The answers the calories come from: while they stay the same, "Regenerate my plan" keeps the reviewed calories.
CALORIE_ANSWERS = ("sex", "age", "height_cm", "goal", "pace", "daily_activity", "experience", "days_per_week", "plan_mode", "health", "calorie_choice",
                   "calorie_doctor_ok")


def _answer(v):
    """An answer as compared between two plans: empty, "no" and not there yet are the same."""
    return {k: x for k, x in v.items() if x} if isinstance(v, dict) else (v or None)


# What an answer counted as in plans made before the question existed.
OLD_ANSWERS = {"meal_variety": "varied", "daily_activity": "onFeet", "plan_mode": "full"}


def answer_changed(was, now, key: str) -> bool:
    """Whether an answer differs between two plans. A limit of 0 (monthly amounts) is an answer, not an empty box."""
    if key == "monthly_amounts":
        keep = lambda v: {k: x for k, x in (v or {}).items() if x is not None}  # noqa: E731
        return keep(was) != keep(now)
    default = OLD_ANSWERS.get(key)
    norm = lambda v: _answer(list(v) if isinstance(v, tuple) else v) or default  # noqa: E731
    return norm(was) != norm(now)


def latest_waist(db: Session, user_id: str, p: Profile) -> float | None:
    """The newest waist measurement (a check-in's or one added from the Progress tab), else the onboarding answer."""
    from app.measurements import latest_measurements  # imported here: app.measurements reads the check-in questions
    w = latest_measurements(db, user_id).get("waist")
    return w if w is not None else p.waist_cm


def active_swaps(db: Session, user_id: str) -> list[ExerciseSwap]:
    """The person's "from now on" swaps that haven't been undone, oldest first."""
    return list(db.scalars(select(ExerciseSwap).where(ExerciseSwap.user_id == user_id, ExerciseSwap.scope == "always",
                                                      ExerciseSwap.ended_at.is_(None)).order_by(ExerciseSwap.created_at)))


def current_plan(db: Session, user_id: str) -> Plan | None:
    return db.scalar(select(Plan).where(Plan.user_id == user_id, Plan.status == "active").order_by(Plan.version.desc()))


def _r(reasons: list[Reason]) -> list[dict]:
    return [r.as_dict() for r in reasons]


def _person_inputs(person: Person) -> dict:
    """The answers saved with a plan version (plans.inputs["person"]): the recovery (with its dates) is saved apart."""
    out = {k: v for k, v in asdict(person).items() if k not in ("injuries", "recovery")}
    if person.program_choice_on:
        out["program_choice_on"] = person.program_choice_on.isoformat()
    return out


def _recovery_inputs(person: Person, day: dt.date, fiber_min_g: float | None) -> dict:
    """What the plan was built for, saved in plans.inputs: the recovery stage, hold and daily walking minutes
    (ensure_recovery_current compares them: the walking grows each week in the stage), the lifting limit that the
    workout targets read (views/training.target_for), and the fibre minimum."""
    r = person.recovery
    on = is_active(r, day)
    return {"recovery_stage": stage_for(r, day) if on else None, "recovery_hold": r.hold if on else None,
            "recovery_walk_min": walking_minutes(r, day) if on else None,
            "max_load_kg": effective_limits(r)["max_lift_kg"] if on else None, "fiber_min_g": fiber_min_g}


def _safety_inputs(person: Person) -> dict:
    """Which safety limits the plan was built with, saved in plans.inputs (ensure_safety_current compares them)."""
    return {"safety": {"no_meals": needs_a_dietitian(person), "underweight": is_underweight(person)}}


def generate_plan(db: Session, user_id: str, trigger: str = "onboarding", *, today: dt.date | None = None,
                  adjust: Adjustments = Adjustments(), calories: int | None = None, maintenance_offset: int = 0, banned: frozenset[str] = frozenset(),
                  weight_kg: float | None = None, extra_reasons: list[Reason] | None = None, keep_meals: bool = False) -> Plan:
    """Builds and saves a new plan version from the saved questionnaire answers (plus any weekly-review changes).
    `keep_meals`: when only the training changed (a swap, an injury), the week's meals and grocery list (with its ticks)
    are carried over as they are, as long as the nutrition targets are the same.
    Nutrition only (person.plan_mode "nutrition"): no program is built or saved, and there are no training or cardio reasons."""
    start = week_start(today or clock.today())
    person = person_for(db, user_id, weight_kg, start)
    if person.plan_mode != "nutrition" and keep_meals and choice_pending(db.get(Profile, user_id), start) and (now_plan := current_plan(db, user_id)) is not None:
        # A program chosen for next week also moves the training days (Profile: "Your program"); this week keeps the
        # program and the days it was built with.
        was = (now_plan.inputs or {}).get("person") or {}
        on = was.get("program_choice_on")
        person = replace(person, days_per_week=was.get("days_per_week") or person.days_per_week, program_choice=was.get("program_choice"),
                         program_choice_on=dt.date.fromisoformat(on) if on else None)
    day = clock.today()  # whether a recovery is under way is decided by the real date (ensure_recovery_current)
    targets = compute_targets(person, calories_override=calories, today=day, maintenance_offset=maintenance_offset)
    fiber = healing_fibre_min_g(person, day)
    # The person's own "from now on" swaps are kept by every version (and what they took out never comes back).
    swaps = active_swaps(db, user_id)
    adjust = replace(adjust, replace=tuple((s.from_exercise_id, s.to_exercise_id, s.reason) for s in swaps))
    if person.plan_mode == "nutrition":
        program = None
    elif is_active(person.recovery, day):  # recovery mode: the stage decides the week (engine/recovery.py)
        program = recovery_program(person, exercises_from_db(db), weeks_done(db, user_id, start), day, adjust)
    else:
        program = build_program(person, exercises_from_db(db), adjust=adjust, weeks_done=weeks_done(db, user_id, start))
    if program and program.cardio and program.cardio.sessions:
        add_cardio_reason(targets, person, len(program.cardio.sessions), program.cardio.sessions[0].minutes)
    before = current_plan(db, user_id) if keep_meals else None
    # (Never carry meals over to someone who must not have any: a plan made before that rule.)
    kept_ok = before is not None and needs_a_dietitian(person) == bool(((before.inputs or {}).get("safety") or {}).get("no_meals"))
    same_targets = kept_ok and (before.calories, before.protein_g, before.carbs_g, before.fat_g,
                                           (before.inputs or {}).get("fiber_min_g")) == (
        targets.calories, targets.protein_g, targets.carbs_g, targets.fat_g, fiber)
    rec_inputs = {**_recovery_inputs(person, day, fiber), **_safety_inputs(person)}
    adjustments = {"avoid": sorted(adjust.avoid), "injury_factors": dict(adjust.injury_factors), "deload": adjust.deload,
                   "weight_offsets": dict(adjust.weight_offsets), "calories": calories, "maintenance_offset": maintenance_offset,
                   "banned_recipes": sorted(banned)}
    if same_targets:
        return _new_version_keeping_meals(db, user_id, trigger, person, targets, program, adjustments, extra_reasons, before, rec_inputs)
    meal_targets = Targets(targets.calories, targets.protein_g, targets.carbs_g, targets.fat_g, fiber)
    recipes = recipes_from_db(db)
    meal_reasons: list[Reason] = []
    try:
        week = plan_week(start, person, meal_targets, recipes, banned, foods=foods_from_db(db))
    except NoMealPlan:
        if not banned:
            raise
        week = plan_week(start, person, meal_targets, recipes, foods=foods_from_db(db))
        meal_reasons.append(Reason("nutrition.review.meals", "Meals you asked to change came back: nothing else fits your targets yet.",
                                   "الوجبات اللي طلبت تغييرها رجعت: لسه مفيش غيرها مناسب لأهدافك.", ""))
    meal_reasons = week.reasons + meal_reasons

    now = clock.now()
    db.execute(update(Plan).where(Plan.user_id == user_id, Plan.status == "active").values(status="superseded"))
    version = (db.scalar(select(func.max(Plan.version)).where(Plan.user_id == user_id)) or 0) + 1
    plan = Plan(
        user_id=user_id, version=version, status="active", trigger=trigger, calories=targets.calories,
        maintenance_calories=targets.maintenance, protein_g=targets.protein_g, carbs_g=targets.carbs_g, fat_g=targets.fat_g,
        conservative=person.conservative, rules_version=rules_version(), created_at=now,
        reasons={**{k: _r(v) for k, v in targets.reasons.items()}, **_training_reasons(program), "meals": _r(meal_reasons),
                 "review": _r(extra_reasons or [])},
        inputs={"person": _person_inputs(person),
                "injuries": [asdict(i) for i in person.injuries], "week_start": start.isoformat(),
                "program_week": program.week if program else None,
                "adjustments": adjustments, **rec_inputs},
    )
    db.add(plan)
    db.flush()

    if program is not None:
        _save_program(db, user_id, plan, program, start)

    mp = MealPlan(user_id=user_id, plan_id=plan.id, week_start=start, created_at=now)
    db.add(mp)
    db.flush()
    items = [MealPlanItem(user_id=user_id, meal_plan_id=mp.id, date=m.date, slot=m.slot, time=m.time, recipe_id=m.recipe_id,
                          amounts=m.amounts_dict, planned_amounts=None, kcal=m.kcal, protein_g=m.protein, carbs_g=m.carbs, fat_g=m.fat)
             for m in week.meals]
    db.add_all(items)
    db.flush()
    leave_out_disliked(db, user_id, items, person.disliked_foods)
    regenerate_grocery_list(db, user_id, mp)
    db.flush()
    return plan


def _training_reasons(program) -> dict:
    """The plan's training and cardio reasons (none without a program: nutrition only)."""
    if program is None:
        return {}
    return {"training": _r(program.reasons), "cardio": _r(program.cardio.reasons if program.cardio else [])}


def _save_program(db: Session, user_id: str, plan: Plan, program, start: dt.date) -> None:
    tp = TrainingProgram(user_id=user_id, plan_id=plan.id, template_id=program.template_id, name_en=program.name["en"],
                         name_ar=program.name["ar"], days_per_week=program.days_per_week, total_weeks=program.total_weeks,
                         deload_week=program.deload_week, start_date=start, cardio=program.cardio.as_dict() if program.cardio else {})
    db.add(tp)
    db.flush()
    for d in program.days:
        pd = ProgramDay(user_id=user_id, program_id=tp.id, day_index=d.day_index, weekday=d.weekday, name_en=d.name["en"],
                        name_ar=d.name["ar"], est_minutes=d.est_minutes, warmup_minutes=d.warmup_minutes, kind=d.kind,
                        warmup=d.warmup, cooldown=d.cooldown, reasons=_r(d.reasons))
        db.add(pd)
        db.flush()
        for e in d.exercises:
            db.add(ProgramExercise(
                user_id=user_id, program_day_id=pd.id, exercise_id=e.exercise_id, position=e.position, sets=e.sets, reps=e.reps,
                rest_sec=e.rest_sec, target_rpe=e.target_rpe, load_factor=e.load_factor, weight_step_kg=e.weight_step_kg,
                start_weight_kg=e.start_weight_kg, weight_offset_kg=e.weight_offset_kg, replaced_exercise_id=e.replaced_exercise_id,
                injury_id=e.injury_id, swap_kind=e.swap_kind, user_reason=e.user_reason, swap_reason={"reasons": _r(e.reasons)}))


def _new_version_keeping_meals(db: Session, user_id: str, trigger: str, person, targets, program, adjustments: dict,
                               extra_reasons, before: Plan, rec_inputs: dict) -> Plan:
    """A new version with the new program, and the previous version's meals and grocery list copied as they are."""
    now = clock.now()
    old_mp = db.scalar(select(MealPlan).where(MealPlan.plan_id == before.id))
    db.execute(update(Plan).where(Plan.user_id == user_id, Plan.status == "active").values(status="superseded"))
    version = (db.scalar(select(func.max(Plan.version)).where(Plan.user_id == user_id)) or 0) + 1
    reasons = dict(before.reasons or {})
    reasons.update({k: _r(v) for k, v in targets.reasons.items()})
    reasons.pop("training", None)
    reasons.pop("cardio", None)
    reasons.update({**_training_reasons(program), "review": _r(extra_reasons or [])})
    inputs = dict(before.inputs or {})
    inputs["person"] = _person_inputs(person)
    inputs.update(rec_inputs)
    inputs["injuries"] = [asdict(i) for i in person.injuries]
    inputs["program_week"] = program.week if program else None
    inputs["adjustments"] = adjustments
    plan = Plan(user_id=user_id, version=version, status="active", trigger=trigger, calories=before.calories,
                maintenance_calories=targets.maintenance, protein_g=before.protein_g, carbs_g=before.carbs_g, fat_g=before.fat_g,
                conservative=person.conservative, rules_version=rules_version(), created_at=now, reasons=reasons, inputs=inputs)
    db.add(plan)
    db.flush()
    start = old_mp.week_start if old_mp else week_start(clock.today())
    if program is not None:
        _save_program(db, user_id, plan, program, start)
    if old_mp is not None:
        mp = MealPlan(user_id=user_id, plan_id=plan.id, week_start=old_mp.week_start, created_at=now)
        db.add(mp)
        db.flush()
        mp.day_notes = dict(old_mp.day_notes or {})
        id_map = {}
        for m in db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == old_mp.id)):
            new = MealPlanItem(user_id=user_id, meal_plan_id=mp.id, date=m.date, slot=m.slot, time=m.time, recipe_id=m.recipe_id,
                               amounts=dict(m.amounts), planned_amounts=m.planned_amounts, kcal=m.kcal, protein_g=m.protein_g, carbs_g=m.carbs_g,
                               fat_g=m.fat_g, eaten=m.eaten, replaced_recipe_id=m.replaced_recipe_id, reason=m.reason)
            db.add(new)
            db.flush()
            id_map[m.id] = new.id
        copy_changes(db, user_id, id_map)
        old_gl = db.scalars(select(GroceryList).where(GroceryList.meal_plan_id == old_mp.id).order_by(GroceryList.created_at.desc())).first()
        if old_gl is not None:
            gl = GroceryList(user_id=user_id, meal_plan_id=mp.id, week_start=old_gl.week_start, change_note=old_gl.change_note, created_at=now)
            db.add(gl)
            db.flush()
            for g in db.scalars(select(GroceryListItem).where(GroceryListItem.grocery_list_id == old_gl.id)):
                db.add(GroceryListItem(user_id=user_id, grocery_list_id=gl.id, grocery_item_id=g.grocery_item_id, period=g.period,
                                       grams_needed=g.grams_needed, qty=g.qty, unit=g.unit, checked=g.checked, have_it=g.have_it))
    db.flush()
    return plan


def regenerate_grocery_list(db: Session, user_id: str, meal_plan: MealPlan, change_note: dict | None = None) -> GroceryList:
    """Runs whenever a meal plan is created or changes. Each meal counts what it's really made of: its recipe after
    the person's ingredient changes (removed foods out, replacements in), in its own grams."""
    items_ = list(db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == meal_plan.id, MealPlanItem.user_id == user_id)))
    changes = changes_by_item(db, user_id, [i.id for i in items_])
    week_meals = [dict(item_ingredients(i, changes.get(i.id, []))) for i in items_]
    items, food_map = grocery_from_db(db)
    pantry = {p.grocery_item_id: p.level for p in db.scalars(select(PantryItem).where(PantryItem.user_id == user_id))}
    gl = GroceryList(user_id=user_id, meal_plan_id=meal_plan.id, week_start=meal_plan.week_start, change_note=change_note, created_at=clock.now())
    db.add(gl)
    db.flush()
    prof = db.get(Profile, user_id)
    capped = limited_groups(AmountLimits(**((prof.monthly_amounts if prof else None) or {})))
    limited = frozenset(item for food, (item, _) in food_map.items() if group_of(food) in capped)
    for line in build_grocery_list(week_meals, food_map, items, pantry, limited):
        db.add(GroceryListItem(user_id=user_id, grocery_list_id=gl.id, grocery_item_id=line.item_id, period=line.period,
                               grams_needed=line.grams_needed, qty=line.qty, unit=line.unit, have_it=line.have_it))
    db.flush()
    return gl


def _answers(db: Session, checkin: CheckIn) -> dict:
    return {a.question_id: a.value.get("value") for a in db.scalars(select(CheckInAnswer).where(CheckInAnswer.checkin_id == checkin.id))}


def run_weekly_review(db: Session, user_id: str, checkin_id: str) -> WeeklyReview:
    """Decides this week's changes from a submitted check-in and saves them as a new plan version."""
    ci = db.scalar(select(CheckIn).where(CheckIn.id == checkin_id, CheckIn.user_id == user_id))
    before = current_plan(db, user_id)
    if ci is None or before is None:
        raise NotReady
    answers = _answers(db, ci)
    person = person_for(db, user_id, ci.weight_kg)
    start = ci.week_start  # the week being reviewed (Saturday to Friday); the new plan starts the week after
    # Meals logged as something else or skipped: a plan that wasn't followed is no reason to change the calories.
    if (followed := followed_pct(db, user_id, before, start)) is not None:
        answers["adherence_pct"] = min(answers.get("adherence_pct") or 0, followed)

    since = calories_since(db, user_id, before)
    weigh_ins = tuple(((w.date - since).days, w.weight_kg) for w in db.scalars(
        select(WeightLog).where(WeightLog.user_id == user_id, WeightLog.date >= since).order_by(WeightLog.date)))

    tp = db.scalar(select(TrainingProgram).where(TrainingProgram.plan_id == before.id))
    # Nutrition only (no program): no effort, sessions or exercise feedback to weigh; calories and meals still change.
    efforts = [] if tp is None else [e for e in db.scalars(select(WorkoutLog.effort).where(WorkoutLog.user_id == user_id, WorkoutLog.status == "done",
                                                                     WorkoutLog.date >= start,
                                                                     WorkoutLog.date < start + dt.timedelta(days=7))) if e]
    previous_pain = {}
    for inj in person.injuries:
        last = db.scalar(select(PainLog.pain).where(PainLog.user_id == user_id, PainLog.injury_id == inj.id,
                                                    PainLog.checkin_id.is_(None) | (PainLog.checkin_id != ci.id))
                         .order_by(PainLog.logged_at.desc()).limit(1))
        if last is not None:
            previous_pain[inj.id] = last
    pe_ids = () if tp is None else tuple(db.scalars(select(ProgramExercise.exercise_id).join(ProgramDay, ProgramExercise.program_day_id == ProgramDay.id)
                                                    .where(ProgramDay.program_id == tp.id)))
    recipe_ids = frozenset(db.scalars(select(MealPlanItem.recipe_id).join(MealPlan, MealPlanItem.meal_plan_id == MealPlan.id)
                                      .where(MealPlan.plan_id == before.id)))
    exp = round((before.calories - before.maintenance_calories) * 7 / load_rules()["nutrition"]["goal"]["kcal_per_kg"], 2)
    result = review_week(ReviewInput(
        person=person, calories=before.calories, maintenance=before.maintenance_calories, expected_weekly_change_kg=exp,
        weigh_ins=weigh_ins, answers=answers, avg_effort=sum(efforts) / len(efforts) if efforts else None, program_exercise_ids=pe_ids,
        previous_pain=previous_pain, plan_recipe_ids=recipe_ids, sessions_planned=tp.days_per_week if tp else 0,
        days_since_calorie_change=(clock.today() - since).days), exercises_from_db(db))

    now = clock.now()
    for iid in result.pause_injuries:
        db.get(Injury, iid).paused_at = now
    for e in answers.get("injury_pain") or []:
        if any(i.id == e["injury_id"] for i in person.injuries):
            region = next(i.region for i in person.injuries if i.id == e["injury_id"])
            db.add(PainLog(user_id=user_id, injury_id=e["injury_id"], region=region, pain=e["pain"], source="checkin",
                           checkin_id=ci.id, worsening=e["trend"] == "worse", sharp_pain=bool(answers.get("sharp_pain")),
                           swelling=bool(answers.get("swelling")), numbness=bool(answers.get("numbness")), logged_at=now))
    db.flush()

    prev = (before.inputs or {}).get("adjustments") or {}
    factors = dict(prev.get("injury_factors") or {})
    for iid, f in result.injury_factors.items():
        factors[iid] = max(load_rules()["training"]["injury_load"]["min_load_factor"], round(factors.get(iid, 1.0) * f, 3))
    adjust = Adjustments(avoid=frozenset(prev.get("avoid") or ()) | frozenset(result.avoid_exercises),
                         injury_factors=tuple(sorted(factors.items())), deload=result.deload,
                         weight_offsets=tuple(sorted(result.weight_offsets.items())))
    calories = result.calories if result.calories is not None else before.calories
    # The weigh-ins showed the maintenance estimate is off by as much as the calories moved: correct it too, so the plan
    # keeps expecting the pace the person chose (else every change would expect a faster one, and change again).
    offset = learned_offset(before) + calories - before.calories
    after = generate_plan(db, user_id, "checkin", today=start + dt.timedelta(days=7), adjust=adjust, calories=calories, maintenance_offset=offset,
                          banned=frozenset(prev.get("banned_recipes") or ()) | frozenset(result.ban_recipes),
                          weight_kg=ci.weight_kg, extra_reasons=as_reasons(result.changes))
    review = WeeklyReview(user_id=user_id, checkin_id=ci.id, plan_before_id=before.id, plan_after_id=after.id, week_number=ci.week_number,
                          state="ready", status=result.status, red_flag=result.red_flag, changes=[c.as_dict() for c in result.changes],
                          created_at=now)
    db.add(review)
    db.flush()
    return review


def rebuild_plan(db: Session, user_id: str, trigger: str) -> Plan | None:
    """A new version after an injury changed (edited, added, removed or paused) or an exercise swap, keeping what the weekly reviews decided
    (calories, swapped exercises, lighter loads, replaced meals) and the week's meals. One-off changes (deload, ± one step)
    aren't repeated. Does nothing before the first plan."""
    before = current_plan(db, user_id)
    if before is None:
        return None
    prev = (before.inputs or {}).get("adjustments") or {}
    adjust = Adjustments(avoid=frozenset(prev.get("avoid") or ()), injury_factors=tuple(sorted((prev.get("injury_factors") or {}).items())))
    # The weight the plan was built with, not today's: a swap must not move the calories (and so change every meal).
    weight = ((before.inputs or {}).get("person") or {}).get("weight_kg")
    return generate_plan(db, user_id, trigger, adjust=adjust, calories=prev.get("calories"), maintenance_offset=learned_offset(before),
                         banned=frozenset(prev.get("banned_recipes") or ()), weight_kg=weight, keep_meals=True)


def regenerate_plan(db: Session, user_id: str, trigger: str) -> Plan:
    """"Regenerate my plan" and switching the plan mode: a new plan from the current answers and the newest weight, that
    keeps what the weekly reviews learned: the corrected maintenance, exercises marked uncomfortable, lighter loads and
    replaced meals. The reviewed calories themselves are kept while the answers they come from (CALORIE_ANSWERS) are the
    same; with a new goal, say, they are worked out again from the corrected maintenance."""
    before = current_plan(db, user_id)
    if before is None:
        return generate_plan(db, user_id, trigger)
    inputs, offset = before.inputs or {}, learned_offset(before)
    prev, was, now = inputs.get("adjustments") or {}, inputs.get("person") or {}, _person_inputs(person_for(db, user_id))
    same = all(_answer(was.get(k)) == _answer(now.get(k)) for k in CALORIE_ANSWERS)
    adjust = Adjustments(avoid=frozenset(prev.get("avoid") or ()), injury_factors=tuple(sorted((prev.get("injury_factors") or {}).items())))
    return generate_plan(db, user_id, trigger, adjust=adjust, calories=prev.get("calories") if offset and same else None,
                         maintenance_offset=offset, banned=frozenset(prev.get("banned_recipes") or ()))


def ensure_safety_current(db: Session, user_id: str) -> bool:
    """Rebuilds the plan (trigger "health") when it no longer fits the person's health: a health answer changed since it
    was built, it has meals although they need a kidney dietitian, or it takes calories off an underweight person (their
    logged weight dropped, or the plan is older than that rule). The calories are worked out again from the answers (and
    the maintenance the reviews learned); the exercises and meals the reviews changed stay changed. True when a new version was made (the caller commits)."""
    plan = current_plan(db, user_id)
    inputs = (plan.inputs or {}) if plan is not None else {}
    if "person" not in inputs:
        return False
    person = person_for(db, user_id)
    was, built = inputs["person"].get("health") or {}, inputs.get("safety") or {}
    changed = {k for k, v in asdict(person.health).items() if (was.get(k) or None) != (v or None)}
    meals_to_drop = needs_a_dietitian(person) and not built.get("no_meals")
    deficit_to_stop = is_underweight(person) and not built.get("underweight") and plan.calories < plan.maintenance_calories
    if not (changed or meals_to_drop or deficit_to_stop):
        return False
    prev = inputs.get("adjustments") or {}
    adjust = Adjustments(avoid=frozenset(prev.get("avoid") or ()), injury_factors=tuple(sorted((prev.get("injury_factors") or {}).items())))
    # Diabetes adds its own warning to the meals, so they are planned again; other answers keep them if the targets stay.
    generate_plan(db, user_id, "health", adjust=adjust, maintenance_offset=learned_offset(plan), banned=frozenset(prev.get("banned_recipes") or ()),
                  keep_meals="diabetes" not in changed)
    return True


def open_hold(db: Session, user_id: str) -> str | None:
    """The warning-sign hold on the person's unfinished recovery (urgent | emergency), or None."""
    return db.scalar(select(Recovery.hold).where(Recovery.user_id == user_id, Recovery.status != "finished",
                                                 Recovery.hold.is_not(None)).limit(1))


def ensure_recovery_current(db: Session, user_id: str, today: dt.date | None = None) -> bool:
    """Keeps the plan in step with the person's recovery. A planned recovery whose surgery date has come becomes
    active; when the current plan was built for another recovery stage, hold or daily walking (None = no recovery under
    way; the walking grows by a step each week in the stage, so a new week of the stage rebuilds too), the plan is rebuilt for today (rebuild_plan keeps the meals when the nutrition targets don't change). True when
    something changed (the caller commits)."""
    today = today or clock.today()
    rec = unfinished_recovery(db, user_id)
    changed = False
    if rec is not None and rec.status == "planned" and rec.start_date <= today:
        rec.status, rec.updated_at = "active", clock.now()
        db.flush()
        changed = True
    plan = current_plan(db, user_id)
    if plan is None:
        return changed
    info = recovery_info(rec)
    on = is_active(info, today)
    want = (stage_for(info, today), info.hold, walking_minutes(info, today)) if on else (None, None, None)
    inputs = plan.inputs or {}
    if (inputs.get("recovery_stage"), inputs.get("recovery_hold"), inputs.get("recovery_walk_min")) != want:
        rebuild_plan(db, user_id, "recovery")
        changed = True
    return changed
