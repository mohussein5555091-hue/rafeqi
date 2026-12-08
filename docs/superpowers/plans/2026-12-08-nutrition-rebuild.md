# Nutrition Rebuild Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace Rafeqi's recipes with the 122 approved book meals, size each meal by its protein and its carb only,
and make every calorie number add up by 4/4/9, with new animated meal art.

**Architecture:**
- **Catalogue:** the YAML catalogue gains ingredient `part`s, meal `family`s and shared `sides`, expanded when seeded.
- **Planner:** a new engine module turns two whole-number "dials" per meal into ingredient grams. The day planner (a
  MILP) chooses meals and dials, and stores the final grams on each plan item (`amounts`). Every screen, swap, rebalance
  and the grocery list read those grams. One function computes calories from protein, carbs and fat.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, scipy MILP (HiGHS), pytest; React + TypeScript + Tailwind,
Playwright.

**Spec:** `docs/superpowers/specs/2026-12-08-nutrition-rebuild-design.md` (read it first). The meal list and steps are in
`docs/meals/2026-12-08-meal-list-draft.md`, `docs/meals/2026-12-08-meal-recipes-draft.md` (EN) and
`docs/meals/2026-12-08-meal-recipes-draft-ar.md` (AR). The art is on the canvas
https://claude.ai/artifact/HpKJ3dYjcgCW5uACiCPgW4 (files `project/Main.dc.html` and `project/Families.dc.html`; copies are
in the plan's Task 11 notes).

## Global Constraints

- Calories everywhere = `4 × protein + 4 × carbs + 9 × fat` (g). The USDA `kcal` field in `foods.yaml` is never used in a
  calculation.
- Each day is within **±50 kcal** of the calorie target, and protein is ≥ target. The ladder's last two steps are
  "protein ≥ 95%" and then "calories ±100 kcal", each explained on "Why this plan".
- Breakfast, lunch and dinner always have ≥ 1 `protein`, ≥ 1 `carb` and ≥ 1 `fibre` ingredient. Snacks are exempt.
- Only the 122 approved meals can be planned: 32 breakfast, 30 lunch, 30 dinner, 30 snack. Ramadan: suhoor uses the
  breakfast meals, iftar the lunch meals, and snacks the snacks.
- Weights: rice, pasta, oats, potatoes and the other carbs are shown **raw**; meat, chicken and fish **cooked**.
- No book photos anywhere (D9). No prices, costs, budgets or brand names (CLAUDE.md rule 4).
- Every user table has `user_id`, and every query filters by it (rule 7). Tests never read the books, `.env` or the real
  database (rule 9).
- Every new rule section in `data/rules/*.yaml` with an `explain` has `summary` (EN + AR) and `uses`. A value not from a
  book is `placeholder: true` and gets an entry in `data/REVIEW.md` (rule 10).
