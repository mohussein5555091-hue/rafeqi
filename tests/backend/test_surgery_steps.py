"""Surgery in the last 6 months: a date and the surgeon's OK, and limits that ease off in steps (safety.yaml surgery)."""

import datetime as dt
from dataclasses import replace

import pytest

from app import clock as clock_module
from app.engine.health import health_limits, surgery_step
from app.engine.nutrition import compute_targets
from app.engine.training import build_program
from app.engine.types import Health
from conftest import PASSWORD
from engine_fixtures import exercise_catalogue
from personas import PERSONAS
from test_onboarding import HEALTH, answer_all
from test_plans import catalogue  # noqa: F401 (a fixture)

TODAY = dt.date(2026, 9, 28)
MAN = PERSONAS["shoulder_man"][1]


def ago(weeks: int) -> dt.date:
    return TODAY - dt.timedelta(weeks=weeks)


@pytest.mark.parametrize("weeks, cleared, step", [
    (4, False, None), (4, True, None), (5, True, None),       # under 6 weeks: full protection, cleared or not
    (6, True, "easing"), (11, True, "easing"), (8, False, None), (20, False, None),
    (12, True, "done"), (26, False, "done"), (40, True, "done"),
])
def test_the_step_follows_the_weeks_and_the_surgeon(weeks, cleared, step):
    assert surgery_step(ago(weeks), cleared, TODAY) == step


def test_no_date_keeps_the_full_protection():
    assert surgery_step(None, True, TODAY) is None


def with_step(step, **health):
    return replace(MAN, health=Health(recent_surgery=True, surgery_step=step, **health))


def test_the_limits_get_lighter_step_by_step():
    full, easing = health_limits(with_step(None)), health_limits(with_step("easing"))
    assert (full["max_deficit_pct"], easing["max_deficit_pct"]) == (15, 20)
    assert full["training"]["load_factor"] < easing["training"]["load_factor"] < 1
    assert health_limits(with_step("done")) is None and not with_step("done").conservative
    assert health_limits(MAN) is None


def test_another_health_answer_keeps_the_full_limits():
    p = with_step("done", diabetes=True)
    assert p.conservative and health_limits(p)["max_deficit_pct"] == 15
    assert health_limits(with_step("easing", heart_condition=True))["max_deficit_pct"] == 15


def test_calories_and_weights_use_the_step():
    kcal = {s: compute_targets(replace(with_step(s), pace="faster", weight_kg=110), today=TODAY).calories for s in (None, "easing", "done")}
    normal = compute_targets(replace(MAN, pace="faster", weight_kg=110), today=TODAY).calories
    assert kcal[None] > kcal["easing"] >= kcal["done"] == normal

    def loads(p):
        return [e.load_factor for d in build_program(p, exercise_catalogue()).days for e in d.exercises]
    full, easing, done, plain = (sum(loads(p)) for p in (with_step(None), with_step("easing"), with_step("done"), MAN))
    assert full < easing < done == plain


def test_easing_says_so_in_both_languages():
    line = next(r for r in compute_targets(with_step("easing"), today=TODAY).reasons["calories"] if r.rule == "safety.surgery")
    assert "20%" in line.en and "20%" in line.ar


def surgery(**kw):
    return HEALTH | {"recentSurgery": True} | kw


def test_the_health_step_keeps_the_date_and_the_answer(make_user, catalogue):
    c = make_user().client
    s = answer_all(c, health=surgery(surgeryDate="2026-08-01", surgeryCleared=True))
    assert (s["health"]["surgeryDate"], s["health"]["surgeryCleared"]) == ("2026-08-01", True)
    s = c.put("/api/onboarding/health", json=HEALTH | {"surgeryDate": "2026-08-01", "surgeryCleared": True}).json()
    assert (s["health"]["surgeryDate"], s["health"]["surgeryCleared"]) == (None, False)  # no surgery: nothing to keep


@pytest.mark.parametrize("day", ["2026-10-05", "2025-01-01"])
def test_the_date_is_in_the_last_year_and_not_in_the_future(make_user, day):
    assert make_user().client.put("/api/onboarding/health", json=surgery(surgeryDate=day)).status_code == 422


def test_the_plan_eases_off_by_itself_as_the_weeks_pass(make_user, catalogue, clock):
    u = make_user()
    c = u.client
    answer_all(c, health=surgery(surgeryDate="2026-08-24", surgeryCleared=True))  # 5 weeks before the test's today
    c.post("/api/onboarding/complete")
    first = c.post("/api/plan").json()
    assert first["conservative"] is True and c.get("/api/onboarding").json()["conservative"] is True
    clock.advance(weeks=1)
    easing = c.get("/api/plan").json()
    assert easing["version"] > first["version"] and any(r["rule"] == "safety.surgery" for r in easing["reasons"]["calories"])
    clock.advance(weeks=6)
    c.post("/api/auth/login", json={"email": u.email, "password": PASSWORD})  # the session has expired by then
    done = c.get("/api/plan").json()
    assert done["conservative"] is False and done["calories"] <= easing["calories"]
    assert c.get("/api/onboarding").json()["conservative"] is False
    assert clock_module.today() >= dt.date(2026, 11, 15)


def test_people_who_answered_before_the_question_keep_their_plan(make_user, catalogue):
    c = make_user().client
    answer_all(c, health=surgery())
    c.post("/api/onboarding/complete")
    v = c.post("/api/plan").json()["version"]
    assert c.get("/api/plan").json()["version"] == v  # no date: the full protection, and no rebuild
