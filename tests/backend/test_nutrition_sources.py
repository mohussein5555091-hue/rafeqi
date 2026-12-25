"""The owner's decisions on the external nutrition sources (data/REVIEW.md Part S, 2026-11-30).

- S2 pregnancy stage and S5 kidney disease: new health answers, saved by the onboarding health step.
- S7 Ramadan with diabetes: its own warning in the plan, and a water tip on Ramadan days.
- S11 `sources`: the published checks behind a rule, validated by the rule loader and shown on "Why this plan" (matches
  and ranges only; a source that differs stays in the review file).
The numbers themselves (S1, S3, S4, S6, S8, S9) are tested in test_engine_nutrition.py.
"""

import datetime as dt

import pytest

from app import clock
from app.engine.meals import Targets, plan_week
from app.engine.nutrition import compute_targets
from app.engine.rules import FILES, _check_external_sources, load_rules
from app.engine.types import Health, Person
from app.views.why import checked_against, rule_section, source_out
from test_engine_meals import FOODS, RECIPES
from test_onboarding import HEALTH, answer_all
from test_plans import catalogue  # noqa: F401 (fixture)


def good_source(**kw) -> dict:
    return {"title": "Scientific Opinion on Dietary Reference Values for energy", "org": "EFSA NDA Panel", "year": 2013,
            "doi": "10.2903/j.efsa.2013.3005", "quote": {"en": "One sentence.", "ar": "جملة واحدة."}, "supports": "exact"} | kw


# ── S11: the rule loader checks every `sources` entry ──

def test_a_good_source_list_passes():
    assert _check_external_sources("x", {"sources": [good_source(), good_source(doi=None, url="https://www.who.int/x",
                                                                                   supports="range", for_=None)]}) == []


@pytest.mark.parametrize("bad, problem", [
    ({"title": ""}, "needs a title, org and year"),
    ({"year": "2013"}, "needs a title, org and year"),
    ({"doi": None}, "a doi or a url"),
    ({"url": "https://doi.org/x"}, "a doi or a url"),  # both
    ({"doi": "efsa-2013"}, "the doi must look like"),
    ({"doi": None, "url": "http://example.org"}, "must start with https://"),
    ({"quote": {"en": "Only English."}}, "quote in en and ar"),
    ({"quote": {"en": "One. Two. Three.", "ar": "جملة."}}, "1–2 sentences"),
    ({"supports": "agrees"}, "exact, range or conflicts"),
    ({"for": "loseFat"}, "list of sub-rule names"),
    ({"note": {"en": "English only"}}, "note needs en and ar"),
])
def test_a_bad_source_is_refused_with_a_clear_message(bad, problem):
    problems = _check_external_sources("nutrition.yaml: 'bmr'", {"sources": [good_source(**bad)]})
    assert len(problems) == 1 and problem in problems[0] and "sources[0]" in problems[0]


def test_sources_must_be_a_non_empty_list():
    assert "non-empty list" in _check_external_sources("x", {"sources": []})[0]


def test_the_real_rule_files_have_the_sources_from_the_research():
    rules = load_rules()  # loading checks every entry
    with_sources = {f"{n}.{k}" for n in FILES for k, s in rules[n].items() if isinstance(s, dict) and s.get("sources")}
    assert {"nutrition.bmr", "nutrition.body_fat", "nutrition.body_fat_bmi", "nutrition.activity", "nutrition.activity_standard",
            "nutrition.goal", "nutrition.protein", "nutrition.fat", "nutrition.carbs", "nutrition.water", "nutrition.ramadan",
            "nutrition.cardio_counted", "safety.calorie_floor", "safety.max_weekly_loss", "recovery.nutrition"} <= with_sources
    assert "recovery.nutrition" in with_sources and "placeholder_fields" not in rules["recovery"]["nutrition"]  # S10


# ── S11: "Why this plan" shows matches and ranges, never a source that differs ──

def test_only_matching_and_in_range_sources_are_shown():
    goal, _ = rule_section("nutrition.goal.loseFat")
    assert any(s["supports"] == "conflicts" for s in goal["sources"])  # Hall 2008 (7,700 kcal per kg) is in the file…
    for sub in ("loseFat", "buildMuscle", "strength", "recomp", "maintain", "final"):
        assert all(c["supports"] in ("exact", "range") for c in checked_against(goal, sub))  # …but never on the page


def test_sources_are_shown_for_their_own_sub_rules():
    goal, _ = rule_section("nutrition.goal.loseFat")
    lose = {c["org"] for c in checked_against(goal, "loseFat")}
    build = {c["org"] for c in checked_against(goal, "buildMuscle")}
    assert "ISSN (Aragon AA et al.)" in lose and not any("Iraki" in o for o in lose)
    assert any("Iraki" in o for o in build) and "ISSN (Aragon AA et al.)" not in build
    assert checked_against(goal, "recomp") == []


def test_a_source_links_to_its_doi_or_url_with_both_languages():
    section, sub = rule_section("nutrition.activity_standard")
    out = source_out(section, sub)
    assert out["kind"] == "formula" and out["book"].startswith("EFSA Journal")
    efsa, fao = out["checkedAgainst"]
    assert efsa["url"] == "https://doi.org/10.2903/j.efsa.2013.3005" and efsa["supports"] == "exact" and efsa["year"] == 2013
    assert fao["url"].startswith("https://www.fao.org/") and fao["supports"] == "range"
    assert efsa["quote"]["en"] and efsa["quote"]["ar"]


def test_a_rule_without_sources_has_no_checked_against():
    section, sub = rule_section("training.volume")
    assert "checkedAgainst" not in source_out(section, sub)


# ── S2 and S5: the health step saves the kidney answer and the pregnancy stage ──

