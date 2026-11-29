"""Meal photos, part 1: the book's dish photos, private to the owner's PC.
A photo is served only when its file exists AND RAFEQI_PRIVATE_PHOTOS is on (never in production). The tests use a
temporary folder, never data/private."""

import pytest

from app.config import get_settings
from test_plans import catalogue, onboarded  # noqa: F401 (fixtures)

RECIPE = "r_diet_brownies"


@pytest.fixture
def photos(tmp_path, monkeypatch):
    folder = tmp_path / "recipe_photos"
    folder.mkdir()
    monkeypatch.setattr(get_settings(), "recipe_photos_dir", folder)
    monkeypatch.setattr(get_settings(), "private_photos", True)
    return folder


def put_photo(folder, recipe_id=RECIPE):
    data = bytes([0xFF, 0xD8, 0xFF, 0xE0]) + b" not a real picture, the server only sends the file"
    (folder / f"{recipe_id}.jpg").write_bytes(data)
    return data


def meals(c):
    return c.get("/api/meals/day/2026-09-28").json()["meals"]


def test_photo_is_served_when_the_file_exists_and_the_setting_is_on(onboarded, catalogue, photos):  # noqa: F811
    data = put_photo(photos)
    r = onboarded.client.get(f"/api/recipes/{RECIPE}/photo")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.content == data
    assert "private" in r.headers["cache-control"]


def test_404_for_a_recipe_without_a_photo(onboarded, catalogue, photos):  # noqa: F811
    assert onboarded.client.get(f"/api/recipes/{RECIPE}/photo").status_code == 404
    assert onboarded.client.get("/api/recipes/r_nope/photo").status_code == 404


def test_404_when_the_setting_is_off(onboarded, catalogue, photos, monkeypatch):  # noqa: F811
    put_photo(photos)
    monkeypatch.setattr(get_settings(), "private_photos", False)
    assert onboarded.client.get(f"/api/recipes/{RECIPE}/photo").status_code == 404


def test_404_in_production_even_when_the_setting_is_on(onboarded, catalogue, photos, monkeypatch):  # noqa: F811
    put_photo(photos)
    monkeypatch.setattr(get_settings(), "env", "production")
    onboarded.client.base_url = "https://testserver"
    assert onboarded.client.get(f"/api/recipes/{RECIPE}/photo").status_code == 404


def test_a_login_is_needed(client_factory, photos):
    put_photo(photos)
    assert client_factory().get(f"/api/recipes/{RECIPE}/photo").status_code == 401


def test_a_strange_id_cannot_reach_other_files(onboarded, catalogue, photos):  # noqa: F811
    (photos.parent / "secret.jpg").write_bytes(b"x")
    assert onboarded.client.get("/api/recipes/..%2Fsecret/photo").status_code == 404


def test_the_recipe_and_meal_cards_point_at_the_photo_only_when_it_is_served(onboarded, catalogue, photos, monkeypatch):  # noqa: F811
    c = onboarded.client
    assert c.post("/api/plan").status_code == 200
    first = meals(c)[0]
    assert "photoUrl" not in first and "photoUrl" not in c.get(f"/api/recipes/{first['recipeId']}").json()
    put_photo(photos, first["recipeId"])
    url = f"/api/recipes/{first['recipeId']}/photo"
    assert meals(c)[0]["photoUrl"] == url
    assert c.get(f"/api/recipes/{first['recipeId']}").json()["photoUrl"] == url
    monkeypatch.setattr(get_settings(), "private_photos", False)
    assert "photoUrl" not in meals(c)[0] and "photoUrl" not in c.get(f"/api/recipes/{first['recipeId']}").json()


def test_the_crop_script_gives_a_page_with_several_recipes_no_photo_unless_named():
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("recipe_photos_script", Path(__file__).resolve().parents[2] / "scripts" / "recipe_photos.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    recipes = [{"id": "a", "source": {"page": 1}}, {"id": "b", "source": {"page": 2}}, {"id": "c", "source": {"page": 2}},
               {"id": "d", "source": {"page": 3}}, {"id": "s", "source": "Rafeqi"}]
    cfg = {"first_on_shared_page": ["b"], "skip": {"d": "hand"}}
    crops, missing = mod.plan(recipes, cfg)
    assert crops == {"a": 1, "b": 2} and set(missing) == {"c", "d", "s"} and missing["d"] == "hand"
