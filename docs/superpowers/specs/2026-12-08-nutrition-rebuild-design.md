# Nutrition rebuild: book meals, sized by protein and carb (design)

Date: 2026-12-08 · Status: approved by the owner (2026-12-08)

Related: the approved meal list [docs/meals/2026-12-08-meal-list-draft.md](../../meals/2026-12-08-meal-list-draft.md),
its recipes in English and Arabic ([EN](../../meals/2026-12-08-meal-recipes-draft.md),
[AR](../../meals/2026-12-08-meal-recipes-draft-ar.md)), and the meal art canvas
(https://claude.ai/artifact/HpKJ3dYjcgCW5uACiCPgW4, 23 dish families).

## 1. Why

Using the app daily, the owner found four problems in the Nutrition section:

1. **The meals aren't the books' meals.** Several were Rafeqi's own staples. Many book dishes are protein only (the
   chicken marinades), so lunches came with no rice or potato.
2. **The weights look wrong.** A meal has one size factor that multiplies every ingredient (½× to 2½×), so a
   sandwich became 250 g of areesh and 2½ loaves of bread.
3. **The calories don't add up.** Meal calories come from each food's USDA "calories" figure, but the daily target uses
   4/4/9, which differs from it by a median of 7.5%. A day may also be ±5% off target. Example from the app:
   "944 kcal · P 66 · C 144 · F 15", but 66×4 + 144×4 + 15×9 = 975.
4. **The ingredient rows break.** A long amount squeezes the ingredient's name into a narrow column.

**What success looks like:** every meal is a real book dish (plus ful medames and shakshuka) that a person in Egypt can
cook and recognise. Its amounts are ones you can weigh. If you look up each ingredient's protein, carbs and fat and
multiply by 4/4/9, you get exactly Rafeqi's numbers, and the day adds up to the target.

## 2. Decisions already made by the owner

| # | Decision |
|---|---|
| D1 | Meals come only from the books: *Diet & Cheat Book 1* recipes, plus plates built from the foods and cooking methods in the *Diet & Cheat Nutrition FAQ* (p. 2 swap table, pp. 10–12) and the *Encyclopedia of Foods*. The only exceptions are **ful medames** and **shakshuka**. No koshary and no other Rafeqi staples. |
| D2 | Breakfast, lunch and dinner always have three parts: **protein + carb + fibre**. Fibre is vegetables, or fruit at a sweet breakfast. Snacks are exempt. |
| D3 | The approved list: 32 breakfasts, 30 lunches, 30 dinners, 30 snacks, with the approved steps in English and Arabic. Ful and shakshuka come with baladi bread. |
| D4 | No desserts for now. The 7 book desserts stay out of plans. |
| D5 | Calories everywhere = **4 × protein + 4 × carbs + 9 × fat**. Everything the user sees adds up. |
| D6 | The daily target method stays as it is: *The Ultimate Guide to Body Recomposition* (Mifflin-St Jeor, Table 5B activity, Table 5A goal %, protein by lean mass, fat 20–35%, carbs = the rest). |
| D7 | **Sizing approach A:** each meal has two dials, its protein amount and its carb amount, in kitchen-friendly steps within limits per food. Vegetables, fruit, sauces and spices stay as written. |
| D8 | Meal pictures: the new animated art in 23 dish families, as on the canvas. They don't need to match each meal exactly. |
| D9 | The book's own photos (meal photos part 1) are no longer used anywhere. The art is the only meal picture. The photo endpoint and its frontend use are removed. The private photo files stay git-ignored on disk and are simply not read. |

## 3. Goals, non-goals, anti-goals

**Goals**
- Replace the recipe catalogue with the 122 approved meals.
- Size each meal by its protein and its carb only, with limits per food.
- Use one calorie formula (4/4/9) end to end, with every day within ±50 kcal of its target.
- Show weights the way the FAQ says to weigh them: rice, pasta, oats, potatoes **raw**; meat, chicken and fish **cooked**.
- Ship the 23 dish-family illustrations, working in light and dark mode.
- Fix the ingredient-row layout.
- Keep what works: swaps, removing or replacing ingredients, the grocery list, the pantry, "Why this plan", nutrition-only
  mode, Ramadan, recovery fibre, cooking time and allergies/dislikes.

