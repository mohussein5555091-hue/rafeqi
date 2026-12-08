"""Portion limits per food and the two dials (protein amount, carb amount) of a meal (spec 6.2, D7)."""

import pytest

from engine_fixtures import food_catalogue, recipe_infos

from app.config import ROOT_DIR


def foods():
    from app.engine.catalogue import foods_from_catalogue

    return foods_from_catalogue(food_catalogue())


def every_dial(r):
    """The min and max of each dial and a middle value, crossed."""
    from app.engine.parts import Dials, dial_range

    def points(part):
        lo, hi = dial_range(r, part)
        return sorted({lo, (lo + hi) // 2, hi}) if hi else [0]

    snack = r.slots == ("snack",)
    return [Dials(p, 0 if snack else c) for p in points("protein" if not snack else _snack_part(r)) for c in
            ([0] if snack else points("carb"))]


def _snack_part(r):
    return "protein" if "protein" in r.parts else "carb"


def scaled(r):
    return [(fid, part) for (fid, _), part in zip(r.ingredients, r.parts) if part in ("protein", "carb")]


def test_amounts_are_whole_steps_within_limits():
    from app.engine.parts import amounts, limit_for

    for r in recipe_infos():
        if r.kind != "meal":
            continue
        for d in every_dial(r):
            a = amounts(r, d)
            for fid, _ in scaled(r):
                lim = limit_for(fid, foods()[fid].role)
                assert lim.min - 0.01 <= a[fid] <= lim.max + 0.01, (r.id, fid, a[fid], d)
                assert abs(a[fid] / lim.step - round(a[fid] / lim.step)) < 0.01, (r.id, fid, a[fid])


def test_fibre_and_fixed_never_move():
    from app.engine.parts import amounts

    for r in recipe_infos():
        if r.kind != "meal":
            continue
        for d in every_dial(r):
            a = amounts(r, d)
            for (fid, g), part in zip(r.ingredients, r.parts):
                if part in ("fibre", "fixed"):
                    assert a[fid] == g, (r.id, fid)


def test_followers_keep_their_ratio():
    from app.engine.parts import Dials, amounts, lead

    b1 = next(r for r in recipe_infos() if r.id.startswith("b01_"))
    assert lead(b1, "protein") == "egg"
    two, four = amounts(b1, Dials(2, 2)), amounts(b1, Dials(4, 2))
    assert two["egg"] == 100 and four["egg"] == 200
    # cottage cheese is half the eggs' weight in the recipe (50 g to 100 g eggs)
    assert two["cottage_cheese"] == 50 and four["cottage_cheese"] == 100


def test_a_dial_never_pushes_a_second_food_past_its_own_limits():
    """The lead's range stops where a follower would leave its own min or max, so a meal's numbers move in step with the
    dial (the planner's model of a meal stays exact up to rounding)."""
    from app.engine.parts import dial_range

    b1 = next(r for r in recipe_infos() if r.id.startswith("b01_"))
    assert dial_range(b1, "protein") == (2, 4)  # 1 egg would need 25 g cottage cheese (its min is 50)
    from app.engine.parts import amounts, Dials
    for r in recipe_infos():
        if r.kind != "meal":
            continue
        for d in every_dial(r):
            a = amounts(r, d)
            for part, steps in (("protein", d.protein), ("carb", d.carb)):
                from app.engine.parts import dial_part, lead, limit_for
                if part not in dial_part(r) and not (r.slots == ("snack",) and part == "protein"):
                    continue
                pt = dial_part(r)[0] if part == "protein" else dial_part(r)[1]
                if not pt:
                    continue
                lid = lead(r, pt)
                base = dict(r.ingredients)
                for (fid, g), p_ in zip(r.ingredients, r.parts):
                    if p_ == pt and fid != lid:
                        exact = g * a[lid] / base[lid]
                        lim = limit_for(fid)
                        assert lim.min - lim.step / 2 <= exact <= lim.max + lim.step / 2, (r.id, fid, exact)


def test_the_lead_is_the_food_with_the_most_protein_or_carbs():
    from app.engine.parts import lead

    by = {r.id[:3]: r for r in recipe_infos()}
    assert lead(by["l21"], "protein") == "beef_liver"  # 75 g liver has more protein than 75 g mince
    assert lead(by["l08"], "carb") == "potato_raw"
    assert lead(by["s05"], "carb") is None


def test_base_dials_give_the_recipe_amounts():
    from app.engine.parts import amounts, base_dials

    for r in recipe_infos():
        if r.kind != "meal":
            continue
        a = amounts(r, base_dials(r))
        assert a == {fid: g for fid, g in r.ingredients}, r.id


def test_macros_use_4_4_9():
    from app.engine.energy import kcal_of
    from app.engine.parts import Dials, amounts, macros

    r = next(r for r in recipe_infos() if r.id.startswith("l01_"))
    m = macros(amounts(r, Dials(8, 4)), foods())
    assert m["kcal"] == pytest.approx(kcal_of(m["protein"], m["carbs"], m["fat"]))
    assert m["protein"] > 50


def test_cottage_cheese_never_above_150_g():
    from app.engine.parts import amounts

    for r in recipe_infos():
        if r.kind == "meal" and "cottage_cheese" in dict(r.ingredients):
            for d in every_dial(r):
                assert amounts(r, d)["cottage_cheese"] <= 150, r.id


def test_every_limit_is_explained():
    from app.engine.rules import load_rules

    mp = load_rules()["nutrition"]["meal_parts"]
    assert mp["summary"]["en"].strip() and mp["summary"]["ar"].strip() and mp["uses"]
    review = (ROOT_DIR / "data" / "REVIEW.md").read_text(encoding="utf-8")
    placeholders = [fid for fid, v in mp["foods"].items() if v.get("placeholder")]
    assert placeholders
    for fid in placeholders:
        assert f"`{fid}`" in review, fid
