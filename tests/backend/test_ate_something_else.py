""""I ate something else" (spec 2026-12-25-five-enhancements-design.md, 5): log a common dish or "skipped" for a meal of
today or earlier this week. The plan doesn't move, and the weekly review counts the meals that weren't the plan's."""

import datetime as dt

import pytest
import yaml
from sqlalchemy import select

from app.config import DATA_DIR
from app.engine.energy import kcal_of
from app.food_catalogue import FORBIDDEN_KEYS
from app.models import MealLog, MealPlanItem, Plan, WeeklyReview
from app.plans import followed_pct
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)

FILE = DATA_DIR / "catalogue" / "quick_meals.yaml"


@pytest.fixture
def planned(onboarded):  # noqa: F811
    assert onboarded.client.post("/api/plan").status_code == 200
    return onboarded


def today(c):
    return c.get("/api/meals/day/today").json()


def log(c, day, slot="lunch", ate="koshary", size="medium", position=0):
    return c.put(f"/api/meals/log/{day}/{slot}/{position}", json={"ate": ate, "size": size})


def meal(day, slot="lunch"):
    return next(m for m in day["meals"] if m["slot"] == slot)


# ── The list of dishes ──

def test_every_dish_is_made_of_known_foods_and_named_in_both_languages():
    d = yaml.safe_load(FILE.read_text(encoding="utf-8"))
    foods = {f["id"] for f in yaml.safe_load((FILE.parent / "foods.yaml").read_text(encoding="utf-8"))["foods"]}
    ids = [q["id"] for q in d["quick_meals"]]
    assert len(ids) == len(set(ids)) and 10 <= len(ids) <= 16 and "skipped" not in ids and d["source"]
    assert d["sizes"]["small"] < d["sizes"]["medium"] == 1 < d["sizes"]["large"]
    for q in d["quick_meals"]:
        assert q["name"]["en"] and q["name"]["ar"] and len(q["id"]) <= 40, q["id"]
        assert set(q["foods"]) <= foods and all(g > 0 for g in q["foods"].values()), q["id"]
        assert not FORBIDDEN_KEYS & set(q)


def test_the_list_has_three_sizes_with_sensible_numbers(planned):
    dishes = planned.client.get("/api/meals/quick").json()
    assert {"id", "name", "sizes"} == set(dishes[0])
    for q in dishes:
        s, m, l = (q["sizes"][k] for k in ("small", "medium", "large"))
        assert s["kcal"] < m["kcal"] < l["kcal"] and 100 <= m["kcal"] <= 1100, q["id"]
        for x in (s, m, l):
            assert x["kcal"] % 10 == 0  # "about": never a false exactness
            assert abs(x["kcal"] - kcal_of(x["proteinG"], x["carbsG"], x["fatG"])) <= 15


# ── Logging it ──

def test_logging_a_dish_shows_it_on_the_meal_and_in_what_was_eaten(planned):
    c = planned.client
    before = today(c)
    assert before["canLog"] is True and "eaten" not in before and "ate" not in meal(before)
    after = log(c, before["date"], size="large").json()
    dish = next(q for q in c.get("/api/meals/quick").json() if q["id"] == "koshary")
    ate = meal(after)["ate"]
    assert (ate["id"], ate["size"], ate["name"], ate["kcal"]) == ("koshary", "large", dish["name"], dish["sizes"]["large"]["kcal"])
    assert after["eaten"]["kcal"] == before["totals"]["kcal"] - meal(before)["kcal"] + ate["kcal"]
    assert after["eaten"]["proteinG"] == before["totals"]["proteinG"] - meal(before)["proteinG"] + ate["proteinG"]
    # The plan itself doesn't move: no making up for it.
    assert after["totals"] == before["totals"] and [m["id"] for m in after["meals"]] == [m["id"] for m in before["meals"]]


def test_skipped_counts_as_nothing(planned):
    c = planned.client
    before = today(c)
    after = log(c, before["date"], ate="skipped", size=None).json()
    assert meal(after)["ate"]["id"] == "skipped" and meal(after)["ate"]["kcal"] == 0
    assert after["eaten"]["kcal"] == before["totals"]["kcal"] - meal(before)["kcal"]