- Every user-visible string exists in English and Arabic. Arabic is Egyptian, in the style of the existing recipe steps.
- Commit after each task with the attribution line `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Run
  `git status` first, and never add `AI Fitness Coach for Egypt.zip`, `design/palette-1b/` or `package-lock.json`.

## Review Focus

1. **A person whose dislikes and allergies remove most breakfasts** (eggs + dairy + gluten): the week must still plan,
   with any easing explained, never a 500 error. Test: Task 5, `test_heavy_restrictions_still_plan_with_reasons`.
2. **Targets at the edges** (1,400 kcal for a small woman; 3,800 kcal for a large man bulking): the dials hit their
   limits. The day either fits, eases to ±100 with a reason, or adds the snack suggestion, and never exceeds a food's
   max. Test: Task 5, `test_extreme_targets_stay_within_limits`.
3. **Removing the lead protein or carb of a meal:** the user must be offered a same-role replacement or a meal swap, and
   never be left with a meal missing a part. Test: Task 8, `test_lead_food_cannot_be_dropped_only_replaced_or_swapped`.
4. **Arabic at phone width:** an amount like "175 جم مطبوخ" next to a long name, plus Remove, must not squeeze or
   overflow. Test: Task 10 e2e `ingredient rows never overflow at phone width in English and Arabic`.
5. **Mid-week upgrade:** after `npm run meals:replan`, past days and eaten meals keep their exact numbers and ingredient
   changes. Test: Task 12, `test_replan_keeps_past_and_eaten_meals`.

---

### Task 1: One calorie formula, and raw carb foods

**Files:**
- Create: `backend/app/engine/energy.py`
- Modify: `backend/app/engine/catalogue.py` (`recipe_macros`, `foods_from_catalogue`, `foods_from_db`)
- Modify: `backend/app/engine/ingredients.py` (`per_serving`, `_distance`)
- Modify: `backend/app/engine/meals.py` (`without_foods`)
- Modify: `data/catalogue/foods.yaml`, `data/catalogue/grocery_items.yaml` (if a new raw item needs a grocery line)
- Test: `tests/backend/test_energy.py`

**Interfaces:**
- Produces:
  - `kcal_of(protein: float, carbs: float, fat: float) -> float` in `app/engine/energy.py` (= 4p + 4c + 9f).
  - `FoodInfo.kcal` and every per-100 g kcal the engine uses are now `kcal_of(...)` of that food.
- Produces these new food ids, raw, each with a USDA SR Legacy `source`, `role: carb`, `tags`, and a `grocery` ratio
  of 1.0:
  - `rice_raw` (white long-grain)
  - `basmati_raw`
  - `jasmine_raw`
  - `brown_rice_raw`
  - `freekeh_raw`
  - `quinoa_raw`
  - `pasta_raw` (`tags: [gluten]`)
  - `oat_pasta_raw` (`tags: [gluten]`)
  - `potato_raw`
  - `sweet_potato_raw`

  Oats are already raw.

- [ ] **Step 1: Write the failing tests** in `tests/backend/test_energy.py`:
  - `test_kcal_of_is_4_4_9`: `kcal_of(10, 20, 5) == 165`.
  - `test_every_food_the_engine_sees_uses_4_4_9`: for every `FoodInfo` from `foods_from_catalogue(food_catalogue())`,
    `f.kcal == pytest.approx(kcal_of(f.protein, f.carbs, f.fat))`.
  - `test_recipe_kcal_equals_4_4_9_of_its_macros`: for every `RecipeInfo` in `recipe_infos()`,
    `abs(r.kcal - kcal_of(r.protein, r.carbs, r.fat)) < 0.01`.
  - `test_raw_carbs_exist_with_usda_sources`: each id listed in Interfaces is in `foods.yaml` with a `source.db`
    starting `USDA`, and its carbs are > 60 g/100 g, except the two potatoes (between 15 and 25).
- [ ] **Step 2: Run them and see them fail.**
  `uv --directory backend run pytest ../tests/backend/test_energy.py -c pyproject.toml --rootdir .`
  Expected: FAIL, `ModuleNotFoundError: app.engine.energy`.
- [ ] **Step 3: Implement it.**
  - Add `kcal_of`.
  - Make the catalogue builders compute `kcal` from macros instead of reading `f["kcal"]` / `f.kcal_100g`.
  - Add the raw foods.
  - The `foods.yaml` header comment says `kcal` is kept for reference only.
  - The loader's existing "kcal doesn't match its macros" check stays as a data sanity check.
- [ ] **Step 4: Run the new tests and the whole backend suite.** Run `npm run test:backend`. Expected: the new tests
  pass. Note which existing tests now fail because of the slightly different kcal values (meal tests with exact numbers).
  Fix only tests that assert a USDA kcal number, by asserting the 4/4/9 value.
- [ ] **Step 5: Commit** "Calories from 4/4/9 everywhere; raw carb foods".

---

### Task 2: Catalogue format: parts, families, sides, retired

**Files:**
- Modify: `backend/app/food_catalogue.py` (validation, side expansion, seeding)
- Modify: `backend/app/models/nutrition.py`: add `RecipeIngredient.part: Mapped[str] = mapped_column(String(8), default="fixed", server_default="fixed")`. `Recipe.visual` keeps its column name and now holds the family.
- Create: an Alembic migration via `uv --directory backend run alembic revision --autogenerate -m "recipe ingredient part"`
- Modify: `backend/app/engine/types.py`: `RecipeInfo` gains `parts: tuple[str, ...] = ()` (one per ingredient, same
  order) and `family: str = "plate"`.
- Modify: `backend/app/engine/catalogue.py`: fill `parts` and `family` in both builders.
- Test: `tests/backend/test_catalogue_format.py`

**Interfaces:**
- Produces:
  - `MEAL_FAMILIES` in `app/food_catalogue.py` (replaces `RECIPE_VISUALS`), exactly:
    `chicken_rice, molokhia, ful, egg_pan, fish, oats, yogurt, pasta, tagine, wrap, toast, salad, soup, stuffed, eggs,
    pancakes, steak, shrimp, pizza, fruit_nuts, shake, rice_cakes, sambousek`.
  - `PARTS = {"protein", "carb", "fibre", "fixed"}`.
  - `RECIPE_KINDS = {"meal", "treat", "retired"}`.
  - `SLOTS` for new meals: `{"breakfast", "lunch", "dinner", "snack"}` (suhoor and iftar are planner mappings, Task 5).
  - `expand_sides(recipe: dict, sides: dict[str, dict]) -> dict`: returns the recipe with each listed side's
    ingredients appended (keeping the side's `part`s) and its steps appended after the meal's own steps.
- **YAML shape** (used by Task 3):

```yaml
sides:
  S-YR: {name: {en: Yellow basmati rice, ar: رز بسمتي أصفر}, source: {book: Diet & Cheat Book 1, page: 34},
         ingredients: [{food: basmati_raw, grams: 75, part: carb, en: ..., ar: ...}, ...], steps: [{en: ..., ar: ...}]}
recipes:
- id: l01_tandoori_biryani
  kind: meal
  family: chicken_rice
  slots: [lunch]
  sides: [S-BR]
  source: {book: Diet & Cheat Book 1, page: 7}   # or {owner: true} for b31/b32
  ingredients: [{food: chicken_breast, grams: 150, part: protein, en: ..., ar: ...}, ...]
  steps: [...]