def test_the_health_step_saves_kidney_disease_and_the_pregnancy_stage(make_user):
    c = make_user().client
    body = HEALTH | {"pregnancy": True, "pregnancyStage": "second", "kidneyDisease": True}
    out = c.put("/api/onboarding/health", json=body).json()
    assert out["conservative"] is True
    assert out["health"] == body | {"surgeryDate": None, "surgeryCleared": False}
    # The stage is only kept with pregnancy: yes.
    out = c.put("/api/onboarding/health", json=HEALTH | {"pregnancyStage": "third"}).json()
    assert out["health"]["pregnancyStage"] is None and out["conservative"] is False


def test_kidney_disease_alone_makes_the_plan_conservative(make_user):
    c = make_user().client
    assert c.put("/api/onboarding/health", json=HEALTH | {"kidneyDisease": True}).json()["conservative"] is True


def test_older_clients_without_the_new_answers_still_work(make_user):
    c = make_user().client
    out = c.put("/api/onboarding/health", json=HEALTH)
    assert out.status_code == 200 and out.json()["health"] == HEALTH | {"kidneyDisease": False, "pregnancyStage": None, "surgeryDate": None, "surgeryCleared": False}


def test_an_unknown_pregnancy_stage_is_refused(make_user):
    r = make_user().client.put("/api/onboarding/health", json=HEALTH | {"pregnancy": True, "pregnancyStage": "fourth"})
    assert r.status_code == 422


def test_a_pregnant_person_s_plan_adds_the_stage_extra(make_user, catalogue):  # noqa: F811
    u = make_user()
    answer_all(u.client, health=HEALTH | {"pregnancy": True, "pregnancyStage": "third"},
               about={"sex": "female", "age": 30, "heightCm": 165, "weightKg": 68, "waistCm": None})
    assert u.client.post("/api/onboarding/complete").status_code == 200
    plan = u.client.post("/api/plan").json()
    assert abs(plan["calories"] - (plan["maintenanceCalories"] + 500)) <= 10
    line = next(r for r in plan["reasons"]["calories"] if r["rule"] == "safety.pregnancy")
    assert "third trimester" in line["en"] and "midwife" in line["en"]
    why = u.client.get("/api/plan/why").json()
    d = next(d for g in why["groups"] for d in g["decisions"] if d["rule"] == "safety.pregnancy")
    assert d["source"]["kind"] == "safety" and d["source"]["guideline"]["org"].startswith("EFSA")
    health = next(a for a in d["answers"] if a["key"] == "health")
    assert health["value"] == ["pregnancy"]  # the stage isn't a "yes"


def test_a_kidney_disease_plan_keeps_protein_low(make_user, catalogue):  # noqa: F811
    u = make_user()
    answer_all(u.client, health=HEALTH | {"kidneyDisease": True})
    assert u.client.post("/api/onboarding/complete").status_code == 200
    plan = u.client.post("/api/plan").json()
    weight = u.client.get("/api/onboarding").json()["about"]["weightKg"]
    assert plan["proteinG"] == round(0.8 * weight)
    assert any(r["rule"] == "safety.kidney" for r in plan["reasons"]["protein"])


# ── S7: Ramadan with diabetes ──

RAMADAN_WEEK = dt.date(2027, 2, 13)


def ramadan_person(**kw) -> Person:
    base = dict(sex="male", age=40, height_cm=175, weight_kg=85, goal="loseFat", pace="steady", experience="intermediate",
                days_per_week=4, session_minutes=60, location="gym", meals_per_day=2, cooking_minutes=60, fasting=("ramadan",))
    return Person(**(base | kw))


def test_ramadan_with_diabetes_has_its_own_warning_in_the_plan():
    for diabetes in (False, True):
        p = ramadan_person(health=Health(diabetes=diabetes))
        t = compute_targets(p)
        w = plan_week(RAMADAN_WEEK, p, Targets(t.calories, t.protein_g, t.carbs_g, t.fat_g), RECIPES, foods=FOODS)
        rules = [r.rule for r in w.reasons]
        assert "nutrition.ramadan" in rules
        assert ("nutrition.ramadan.diabetes" in rules) == diabetes
    line = next(r for r in w.reasons if r.rule == "nutrition.ramadan.diabetes")
    assert "doctor before Ramadan" in line.en and "رمضان" in line.ar and line.source


def test_a_ramadan_day_shows_the_water_tip_and_the_diabetes_warning(make_user, catalogue, monkeypatch):  # noqa: F811
    today = clock.today()
    monday = today - dt.timedelta(days=7)
    monkeypatch.setitem(load_rules()["nutrition"]["meals"], "ramadan", [{"start": monday, "end": today + dt.timedelta(days=14)}])
    u = make_user()
    answer_all(u.client, health=HEALTH | {"diabetes": True},
               food={"mealsPerDay": 2, "dislikes": [], "allergies": ["none"], "fasting": ["ramadan"], "cookingMinutes": 30})
    assert u.client.post("/api/onboarding/complete").status_code == 200
    assert u.client.post("/api/plan").status_code in (200, 201)
    day = u.client.get("/api/meals/day/today").json()
    assert {m["slot"] for m in day["meals"]} <= {"suhoor", "iftar"}
    assert "iftar and suhoor" in day["ramadanTip"]["en"] and day["ramadanTip"]["ar"]
    assert "doctor before Ramadan" in day["ramadanWarning"]["en"] and day["ramadanWarning"]["ar"]


def test_a_normal_day_has_no_ramadan_tip(make_user, catalogue):  # noqa: F811
    u = make_user()
    answer_all(u.client)
    assert u.client.post("/api/onboarding/complete").status_code == 200
    u.client.post("/api/plan")
    day = u.client.get("/api/meals/day/today").json()
    assert "ramadanTip" not in day and "ramadanWarning" not in day
