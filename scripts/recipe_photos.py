"""Crops each book recipe's dish photo from the book page images, for the owner's PC only (Meal photos, Part 1).

    uv run --no-project --with pillow --with pyyaml python scripts/recipe_photos.py [--src DIR] [--out DIR]

Reads data/catalogue/recipes.yaml (the page of each recipe is in its `source`) and scripts/recipe_photo_boxes.json.
Writes <out>/<recipe_id>.jpg and <out>/MISSING.md. The output folder is data/private/recipe_photos (git-ignored): the
photos belong to the book's publisher and are never committed or deployed. A page with several recipes has one
picture of one dish, so only the recipes named in `first_on_shared_page` get it.
"""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def plan(recipes: list[dict], cfg: dict) -> tuple[dict[str, int], dict[str, str]]:
    """(recipe id -> page to crop, recipe id -> why it has no photo)."""
    by_page: dict[int, list[str]] = defaultdict(list)
    for r in recipes:
        page = (r.get("source") or {}).get("page") if isinstance(r.get("source"), dict) else None
        if isinstance(page, int):
            by_page[page].append(r["id"])
    crops, missing = {}, {}
    for r in recipes:
        s = r.get("source")
        if not isinstance(s, dict):
            missing[r["id"]] = "a Rafeqi staple, not from the book"
            continue
        rid, page = r["id"], s["page"]
        if rid in cfg["skip"]:
            missing[rid] = cfg["skip"][rid]
        elif len(by_page[page]) > 1 and rid not in cfg["first_on_shared_page"]:
            missing[rid] = f"page {page} has {len(by_page[page])} recipes and one picture, which is not clearly this dish"
        else:
            crops[rid] = page
    return crops, missing


def main() -> None:
    from PIL import Image  # only the cropping needs Pillow (uv run --with pillow)

    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=ROOT / "data/private/books/07-diet-cheat-recipes/images")
    ap.add_argument("--out", type=Path, default=ROOT / "data/private/recipe_photos")
    a = ap.parse_args()
    cfg = json.loads((HERE / "recipe_photo_boxes.json").read_text(encoding="utf8"))
    recipes = yaml.safe_load((ROOT / "data/catalogue/recipes.yaml").read_text(encoding="utf8"))["recipes"]
    crops, missing = plan(recipes, cfg)
    a.out.mkdir(parents=True, exist_ok=True)
    for rid, page in crops.items():
        Image.open(a.src / f"recipe-p{page:03d}.png").convert("RGB").crop(tuple(cfg["box"])).save(a.out / f"{rid}.jpg", quality=90)
    lines = ["# Recipes without a book photo", ""] + [f"- `{rid}`: {why}" for rid, why in missing.items()]
    (a.out / "MISSING.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"{len(crops)} photos, {len(missing)} recipes without")


if __name__ == "__main__":
    main()
