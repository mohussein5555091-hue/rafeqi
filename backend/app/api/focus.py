"""Muscle focus: one muscle to bring up on top of the program (engine/focus.py, training.yaml `focus`).

- GET /api/me/focus: the current focus and its block (6–8 weeks), and every muscle with whether it can be chosen now.
- PUT /api/me/focus {muscle}: starts a block today (or ends the focus with null) and rebuilds the plan (the meals stay).
  A beginner and an injured area are refused with the reason (422 focus_refused); a recovery stage only pauses it.
- Home suggests going back to normal or picking another muscle once the block has run its minimum length.
"""

from dataclasses import replace
from typing import Literal

from fastapi import APIRouter, HTTPException
from sqlalchemy.orm import Session

from app.api.training import not_nutrition_only
from app import clock
from app.api.deps import CurrentAuth, Db
from app.engine.focus import injured_area, muscle_options, refusal
from app.engine.rules import load_rules
from app.engine.types import Person
from app.models import Profile
from app.plans import NotReady, person_for, rebuild_plan
from app.schemas.base import ApiModel

router = APIRouter(prefix="/api/me/focus", tags=["focus"])


class FocusIn(ApiModel):
    muscle: Literal["shoulders", "chest", "back", "biceps", "triceps", "quads", "hamstrings", "glutes", "calves"] | None = None


def _why(person: Person, muscle: str, code: str) -> dict:
    """The refusal's wording (training.yaml focus.explain.refused), in both languages."""
    f = load_rules()["training"]["focus"]
    t = f["explain"]["refused"][code]
    values = {"muscle": f["muscles"][muscle]["name"]}
    if code == "injury":
        values["area"] = load_rules()["safety"]["region_names"][injured_area(person, muscle).region]
    if code == "ended":
        values["weeks"] = f["block_weeks"]["max"]
    return {lang: t[lang].format(**{k: v[lang] if isinstance(v, dict) else v for k, v in values.items()}) for lang in ("en", "ar")}


def _person(db: Session, user_id: str) -> Person:
    try:
        return person_for(db, user_id)
    except NotReady:
        raise HTTPException(409, "onboarding_incomplete") from None


def state(db: Session, user_id: str) -> dict:
    f = load_rules()["training"]["focus"]
    profile = db.get(Profile, user_id)
    person = _person(db, user_id)
    today = clock.today()
    weeks_done = max(0, (today - profile.focus_since).days // 7) if profile.focus_muscle and profile.focus_since else 0
    blocks = f["block_weeks"]
    options = []
    for mid, m in f["muscles"].items():
        why = refusal(person, mid)
        refused = why if why in ("beginner", "injury") else None
        options.append({"id": mid, "name": m["name"], "refused": refused, "why": _why(person, mid, refused) if refused else None})
    out = {"muscle": profile.focus_muscle, "since": profile.focus_since, "weeksDone": weeks_done, "blockWeeks": blocks,
           "level": person.experience, "status": "off", "options": options}
    if profile.focus_muscle:
        why = refusal(replace_focus(person, profile.focus_muscle, weeks_done), profile.focus_muscle)
        out["status"] = {"ended": "ended", "recovery": "paused", "injury": "refused", "beginner": "refused"}.get(why) or (
            "suggestEnd" if weeks_done >= blocks["min"] else "active")
        if why:
            out["why"] = _why(person, profile.focus_muscle, why)
    return out


def replace_focus(person: Person, muscle: str, weeks: int = 0) -> Person:
    return replace(person, focus_muscle=muscle, focus_week=weeks)


@router.get("")
def get_focus(auth: CurrentAuth, db: Db):
    not_nutrition_only(db, auth.user.id)  # nutrition only has no program to focus
    return state(db, auth.user.id)


@router.put("")
def set_focus(body: FocusIn, auth: CurrentAuth, db: Db):
    """Starts a block on this muscle today, or ends the focus (muscle null). The plan is rebuilt around it."""
    not_nutrition_only(db, auth.user.id)
    person = _person(db, auth.user.id)
    profile = db.get(Profile, auth.user.id)
    if body.muscle is not None:
        if body.muscle not in muscle_options():
            raise HTTPException(422, {"error": "unknown_muscle"})
        why = refusal(replace_focus(person, body.muscle), body.muscle)
        if why in ("beginner", "injury"):
            raise HTTPException(422, {"error": "focus_refused", "reason": why, "message": _why(person, body.muscle, why)})
    profile.focus_muscle, profile.focus_since = body.muscle, (clock.today() if body.muscle else None)
    db.flush()
    rebuild_plan(db, auth.user.id, "focus")
    db.commit()
    return state(db, auth.user.id)