```

- [ ] **Step 1: Write the failing tests:**
  - `test_parts_and_families_are_validated`: a recipe with `part: sauce`, `family: dessert`, or `slots: [brunch]` is
    rejected by `validate_food_catalogue`, each with a message naming the field.
  - `test_meals_need_protein_carb_and_fibre`: a lunch with no `carb` ingredient (after expanding sides) is rejected with
    "needs protein, carb and fibre"; the same recipe with `slots: [snack]` passes.
  - `test_sides_are_expanded_into_the_meal`: `expand_sides` of a meal with `sides: [S-YR]` has the side's ingredients
    after its own and the side's steps after its own; an unknown side id is rejected.
  - `test_source_is_a_book_page_or_owner`: `{book, page}` and `{owner: true}` pass; the string `"Rafeqi"` is now
    rejected.
  - `test_seed_marks_missing_recipes_retired`: seeding a catalogue without a recipe id that is already in the database
    sets that row's `kind` to `retired` and keeps its ingredients.
- [ ] **Step 2: Run them and see them fail** (`-k "parts or sides or retired or source_is or protein_carb"`).
- [ ] **Step 3: Implement the validation, `expand_sides`, the column, the migration, the seeding** (expand sides before
  storing; recipes in the database but not in YAML become `retired`), and the `RecipeInfo` fields.
  `eligible_recipes` skips `kind != "meal"`.
- [ ] **Step 4: Run the tests and see them pass.** Also run `test_database.py`, the migrations-match-models test.
- [ ] **Step 5: Commit** "Catalogue: ingredient parts, meal families, shared sides, retired recipes".

---

### Task 3: The 122 meals

**Files:**
- Rewrite: `data/catalogue/recipes.yaml`: header comment, `sides:` (every S-* side in the recipes draft), and
  `recipes:` (the 122 meals).
- Test: `tests/backend/test_meal_catalogue.py`

**Interfaces:**
- Consumes: the format from Task 2 and the foods from Task 1.
- Produces:
  - Meal ids `b01_…`–`b32_…`, `l01_…`–`l30_…`, `d01_…`–`d30_…` and `s01_…`–`s30_…`, numbered as in the meal list, with a
    short slug: `b31_ful_medames`, `b32_shakshuka`, `l13_molokhia_chicken_rice`.
  - The family of each meal, picked from the canvas captions:

    | Family | Meals |
    |---|---|
    | `chicken_rice` | most chicken plates |
    | `soup` | lentil, oat and chickpea soups |
    | `stuffed` | mahshi, vine leaves, stuffed pepper |
    | `wrap` | wraps and the quesadilla |
    | `toast` | toasts and sandwiches |
    | `fruit_nuts` | fruit and nut snacks |

- **Data rules:**
  - Names, steps and step order come from the two recipe drafts. Shared sides are referenced, not copied.
  - Every carb that the FAQ weighs raw uses a `*_raw` food.
  - Meat and fish are cooked.
  - Base grams are the "everyday" amount and must be within the Task 4 limits.
  - Fixed and fibre amounts are the drafts' everyday amounts.
  - `prep_min`, `cook_min`, `batch` and `fridge_days` are kept from the old recipe where the meal is a book recipe;
    otherwise they are estimated.
  - `video_url` is kept where the old recipe had one.
  - No `photo` anything.

- [ ] **Step 1: Write the failing tests:**
  - `test_exactly_the_approved_meals`: 122 meal-kind recipes; slot counts `{breakfast: 32, lunch: 30, dinner: 30,
    snack: 30}`; each meal has exactly one slot.
  - `test_every_meal_matches_the_approved_list`: the English names, in id order, equal the names parsed from the tables
    in `docs/meals/2026-12-08-meal-list-draft.md`. The parser reads the second column of rows starting `| <n> |` under
    each `## ` heading.
  - `test_every_step_has_english_and_arabic`: non-empty `en` and `ar` for every step of every meal and side.
  - `test_only_ful_and_shakshuka_are_not_from_a_book`: `{r.id for r if "owner" in r.source} == {"b31_ful_medames",
    "b32_shakshuka"}`.
  - `test_every_family_is_used_and_known`: the set of families used equals `MEAL_FAMILIES`.
  - `test_carbs_are_raw_and_meat_is_cooked`: no meal ingredient with `part: carb` uses `rice`, `pasta`, `potato` or
    `sweet_potato` (the old cooked ids).
  - `test_no_desserts_or_staples_are_plannable`: the ids `r_koshary`, `r_cheese_sandwich`, `r_zabadi_oats` and
    `r_lentil_soup_chicken`, and every `kind: treat`, are absent from `eligible_recipes(...)` for a plain person.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Write `recipes.yaml`.** Then run `npm run db:seed` against a scratch copy (`RAFEQI_DATABASE_URL` pointing
  to a temp file) and check that it loads without problems.
- [ ] **Step 4: Run the tests and see them pass.**
- [ ] **Step 5: Commit** "The 122 approved book meals".

---

### Task 4: Portion limits and the two dials

**Files:**
- Modify: `data/rules/nutrition.yaml`: a new `meal_parts` section with `summary` (EN/AR), `uses: [calories, protein]`,
  `source`, and `placeholder: true` on the values the spec marks as placeholders. Add each to `data/REVIEW.md`
  (new "Part N: portion limits").
- Create: `backend/app/engine/parts.py`
- Test: `tests/backend/test_engine_parts.py`

