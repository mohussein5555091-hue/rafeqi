"""The 122 approved book meals (docs/meals/2026-12-08-meal-list-draft.md; spec 6.1, D1–D4)."""

import re
from engine_fixtures import food_catalogue, recipe_infos
from personas import PERSONAS

from app.config import ROOT_DIR

MEAL_LIST = ROOT_DIR / "docs" / "meals" / "2026-12-08-meal-list-draft.md"
SLOT_OF = {"Breakfast": "breakfast", "Lunch": "lunch", "Dinner": "dinner", "Snacks": "snack"}


def approved_names() -> dict[str, list[str]]:
    """The English names in each table of the approved list, in order."""
    out: dict[str, list[str]] = {}
    slot = None
    for line in MEAL_LIST.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            slot = SLOT_OF.get(line[3:].split(" (")[0].strip())
        elif slot and re.match(r"\| \d+ \|", line):
            out.setdefault(slot, []).append(line.split("|")[2].strip())
    return out


def meals() -> list[dict]:
    return [r for r in food_catalogue()["recipes"] if r.get("kind", "meal") == "meal"]


def test_exactly_the_approved_meals():
    ms = meals()
    assert len(ms) == 122
    assert all(len(r["slots"]) == 1 for r in ms)
    counts = {s: sum(r["slots"] == [s] for r in ms) for s in ("breakfast", "lunch", "dinner", "snack")}
    assert counts == {"breakfast": 32, "lunch": 30, "dinner": 30, "snack": 30}


def test_every_meal_matches_the_approved_list():
    want = approved_names()
    for slot, prefix in (("breakfast", "b"), ("lunch", "l"), ("dinner", "d"), ("snack", "s")):
        mine = sorted((r for r in meals() if r["id"].startswith(prefix) and r["slots"] == [slot]), key=lambda r: r["id"])
        assert [r["name"]["en"] for r in mine] == want[slot], slot
        assert [int(r["id"][1:3]) for r in mine] == list(range(1, len(want[slot]) + 1)), slot


def test_every_step_has_english_and_arabic():
    for r in meals():
        assert r["steps"], r["id"]
        for s in r["steps"]:
            assert s["en"].strip() and s["ar"].strip(), r["id"]
            assert not re.search(r"\bS-[A-Z]+\b", s["en"] + s["ar"]), (r["id"], s)  # side codes never reach the user
    for sid, side in food_catalogue()["sides"].items():
        assert all(s["en"].strip() and s["ar"].strip() for s in side["steps"]), sid


def test_only_ful_and_shakshuka_are_not_from_a_book():
    assert {r["id"] for r in meals() if "owner" in r["source"]} == {"b31_ful_medames", "b32_shakshuka"}
    for r in meals():
        assert "owner" in r["source"] or (r["source"]["book"] and r["source"]["page"]), r["id"]


def test_every_family_is_used_and_known():
    from app.food_catalogue import MEAL_FAMILIES

    assert {r["family"] for r in meals()} == MEAL_FAMILIES


def test_carbs_are_raw_and_meat_is_cooked():
    cooked_carbs = {"rice", "brown_rice", "pasta", "whole_wheat_pasta", "oat_pasta", "potato", "sweet_potato", "bulgur"}
    for r in meals():
        for i in r["ingredients"]:
            if i["part"] == "carb":
                assert i["food"] not in cooked_carbs, (r["id"], i["food"])


def test_no_desserts_or_staples_are_plannable():
    from app.engine.meals import eligible_recipes

    ids = {r.id for r in eligible_recipes(list(recipe_infos()), PERSONAS["beginner_woman"][1])}
    assert not ids & {"r_koshary", "r_cheese_sandwich", "r_zabadi_oats", "r_lentil_soup_chicken"}
    assert not ids & {r["id"] for r in food_catalogue()["recipes"] if r.get("kind") == "treat"}
    assert len(ids) > 60