**Non-goals**
- Changing how the daily target is calculated (D6).
- Real photos of meals (meal photos part 2 stays open).
- AI work: no PLAN-AI phases during the month of daily use.
- Desserts and koshary.

**Anti-goals** (the build fails even if it runs, if any of these happen)
- Any meal shows calories that don't match 4/4/9 of the amounts it shows.
- Any amount is absurd for one sitting: above its food's limit, or odd numbers like "37 g".
- A breakfast, lunch or dinner without all three parts.
- A meal that isn't on the approved list.
- Past weeks breaking: history must still open and show what was planned.

## 4. Constraints (from CLAUDE.md)

- Every number comes from tested engine code and `data/rules/*.yaml`, with a reason in EN + AR. New rule sections need
  `summary`, `uses`, and `ref` (or `placeholder: true` plus an entry in `data/REVIEW.md`).
- No prices, costs, budgets or brand names anywhere.
- Every user table has `user_id`, and `test_isolation.py` covers any new table or endpoint.
- Tests run without the books, `.env`, the real database or Ollama.
- Book text is never shown: steps are in our own words (already done in the recipe drafts).
- The `design/` folder is read-only. The new art replaces `MealArt.tsx` drawings and keeps using the app's colour
  tokens for plates and bowls.

## 5. Approaches considered

| | Approach | Trade-off | Verdict |
|---|---|---|---|
| **A** | Two dials per meal (protein amount, carb amount) in kitchen steps, everything else fixed | Measurable amounts, and days land close to target. Needs a limits table per food. | **Chosen by the owner** |
| B | Every ingredient sized on its own | Most precise, but odd amounts ("37 g oats") and hard to explain | Rejected |
| C | Fixed small, medium and large plates | Easiest to follow, but days miss the target more and need filler snacks | Rejected |

Today's single size factor is the cause of problem 2 and is removed.

## 6. The design

### 6.1 Catalogue data (`data/catalogue/`)

- **`recipes.yaml` is rewritten** with the 122 meals. Each meal has:
  - `slots`: breakfast | lunch | dinner | snack
  - `family`: one of the 23 art families
  - `source`: a book page, or `owner` for ful and shakshuka
  - `steps` in EN + AR, from the approved drafts
  - `prep_min` / `cook_min` / `batch` / `fridge_days`, as today
  - ingredients, each with a **`part`**: `protein` | `carb` | `fibre` | `fixed`. `fixed` covers sauces, spices, oil
    spray and dressings.
- **Shared sides** (yellow rice, oven fries, roasted vegetables and the rest) are written once under `sides:`. A meal
  lists `sides: [S-YR, S-GS]`. When the catalogue is seeded, each side's ingredients and steps are added to the meal,
  so the database still holds one complete recipe per meal.
- **Every meal but a snack must have at least one `protein`, one `carb` and one `fibre` ingredient.** The loader refuses
  the catalogue otherwise, and a test checks it.
- **`foods.yaml`:**
  - gains raw-weight carbs where the FAQ says to weigh raw: rice, basmati, jasmine, brown rice, freekeh, quinoa,
    pasta, oat pasta, oats and potatoes, each from USDA raw entries.
  - Meat and fish stay cooked.
  - Its `kcal` field is kept only for reference: the engine always calculates 4/4/9 from protein, carbs and fat.
- **Old recipes** are not deleted. They are marked `kind: retired`, so past weeks still open, but the planner never
  picks them.
- **Ramadan:** suhoor uses the breakfast list, and iftar uses the lunch list.

### 6.2 Portion limits (`data/rules/nutrition.yaml`, new `meal_parts` section)

Each scalable food has a **step** (its kitchen unit), a **min** and a **max** for one meal. The proposed values follow
the FAQ p. 2 swap units where it gives them. The rest are `placeholder: true` and listed in `data/REVIEW.md` for the owner.

