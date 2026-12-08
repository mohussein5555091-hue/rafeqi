"""One calorie formula everywhere: 4 kcal per gram of protein and carbs, 9 per gram of fat (spec 6.3)."""

import pytest

from engine_fixtures import food_catalogue, recipe_infos

RAW_CARBS = ("rice_raw", "basmati_raw", "jasmine_raw", "brown_rice_raw", "freekeh_raw", "quinoa_raw", "pasta_raw",
             "oat_pasta_raw", "potato_raw", "sweet_potato_raw")


def test_kcal_of_is_4_4_9():
    from app.engine.energy import kcal_of

    assert kcal_of(10, 20, 5) == 165


def test_every_food_the_engine_sees_uses_4_4_9():
    from app.engine.catalogue import foods_from_catalogue
    from app.engine.energy import kcal_of

    for f in foods_from_catalogue(food_catalogue()).values():
        assert f.kcal == pytest.approx(kcal_of(f.protein, f.carbs, f.fat)), f.id


def test_recipe_kcal_equals_4_4_9_of_its_macros():
    from app.engine.energy import kcal_of

    for r in recipe_infos():
        assert abs(r.kcal - kcal_of(r.protein, r.carbs, r.fat)) < 0.01, r.id


def test_raw_carbs_exist_with_usda_sources():
    foods = {f["id"]: f for f in food_catalogue()["foods"]}
    for fid in RAW_CARBS:
        f = foods[fid]
        assert f["source"]["db"].startswith("USDA"), fid
        assert f["role"] == "carb", fid
        assert f["grocery"]["ratio"] == 1.0, fid
        if fid in ("potato_raw", "sweet_potato_raw"):
            assert 15 < f["carbs"] < 25, fid
        else:
            assert f["carbs"] > 60, fid
    assert "gluten" in foods["pasta_raw"]["tags"] and "gluten" in foods["oat_pasta_raw"]["tags"]
