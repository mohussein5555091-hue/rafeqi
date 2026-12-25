""""I ate something else": the common dishes (data/catalogue/quick_meals.yaml), and the log of what was eaten instead of a
planned meal, or skipped. The plan never moves because of it; the weekly review counts it (followed_pct)."""

import datetime as dt
from functools import lru_cache

import yaml
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import clock
from app.config import get_settings
from app.engine.catalogue import foods_from_db
from app.engine.parts import macros
from app.engine.types import FoodInfo
from app.models import MealLog, MealPlan, MealPlanItem, Plan

SKIPPED = "skipped"
SIZES = ("small", "medium", "large")


@lru_cache
def quick_meals() -> dict:
    return yaml.safe_load((get_settings().catalogue_dir / "quick_meals.yaml").read_text(encoding="utf-8"))


def dish(dish_id: str) -> dict | None:
    return next((q for q in quick_meals()["quick_meals"] if q["id"] == dish_id), None)


def numbers(q: dict, size: str, foods: dict[str, FoodInfo]) -> dict[str, int]:
    """One portion's calories (to the nearest 10: it's an estimate) and grams of protein, carbs and fat."""
    times = quick_meals()["sizes"][size]
    m = macros({f: g * times for f, g in q["foods"].items()}, foods)
    return {"kcal": round(m["kcal"] / 10) * 10, "proteinG": round(m["protein"]), "carbsG": round(m["carbs"]), "fatG": round(m["fat"])}


def quick_meals_out(db: Session) -> list[dict]:
    foods = foods_from_db(db)
    return [{"id": q["id"], "name": q["name"], "sizes": {s: numbers(q, s, foods) for s in SIZES}} for q in quick_meals()["quick_meals"]]


def positions(items: list[MealPlanItem]) -> dict[str, tuple[str, int]]:
    """{meal id: (meal time, its place among that time's meals)} for one day's meals in order: two snacks are 0 and 1."""
    seen: dict[str, int] = {}
    out = {}
    for i in items:
        out[i.id] = (i.slot, seen.get(i.slot, 0))
        seen[i.slot] = seen.get(i.slot, 0) + 1
    return out


def logs_on(db: Session, user_id: str, day: dt.date) -> dict[tuple[str, int], MealLog]:
    return {(x.slot, x.position): x for x in db.scalars(select(MealLog).where(MealLog.user_id == user_id, MealLog.date == day))}


def log_out(x: MealLog) -> dict:
    """What a meal card shows. A dish that left the list keeps its numbers, without a name."""
    q = dish(x.ate)
    return {"id": x.ate, "size": x.size, "name": q["name"] if q else None, "kcal": x.kcal, "proteinG": x.protein_g, "carbsG": x.carbs_g,
            "fatG": x.fat_g}


def save_log(db: Session, user_id: str, day: dt.date, slot: str, position: int, ate: str, size: str | None) -> None:
    """Logs it (a new answer replaces the one before). The caller has checked the meal, the dish and the size."""
    n = {"kcal": 0, "proteinG": 0, "carbsG": 0, "fatG": 0} if ate == SKIPPED else numbers(dish(ate), size, foods_from_db(db))
    row = logs_on(db, user_id, day).get((slot, position))
    if row is None:
        row = MealLog(user_id=user_id, date=day, slot=slot, position=position)
        db.add(row)
    row.ate, row.size, row.logged_at = ate, None if ate == SKIPPED else size, clock.now()
    row.kcal, row.protein_g, row.carbs_g, row.fat_g = n["kcal"], n["proteinG"], n["carbsG"], n["fatG"]
    db.flush()


def followed_pct(db: Session, user_id: str, plan: Plan, start: dt.date) -> int | None:
    """The share of the week's planned meals that weren't logged as something else or skipped; None with nothing logged
    (the person's own answer in the check-in counts then)."""
    other = db.scalar(select(func.count()).select_from(MealLog).where(
        MealLog.user_id == user_id, MealLog.date >= start, MealLog.date < start + dt.timedelta(days=7)))
    meals = db.scalar(select(func.count()).select_from(MealPlanItem).join(MealPlan, MealPlan.id == MealPlanItem.meal_plan_id)
                      .where(MealPlan.plan_id == plan.id, MealPlanItem.user_id == user_id))
    return round(100 * max(0, meals - other) / meals) if other and meals else None