**Interfaces:**
- Produces, in `app/engine/parts.py`:
  - `@dataclass(frozen=True) class Limit: step: float; min: float; max: float` (grams).
  - `limit_for(food_id: str) -> Limit`: per-food values from `meal_parts.foods`, falling back to
    `meal_parts.by_role[role]`.
  - `@dataclass(frozen=True) class Dials: protein: int; carb: int` (whole steps of the lead food; `carb = 0` for a
    snack's single dial).
  - `lead(r: RecipeInfo, part: str) -> str | None`: the ingredient of that part with the most protein (for `protein`) or
    the most carbs (for `carb`).
  - `dial_range(r: RecipeInfo, part: str) -> tuple[int, int]`: min and max steps of the lead food.
  - `base_dials(r: RecipeInfo) -> Dials`: the steps closest to the recipe's own grams.
  - `amounts(r: RecipeInfo, d: Dials) -> dict[str, float]`: grams per food. Lead food = steps × step. Followers in the
    same part keep their ratio to the lead's base grams, rounded to their own step and clamped to their limit. Fibre and
    fixed foods are as written.
  - `macros(a: dict[str, float], foods: dict[str, FoodInfo]) -> dict[str, float]`: protein, carbs, fat, kcal (kcal via
    `kcal_of`), plus `fiber` when the foods carry it.
- **Snacks:** the snack's single dial is the lead of its `protein` part if it has one, else its `carb` part, else no dial
  (fixed). Pass it in `Dials.protein`.
- **Values** (spec 6.2): one row per food group, keyed by the food ids in `foods.yaml`, for example
  `chicken_breast: {step: 25, min: 100, max: 250}` and `egg: {step: 50, min: 50, max: 200}`. Eggs are 50 g = 1 egg; egg
  whites 33 g each; a brown toast slice 30 g; a tortilla 45 g; a rice cake 9 g; half a baladi loaf 45 g. Whey is
  `{step: 15, min: 15, max: 30}`.

- [ ] **Step 1: Write the failing tests:**
  - `test_amounts_are_whole_steps_within_limits`: for every meal in `recipe_infos()` and every dial value in its
    range, every protein and carb food in `amounts(...)` is a multiple of its step (±0.01) within `[min, max]`.
  - `test_fibre_and_fixed_never_move`: their grams equal the recipe's at the min and the max dials.
  - `test_followers_keep_their_ratio`: for a meal whose protein part has two foods (B1: egg + cottage cheese), doubling
    the lead's steps roughly doubles the follower (within one follower step).
  - `test_macros_use_4_4_9`: `macros(...)["kcal"] == pytest.approx(kcal_of(p, c, f))`.
  - `test_cottage_cheese_never_above_150_g`: no meal at any dial gives `cottage_cheese` more than 150.
  - `test_every_limit_is_explained`: `meal_parts` has `summary.en`, `summary.ar` and `uses`, and every placeholder
    value's food appears in `data/REVIEW.md`.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement `parts.py` and the rules section.**
- [ ] **Step 4: Run the tests and see them pass.**
- [ ] **Step 5: Commit** "Portion limits per food and the protein/carb dials".

---

### Task 5: The day planner with dials

**Files:**
- Modify: `backend/app/engine/meals.py` (`MealChoice`, `_solve_day`, `plan_week`, `portion_reasons`, `day_slots` slot
  mapping)
- Modify: `data/rules/nutrition.yaml` `meals`:
  - remove `portion_step`, `portion_min` and `portion_max`;
  - add `calorie_tolerance_kcal: 50`, `aim_tolerance_kcal: 35` and `relax_calorie_kcal: 100`;
  - add `slot_lists: {suhoor: breakfast, iftar: lunch}`;
  - rewrite `summary.portions`, `explain` and `explain_portions` (EN/AR) around the protein and carb sizes and the
    ±50 kcal;
  - change `relaxed.calories` to ±100 kcal.
- Modify: `tests/backend/test_engine_meals.py`: rewrite the tests that use old recipe ids or portions.
- Test: `tests/backend/test_engine_meals.py`

**Interfaces:**
- Consumes: `parts.amounts`, `parts.dial_range`, `parts.macros`, `parts.Dials` (Task 4).
- Produces:
  - `MealChoice` drops `portion` and gains `amounts: dict[str, float]` (frozen; store it as a tuple of pairs, and give
    it an `.amounts_dict` property). `kcal`, `protein`, `carbs` and `fat` are ints rounded from `parts.macros(amounts)`.
  - `plan_week(week_start, p, t, recipes, banned=frozenset(), foods: dict[str, FoodInfo]) -> WeekMeals`. `foods` is a
    new required argument; update both callers.
- **MILP:**
  - Per candidate cell: `x`, `kp` and `kc` (integers). `kp ∈ [min·x, max·x]`; `kc` likewise (fixed at 0 for snacks and
    for a meal with no carb part).
  - The meal's macros are linear:
    `fixed_macros·x + protein_per_step·kp + carb_per_step·kc`.
    The per-step values include the followers' share at their base ratio; rounding is checked after the solve.
  - Calories within `target ± aim_tolerance_kcal`, and protein ≥ target.
  - The rest (one meal per slot, once a day, variety, cooking time, fibre, soft carb and fat targets, the constant
    offset) is as today.
- **After the solve:** compute `amounts` with `parts.amounts`.
  - If the day's 4/4/9 total is outside `± calorie_tolerance_kcal`, re-solve that day with `aim_tolerance_kcal` lowered
    by 10 (at most twice), then accept and mark the day eased.
  - Ladder steps: as today, with `calories` = `± relax_calorie_kcal`.

- [ ] **Step 1: Write the failing tests:**
  - `test_every_persona_day_is_within_50_kcal_and_meets_protein` (parametrised over the 6 personas, normal and Ramadan
    weeks): `abs(day_kcal - t.calories) <= 50` and `day_protein >= t.protein` on every day where `"calories"` and
    `"protein"` are not in `w.relaxed`.
  - `test_meal_numbers_add_up_by_4_4_9`: for every `MealChoice`,
    `abs(m.kcal - kcal_of(m.protein, m.carbs, m.fat)) <= 9`. That is one rounded gram of fat; the exact check is on the
    unrounded values in `parts.macros`.
  - `test_breakfast_lunch_dinner_have_all_three_parts`: every non-snack choice's `amounts` holds a food of each part.
  - `test_amounts_never_exceed_limits`: every amount is within `limit_for(food)`.
  - `test_extreme_targets_stay_within_limits` (Review Focus 2): a 1,400 kcal woman (3 meals) and a 3,800 kcal man
    (5 meals). Every day either is within ±50 kcal or lists `calories` in `relaxed`, and no amount exceeds its limit.
  - `test_heavy_restrictions_still_plan_with_reasons` (Review Focus 1): dislikes `{eggs, dairy}` + allergy `gluten`,
    4 meals. `plan_week` returns 7 days, and every eased step has a reason.
  - `test_ramadan_uses_breakfast_and_lunch_lists`: on Ramadan days, suhoor choices have `breakfast` in their recipe's
    slots and iftar choices `lunch`.
  - Keep and update: dislikes and allergies, variety, cooking time, banned recipes, determinism
    (`test_same_answers_give_the_same_week`), fibre minimum, solve-to-gap speed.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement it.** Update `portion_reasons` to say, per meal and in EN and AR, "{name}: {times}× this week,
  {protein food} {g} g and {carb food} {g} g raw, sized so the day lands on {calories} kcal". Use
  `explain_portions`.
- [ ] **Step 4: Run** `npm run test:backend -- -k "engine_meals or energy or parts"`. Expected: PASS. Check the timing:
  the whole file still runs in under about 60 s.
- [ ] **Step 5: Commit** "Meal planner: protein and carb dials, ±50 kcal days".

---

### Task 6: Storage, migration and plan saving

**Files:**
- Modify: `backend/app/models/nutrition.py` `MealPlanItem`:
  - add `amounts: Mapped[dict] = mapped_column(default=dict, server_default="{}")`;
  - add `planned_amounts: Mapped[dict | None]`;
  - drop `portion` and `planned_portion`.
- Create: an Alembic migration. It adds the columns, fills `amounts = {food_id: round(grams × portion)}` for every
  existing item from its recipe's ingredients (and `planned_amounts` from `planned_portion` when it differs), then drops
  the old columns. It works on SQLite and PostgreSQL: do the data step in Python with `op.get_bind()`, and use batch mode
  for SQLite.
- Modify: `backend/app/plans.py`:
  - the save at lines 242–244 and the copy at lines 314–316 use `amounts` and `planned_amounts`;
  - `regenerate_grocery_list` passes amounts;
  - `generate_plan` passes `foods_from_db(db)` to `plan_week`.
- Modify: `backend/app/engine/grocery.py`: `item_grams(meals: list[dict[str, float]], food_map)`. Each meal is an
  `amounts` dict after ingredient changes.
- Modify: `backend/app/api/plans.py:49`: the export shows `amounts` instead of `portion`.
- Modify: `backend/app/meal_changes.py`: `item_ingredients(item, rows)` reads `item.amounts`, then applies changes.
  `replacement_grams` is now grams for that meal.
- Test: `tests/backend/test_plans.py`, `tests/backend/test_database.py` (migration), and the grocery tests in
  `test_engine_meals.py`.

**Interfaces:**
- Produces:
  - `item_ingredients(item: MealPlanItem, rows: list[MealIngredientChange]) -> list[tuple[str, float]]` (grams for
    this meal, after changes).
  - `item_grams(meals: list[dict[str, float]], food_map) -> dict[str, float]`.

- [ ] **Step 1: Write the failing tests:**
  - `test_saved_items_store_amounts_that_add_up`: after `generate_plan`, every item's `kcal` equals the rounded 4/4/9
    of `amounts` (± 1 per ingredient), and `protein_g` / `carbs_g` / `fat_g` equal the rounded sums.
  - `test_migration_converts_portions_to_amounts`: in `test_database.py`, build a database at the previous revision,
    insert a recipe (2 ingredients: 100 g and 50 g) and an item with `portion=1.5`. Upgrade, and check
    `amounts == {a: 150, b: 75}`, with kcal unchanged.
  - `test_grocery_sums_amounts`: two meals with `{rice_raw: 75}` and `{rice_raw: 50}` give 125 g of the rice item
    (ratio 1).
  - `test_isolation.py` still passes unchanged.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement it.**
- [ ] **Step 4: Run** `npm run test:backend`. Expected: everything passes except the swap, ingredient and view tests
  that Tasks 7–9 rewrite. List those failures in the commit message.
- [ ] **Step 5: Commit** "Store each meal's grams (amounts); migrate old plans".

---

### Task 7: Swaps sized with the dials

**Files:**
- Modify: `backend/app/engine/meals.py` `swap_options(day, index, t, p, recipes, foods, banned=frozenset(), limit=4) -> list[MealChoice]`
- Modify: `backend/app/views/nutrition.py` (`swap_options` view and `swap_meal`): set `item.amounts` and
  `item.planned_amounts` from the choice.
- Test: `tests/backend/test_engine_meals.py`, `tests/backend/test_swaps_api.py` (meal swaps)

- **Rule:** for each eligible meal in the same slot list, try every `(kp, kc)` in range. Keep the one that puts the day
  within ±50 kcal with protein ≥ target and is closest to the replaced meal's kcal; with none, the closest overall, if
  within ±100. Order the options by closeness.

- [ ] **Step 1: Write the failing tests:**
  - `test_swap_options_keep_the_day_within_50_kcal` (replaces the ±5% version).
  - `test_swap_options_are_within_limits_and_add_up`.
  - `test_swap_options_respect_dislikes_and_bans` (updated ids).
  - API: `test_swapping_a_meal_stores_its_amounts`. After POST `/api/meals/{id}/swap`, the item's `amounts` equal the
    chosen option's, and the day total is within ±50 of the target.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement it.**
- [ ] **Step 4: Run them and see them pass.**
- [ ] **Step 5: Commit** "Swaps sized with the protein and carb dials".

---

### Task 8: Removing and replacing ingredients with dials

**Files:**
- Modify: `backend/app/engine/ingredients.py`:
  - `DayMeal` drops `planned` and gains `recipe: RecipeInfo`, `planned: Dials` and `amounts: dict[str, float]`;
  - `Rebalance.portions` becomes `Rebalance.dials: dict[str, Dials]`;
  - `rebalance_day` and `_solve` move each unlocked meal by at most `ingredients.max_dial_change: 2` steps per dial;
  - `snack_for` sizes the snack with its single dial.
- Modify: `data/rules/nutrition.yaml` `ingredients`:
  - `max_portion_change` becomes `max_dial_change: 2`;
  - the `rebalanced` text becomes "{meal}: {food} {from} g → {to} g" (EN/AR);
  - the `snack` text shows grams instead of portions.
- Modify: `backend/app/views/ingredients.py` (`ingredient_rows`, `replacement_options`, `remove_ingredient`,
  `recompute_day`, `_change_line`): all read and write `item.amounts` / `planned_amounts`.
- Modify: `backend/app/food_catalogue.py` seeding: a meal's lead protein and lead carb foods are stored with
  `essential=True`. Other `essential: true` flags in YAML are kept.
- Test: `tests/backend/test_engine_ingredients.py`, `tests/backend/test_ingredients_api.py` (both rewritten for the new
  ids)

**Interfaces:**
- Consumes: `parts.Dials`, `parts.amounts`, `parts.dial_range` (Task 4).
- Produces:
  `rebalance_day(meals: list[DayMeal], calories: int, protein: int, before: dict[str, float], snacks: list[RecipeInfo] = (), foods: dict[str, FoodInfo] = {}) -> Rebalance`.

- [ ] **Step 1: Write the failing tests:**
  - `test_lead_food_cannot_be_dropped_only_replaced_or_swapped` (Review Focus 3): for `l01`'s `chicken_breast`,
    `replacement_options` says `essential: true` with ≥ 1 same-role option (fish or beef). POST remove without a
    replacement returns 422.
  - `test_rebalance_moves_other_meals_by_at_most_two_steps`: after removing a follower or fibre food from one meal, every
    other unlocked meal's dials differ from planned by ≤ 2, and the day is within ±50 (or a snack or short reason is
    given).
  - `test_eaten_meals_never_move`.
  - `test_replacement_is_sized_to_the_same_role_and_adds_up`: replacing 150 g chicken with fish gives fish grams within
    the fish limit; the meal's kcal = 4/4/9 of its new amounts.
  - `test_undo_restores_planned_amounts`.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement it.**
