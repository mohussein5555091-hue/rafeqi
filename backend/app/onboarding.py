"""The onboarding questionnaire, saved step by step into `profiles` (and `injuries`).

- Each step can be saved again; `profiles.onboarding_step` remembers the furthest step reached, to resume there.
- Any health answer "yes" makes the plan conservative (lighter loads, lower effort targets, more rest).
- Completing needs every step answered. The plan itself is built by the plan engine (Phase 4).
- Nutrition only (`plan_mode` "nutrition", the goal step's first question): the training step is only the daily-activity
  question (PUT /api/onboarding/activity), the injuries step is skipped, and the goal is loseFat or maintain.
"""

from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.engine.nutrition import CalorieOptions, bmi, calorie_options
from app.engine.rules import load_rules
from app.models import Injury, Profile, Recovery
from app.schemas.onboarding import (
    GOALS_BY_MODE, STEPS, AboutIn, ActivityIn, CaloriesIn, FoodIn, GoalIn, GoalOut, HealthIn, HealthOut, InjuriesIn, InjuryOut, OnboardingOut, TrainingIn,
    TrainingOut,
)
from app.plans import current_plan, learned_offset, person_for, surgery_step_of
from app.weights import current_weight

ORDER = (*STEPS, "review")
HEALTH_FIELDS = ("heart_condition", "diabetes", "pregnancy", "recent_surgery", "exercise_medication", "kidney_disease")
FIELDS = {
    "about": ("sex", "age", "height_cm", "weight_kg", "waist_cm"),
    "goal": ("goal", "pace"),
    "training": ("experience", "days_per_week", "session_minutes", "location", "daily_activity"),
    "activity": ("daily_activity",),
    "health": (*HEALTH_FIELDS, "pregnancy_stage", "surgery_date", "surgery_cleared"),
    "food": ("meals_per_day", "dislikes", "allergies", "fasting", "cooking_minutes", "monthly_amounts", "meal_variety"),
    "calories": (),  # save_calories
}
MODELS: dict[str, type[BaseModel]] = {"about": AboutIn, "goal": GoalIn, "training": TrainingIn, "activity": ActivityIn,
                                      "health": HealthIn, "food": FoodIn}
# What a finished step must have. daily_activity is required when the training step is saved (TrainingIn), but not
# here: people who finished before the question existed keep their plan and answer it on their next edit.
REQUIRED = {"about": ("sex", "age", "height_cm", "weight_kg"), "food": ("meals_per_day", "cooking_minutes"),
            "health": HEALTH_FIELDS,  # the pregnancy stage is optional (asked only with pregnancy, added later)
            "training": ("experience", "days_per_week", "session_minutes", "location")}
OUT_MODELS: dict[str, type[BaseModel]] = {**MODELS, "goal": GoalOut, "training": TrainingOut, "health": HealthOut}
NUTRITION_STEPS = ("about", "goal", "training", "health", "food", "calories")  # nutrition only: no injuries step


class GoalNotForMode(ValueError):
    """The goal doesn't suit the plan mode: goal_needs_training (buildMuscle, recomp or strength with nutrition only)
    or maintain_is_nutrition_only. Or it doesn't suit the person: underweight_no_deficit (lose fat, BMI under 18.5)."""


def check_goal(db: Session, p: Profile, plan_mode: str, goal: str) -> None:
    if goal not in GOALS_BY_MODE[plan_mode]:
        raise GoalNotForMode("goal_needs_training" if plan_mode == "nutrition" else "maintain_is_nutrition_only")
    weight = current_weight(db, p.user_id) or p.weight_kg
    if goal == "loseFat" and weight and p.height_cm and bmi(weight, p.height_cm) < load_rules()["safety"]["underweight"]["min_bmi"]:
        raise GoalNotForMode("underweight_no_deficit")


class CalorieChoiceRefused(ValueError):
    """The chosen calories aren't one the person may have: calories_locked, calories_too_low or needs_doctor_ok."""


def steps_for(plan_mode: str) -> tuple[str, ...]:
    """The questionnaire steps that must be answered for this plan mode."""
    return NUTRITION_STEPS if plan_mode == "nutrition" else STEPS


class RecoveryExists(Exception):
    """The injuries step left out an injury that has an unfinished recovery (planned or active)."""


class Incomplete(Exception):
    def __init__(self, missing: list[str]):
        super().__init__(", ".join(missing))
        self.missing = missing


def _profile(db: Session, user_id: str) -> Profile:
    p = db.get(Profile, user_id)
    if p is None:  # every account gets one at sign-up; this only covers older rows
        p = Profile(user_id=user_id, updated_at=clock.now())
        db.add(p)
        db.flush()
    return p


def _reached(p: Profile, step: str) -> bool:
    """True once the person has moved past `step` (or finished)."""
    return p.completed_at is not None or ORDER.index(p.onboarding_step) > ORDER.index(step)


def _advance(p: Profile, step: str) -> None:
    nxt = ORDER[ORDER.index(step) + 1]
    if ORDER.index(nxt) > ORDER.index(p.onboarding_step):
        p.onboarding_step = nxt
    p.updated_at = clock.now()