| Food (as weighed) | Step | Min–max per meal | Basis |
|---|---|---|---|
| Chicken, turkey, beef, liver, fish, shrimp, salmon (cooked) | 25 g | 100–250 g | FAQ p. 2 (100 g units) |
| Tuna (drained) | 25 g | 50–150 g | placeholder |
| Whole eggs | 1 egg | 1–4 | FAQ p. 2 (4 eggs = 1 unit) |
| Egg whites | 1 white | 2–8 | FAQ p. 2 (6–8 whites) |
| Cottage cheese | 25 g | 50–150 g | FAQ p. 9; placeholder |
| Greek yogurt | 50 g | 100–250 g | placeholder |
| Whey protein | ½ scoop | ½–1 scoop | FAQ p. 2 (1 scoop) |
| Rice, freekeh, quinoa, pasta, oat pasta (raw) | 25 g | 25–125 g | FAQ p. 2 (100 g units); placeholder max |
| Potato, sweet potato (raw) | 50 g | 100–400 g | FAQ p. 2 (400 g unit) |
| Oats (raw) | 10 g | 30–100 g | FAQ p. 2 |
| Brown toast | 1 slice | 1–4 slices | FAQ p. 2 (5–6 slices unit) |
| Whole-wheat tortilla | 1 | 1–2 | FAQ p. 10 |
| Rice cakes | 1 | 2–6 | FAQ p. 2 (8–9 unit) |
| Baladi bread | ½ loaf | ½–1½ loaves | placeholder |
| Lentils, chickpeas, fava beans (cooked) | 25 g | 100–250 g | placeholder |
| Nuts (snacks) | 5 g | 15–30 g | placeholder |

**When a part has two foods** (for example eggs and cottage cheese), the **lead food** (the one with the most protein,
or the most carb for a carb part) is the dial. The other foods keep their ratio to it, rounded to their own step.

### 6.3 Calories (one formula)

- A food's calories for `g` grams = g/100 × (4 × protein + 4 × carbs + 9 × fat).
  - Carbs are USDA total carbohydrate, which is what a nutrition-facts search shows.
- A meal's protein, carbs and fat are the sums over its ingredients at their final grams. Its calories are
  4P + 4C + 9F of those sums.
- A day's numbers are the sums of its meals.
- **Rounding:**
  - Grams are whole numbers.
  - The macros shown are rounded to whole grams.
  - The calories shown are calculated from the unrounded macros.

  So a user's own calculation can differ by a few kcal at most. The test allows ±1 kcal per ingredient.
- Every place that shows a number (meal card, recipe page, day total, swap options, "Why this plan", grocery) reads the
  same stored amounts.

### 6.4 The meal planner (`backend/app/engine/meals.py`)

Same structure as today (one small optimisation model per day, the same easing ladder), but each candidate meal has
two whole-number dials instead of one portion:

- `x` = pick this meal for this slot (0/1).
- `kp` = protein-lead steps, between min·x and max·x.
- `kc` = carb-lead steps, between min·x and max·x. A snack has a single dial on its lead food.
- The meal's macros are linear in `kp` and `kc` (fixed and fibre parts are constants times `x`), so the model stays a
  MILP.

**Hard limits:**
- Calories within **±50 kcal** of target. The model aims for ±35, so rounding of follower foods stays inside 50.
- Protein ≥ target.
- One meal per slot.
- No dislikes or allergens.
- Cooking time, variety and the recovery fibre floor, as today.

**Soft:** stay close to the fat and carb targets, as today.

**Easing ladder:** as today. The last two steps become "protein ≥ 95%" and then "calories within ±100 kcal", and the plan
says so on "Why this plan".

**After solving,** every ingredient's grams are fixed and stored (6.5). The ±50 kcal check is then run on the stored
grams, and a test asserts it.

**Swaps:** offer meals for the same slot, sized with the same two dials to match the replaced meal's calories as
closely as possible (within ±50 kcal where possible). Each option shows its calories.

**Removing or replacing an ingredient:**
- The replacement rule stays the same (same role, sized to the same protein, carbs or fat).
- The day is then rebalanced by moving the **other meals' dials** by at most 2 steps each, instead of their portions.
- The snack suggestion stays.

### 6.5 Storage (database)

- `meal_plan_items` gains **`amounts`**, a JSON map `{food_id: grams}`: the meal's final grams after the planner.
  - `kcal`, `protein_g`, `carbs_g` and `fat_g` are recalculated from it.
  - `portion` and `planned_portion` are dropped. Their job moves to `amounts` plus `planned_amounts`, which is kept while
    a rebalance changes `amounts` so the card can show "changed from…".
- No new table, so the isolation tests stay as they are (`meal_plan_items` already has `user_id`).
- **Migration:**
  - Existing items get `amounts` = recipe grams × old portion, so past weeks keep showing what was planned.
  - Old recipes become `kind: retired`.