- [ ] **Step 4: Run** `npm run test:backend -- -k "ingredients"`. Expected: PASS.
- [ ] **Step 5: Commit** "Ingredient changes rebalance the day with the dials".

---

### Task 9: API and view shapes, "Why this plan", and no book photos

**Files:**
- Modify: `backend/app/views/nutrition.py`:
  - `meal_out` drops `portions` and `portionChange`. It adds `parts: [{part, foodId, name, grams, amount}]` for the
    protein and carb foods, then one line `{part: "fibre", name}` that lists the fibre foods by name. `amount` is
    `"175 g cooked"` / `"175 جم مطبوخ"` for protein, `"75 g raw"` / `"75 جم ني"` for carbs, and units for count foods
    (`"2 eggs"` / `"2 بيض"`, `"2 slices"` / `"2 شريحة"`).
  - It also adds `changedFrom: {foodId: grams}` when `amounts != planned_amounts`.
  - `meal_day` adds `totals: {kcal, proteinG, carbsG, fatG}` and `targets: {kcal, proteinG, carbsG, fatG}`.
  - The recipe view groups ingredients into `groups: [{part, items: [...]}]` (order protein, carb, fibre, fixed), each
    item with the scaled `grams` and `amount` and the recipe's everyday `everyday` text. It drops `photoUrl` and
    `portion`.
