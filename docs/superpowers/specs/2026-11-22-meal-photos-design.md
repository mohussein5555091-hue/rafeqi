# Meal photos — design (short)

Status: **approved by the owner on 2026-11-21 (option C).** It will be built after "Muscle focus".

## Why
A picture of the meal helps people see what they're about to cook and eat.

## Approaches considered
- A) Book photos only on the owner's PC.
- B) AI illustrations for everyone.
- **C) A now, then B (chosen).**
- Free stock photos were rejected: few Egyptian dishes, so many recipes would get wrong or missing pictures.
- Book photos for everyone were rejected: the book's photos belong to its publisher, and the owner's rule is that the
  books are never committed or uploaded to the server.

## Part 1: book photos, private (owner's PC only)
- An agent crops each recipe's photo from the page images in
  `data/private/books/07-diet-cheat-recipes/images/` (pages with several recipes give one crop each). The crops go
  to `data/private/recipe_photos/<recipe_id>.jpg`, which is git-ignored, never committed and never deployed.
  - It writes a list of recipes without a photo.
- `GET /api/recipes/{id}/photo` serves the file only when it exists **and** private photos are switched on
  (`RAFEQI_PRIVATE_PHOTOS`: on by default in dev, always off in production mode). Otherwise it returns 404.
- The recipe page and meal cards show the photo in the existing image box (the whole photo, never cropped, like the
  exercise photos). Without a photo they look exactly as they do today.
- Tests:
  - The photo is served when the file exists and the setting is on.
  - 404 when the setting is off or in production, and 404 for a recipe without a photo.
  - It needs a login (the catalogue-read class in `test_isolation.py`).
  - Tests use a temporary folder, never `data/private`.

## Part 2: AI illustrations, for everyone (later)
- One illustration per recipe, matching its ingredients, in a consistent style, labelled "Illustration" ("رسم توضيحي").
  - The book photo may be used as a reference for what the dish looks like, but it is not copied.
- Committed as `frontend/public/recipes/<recipe_id>.webp`, with the generator and prompt recorded per image.
- Shown whenever no private photo is available, so this is what the deployed app shows.
- **Open:** which image-generation service to use (the owner signs in to Higgsfield in the claude.ai connector
  settings, or names another).

## Left to the builder
The crop boundaries per recipe, the image size and compression, and where the label sits in the existing image box.
