"""The person's plan: build it (after onboarding, or "regenerate my plan") and read the current version."""

from fastapi import APIRouter, BackgroundTasks, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock, plans
from app.ai import hooks as ai
from app.api.deps import CurrentAuth, Db
from app.engine.nutrition import water_litres
from app.models import (
    Exercise, GroceryList, GroceryListItem, Injury, MealPlan, MealPlanItem, Plan, Profile, ProgramDay, ProgramExercise, TrainingProgram,
)
from app.schemas.screens import PlanSeenIn
from app.views.changes import changes_out
from app.views.why import why_out
from app.week import keep_plan_current, program_week_number

router = APIRouter(prefix="/api/plan", tags=["plan"])


def plan_out(db: Session, plan: Plan) -> dict:
    """Everything in one plan version (frontend/src/data/api.ts turns it into the screens' Plan)."""
    tp = db.scalar(select(TrainingProgram).where(TrainingProgram.plan_id == plan.id))
    mp = db.scalar(select(MealPlan).where(MealPlan.plan_id == plan.id))
    gl = db.scalar(select(GroceryList).where(GroceryList.meal_plan_id == mp.id).order_by(GroceryList.created_at.desc())) if mp else None
    days = list(db.scalars(select(ProgramDay).where(ProgramDay.program_id == tp.id).order_by(ProgramDay.day_index))) if tp else []
    names = {e.id: {"en": e.name_en, "ar": e.name_ar} for e in db.scalars(select(Exercise))}
    regions = {i.id: i.region for i in db.scalars(select(Injury).where(Injury.user_id == plan.user_id))}
    return {
        "id": plan.id, "version": plan.version, "trigger": plan.trigger, "createdAt": plan.created_at.isoformat(),
        "calories": plan.calories, "maintenanceCalories": plan.maintenance_calories, "proteinG": plan.protein_g,
        "carbsG": plan.carbs_g, "fatG": plan.fat_g, "waterL": water_litres(plan.calories, ((plan.inputs or {}).get("person") or {}).get("sex")), "conservative": plan.conservative, "rulesVersion": plan.rules_version,
        "reasons": plan.reasons,
        "program": tp and {
            "name": {"en": tp.name_en, "ar": tp.name_ar}, "templateId": tp.template_id, "daysPerWeek": tp.days_per_week,
            "totalWeeks": tp.total_weeks, "deloadWeek": tp.deload_week, "startDate": tp.start_date.isoformat(),
            "currentWeek": program_week_number(db, plan.user_id, plans.week_start(clock.today()), tp.total_weeks),
            "cardio": tp.cardio or {},
            "days": [{
                "id": d.id, "weekday": d.weekday, "kind": d.kind, "warmup": d.warmup, "cooldown": d.cooldown, "reasons": d.reasons, "name": {"en": d.name_en, "ar": d.name_ar}, "estMinutes": d.est_minutes,
                "exercises": [{
                    "exerciseId": e.exercise_id, "sets": e.sets, "reps": e.reps, "restSec": e.rest_sec, "rpe": e.target_rpe,
                    "startWeightKg": e.start_weight_kg, "weightStepKg": e.weight_step_kg, "loadFactor": e.load_factor,
                    "replacedExerciseId": e.replaced_exercise_id, "replacedName": names.get(e.replaced_exercise_id),
                    "injuryId": e.injury_id, "injuryRegion": regions.get(e.injury_id), "swapKind": e.swap_kind,
                    "reasons": (e.swap_reason or {}).get("reasons", []),
                } for e in db.scalars(select(ProgramExercise).where(ProgramExercise.program_day_id == d.id).order_by(ProgramExercise.position))],
            } for d in days],
        },
        "meals": [{"date": m.date.isoformat(), "slot": m.slot, "time": m.time, "recipeId": m.recipe_id, "amounts": m.amounts,
                   "kcal": m.kcal, "proteinG": m.protein_g, "carbsG": m.carbs_g, "fatG": m.fat_g}
                  for m in (db.scalars(select(MealPlanItem).where(MealPlanItem.meal_plan_id == mp.id).order_by(MealPlanItem.date, MealPlanItem.time)) if mp else [])],
        "grocery": [{"itemId": g.grocery_item_id, "period": g.period, "qty": g.qty, "unit": g.unit, "haveIt": g.have_it}
                    for g in (db.scalars(select(GroceryListItem).where(GroceryListItem.grocery_list_id == gl.id)) if gl else [])],
    }


@router.get("")
def get_plan(auth: CurrentAuth, db: Db):
    keep_plan_current(db, auth.user.id)  # a new recovery stage or a changed health answer rebuilds the week first
    plan = plans.current_plan(db, auth.user.id)
    if plan is None:
        raise HTTPException(404, "no_plan_yet")
    return plan_out(db, plan)


@router.get("/why")
def get_why(auth: CurrentAuth, db: Db):
    """The "Why this plan" page: every decision in the current plan with the answers used, the rule, its source and
    the result (app/views/why.py)."""
    keep_plan_current(db, auth.user.id)
    plan = plans.current_plan(db, auth.user.id)
    if plan is None:
        raise HTTPException(404, "no_plan_yet")
    return why_out(db, plan)


def _plan_and_profile(db: Session, user_id: str) -> tuple[Plan, Profile]:
    plan = plans.current_plan(db, user_id)
    if plan is None:
        raise HTTPException(404, "no_plan_yet")
    return plan, db.scalar(select(Profile).where(Profile.user_id == user_id))


@router.get("/changes")
def get_changes(auth: CurrentAuth, db: Db):
    """The "What changed" card on Home: this plan against the last version the person saw (app/views/changes.py).
    The first time anyone asks, the plan they have now becomes the one they've seen (before it is brought up to date)."""
    plan, profile = _plan_and_profile(db, auth.user.id)
    if profile.plan_seen_version is None:
        profile.plan_seen_version = plan.version
    keep_plan_current(db, auth.user.id)
    plan = plans.current_plan(db, auth.user.id)
    out = changes_out(db, profile, plan)
    db.commit()
    return out


@router.post("/seen", status_code=204)
def plan_seen(body: PlanSeenIn, auth: CurrentAuth, db: Db):
    """"Got it": the version on the card has been seen (never one past the current plan, and never back)."""
    plan, profile = _plan_and_profile(db, auth.user.id)
    profile.plan_seen_version = max(profile.plan_seen_version or 0, min(body.version, plan.version))
    db.commit()


@router.post("")
def build_plan(auth: CurrentAuth, db: Db, background: BackgroundTasks):
    """Builds a new plan version from the saved questionnaire answers (409 until onboarding is complete)."""
    try:
        first = plans.current_plan(db, auth.user.id) is None
        plan = plans.regenerate_plan(db, auth.user.id, "onboarding" if first else "regenerate")
    except plans.NotReady as e:
        raise HTTPException(409, "onboarding_incomplete") from e
    db.commit()
    if ai.enabled():  # the plan's summary for "Why this plan", written after this answer is sent
        background.add_task(ai.after_plan, db.get_bind(), plan.id)
    return plan_out(db, plan)