- Delete: `backend/app/recipe_photos.py`, `tests/backend/test_recipe_photos.py`, the `/api/recipes/{id}/photo` route in
  `backend/app/api/nutrition.py`, and `recipe_photos_dir` in `backend/app/config.py`. Also delete `scripts/recipe_photos.py`
  if it exists. The `Recipe.photo_url` column stays, unused, to avoid a migration.
- Modify: `data/rules/nutrition.yaml`: add an `energy` rule section with `summary`, `uses: []`, `source` = the USDA FDC
  database plus the 4/4/9 Atwater general factors, and `explain` (EN/AR): "Calories are worked out as 4 per gram of
  protein and carbs and 9 per gram of fat, from each ingredient's USDA values." `plan_week` adds this reason once.
  `ref` cites *Diet & Cheat Book 1* p. 44 only if that page states the factors. Otherwise mark it
  `placeholder: false` with `sources:` (USDA Handbook 74 / Atwater), not a book `ref`.
- Modify: `frontend/src/types.ts`: `Meal`, `MealDay`, `Recipe` and `DayNote.snack` match the shapes above.
  `MealVisual` becomes `MealFamily` (the 23 names).
- Test: `tests/backend/test_screens_api.py`, `tests/backend/test_why.py`, `tests/backend/test_nutrition_only.py`

