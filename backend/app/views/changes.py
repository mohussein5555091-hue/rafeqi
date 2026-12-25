"""The "What changed" card on Home: the current plan against the last version the person saw (profiles.plan_seen_version).
Built only from what the versions stored: their numbers, reasons and answers. Never from an LLM."""

from dataclasses import fields
from types import SimpleNamespace

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.engine.health import health_limits
from app.engine.rules import load_rules
from app.engine.types import Health
from app.models import MealPlan, MealPlanItem, Plan, Profile
from app.plans import CALORIE_ANSWERS, answer_changed

MEAL_ANSWERS = ("monthly_amounts", "meal_variety", "meals_per_day", "cooking_minutes", "dislikes", "allergies", "fasting")
MIN_PROTEIN_G = 5  # a smaller change is rounding, not news


def _person(plan: Plan) -> dict:
    return (plan.inputs or {}).get("person") or {}


def _changed(keys: tuple[str, ...], before: Plan, after: Plan) -> list[str]:
    return [k for k in keys if answer_changed(_person(before).get(k), _person(after).get(k), k)]


def _loads(plan: Plan) -> str:
    """How careful the training is: careful | easing (after a surgery) | normal."""
    saved, known = _person(plan).get("health") or {}, {f.name for f in fields(Health)}
    health = Health(**{k: v for k, v in saved.items() if k in known})
    limits = health_limits(SimpleNamespace(health=health, conservative=bool(health.yes())))
    if limits is None:
        return "normal"
    return "easing" if limits is load_rules()["safety"]["surgery"]["easing"] else "careful"


def _new_reason(before: Plan, after: Plan) -> dict | None:
    """The first calorie reason whose rule wasn't in the version before ("Kept conservative because…")."""
    old = {r["rule"] for r in (before.reasons or {}).get("calories", [])}
    r = next((r for r in (after.reasons or {}).get("calories", []) if r["rule"] not in old), None)
    return {"en": r["en"], "ar": r["ar"]} if r else None


def _has_meals(db: Session, plan: Plan) -> bool:
    return db.scalar(select(MealPlanItem.id).join(MealPlan, MealPlan.id == MealPlanItem.meal_plan_id)
                     .where(MealPlan.plan_id == plan.id, MealPlan.user_id == plan.user_id).limit(1)) is not None


def compare(db: Session, before: Plan, after: Plan) -> list[dict]:
    out: list[dict] = []
    answers = _changed((*CALORIE_ANSWERS, "weight_kg"), before, after)
    if before.calories != after.calories:
        line = {"kind": "calories", "from": before.calories, "to": after.calories, "because": answers}
        if why := _new_reason(before, after):
            line["why"] = why
        out.append(line)
    if abs(before.protein_g - after.protein_g) >= MIN_PROTEIN_G:
        out.append({"kind": "protein", "from": before.protein_g, "to": after.protein_g, "because": answers})
    trains = all(_person(p).get("plan_mode", "full") == "full" for p in (before, after))
    if trains and _loads(before) != _loads(after):
        out.append({"kind": "training", "to": _loads(after), "because": ["health"]})
    food = _changed(MEAL_ANSWERS, before, after)
    if food and _has_meals(db, after):
        out.append({"kind": "meals", "because": food})
    return out


def baseline(db: Session, profile: Profile, current: Plan) -> Plan | None:
    """The version to compare with: the last one seen, or the last weekly review's (its own page told everything so far)."""
    review = db.scalar(select(Plan.version).where(Plan.user_id == current.user_id, Plan.trigger == "checkin").order_by(Plan.version.desc()).limit(1))
    version = max(profile.plan_seen_version or 0, review or 0)
    return db.scalar(select(Plan).where(Plan.user_id == current.user_id, Plan.version == version))


def changes_out(db: Session, profile: Profile, current: Plan) -> dict:
    """{"version", "changes"}: no changes when the current plan is the one they've seen."""
    before = baseline(db, profile, current)
    same = before is None or before.id == current.id
    return {"version": current.version, "changes": [] if same else compare(db, before, current)}
