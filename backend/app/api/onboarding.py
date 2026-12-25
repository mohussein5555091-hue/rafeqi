"""The onboarding questionnaire: one PUT per step (saved as you go), then complete."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app import clock, onboarding
from app.api.deps import CurrentAuth, Db
from app.engine.meals import NoMealPlan
from app.models import Profile, WeightLog
from app.plans import current_plan, regenerate_plan
from app.schemas.onboarding import AboutIn, ActivityIn, CalorieOptionsOut, CaloriesIn, FoodIn, GoalIn, HealthIn, InjuriesIn, OnboardingOut, TrainingIn
from app.week import keep_plan_current
from app.weights import record_weight

router = APIRouter(prefix="/api/onboarding", tags=["onboarding"])


@router.get("", response_model=OnboardingOut)
def get_onboarding(auth: CurrentAuth, db: Db):
    """Everything answered so far and the step to resume at."""
    return onboarding.state(db, auth.user.id)


def _save(db, user_id: str, step: str, body) -> OnboardingOut:
    try:
        onboarding.save_step(db, user_id, step, body)
    except onboarding.GoalNotForMode as e:
        raise HTTPException(422, str(e)) from e
    db.commit()
    return onboarding.state(db, user_id)


@router.put("/about", response_model=OnboardingOut)
def save_about(body: AboutIn, auth: CurrentAuth, db: Db):
    """A new weight given in Profile, after onboarding, is also today's weigh-in: plans use the newest logged weight."""
    p = db.get(Profile, auth.user.id)
    if p is not None and p.completed_at is not None and p.weight_kg != body.weight_kg:
        record_weight(db, auth.user.id, clock.today(), body.weight_kg, "daily")
    return _save(db, auth.user.id, "about", body)


@router.put("/goal", response_model=OnboardingOut)
def save_goal(body: GoalIn, auth: CurrentAuth, db: Db):
    return _save(db, auth.user.id, "goal", body)


@router.put("/training", response_model=OnboardingOut)
def save_training(body: TrainingIn, auth: CurrentAuth, db: Db):
    return _save(db, auth.user.id, "training", body)


@router.put("/activity", response_model=OnboardingOut)
def save_activity(body: ActivityIn, auth: CurrentAuth, db: Db):
    """Nutrition only: the training step is just the daily-activity question (the injuries step is skipped)."""
    return _save(db, auth.user.id, "activity", body)


@router.put("/injuries", response_model=OnboardingOut)
def save_injuries(body: InjuriesIn, auth: CurrentAuth, db: Db):
    """409 recovery_exists (nothing saved) when the list leaves out an injury that has an unfinished recovery."""
    try:
        onboarding.save_injuries(db, auth.user.id, body)
    except onboarding.RecoveryExists as e:
        raise HTTPException(409, "recovery_exists") from e
    db.commit()
    return onboarding.state(db, auth.user.id)


@router.put("/health", response_model=OnboardingOut)
def save_health(body: HealthIn, auth: CurrentAuth, db: Db):
    """Changed after onboarding, the health answers rebuild the plan at once (kidney disease and pregnancy change what
    is safe to eat), not at the next "Regenerate my plan"."""
    out = _save(db, auth.user.id, "health", body)
    keep_plan_current(db, auth.user.id)
    return out


@router.put("/food", response_model=OnboardingOut)
def save_food(body: FoodIn, auth: CurrentAuth, db: Db):
    return _save(db, auth.user.id, "food", body)


@router.get("/calories", response_model=CalorieOptionsOut)
def get_calories(auth: CurrentAuth, db: Db):
    """The "Your calories" step: the recommended calories and every lower number the person may choose, each with its
    macros and expected weekly change. 409 until the earlier steps are answered."""
    try:
        o = onboarding.calories_now(db, auth.user.id)
    except onboarding.Incomplete as e:
        raise HTTPException(409, "onboarding_incomplete") from e
    saved = onboarding.state(db, auth.user.id).calories
    return CalorieOptionsOut(recommended=o.recommended, maintenance=o.maintenance, options=o.options, locked=o.locked,
                             choice=saved.calorie_choice, doctor_ok=saved.doctor_ok)


@router.put("/calories", response_model=OnboardingOut)
def save_calories(body: CaloriesIn, auth: CurrentAuth, db: Db):
    """Saves the chosen calories: 422 calories_locked, calories_too_low or needs_doctor_ok when they aren't allowed.
    Changed after the plan exists, the plan is rebuilt at once (409 no_meals_fit, nothing saved, when no meals fit)."""
    uid = auth.user.id
    try:
        changed = onboarding.save_calories(db, uid, body)
        if changed and current_plan(db, uid) is not None:
            regenerate_plan(db, uid, "calories")
    except onboarding.CalorieChoiceRefused as e:
        db.rollback()
        raise HTTPException(422, str(e)) from e
    except onboarding.Incomplete as e:
        raise HTTPException(409, "onboarding_incomplete") from e
    except NoMealPlan as e:
        db.rollback()
        raise HTTPException(409, "no_meals_fit") from e
    db.commit()
    return onboarding.state(db, uid)


@router.post("/complete", response_model=OnboardingOut)
def complete(auth: CurrentAuth, db: Db):
    """Marks onboarding done (422 listing the missing steps otherwise). The plan is built from here in Phase 4."""
    try:
        onboarding.complete(db, auth.user.id)
    except onboarding.Incomplete as e:
        raise HTTPException(422, {"error": "onboarding_incomplete", "missing": e.missing}) from e
    # The questionnaire weight is the first point on the weight chart.
    if db.scalar(select(WeightLog.id).where(WeightLog.user_id == auth.user.id).limit(1)) is None:
        record_weight(db, auth.user.id, clock.today(), db.get(Profile, auth.user.id).weight_kg, "daily")
    db.commit()
    return onboarding.state(db, auth.user.id)