- **After deploy:** the current week's meals are re-planned **from today on**. Past days, and anything already marked
  eaten, stay as they were. This happens once, with a command (`npm run meals:replan`), so it never happens by surprise.

### 6.6 What the user sees

- **Meal card:**
  - the meal name and its family art;
  - one line per part, with amounts in the FAQ's way: "Chicken breast 175 g cooked · Basmati rice 75 g raw · Salad";
  - kcal and P/C/F that add up by 4/4/9.
- **Day header:** "2,186 of 2,200 kcal" plus protein, carbs and fat against their targets.
- **Recipe page:**
  - ingredients grouped as Protein / Carb / Vegetables & fruit / Sauces & spices, scaled amounts first, the everyday
    amount after them;
  - the steps;
  - the book page it comes from.
- **Ingredient rows:**
  - the name takes the full width;
  - the amount sits under it on narrow screens, and to its right only when there is room;
  - "Remove" never pushes the name into a narrow column;
  - an e2e check that nothing overflows, in English and Arabic, at phone width.
- **"Why this plan":**
  - The portions line now says how the protein and carb were sized and the per-food limits.
  - A new rule line explains 4/4/9 ("Calories are worked out as 4 per gram of protein and carbs and 9 per gram of
    fat, from each ingredient's USDA values").
- **Art:**
  - 23 animated SVG families replace the 13 in `MealArt.tsx`.
  - Plates, bowls and shadows use the app's colour tokens (light and dark). Food keeps its real colours.
  - With reduced motion on, nothing moves.
  - `recipes.yaml` `visual` becomes `family`. `RECIPE_VISUALS` in `food_catalogue.py` and `MEAL_VISUALS` in the
    frontend list the 23 families.

### 6.7 Tests (owner's rule: tests for everything)

**Backend:**
- **Catalogue:**
  - exactly the approved 122 meals;
  - every breakfast, lunch and dinner has protein, carb and fibre parts;
  - every meal has a book `source` (or `owner` for the two exceptions);
  - every step has EN and AR;
  - no treat or retired meal is ever planned;
  - every family is a known art family.
- **Calories:**
  - for every food, meal and day the engine produces, kcal = 4P + 4C + 9F (±1 per ingredient);
  - a day equals the sum of its meals.
- **Limits:** across the 6 test personas and a range of calorie targets (1,400–3,600), no ingredient is outside its min
  or max, and every amount is a whole number of steps.
- **Targets:** every persona day is within ±50 kcal with protein ≥ target. Any easing is reported.
- **Weights:** carbs are stored and shown raw, meat cooked.
- **Swaps and removal:** results stay within limits and add up; a rebalance moves other meals by ≤ 2 steps.
- **Migration:** an old plan keeps its numbers, and the replan command leaves past and eaten days alone.
- **Grocery:** amounts are the sum of stored `amounts` (raw rice → dry rice, ratio 1).
- **Isolation:** still covered.

**Browser:**
- the meal card's numbers add up (read from the page and recomputed);
- the ingredient rows don't overflow, in EN and AR at phone width;
- the art renders for each family.

## 7. Calls made in this design (not yet confirmed by the owner)

- Ramadan: suhoor uses the breakfast list, and iftar uses the lunch list.
- ±50 kcal a day; when nothing fits, the plan eases to ±100 kcal and says so.
- The portion limits in 6.2 (placeholders marked).
- Replanning from today with a command; past and eaten days untouched.
- Removing a protein or carb **lead** food offers a replacement of the same role, or a meal swap. A lead food can't simply
  be dropped, or the meal would lose a part.
- `meal_ingredient_changes.replacement_grams` becomes the grams for that meal, not "per serving".

The owner approved the five points above on 2026-12-08. The book photos were decided separately: see D9.

## 8. Left to the builder

- Exact USDA raw entries for the new raw carbs (with `source`), and their grocery ratios.
- The base amounts written in each recipe (the everyday amount shown after the scaled one).
- The MILP's soft weights, and how far inside ±50 to aim.
- How the 23 SVGs are split into components; the drawings follow the canvas.
- Wording of the new "Why this plan" lines (EN + AR), in the app's tone.

## 9. Open for the owner (in `data/REVIEW.md` after build)

- The placeholder limits in 6.2: confirm or change them after a week of use.