- [ ] **Step 1: Write the failing tests:**
  - `test_meal_card_numbers_add_up`: from `/api/meals/day/{date}`, each meal's
    `abs(kcal - (4p + 4c + 9f)) <= 9`, and `totals` equal the sums of the meals.
  - `test_day_totals_are_within_50_of_targets`.
  - `test_meal_parts_show_raw_and_cooked`: the carb `amount.en` ends with `"g raw"` and the meat `amount.en` with
    `"g cooked"`.
  - `test_recipe_groups_in_order`: `[g["part"] for g in groups] == ["protein", "carb", "fibre", "fixed"]` (absent parts
    skipped).
  - `test_no_photo_anywhere`: no `photoUrl` key in meal or recipe responses; GET `/api/recipes/x/photo` returns 404.
  - `test_why_explains_4_4_9_and_portions`: the why page has a decision with rule `nutrition.energy` and one per planned
    meal from `explain_portions`.
  - `test_isolation.py` still passes.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement it.**
- [ ] **Step 4: Run** `npm run test:backend` and `npm run typecheck`. Expected: backend passes; the typecheck fails only
  in the screens Task 10 changes.
- [ ] **Step 5: Commit** "Meal and recipe shapes by part; day totals; 4/4/9 explained; book photos removed".

---

### Task 10: Screens: meal card, day header, recipe page, ingredient rows

**Files:**
- Modify: `frontend/src/screens/nutrition/NutritionScreens.tsx`:
  - meal card: one line per part plus kcal/P/C/F; no photo branch;
  - day header: "2,186 of 2,200 kcal" plus macro bars against targets;
  - swap sheet: options show part amounts;
  - recipe page: grouped ingredients with headings Protein / Carb / Vegetables & fruit / Sauces & spices; delete
    `RecipePhoto` and the portion `Segmented` control.
- Modify: `frontend/src/screens/nutrition/Ingredients.tsx`: the row is a two-line grid. The name takes the full width.
  Under 380 px the amount and Remove sit on a second line; from 380 px up the amount is right-aligned on the first line.
  The row never uses `whitespace-nowrap` on the name.
- Modify: `frontend/src/screens/home/Dashboard.tsx`: today's meals list uses the new shape.
- Modify: `frontend/src/data/api.ts` and the i18n files (EN + AR keys for the part headings, "raw", "cooked", "of",
  "kcal").
- Test: `tests/e2e/specs/nutrition-rebuild.spec.ts` (new); update `meal-art.spec.ts`, `nutrition-only.spec.ts` and
  `every-page.spec.ts` if they break.

- [ ] **Step 1: Write the failing e2e tests** (use `freshUser(page)` where the test changes data):
  - `meal card numbers add up`: for each meal card, read kcal and the P/C/F values from the card. Assert
    `|kcal − (4P + 4C + 9F)| ≤ 9`, and that the day header's total equals the sum of the cards.
  - `ingredient rows never overflow at phone width in English and Arabic` (Review Focus 4): at a 360 × 740 viewport, open
    each meal's ingredients on the first day. For every row, `scrollWidth <= clientWidth`, and the name element is at
    least 50% of the row's width. Repeat after switching to Arabic (`dir=rtl`).
  - `recipe page groups ingredients by part`: the headings appear in the order Protein, Carb, Vegetables & fruit, Sauces
    & spices.
  - `no book photos`: `page.locator('[data-testid="meal-photo"]')` has count 0 on `/nutrition` and on a recipe.
- [ ] **Step 2: Run** `npm run test:e2e -- nutrition-rebuild` and see them fail.
- [ ] **Step 3: Implement the screens.** Keep the designed look: reuse the existing Card, MacroBars, Segmented, Button
  and token classes. Don't add new colours.
- [ ] **Step 4: Run** `npm run typecheck` and `npm run test:e2e -- nutrition`. Expected: PASS.
- [ ] **Step 5: Commit** "Nutrition screens: parts, day totals, grouped recipe, ingredient rows that fit".

