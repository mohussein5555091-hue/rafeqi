"""This week, as the screens show it.

A plan version holds one week of sessions and meals. That week repeats until the next version (the weekly review or
"regenerate my plan"), so a date is matched to the plan by its weekday: Saturday's sessions and meals are the plan's
Saturday, whichever week it is. Weeks run Saturday to Friday (the Egyptian week).

The real programs change every week (data/programs/*.json `weeks`): when a new program week starts and the current
plan was built for an earlier one, the first screen that asks for "this week" builds the new week's sessions as a new
plan version, keeping the meals, calories and the weekly reviews' changes (plans.rebuild_plan, trigger "newWeek").
Recovery mode works the same way: on the surgery date, or when the plan was built for another recovery stage or hold,
the first screen that asks rebuilds the current week (plans.ensure_recovery_current, trigger "recovery"), and so do
changed health answers or a safety limit the plan breaks (plans.ensure_safety_current, trigger "health").
Nutrition only: the plan has no program, so `Week.program` is None, there are no sessions, and the week number counts
the weeks since the first plan.
"""

import datetime as dt
import logging
from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import clock
from app.models import MealPlan, Plan, ProgramDay, Profile, TrainingProgram, WorkoutMove
from sqlalchemy.exc import IntegrityError

from app.engine.meals import NoMealPlan
from app.engine.rules import deload_in_tables, template_by_id
from app.plans import choice_in_force, choice_pending, current_plan, ensure_recovery_current, ensure_safety_current, program_origin, rebuild_plan, week_start

log = logging.getLogger(__name__)

WEEKDAYS = ("sat", "sun", "mon", "tue", "wed", "thu", "fri")
# The weekly check-in opens this many days before the week ends (Friday): Thursday and Friday.
CHECKIN_OPENS_DAYS_BEFORE_END = 1


class NoPlan(Exception):
    """No plan yet (onboarding not finished, or the plan wasn't built)."""


def weekday_of(d: dt.date) -> str:
    return WEEKDAYS[(d - week_start(d)).days]


@dataclass
class Week:
    """The logged-in person's current plan, and this week's dates."""

    plan: Plan
    program: TrainingProgram | None  # None: nutrition only (no workout plan)
    days: list[ProgramDay]
    meal_plan: MealPlan
    today: dt.date
    start: dt.date  # Saturday
    number: int  # week of the program, 1…total_weeks (nutrition only: weeks since the first plan, from 1)
    moves: dict[str, dt.date] = field(default_factory=dict)  # program weekday → the date it was moved to this week

    @property
    def end(self) -> dt.date:
        return self.start + dt.timedelta(days=6)

    @property
    def dates(self) -> list[dt.date]:
        return [self.start + dt.timedelta(days=i) for i in range(7)]

    def planned_date_of(self, day: ProgramDay) -> dt.date:
        """The program's own day this week (before any move)."""
        return self.start + dt.timedelta(days=WEEKDAYS.index(day.weekday))

    def date_of(self, day: ProgramDay) -> dt.date:
        """The day the session happens this week: the program's day, or the day the person moved it to."""
        return self.moves.get(day.weekday) or self.planned_date_of(day)

    def day_on(self, d: dt.date) -> ProgramDay | None:
        return next((x for x in self.days if self.date_of(x) == d), None)

    def meal_date(self, d: dt.date) -> dt.date:
        """The date in the stored meal plan whose meals apply on `d` (same weekday)."""
        return self.meal_plan.week_start + dt.timedelta(days=(d - self.meal_plan.week_start).days % 7)

    def in_week(self, d: dt.date) -> bool:
        return self.start <= d <= self.end


def program_week_number(db: Session, user_id: str, start: dt.date, total_weeks: int) -> int:
    """Weeks since the first plan's program started (plan versions continue the count), 1…total_weeks, then from 1
    again: the books suggest running a program again once it's finished."""
    first = program_origin(db, user_id, start) or start
    return max(0, (start - first).days // 7) % total_weeks + 1


def nutrition_week_number(db: Session, user_id: str, start: dt.date) -> int:
    """Nutrition only: weeks since the first plan was built, from 1."""
    first = db.scalar(select(func.min(Plan.created_at)).where(Plan.user_id == user_id))
    return max(0, (start - week_start(first.date())).days // 7) + 1 if first else 1


def _needs_new_week(db: Session, user_id: str, plan: Plan, tp: TrainingProgram, number: int) -> bool:
    """A plan built for a program the person no longer follows this week (a chosen program, or "back to Rafeqi's pick",
    that has come into force), or a real program (one with its weeks written out) built for an earlier program week."""
    profile, today = db.get(Profile, user_id), clock.today()
    if not choice_pending(profile, week_start(today)) and (plan.inputs or {}).get("person", {}).get("program_choice") != choice_in_force(profile, week_start(today))[0]:
        return True
    if not deload_in_tables(template_by_id(tp.template_id)):
        return False
    built_for = program_week_number(db, user_id, week_start(plan.created_at.date()), tp.total_weeks)
    return built_for != number


def keep_plan_current(db: Session, user_id: str) -> None:
    """Rebuilds the current week before anything is shown or logged when it no longer fits the person: recovery mode's
    surgery date, stage or hold (plans.ensure_recovery_current), or their health answers and safety limits
    (plans.ensure_safety_current)."""
    for ensure in (lambda: ensure_recovery_current(db, user_id, clock.today()), lambda: ensure_safety_current(db, user_id)):
        try:
            if ensure():
                db.commit()
        except IntegrityError:  # another request just built it: use that version
            db.rollback()
        except NoMealPlan:  # nothing fits the new targets: keep the old plan on screen rather than no app at all
            db.rollback()
            log.warning("a plan could not be rebuilt for changed answers: no meals fit")


def this_week(db: Session, user_id: str, _rebuilt: bool = False) -> Week:
    if not _rebuilt:
        keep_plan_current(db, user_id)
    plan = current_plan(db, user_id)
    if plan is None:
        raise NoPlan
    tp = db.scalar(select(TrainingProgram).where(TrainingProgram.plan_id == plan.id, TrainingProgram.user_id == user_id))
    mp = db.scalar(select(MealPlan).where(MealPlan.plan_id == plan.id, MealPlan.user_id == user_id))
    if mp is None:
        raise NoPlan
    today = clock.today()
    start = week_start(today)
    if tp is None:  # nutrition only
        return Week(plan, None, [], mp, today, start, nutrition_week_number(db, user_id, start))
    days = list(db.scalars(select(ProgramDay).where(ProgramDay.program_id == tp.id).order_by(ProgramDay.day_index)))
    moves = {m.from_weekday: m.to_date for m in db.scalars(select(WorkoutMove).where(WorkoutMove.user_id == user_id,
                                                                                     WorkoutMove.week_start == start))}
    number = program_week_number(db, user_id, start, tp.total_weeks)
    if not _rebuilt and _needs_new_week(db, user_id, plan, tp, number):
        try:
            rebuild_plan(db, user_id, "newWeek")
            db.commit()
        except IntegrityError:  # another request just built it: use that version
            db.rollback()
        return this_week(db, user_id, _rebuilt=True)
    return Week(plan, tp, days, mp, today, start, number, moves)
