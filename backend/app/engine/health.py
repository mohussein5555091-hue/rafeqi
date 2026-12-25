"""Which health limits apply (data/rules/safety.yaml `conservative` and `surgery`).

Any "yes" in the health check gives the full limits. A surgery is the exception: once the surgeon has cleared the person
its limits ease off with the weeks, and stop. The step is worked out from the date when the plan is built, so a plan
is rebuilt when the step changes (app/plans.py ensure_safety_current)."""

import datetime as dt

from app.engine.rules import load_rules
from app.engine.types import Person


def surgery_step(on: dt.date | None, cleared: bool, today: dt.date) -> str | None:
    """None (full protection) | "easing" | "done" (the surgery no longer counts)."""
    if on is None:
        return None
    r, weeks = load_rules()["safety"]["surgery"], (today - on).days / 7
    if weeks >= r["end_weeks"] or (cleared and weeks >= r["done_weeks"]):
        return "done"
    return "easing" if cleared and weeks >= r["protect_weeks"] else None


def easing_only(p: Person) -> bool:
    """The surgery is the only "yes" left, and its limits have eased."""
    return p.health.yes() == ["recent_surgery"] and p.health.surgery_step == "easing"


def health_limits(p: Person) -> dict | None:
    """max_deficit_pct, max_surplus_kcal and training {rpe_minus, load_factor, extra_rest_sec}; None without limits."""
    if not p.conservative:
        return None
    s = load_rules()["safety"]
    return s["surgery"]["easing"] if easing_only(p) else s["conservative"]