---

### Task 11: The 23 animated meal families

**Files:**
- Rewrite: `frontend/src/components/MealArt.tsx`: `export function MealArt({ kind, className }: { kind: MealFamily; className?: string })`,
  with one drawing per family in a `viewBox="0 0 200 200"`, `aria-hidden="true"`, `data-meal-art={kind}`.
- Modify: the CSS where the `ma-*` keyframes live (find them with `grep -rn "ma-steam" frontend/src`). Add the canvas's
  `steam`, `bob`, `bubble`, `glint`, `shimmer` and `sway` animations as `ma-*` classes, all inside
  `@media (prefers-reduced-motion: no-preference)`.
- Test: `tests/e2e/specs/meal-art.spec.ts`

- **Source:** copy the 23 SVG drawings from the canvas files `project/Main.dc.html` (8) and `project/Families.dc.html`
  (15). Read them with the artifacts `read_file` tool, slug `882d7323-49be-4053-89f7-192ef9436811`. Convert them to JSX
  (`stroke-width` → `strokeWidth`, `class` → `className`, `style="animation-delay: 1.2s"` →
  `style={{ animationDelay: '1.2s' }}`).
- **Token mapping** (light and dark mode): food colours stay literal.

  | Canvas colour | What it is | Token |
  |---|---|---|
  | `#fffdf8`, `#fffaf1`, `#fbf8f2` | plates and bowl insides | `var(--color-neutral-100)` |
  | `#efe5d3`, `#eadfcb` | rim lines | `var(--color-neutral-300)` |
  | `#5a4630` | shadow ellipses (keep their opacity) | `var(--color-neutral-900)` |
  | `#b9a68a` | steam | `var(--color-neutral-500)` |
  | `#c86f3b` | terracotta bowl rims | `var(--color-accent-500)` |
  | `#7a8a5e` | sage bowl rims | `var(--color-accent-2-500)` |

- [ ] **Step 1: Update the e2e test.**
  - `data-meal-art` matches the 23-name regex.
  - A new test, `every family renders`, visits a dev-only route that renders all 23 at once, or renders them in the
    recipe page of one meal per family through `resolve()`. It asserts 23 visible `svg[data-meal-art]` with distinct
    values.
  - With `page.emulateMedia({ reducedMotion: 'reduce' })`, no `svg [class*="ma-"]` element has a computed
    `animation-name` other than `none`.
- [ ] **Step 2: Run it and see it fail.**
- [ ] **Step 3: Implement it.** If a dev-only route is used, put it behind `import.meta.env.DEV` and leave it out of
  `every-page.spec.ts`. Otherwise use one meal per family.
- [ ] **Step 4: Run** `npm run test:e2e -- meal-art` and `npm run typecheck`. Expected: PASS. Check by hand in dark mode
  (`npm run dev`, toggle the theme): plates are dark and the food still reads.
- [ ] **Step 5: Commit** "Meal art: the 23 animated dish families".

---

### Task 12: The replan command, docs and the full run

**Files:**
- Create: `scripts/replan_meals.py`, and `"meals:replan": "uv --directory backend run python ../scripts/replan_meals.py"`
  in `package.json`.
- Create: `backend/app/replan.py` with `replan_from(db: Session, user_id: str, today: dt.date) -> int`. It re-plans the
  current meal plan's items dated `today` or later that are not `eaten`. The person and targets are as stored on the
  current plan. Their ingredient changes are deleted. Past and eaten items are untouched. The grocery list is
  regenerated. It returns the number of meals replanned.
- Modify: `README.md` (Status list, plus a "Meals" section: 4/4/9, raw and cooked, `meals:replan`), `CLAUDE.md` (Current
  phase), `data/REVIEW.md` (the portion-limit placeholders, done in Task 4), and `docs/database.md` (`amounts`,
  `planned_amounts`, `part`).
- Run `npm run personas` (it rewrites `docs/personas.md`).
- Test: `tests/backend/test_replan.py`

- [ ] **Step 1: Write the failing tests:**
  - `test_replan_keeps_past_and_eaten_meals` (Review Focus 5): a user with a plan made under the old catalogue (seed an
    old-style recipe, then migrate). Mark Monday's breakfast eaten, and set today = Wednesday. After `replan_from`, every
    item before Wednesday and the eaten one keep identical `amounts` and kcal; every item from Wednesday is a new-
    catalogue meal within limits; the days from Wednesday are within ±50 kcal.
  - `test_replan_is_per_user`: another user's plan is unchanged.
- [ ] **Step 2: Run them and see them fail.**
- [ ] **Step 3: Implement `replan_from` and the script.** The script runs it for every user with a current plan, prints
  `"<n> meals replanned for <m> people"`, and prints nothing personal.
- [ ] **Step 4: Full verification.** Run `npm test` (backend + typecheck + e2e). Expected: all pass. Then by hand: run
  `npm run dev`, then `npm run meals:replan` on a copy of `data/rafeqi.db` (`npm run backup` first). Open Nutrition on a
  phone-width window in English and Arabic, and check that the meal card numbers add up with a calculator.
- [ ] **Step 5: Commit** "meals:replan command; docs and status for the nutrition rebuild". Then stop. Report the
  test results, how to try it by hand, and the assumptions (CLAUDE.md rule 2).
