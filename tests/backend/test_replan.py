"""`npm run meals:replan` (app/replan.py): an existing plan's meals from today on are planned again with the current
catalogue and dials. Past days and eaten meals stay exactly as they were, and only the person's own plan changes."""

import datetime as dt
import re

import pytest
from sqlalchemy import select

from app.engine import parts
from app.engine.catalogue import foods_from_db, recipes_from_db
from app.engine.energy import kcal_of
from app.engine.rules import load_rules
from app.models import GroceryList, MealIngredientChange, MealPlanItem
from app.plans import current_plan
from app.replan import replan_from
from test_plans import catalogue, onboarded  # noqa: F401  (fixtures)

WEDNESDAY = dt.date(2026, 9, 30)  # the test clock's week runs Saturday 26 Sep → Friday 2 Oct


def _items(db, user_id: str) -> list[MealPlanItem]:
    db.expire_all()
    return list(db.scalars(select(MealPlanItem).where(MealPlanItem.user_id == user_id).order_by(MealPlanItem.date, MealPlanItem.time)))


def _age(db, user_id: str) -> None:
    """Make the plan look like one made before the rebuild: every meal's grams off target (half as much again)."""
    for i in _items(db, user_id):
        i.amounts = {f: round(g * 1.5, 1) for f, g in i.amounts.items()}
        i.kcal += 300
    db.commit()


def _snapshot(items: list[MealPlanItem]) -> dict[str, tuple]:
    return {i.id: (i.date, i.slot, i.recipe_id, dict(i.amounts), i.kcal, i.protein_g, i.eaten) for i in items}


@pytest.fixture
def aged(onboarded, db):
    onboarded.client.post("/api/plan")
    _age(db, onboarded.id)
    return onboarded


def test_replan_keeps_past_and_eaten_meals(aged, db):
    items = _items(db, aged.id)
    monday_breakfast = next(i for i in items if i.date == dt.date(2026, 9, 28) and i.slot == "breakfast")
    monday_breakfast.eaten = True
    thursday = next(i for i in items if i.date == dt.date(2026, 10, 1))
    db.add(MealIngredientChange(user_id=aged.id, meal_plan_item_id=thursday.id, group_id="g1", food_id=next(iter(thursday.amounts)),
                                reason="unavailable", scope="meal"))
    db.commit()
    before = _snapshot(_items(db, aged.id))
    lists_before = len(db.scalars(select(GroceryList.id).where(GroceryList.user_id == aged.id)).all())

    n = replan_from(db, aged.id, WEDNESDAY)
    db.commit()

    after_items = _items(db, aged.id)
    after = _snapshot(after_items)
    kept = {k: v for k, v in before.items() if v[0] < WEDNESDAY or v[6]}
    assert kept and all(after.get(k) == v for k, v in kept.items())  # same rows, same grams and numbers
    new = [i for i in after_items if i.date >= WEDNESDAY]
    assert n == len(new) == len([v for v in before.values() if v[0] >= WEDNESDAY])

    foods, recipes = foods_from_db(db), {r.id: r for r in recipes_from_db(db)}
    tol = load_rules()["nutrition"]["meals"]["calorie_tolerance_kcal"]
    plan = current_plan(db, aged.id)
    for i in new:
        r = recipes[i.recipe_id]
        d = parts.dials_of(r, i.amounts)
        (p_lo, p_hi), (c_lo, c_hi) = parts.dial_ranges(r)
        assert p_lo <= d.protein <= p_hi and c_lo <= d.carb <= c_hi, (i.recipe_id, d)
        sums = {k: sum(getattr(foods[f], k) * g / 100 for f, g in i.amounts.items()) for k in ("protein", "carbs", "fat")}
        assert abs(i.kcal - kcal_of(sums["protein"], sums["carbs"], sums["fat"])) <= len(i.amounts)
        assert i.planned_amounts is None
    for day in sorted({i.date for i in new}):
        meals = [i for i in new if i.date == day]
        assert abs(sum(i.kcal for i in meals) - plan.calories) <= tol + len(meals), day
    changes = db.scalars(select(MealIngredientChange).where(MealIngredientChange.user_id == aged.id)).all()
    assert changes == []  # the old day's ingredient changes went with its old meals
    lists_after = len(db.scalars(select(GroceryList.id).where(GroceryList.user_id == aged.id)).all())
    assert lists_after == lists_before + 1  # a new grocery list for the new meals (the clock is fixed, so count them)


