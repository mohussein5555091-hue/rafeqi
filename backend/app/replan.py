"""Planning a person's meals again from today on, with the current catalogue and engine (`npm run meals:replan`).

Used after the meal catalogue or the meal planner changes, so plans made before it don't wait for next week.
Past days and meals already marked eaten stay exactly as they were. The targets are the ones stored on the current plan
(no new plan version: the calorie and macro targets on "Why this plan" don't change; its meal reasons are the new
planning's). The ingredient changes and day notes of the meals
planned again go with them, and the grocery list is made again."""

import datetime as dt

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.engine.catalogue import foods_from_db, recipes_from_db
from app.engine.meals import NoMealPlan, Targets, plan_week
from app.meal_changes import leave_out_disliked
from app.models import MealIngredientChange, MealPlan, MealPlanItem
from app.plans import current_plan, person_for, regenerate_grocery_list, week_start


def replan_from(db: Session, user_id: str, today: dt.date) -> int:
    """Plans the current plan's meals from today's weekday on that aren't eaten again. Returns how many were planned."""
    plan = current_plan(db, user_id)
    if plan is None:
        return 0
    mp = db.scalar(select(MealPlan).where(MealPlan.user_id == user_id, MealPlan.plan_id == plan.id)
                   .order_by(MealPlan.created_at.desc()))
    if mp is None:
        return 0
    # A plan's week repeats until the next version (app/week.py), so "from today" is from today's weekday in the plan's week.
    this_week = week_start(today)
    cut = mp.week_start if mp.week_start > this_week else mp.week_start + dt.timedelta(days=(today - this_week).days)
    old = list(db.scalars(select(MealPlanItem).where(MealPlanItem.user_id == user_id, MealPlanItem.meal_plan_id == mp.id,
                                                    MealPlanItem.date >= cut)))
    redo = [i for i in old if not i.eaten]
    if not redo:
        return 0
    eaten = {(i.date, i.slot) for i in old if i.eaten}

    person = person_for(db, user_id, start=mp.week_start)
    inputs = plan.inputs or {}
    targets = Targets(plan.calories, plan.protein_g, plan.carbs_g, plan.fat_g, inputs.get("fiber_min_g"))
    banned = frozenset((inputs.get("adjustments") or {}).get("banned_recipes") or ())
    recipes, foods = recipes_from_db(db), foods_from_db(db)
    try:
        week = plan_week(mp.week_start, person, targets, recipes, banned, foods=foods)
    except NoMealPlan:
        week = plan_week(mp.week_start, person, targets, recipes, foods=foods)
    # "Why this plan" explains the meals as they are now planned (rule 6: every number keeps its reason).
    plan.reasons = {**(plan.reasons or {}), "meals": [r.as_dict() for r in week.reasons]}

    ids = [i.id for i in redo]
    db.execute(delete(MealIngredientChange).where(MealIngredientChange.user_id == user_id,
                                                  MealIngredientChange.meal_plan_item_id.in_(ids)))
    db.execute(delete(MealPlanItem).where(MealPlanItem.user_id == user_id, MealPlanItem.id.in_(ids)))
    items = [MealPlanItem(user_id=user_id, meal_plan_id=mp.id, date=m.date, slot=m.slot, time=m.time, recipe_id=m.recipe_id,
                          amounts=m.amounts_dict, planned_amounts=None, kcal=m.kcal, protein_g=m.protein, carbs_g=m.carbs, fat_g=m.fat)
             for m in week.meals if m.date >= cut and (m.date, m.slot) not in eaten]
    db.add_all(items)
    days = {i.date.isoformat() for i in redo}
    mp.day_notes = {d: n for d, n in (mp.day_notes or {}).items() if d not in days}
    db.flush()
    leave_out_disliked(db, user_id, items, person.disliked_foods)
    regenerate_grocery_list(db, user_id, mp)
    db.flush()
    return len(items)