def save_step(db: Session, user_id: str, step: str, answers: BaseModel) -> Profile:
    """Saves one step's answers (about, goal, training, activity, health or food). GoalNotForMode (nothing saved)
    when the goal doesn't suit the plan mode or the person's weight."""
    p = _profile(db, user_id)
    if step == "goal":
        mode = answers.plan_mode or p.plan_mode or "full"
        check_goal(db, p, mode, answers.goal)
        p.plan_mode = mode
    for field in FIELDS[step]:
        value = getattr(answers, field)
        if field == "monthly_amounts":
            if value is None:
                continue  # an older client that doesn't send it: what was saved stays
            value = value.model_dump()
        if field == "meal_variety" and value is None:
            continue
        if field in HEALTH_FIELDS and (getattr(p, field) or False) != value:
            p.calorie_doctor_ok = False  # the doctor agreed to other answers
        setattr(p, field, value)
    if step == "health":
        p.conservative = any(getattr(answers, f) for f in HEALTH_FIELDS)
    # The activity step is the nutrition-only training step: it also skips the injuries step.
    _advance(p, "injuries" if step == "activity" else step)
    if p.plan_mode == "nutrition" and p.onboarding_step == "injuries":
        p.onboarding_step = "health"
    db.flush()
    return p


def calories_now(db: Session, user_id: str) -> CalorieOptions:
    """The "Your calories" step's numbers from the answers so far. Incomplete until the earlier steps are answered."""
    p = _profile(db, user_id)
    if missing := missing_steps(db, p):
        raise Incomplete(missing)
    return calorie_options(person_for(db, user_id, draft=True), clock.today(), learned_offset(current_plan(db, user_id)))


def save_calories(db: Session, user_id: str, answers: CaloriesIn) -> bool:
    """Saves the chosen calories (CalorieChoiceRefused when they aren't allowed). True when the answer changed."""
    p, offer = _profile(db, user_id), calories_now(db, user_id)
    choice = answers.calorie_choice
    if choice is not None and choice >= offer.recommended:
        choice = None
    needs_doctor = choice is not None and choice < min(x.calories for x in offer.options if not x.needs_doctor)
    if choice is not None:
        if offer.locked:
            raise CalorieChoiceRefused("calories_locked")
        if choice < offer.options[-1].calories:
            raise CalorieChoiceRefused("calories_too_low")
        if needs_doctor and not answers.doctor_ok:
            raise CalorieChoiceRefused("needs_doctor_ok")
    changed = (p.calorie_choice, p.calorie_doctor_ok or False) != (choice, needs_doctor)
    p.calorie_choice, p.calorie_doctor_ok = choice, needs_doctor
    _advance(p, "calories")
    db.flush()
    return changed


def save_injuries(db: Session, user_id: str, answers: InjuriesIn) -> list[Injury]:
    """The injuries step sends the full list: same region → updated, new region → added, missing region → removed.

    An injury with an unfinished recovery is never removed here (RecoveryExists, nothing saved): deleting it would take
    the recovery and any warning-sign hold with it. It is removed only from its own page (DELETE /api/injuries/{id})."""
    p = _profile(db, user_id)
    now = clock.now()
    existing = {i.region: i for i in db.scalars(select(Injury).where(Injury.user_id == user_id, Injury.status != "resolved"))}
    wanted = {i.region: i for i in answers.injuries}
    gone = [row.id for region, row in existing.items() if region not in wanted]
    if gone and db.scalar(select(Recovery.id).where(Recovery.user_id == user_id, Recovery.injury_id.in_(gone),
                                                   Recovery.status != "finished").limit(1)) is not None:
        raise RecoveryExists()
    for region, row in existing.items():
        if region not in wanted:
            db.delete(row)
    for region, given in wanted.items():
        row = existing.get(region) or Injury(user_id=user_id, region=region, since=clock.today(), created_at=now)
        row.side, row.type, row.severity = given.side, given.type, given.severity
        row.painful_movements, row.restrictions, row.updated_at = given.painful_movements, given.restrictions, now
        db.add(row)
    _advance(p, "injuries")
    db.flush()
    return injuries(db, user_id)


def injuries(db: Session, user_id: str) -> list[Injury]:
    return list(db.scalars(select(Injury).where(Injury.user_id == user_id, Injury.status != "resolved").order_by(Injury.created_at)))


def missing_steps(db: Session, p: Profile) -> list[str]:
    missing = []
    for step in steps_for(p.plan_mode):
        if step == "training" and p.plan_mode == "nutrition":
            if p.daily_activity is None:
                missing.append(step)
        elif step == "injuries":
            if not _reached(p, "injuries"):
                missing.append(step)
        elif any(getattr(p, f) is None for f in REQUIRED.get(step, FIELDS[step])):
            missing.append(step)
    return missing


def complete(db: Session, user_id: str) -> Profile:
    p = _profile(db, user_id)
    if missing := missing_steps(db, p):
        raise Incomplete(missing)
    if p.completed_at is None:
        p.completed_at = clock.now()
    p.onboarding_step = "review"
    db.flush()
    return p


def _conservative_now(db: Session, p: Profile) -> bool:
    """Any health answer "yes" that still counts (a surgery stops counting by itself, engine/health.py)."""
    others = any(getattr(p, f) for f in HEALTH_FIELDS if f != "recent_surgery")
    return others or bool(p.recent_surgery and surgery_step_of(db, p) != "done")


def state(db: Session, user_id: str) -> OnboardingOut:
    p = _profile(db, user_id)

    def step(name: str):
        if any(getattr(p, f) is None for f in REQUIRED.get(name, FIELDS[name])):
            return None
        return OUT_MODELS[name].model_validate({f: getattr(p, f) for f in FIELDS[name]})

    return OnboardingOut(
        step=p.onboarding_step, completed=p.completed_at is not None, plan_mode=p.plan_mode or "full", missing=missing_steps(db, p),
        conservative=_conservative_now(db, p), about=step("about"), goal=step("goal"), training=step("training"), activity=step("activity"),
        injuries=[InjuryOut.model_validate(i) for i in injuries(db, user_id)], injuries_answered=_reached(p, "injuries"),
        health=step("health"), food=step("food"),
        calories=CaloriesIn(calorie_choice=p.calorie_choice, doctor_ok=p.calorie_doctor_ok or False),
    )