def test_replan_is_per_user(aged, make_user, db):
    from test_onboarding import answer_all

    other = make_user()
    answer_all(other.client)
    assert other.client.post("/api/onboarding/complete").status_code == 200
    other.client.post("/api/plan")
    _age(db, other.id)
    theirs = _snapshot(_items(db, other.id))

    assert replan_from(db, aged.id, WEDNESDAY) > 0
    db.commit()
    assert _snapshot(_items(db, other.id)) == theirs


def test_replan_without_a_plan_does_nothing(make_user, catalogue, db):  # noqa: F811
    assert replan_from(db, make_user().id, WEDNESDAY) == 0


def test_the_script_replans_everyone_and_prints_nothing_personal(aged, SessionTest, monkeypatch, capsys):
    import importlib.util
    from pathlib import Path

    from app import clock as clock_module

    path = Path(__file__).resolve().parents[2] / "scripts" / "replan_meals.py"
    spec = importlib.util.spec_from_file_location("replan_meals", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "SessionLocal", SessionTest)
    monkeypatch.setattr(clock_module, "today", lambda: WEDNESDAY)

    assert mod.main() == 0
    out = capsys.readouterr().out
    assert re.fullmatch(r"[1-9]\d* meals replanned for 1 people", out.strip()), out
    assert aged.email not in out and aged.id not in out


def test_replan_a_plan_whose_week_has_passed_goes_by_weekday(aged, db):
    """A plan's week repeats until the next version (app/week.py), so two weeks later "from Wednesday" still means the
    plan's Wednesday to Friday."""
    before = _snapshot(_items(db, aged.id))
    n = replan_from(db, aged.id, WEDNESDAY + dt.timedelta(days=14))
    db.commit()
    after = _snapshot(_items(db, aged.id))
    assert n == len([v for v in before.values() if v[0] >= WEDNESDAY]) > 0
    assert all(after.get(k) == v for k, v in before.items() if v[0] < WEDNESDAY)


def test_replan_refreshes_why_this_plan(aged, db):
    """Review: the plan's meal reasons ("Why this plan") are the new planning's, not the old portions' (rule 6: every
    number keeps its reason)."""
    plan = current_plan(db, aged.id)
    plan.reasons = {**plan.reasons, "meals": [{"rule": "nutrition.meals.portions", "en": "old", "ar": "old", "source": ""}]}
    db.commit()
    replan_from(db, aged.id, WEDNESDAY)
    db.commit()
    db.expire_all()
    rules = [r["rule"] for r in current_plan(db, aged.id).reasons["meals"]]
    assert "nutrition.energy" in rules and "nutrition.meal_parts" in rules and "nutrition.meals" in rules
    assert not any(r.get("en") == "old" for r in current_plan(db, aged.id).reasons["meals"])


def test_replan_keeps_a_later_eaten_meal_and_past_ingredient_changes(aged, db):
    """Review focus 5, the cases the first test missed: a meal already eaten on a later day stays (and its slot isn't
    planned twice), and an ingredient change on a past day survives with its meal."""
    items = _items(db, aged.id)
    thursday = next(i for i in items if i.date == dt.date(2026, 10, 1) and i.slot == "breakfast")
    thursday.eaten = True
    monday = next(i for i in items if i.date == dt.date(2026, 9, 28) and i.slot == "lunch")
    db.add(MealIngredientChange(user_id=aged.id, meal_plan_item_id=monday.id, group_id="past", food_id=next(iter(monday.amounts)),
                                reason="unavailable", scope="meal"))
    db.commit()
    kept = _snapshot([thursday, monday])

    replan_from(db, aged.id, WEDNESDAY)
    db.commit()
    after = _items(db, aged.id)
    assert {k: v for k, v in _snapshot(after).items() if k in kept} == kept
    assert len([i for i in after if i.date == thursday.date and i.slot == "breakfast"]) == 1
    left = db.scalars(select(MealIngredientChange).where(MealIngredientChange.user_id == aged.id)).all()
    assert [(c.meal_plan_item_id, c.group_id) for c in left] == [(monday.id, "past")]
