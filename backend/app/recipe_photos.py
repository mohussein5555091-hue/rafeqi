"""Meal photos, part 1: the book's dish photos, private to the owner's PC.

The crops live in RAFEQI_RECIPE_PHOTOS_DIR (default data/private/recipe_photos/<recipe_id>.jpg, made by
scripts/recipe_photos.py). They belong to the book's publisher, so they are git-ignored and never deployed: nothing is
served unless RAFEQI_PRIVATE_PHOTOS is on, and it is always off in production mode.
"""

import re
from pathlib import Path

from app.config import get_settings

_ID = re.compile(r"^[A-Za-z0-9_]+$")  # a recipe id is never a path


def photo_path(recipe_id: str) -> Path | None:
    s = get_settings()
    if not s.private_photos_on or not _ID.match(recipe_id):
        return None
    path = s.recipe_photos_dir / f"{recipe_id}.jpg"
    return path if path.is_file() else None


def photo_url(recipe_id: str) -> str | None:
    return f"/api/recipes/{recipe_id}/photo" if photo_path(recipe_id) else None