def test_logging_again_replaces_it_and_undo_removes_it(planned, db):
    c = planned.client
    day = today(c)["date"]
    log(c, day)
    log(c, day, ate="pizza", size="small")
    assert meal(today(c))["ate"]["id"] == "pizza"
    assert len(list(db.scalars(select(MealLog).where(MealLog.user_id == planned.id)))) == 1
    back = c.delete(f"/api/meals/log/{day}/lunch/0")
    assert back.status_code == 200 and "ate" not in meal(back.json()) and "eaten" not in back.json()
    assert c.delete(f"/api/meals/log/{day}/lunch/0").status_code == 200  # nothing there: still fine


def test_the_log_survives_a_new_plan_and_does_not_repeat_next_week(planned, clock):
    c = planned.client
    day = today(c)["date"]
    log(c, day)
    assert c.post("/api/plan").status_code == 200
    assert meal(today(c))["ate"]["id"] == "koshary"
    clock.advance(days=7)
    again = today(c)
    assert again["date"] != day and "ate" not in meal(again)


def test_only_real_meals_up_to_today(planned):
    c = planned.client
    day = dt.date.fromisoformat(today(c)["date"])
    week = [dt.date.fromisoformat(d["date"]) for d in c.get("/api/meals/week").json()]
    later = next(d for d in week if d > day)
    assert c.get(f"/api/meals/day/{later}").json()["canLog"] is False
    assert log(c, later).status_code == 422
    assert log(c, week[0] - dt.timedelta(days=1)).status_code == 404
    assert log(c, "someday").status_code == 404
    assert log(c, day, slot="suhoor").status_code == 404 and log(c, day, position=3).status_code == 404
    assert log(c, day, ate="caviar").status_code == 422
    assert log(c, day, size=None).status_code == 422  # a dish needs a size
    assert log(c, day, ate="skipped", size="small").status_code == 200  # the size is left out


# ── The weekly review ──

def test_the_share_of_meals_followed(planned, db):
    c = planned.client
    plan = db.scalar(select(Plan).where(Plan.user_id == planned.id))
    day = dt.date.fromisoformat(today(c)["date"])
    start = dt.date.fromisoformat(c.get("/api/meals/week").json()[0]["date"])
    meals = len(list(db.scalars(select(MealPlanItem).where(MealPlanItem.user_id == planned.id))))
    assert followed_pct(db, planned.id, plan, start) is None  # nothing logged: only the person's own answer counts
    log(c, day)
    log(c, day, slot="dinner", ate="skipped", size=None)
    db.expire_all()
    assert followed_pct(db, planned.id, plan, start) == round(100 * (meals - 2) / meals)
    assert followed_pct(db, planned.id, plan, start + dt.timedelta(days=7)) is None


def test_a_week_of_other_food_never_cuts_the_calories(planned, db, clock, monkeypatch):
    """They answer 100%, but half the meals were logged as something else: the review works with the lower number."""
    from app import plans
    from test_screens_api import checkin_body

    seen = {}
    real = plans.review_week
    monkeypatch.setattr(plans, "review_week", lambda inp, cat: seen.update(inp.answers) or real(inp, cat))
    monkeypatch.setattr(plans, "followed_pct", lambda *a: 54)
    clock.advance(days=3)
    _, body = checkin_body(planned.client, nutrition={"adherencePct": 100, "hunger": 3, "mealsToChange": [], "moreOf": [], "lessOf": []})
    assert planned.client.post("/api/checkins", json=body).status_code in (200, 201)
    assert seen["adherence_pct"] == 54
    assert db.scalar(select(WeeklyReview).where(WeeklyReview.user_id == planned.id)) is not None


def test_someone_elses_log_is_never_shown(planned, make_user, db):
    c = planned.client
    day = today(c)["date"]
    log(c, day)
    other = make_user()
    db.add(MealLog(user_id=other.id, date=dt.date.fromisoformat(day), slot="dinner", ate="pizza", size="small", kcal=1, protein_g=1, carbs_g=1, fat_g=1))
    db.commit()
    assert "ate" not in meal(today(c), "dinner")
