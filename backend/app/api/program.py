"""Choose your split: the person picks one of the book programs in Profile → "Your program" (or goes back to Rafeqi's pick).

The choice is saved on the profile with the day it was made and takes effect from next week (plans.choice_in_force), so this
week's sessions never change under them. Choosing a program also moves the training days to the closest the program offers.
"""

from dataclasses import replace

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.api.deps import CurrentAuth, Db
from app.api.training import not_nutrition_only
from app.engine.rules import load_rules, load_templates
from app.engine.training import choice_starts, choose_template, closest_days, program_advice, typical_session_minutes
from app.engine.types import Person
from app.models import Profile, TrainingProgram
from app.plans import NotReady, choice_in_force, choice_pending, current_plan, person_for, week_start
from app.schemas.account import ProgramChoiceIn

router = APIRouter(prefix="/api/me/program", tags=["me"])


def _offered(person: Person) -> list[dict]:
    """The programs made for where the person trains (all of them if none is), the shortest first."""
    templates = load_templates()
    fits = [t for t in templates if person.location in t["locations"]] or list(templates)
    return sorted(fits, key=lambda t: (min(t["days_per_week"]), max(t["days_per_week"]), t["id"]))


def _day_names(template: dict, days: int) -> list[dict]:
    by_key = {d["key"]: d["name"] for d in template["days"]}
    return [by_key[k] for k in template["rotation"][str(days)]]


def program_state(db: Session, user_id: str) -> dict:
    profile = db.get(Profile, user_id)
    try:
        person = person_for(db, user_id)
    except NotReady:
        raise HTTPException(409, "onboarding_incomplete")
    start = week_start(clock.today())
    styles = load_rules()["training"]["template_choice"].get("styles") or {}
    in_force, _ = choice_in_force(profile, start)
    plan = current_plan(db, user_id)
    tp = db.scalar(select(TrainingProgram).where(TrainingProgram.plan_id == plan.id)) if plan else None
    auto = choose_template(replace(person, program_choice=None, program_choice_on=None))[0]
    out = {
        # What the plan follows this week (None before the first plan or in a mode without training).
        "current": tp and {"templateId": tp.template_id, "name": {"en": tp.name_en, "ar": tp.name_ar}, "daysPerWeek": tp.days_per_week},
        "choice": in_force,  # the program chosen and in force this week; null = Rafeqi's pick
        "automatic": {"id": auto["id"], "name": auto["name"]},
        "daysPerWeek": person.days_per_week,  # the days they train now
        "nextWeek": choice_starts(clock.today()).isoformat(),  # the Saturday a choice made today starts
        "pending": None,
        "programs": [{
            "id": t["id"], "name": t["name"], "days": sorted(t["days_per_week"]), "daysPerWeek": closest_days(t, person.days_per_week),
            "sessionMinutes": typical_session_minutes(t), "style": styles.get(t["id"]), "advice": program_advice(person, t),
        } for t in _offered(person)],
    }
    if choice_pending(profile, start):
        nxt = next((t for t in load_templates() if t["id"] == profile.program_choice), None) if profile.program_choice else auto
        if nxt is not None:
            days = closest_days(nxt, person.days_per_week)
            out["pending"] = {"programId": profile.program_choice, "name": nxt["name"], "from": choice_starts(profile.program_choice_since).isoformat(),
                              "daysPerWeek": days, "dayNames": _day_names(nxt, days)}
    return out


@router.get("")
def get_program(auth: CurrentAuth, db: Db):
    """The programs to choose from, what the plan follows now and any choice waiting for next week."""
    not_nutrition_only(db, auth.user.id)  # nutrition only has no program to choose
    return program_state(db, auth.user.id)


@router.put("")
def choose_program(body: ProgramChoiceIn, auth: CurrentAuth, db: Db):
    """Saves the choice (from next week) and moves the training days to the closest the program offers. null = back to
    Rafeqi's pick (the days stay). Choosing what is already chosen changes nothing."""
    not_nutrition_only(db, auth.user.id)
    profile = db.get(Profile, auth.user.id)
    if profile is None or profile.completed_at is None:
        raise HTTPException(409, "onboarding_incomplete")
    template = None
    if body.program_id is not None:
        person = person_for(db, auth.user.id)
        template = next((t for t in _offered(person) if t["id"] == body.program_id), None)
        if template is None:
            raise HTTPException(422, {"error": "unknown_program", "programId": body.program_id})
    if body.program_id != profile.program_choice:
        profile.program_choice, profile.program_choice_since = body.program_id, clock.today()
        if template is not None:
            profile.days_per_week = closest_days(template, profile.days_per_week)
        db.commit()
    return program_state(db, auth.user.id)
