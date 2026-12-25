"""The "What changed" card on Home (spec 2026-12-25-five-enhancements-design.md, 4): what a rebuilt plan changed since the
version the person last saw, and why. Never for the first plan or after a weekly review (it has its own page)."""

import pytest
from sqlalchemy import select

from app.models import Plan, Profile
from test_onboarding import ABOUT, FOOD, HEALTH
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)


@pytest.fixture
def seen(onboarded):  # noqa: F811
    """Someone with a plan who has opened Home once."""
    c = onboarded.client
    assert c.post("/api/plan").status_code == 200
    assert changes(c) == []
    return onboarded


def changes(c):
    r = c.get("/api/plan/changes")
    assert r.status_code == 200, r.text
    return r.json()["changes"]


def by_kind(c):
    return {x["kind"]: x for x in changes(c)}


def test_the_first_plan_has_nothing_to_tell(seen):
    assert changes(seen.client) == []


def test_a_health_answer_that_raises_the_calories_says_so_and_why(seen):
    c = seen.client
    before = c.get("/api/plan").json()
    c.put("/api/onboarding/health", json=HEALTH | {"recentSurgery": True})
    got, after = by_kind(c), c.get("/api/plan").json()
    assert (got["calories"]["from"], got["calories"]["to"]) == (before["calories"], after["calories"])
    assert after["calories"] > before["calories"]
    assert got["calories"]["because"] == ["health"]
    assert "health answers" in got["calories"]["why"]["en"] and got["calories"]["why"]["ar"]
    assert got["training"]["to"] == "careful"


def test_got_it_hides_the_card_until_the_next_change(seen):
    c = seen.client
    c.put("/api/onboarding/health", json=HEALTH | {"diabetes": True})
    version = c.get("/api/plan/changes").json()["version"]
    assert changes(c)
    assert c.post("/api/plan/seen", json={"version": version}).status_code == 204
    assert changes(c) == []
    c.put("/api/onboarding/health", json=HEALTH)
    assert by_kind(c)["training"]["to"] == "normal"


def test_several_rebuilds_are_compared_with_the_last_version_seen(seen):
    c = seen.client
    start = c.get("/api/plan").json()["calories"]
    c.put("/api/onboarding/health", json=HEALTH | {"diabetes": True})
    c.get("/api/plan")
    c.put("/api/onboarding/health", json=HEALTH)
    c.get("/api/plan")
    assert changes(c) == []  # back to where it was
    low = c.get("/api/onboarding/calories").json()["options"][1]["calories"]
    c.put("/api/onboarding/calories", json={"calorieChoice": low, "doctorOk": False})
    got = by_kind(c)["calories"]
    assert (got["from"], got["to"], got["because"]) == (start, low, ["calorie_choice"])


def test_new_food_answers_say_the_meals_were_planned_again(seen):
    c = seen.client
    c.put("/api/onboarding/food", json=FOOD | {"mealVariety": "simple", "monthlyAmounts": {"chickenKg": 5}})
    c.post("/api/plan")
    got = by_kind(c)
    assert set(got) == {"meals"} and set(got["meals"]["because"]) == {"meal_variety", "monthly_amounts"}


def test_a_new_weight_is_named_as_the_reason(seen):
    c = seen.client
    c.put("/api/onboarding/about", json=ABOUT | {"weightKg": ABOUT["weightKg"] + 15})
    c.post("/api/plan")
    got = by_kind(c)
    assert "weight_kg" in got["calories"]["because"] and got["protein"]["to"] > got["protein"]["from"]


def test_a_rebuild_that_changes_nothing_shows_nothing(seen):
    seen.client.post("/api/plan")
    assert changes(seen.client) == []


def test_a_weekly_review_has_its_own_page(seen, db):
    """Whatever came before the review is told by it; only what changes after it is on the card."""
    c = seen.client
    c.put("/api/onboarding/health", json=HEALTH | {"diabetes": True})
    c.get("/api/plan")
    plan = db.scalar(select(Plan).where(Plan.user_id == seen.id, Plan.status == "active"))
    plan.trigger = "checkin"
    db.commit()
    assert changes(c) == []


def test_seen_never_goes_past_the_plan_or_back(seen, db):
    c = seen.client
    assert c.post("/api/plan/seen", json={"version": 99}).status_code == 204
    c.put("/api/onboarding/health", json=HEALTH | {"diabetes": True})
    assert changes(c)
    version = c.get("/api/plan/changes").json()["version"]
    c.post("/api/plan/seen", json={"version": version})
    c.post("/api/plan/seen", json={"version": 1})
    db.expire_all()
    assert db.scalar(select(Profile.plan_seen_version).where(Profile.user_id == seen.id)) == version


def test_no_plan_no_card(make_user):
    c = make_user().client
    assert c.get("/api/plan/changes").status_code == 404 and c.post("/api/plan/seen", json={"version": 1}).status_code == 404
