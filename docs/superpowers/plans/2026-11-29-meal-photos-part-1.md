# Meal photos, part 1: implementation plan

Spec: `docs/superpowers/specs/2026-11-22-meal-photos-design.md` (Part 1 only; Part 2 needs an image service).

1. **Crops.** `scripts/recipe_photos.py` (Pillow, run with `uv run --no-project --with pillow --with pyyaml`) reads
   `data/catalogue/recipes.yaml` (page from each recipe's `source`) and `scripts/recipe_photo_boxes.json` (crop box
   278,666,752,1002 on the 2208x1818 page images; recipes to skip with a reason; the recipes that get the single picture
   on a page with several recipes). Writes `data/private/recipe_photos/<id>.jpg` and `MISSING.md`. Checked by eye.
2. **Settings.** `recipe_photos_dir` (default `data/private/recipe_photos`), `private_photos` (default true),
   `private_photos_on` = on and not production.
3. **Backend (tests first, `tests/backend/test_recipe_photos.py`).** `app/recipe_photos.py` (`photo_path`, `photo_url`;
   id must be `[A-Za-z0-9_]+`), `GET /api/recipes/{id}/photo` (login, 404 otherwise), `photoUrl` on the recipe and on
   each meal card only when the photo is served. `test_isolation.py`: the endpoint joins the catalogue-read class.
4. **Frontend.** Recipe page: `RecipePhoto` (box takes the photo's proportions, `object-contain`, like
   `ExerciseMedia`); meal card: the 84px box shows the photo with `object-contain`. No photo: unchanged. No new text.
5. **Checks.** Every backend test file, typecheck, e2e `every-page` and nutrition/recipe specs (no photos there).
