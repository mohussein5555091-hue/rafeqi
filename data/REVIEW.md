# Review list: decisions for you

Every conflict between books, every number I had to map onto the questionnaire, every OCR doubt and every rule no book
covers. Nothing here was resolved silently: each item says what the app does **now** and what you could choose instead.
Page numbers are **PDF pages** (what your PDF viewer shows). Tick an item (`[x]`) or write your decision under it.

Books: (1) Upper Lower Strength and Size, (2) The Ultimate Guide to Body Recomposition, (3) Intermediate Advanced LPP,
(4) Fundamentals Hypertrophy, (5) Encyclopedia of Foods, (6) Strength Training Anatomy, (7) Diet & Cheat Book 1,
(8) Diet & Cheat Nutrition FAQ.

---

## Part B1: rules (`data/rules/*.yaml`)

### Conflicts between books

- [x] **C1. Protein.**
  - (2) pp. 98–106: 1.2–1.6 g per **pound of lean mass**, more the leaner you are. For a 75 kg man at about 18% body fat that's about 188 g (2.5 g/kg of body weight).
  - (7) p. 50: 1.6–2.5 g per kg of body weight for athletic men, but only **0.8–1.2 g/kg for women**.
  - (1)/(3)/(4) FAQ (e.g. (4) p. 23): "0.8–1 g per pound of body weight as a ballpark" (1.8–2.2 g/kg).
  - **Now:** (2)'s sliding model for everyone. A 68 kg woman gets 124 g (1.8 g/kg); (7) would give 54–82 g.
  **Decided:** keep the recomposition guide's protein (no change).
- [x] **C2. Fat.** (2) p. 108: 20–35% of calories, more with more body fat. (7) p. 50: 20–30%. **Now:** (2), so heavier
  people get up to 35%.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **C3. Activity factors.**
  - (2) p. 69: by lifestyle, for people lifting 3–6 times a week: sedentary 1.2–1.5, lightly active 1.5–1.8, moderately active 1.8–2.0, highly active 2.0–2.2.
  - (7) p. 46: by exercise days: 1.2 / 1.375 (1–3 days) / 1.55 (3–5) / 1.725 (6–7) / **1.725 again** for "very heavy". The book repeats 1.725, which is almost certainly a typo for the usual 1.9. Checked by eye: the OCR read it correctly.
  - **Now:** (2)'s "lightly active" row (see D1). For a 3-day lifter that's 1.5, close to (7)'s 1.375–1.55.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **C4. Energy in a kilo of fat.** (5) p. 64 and (7) pp. 44, 48: 3,500 kcal per pound (7,700 per kg). (2) p. 64 uses it
  but warns it "often overestimates" weight loss. **Now:** 7,700 kcal/kg, used only to show the expected weekly change and
  in the weekly review.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **C5. Meals a day.** (2) pp. 131–134: 4–6 protein meals, 3–5 hours apart. (5) p. 65: three meals and occasional snacks.
  (7) p. 49 lists "eat every 3 hours" as a myth. **Now:** the person's own choice (2–5 meals); not changed.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **C6. Cheat meals and refeeds.** (8) p. 4: a refeed day or cheat meal at the end of each diet period, depending on
  progress. (2) pp. 71–73: scheduled refeeds aren't needed for recomposition; an occasional "free meal" is fine.
  **Now:** neither (the app has no cheat or refeed days). Decide whether you want one.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **C7. Water.** (8) p. 5: 4.5 litres a day. (2) p. 162: about 1 ml per kcal (about 2–3 L). (7) p. 60: "at least … litres a
  day" (the digit isn't readable in the OCR; to check by eye in B3). **Now:** the app gives no water target.
  **Decided (2026-11-21):** built. A daily water guide of about 1 ml per kcal of the day's target ((2) p. 162), rounded to 0.25 L, shown as advice only. It is a new rule `nutrition.water` (with its reason line), appears on "Why this plan" under "Water", and under the daily total on the Nutrition screen. Nothing else in the plan changes with it.
- [x] **C8. Calorie floor.** (5) p. 64: under about 1,400 kcal it's hard to eat enough nutrients. Before B1 the app used
  1,200 (women) / 1,500 (men), not from a book. **Now:** 1,400 for everyone (lower than before for men, higher for women).
  **Decided:** 1,400 kcal for everyone (no change).
- [x] **C9. Maximum weekly loss.** (5) pp. 64, 66: 1–2 pounds a week. Before B1 the app used 1% of body weight a week (not from a
  book). **Now:** at most 0.9 kg (2 lb) a week. For people under 90 kg that's looser than 1% was. Keep 1% as an extra limit?
  **Decided:** the lower of 0.9 kg and 1% of body weight a week (`safety.yaml` `max_pct_of_body_weight`).

### How the books' values were mapped onto the questionnaire

- [x] **D1. No lifestyle question.** (2)'s activity table needs your job and daily activity. **Now:** everyone is treated as
  "lightly active" (1.5–1.8 by training days), because the plan gives a daily step target (about 8,000, (2) p. 177),
  which matches (2)'s example of "a desk job plus daily walks". 2 training days use 1.5, the row's lowest value, since the
  table starts at 3 days. *Option:* add a lifestyle question so the full table can be used.
  **Decided:** a required onboarding question on the training step, "Your day outside training": mostly sitting → sedentary (1.2–1.5), on my feet part of the day → lightly active (1.5–1.8), physically active job → moderately active (1.8–2.0). (2)'s "highly active" row (2.0–2.2, construction work) isn't offered. People who answered before keep "on my feet" until they next save the training step from Profile; their calorie reason says so.
- [x] **D2. No body-fat question.** (2)'s protein (Figure 8B, p. 101) and fat (Figure 8E, p. 110) depend on body fat %.
  **Now:** estimated from BMI, age and sex with the Deurenberg formula (1991). "Why this plan" labels it "Standard formula";
  it's not from your books. (2) p. 96 says a rough estimate is good enough. *Option:* add an optional body-fat question.
  **Decided:** with a waist (the latest check-in, else onboarding): Relative Fat Mass (Woolcott & Bergman 2018); without one: the BMI formula (Deurenberg 1991). Both labelled "Standard formula" with their source.
- [x] **D3. Fat-loss pace.** (2) gives about 20% under maintenance (p. 65), up to 20% for recomposition (p. 174), 20–30% for obese
  people (men above ~25% body fat, women above ~35%, p. 67), and 5–10% as a "small deficit" (p. 66).
  **Now:** gentle 10%, steady 20%, faster 20%. "Faster" becomes 25% only when the estimated body fat is above those
  thresholds. The pace question itself isn't in the books.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D4. Muscle-gain surplus.** (2) Table 5A: beginner ~25%, intermediate 15–20%, advanced 10–15%, all **for lean people**
  (men 8–12%, women 18–22% body fat). For higher body fat (2) p. 59 recommends maintenance or a deficit instead.
  **Now:** the lower end (25 / 15 / 10%) for whoever picks "build muscle", whatever their body fat. *Option:* use maintenance
  when the estimated body fat is above the "moderate" range.
  **Decided (2026-11-21):** built. People who pick build muscle or strength (D5: same surplus) whose estimated body fat is above book 2's "moderate" range (about 18% for men, 28% for women, (2) p. 59) now eat at maintenance instead of a surplus. Their calorie reason line says why, in English and Arabic. The limit is `surplus_max_body_fat_pct` in `nutrition.yaml`.
- [x] **D5. Strength goal.** None of the books has a separate "strength" calorie rule. **Now:** the same surplus as muscle
  gain.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D6. Recomposition.** (2) Table 5A: maintenance for beginners and intermediates; advanced lifters ±5–10% "depending on
  the primary goal". **Now:** maintenance for everyone (before B1 it was 10% under, not from a book).
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D7. Carbs minimum.** (2) p. 107: never cut a macronutrient out. **Now:** carbs never below 50 g. The 50 is the app's
  number; it only matters in extreme cases.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D8. Warm-up ramp-up sets.** (1) p. 30 and (3) p. 29: 3–4 lighter sets before main lifts (example: bar × 15, then
  about 40%, 65%, 80% and 90% of the working weight for 5, 4, 3 and 2 reps). (4) p. 26: 1–3 light sets.
  **Now:** 40% × 5, 65% × 4, 80% × 3, plus 90% × 2 when the working weight is 60 kg or more. **The 60 kg is the app's
  number.** The bar × 15 set isn't shown separately.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D9. Warm-up moves.** The programs' dynamic drills (leg swings, glute squeeze, prone trap raise, cable rotations,
  overhead shrug, 2 × 12–15, plus 2–3 min of foam rolling) aren't all in the exercise catalogue yet. **Now:** the existing
  moves; leg swings changed to the books' "2 × 12 each leg". They'll be replaced with the programs' drills in B2.
  Foam rolling needs a roller; include it as optional?
  **Decided (2026-11-21):** built. Optional foam rolling ("if you have a foam roller", 2–3 min) is in every warm-up as an extra, with a catalogue entry `ex_foam_roll` (type mobility, how-to in my own words, no photo). It isn't counted in the warm-up minutes and is never needed for "Warm-up done". The rest of the warm-up stays as it is.
- [x] **D10. Cardio for muscle and strength.** (2) p. 178: easy cardio "not needed"; optionally 1–2 short interval sessions a
  week (e.g. 6 × 20 s fast, 40 s easy). **Now:** one 15-minute interval session a week.
  *Option:* none at all for these goals.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D11. Cardio placement.** (2) pp. 180–181: any time that fits, just not long or hard cardio right before lifting.
  **Now:** rest days first, then after lifting, and never the day before a leg day. That last part is the app's rule.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D12. Deload.** (3) p. 56 (week 9): mostly 2 sets instead of 3, with effort 1–2 RPE lower; (1) p. 11: lighter
  "mini-deload" weeks 1, 4 and 7. **Now:** one set fewer and RPE one lower. Which weeks are lighter comes from each
  program in B2.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **D13. Ingredient swaps.** (8) p. 2: swap within the same food group by equal weight (carbs by the listed equal
  amounts). **Now:** the swap is matched by the same protein, carbs or fat. That's close to the FAQ's table, which gives
  equal amounts. The number of choices (3), the rounding (5 g) and the day rebalancing (at most ½ portion) are app
  settings.
  **Decided (2026-11-21):** keep as it is (the current behaviour).

### Rules no book covers (still "Not yet from a book")

- [x] **N1. Ramadan.** Neither Arabic book mentions Ramadan, fasting, suhoor or iftar: searched in the OCR text and in the
  FAQ's own text layer. The closest is (2) pp. 132–134 on intermittent fasting: a moderate eating window, protein spread
  across it, and a slow-digesting last meal. **Now:** the app's Ramadan meal times (suhoor 03:30, iftar 18:00). Do you have
  another source for Ramadan?
  **Decided:** Ramadan stays meal timing only (suhoor, iftar, snacks), with the same daily targets, as its own rule `nutrition.ramadan`, labelled "Not yet from a book".
- [x] **N2. Weekly calorie review.** (2) ch. 6 (pp. 78–80) reviews calories only **once or twice a month**, using the 7-day
  average weight, waist and photos together. It then removes 100–250 kcal (from carbs or fat, never protein, fat ≥ 20%)
  or adds 1–2 × 30-min easy cardio; for muscle gain it adds 100–500 kcal. **Now:** the app checks every week and moves
  100 kcal. Switch to every 2 weeks with the book's steps?
  **Decided:** follow the book. Calories change at most every 2 weeks (from when the current target started), comparing the average weight of the last two weeks; steps 100–250 kcal down or 100–500 up, sized by the gap. The weekly check-in still adjusts training, pain and meals every week.
- [x] **N3. Cool-down.** No book gives a stretching cool-down. The programs only suggest 3–5 min of foam rolling after workouts
  if you're often sore ((4) p. 22). **Now:** 4–5 static stretches and a minute of breathing (the app's design). Keep,
  replace with foam rolling, or both?
  **Decided (2026-11-21):** built. Optional foam rolling (3–5 min, (4) p. 22: if you're often sore) is added to every cool-down as an extra, after the stretches (which stay). Not counted in the minutes and never needed for "Cool-down done". The cool-down rule stays marked "Not yet from a book" for the stretches.
- [x] **N4. Starting weights.** The programs choose loads by %1RM or by effort (RPE) for the target reps; neither works before
  a first session. **Now:** body-weight ratios, capped by experience (the app's numbers).
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **N5. Lighter loads for a recovering injury** (80%, never below 50%), **red-flag thresholds** (pain 7/10, rising 3
  logs in a row), **health-flag numbers** (deficit ≤ 15%, RPE −1, 85% load, +30 s rest) and **no deficit in pregnancy**.
  These are medical safety settings. The books only say to check with a doctor ((5) pp. 64, 66) and not to train through
  pain that stops a full range of motion ((4) p. 22).
  **Decided:** these four (red flags, health flag, pregnancy, recovering-injury loads) are labelled "Rafeqi safety rule" on "Why this plan", with the line "Set by Rafeqi on purpose to keep you safe. It's deliberately conservative and not taken from a fitness book."
- [x] **N6. Meal optimizer settings** (±5% calories, quarter portions, ½–2½ servings, a recipe at most 4 times a week)
  and the 4.3 weeks a month for staples: app settings.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
  **Changed 2026-12-08** (the nutrition rebuild): no portion factor any more. Each day is within ±50 kcal and each meal's
  protein and carb move in kitchen steps (Part N, N10).
- [x] **N7. Check-in trigger for a lighter week** (difficulty 5/5, soreness 4/5 or effort RPE 9+): the app's thresholds.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **N8. Nutrition only: the activity factor without training** (decided with S1: 1.4 / 1.6 / 1.8, EFSA 2013) (added 2026-11-29, `nutrition.activity_standard`).
  Table 5B ((2) p. 69) is for people who lift 3–6 times a week, so it doesn't fit someone with no workout plan.
  **Now:** the common published multipliers used with Mifflin-St Jeor, from the daily-activity answer alone: mostly
  sitting 1.2, on your feet part of the day 1.375, a physically active job 1.55 (not answered yet: 1.375). Marked
  "Not yet from a book", source "Standard formula". Do the books give multipliers for people who don't train? If not,
  keep these, or use the low end of each Table 5B row (1.2 / 1.5 / 1.8)?
- [ ] **N9. The "maintain" goal (nutrition only).** Calories at maintenance, like the book's "both goals equally"
  setting (Table 5A, (2) p. 65), with the same protein, fat and carb rules. **Now:** built that way, under the goal
  rule's book reference. Is that the reading you want, or should maintain have its own rule?

### After B2: what came from the programs, and what stays an app setting

From the books now: program choice (`template_choice`), sets/reps/effort/rest every week (`volume`, `pct_1rm`), the
programs' lighter weeks (`deload`), and each exercise's substitutions (the catalogue's alternatives). Still marked "Not
yet from a book", because the programs don't cover them: starting weights (`start_load`, P7), session length and the
time estimate (`session`, P8), the weekly days (`schedule`), a leg exercise on every full-body day (`full_body_legs`),
how the app picks the closest substitute (`equipment`, `swaps`, L6), the check-in rules (`review`, N7) and the
cool-down (`cooldown`).

### OCR doubts in the rules

- (7) p. 46: the last two activity factors are both printed 1.725 (see C3). Checked by eye.
- (7) p. 50: the OCR misread the protein numbers ("1٠,1 … 1,0"). Read by eye: 1.6–2.5 g/kg (men), 0.8–1.2 g/kg (women),
  fat 20–30%.
- (8) p. 2: the exchange table's carb column reads "86 الرز" where the page says "100g الرز". The swap rule doesn't use
  these numbers yet; they'll be checked by eye in B3.

### Found while working on B1 (not about the books)

- [x] **F1. Saving a workout at the same moment from two places.** The logger now sends exercise results one after
  another and finishes only after the last one. That fixes a real race where a "Log each set" edit could be lost if
  "Save & finish" reached the server first. The server itself still allows two "today" workout logs if two devices save
  at the very same instant (no unique rule on user + date). Fixing that needs a migration that first merges any duplicate
  logs already in the database. Do it in the Render prep, or now?
  **Decided:** fixed. The database allows one workout log per person per day (migration `4efa72e27bbd` first merges any duplicates), and a save that loses the race uses the log just created. While testing this, SQLite migrations were found to delete dependent rows when they rebuild a table (foreign keys were on): `migrations/env.py` now turns them off while migrating and checks integrity afterwards. Your local database was checked and is intact.

---

## Part B2: programs and exercises

The programs are read from the tables Phase A extracted (`npm run books:programs`, `scripts/books/programs.py`) into
`data/programs/<id>.json`. Only numbers are taken (sets, reps, effort, %1RM, rest); the books' coaching notes are not
copied. Each book name is mapped to a catalogue exercise in `data/programs/exercise_names.yaml`, and everything that
isn't in the tables (who each program is for, day order, lighter weeks) is in `data/programs/program_meta.yaml`.
The two sample programs moved to `tests/backend/fixtures/programs/` (the tests still use them).

### Fundamentals (4): three programs, 8 weeks each

- [x] **P1. Full body on 2 days a week.** The book's full-body program has 3 days and no 2-day version. On 2 days the
  app uses its first two days (Full body 1 and 2), so Full body 3's exercises are never done. Alternative: rotate
  the three days over the weeks (1-2, 3-1, 2-3, …).
  **Decided (2026-11-21):** built. Full body on 2 days a week rotates through all three days over the weeks: week 1 days 1–2, week 2 days 3–1, week 3 days 2–3, then again (`rotate_over_weeks` in the program file). The plan has a reason line saying so.
- [x] **P2. Who gets Fundamentals.** Beginners always (whatever days they pick, the closest program days: 6 days →
  the 5-day body-part split). Intermediate and advanced lifters training 2–4 days too, as (1) p. 28 advises for 4 days.
  Until the LPP and Upper/Lower programs are in (the next two commits), an advanced lifter who picked 5 days gets the
  4-day Fundamentals Upper/Lower (persona 3 below).
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **P3. Rest times.** The book gives ranges ("2-3 min"); the app uses the middle (150 s), so the session time
  estimate has one number. Alternative: the low end (shorter sessions).
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **P4. Lighter weeks.** Fundamentals has no planned deload week in its 8 weeks; the app's check-in deload (N7) still
  applies. After week 8 the program starts again at week 1 (the books suggest re-running a program).
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **P5. Supersets and techniques** (two exercises back to back, "A1/A2"; tempo, pauses, single-leg…): Fundamentals
  has none, LPP and Upper/Lower use them (next commits). Techniques will show as a reason line on the exercise, in my
  words (`program_meta.yaml`). Supersets are recorded (`superset`) but the workout screen will still show them one
  after the other with the normal rest; showing them as a pair is a screen change for later. Say if you want it now.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **P6. New movement tag `hipAbduction`** (machine hip abduction had no fitting tag). It counts as a hip
  exercise for swaps (`training.yaml` `directions.hipDominant`).
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **P7. Starting weights for the 29 new loaded exercises** are body-weight ratios like the old ones (`training.yaml`
  `start_load.ratio`), still app settings and still marked "Not yet from a book": the books pick weights by effort
  (RPE) in the first session, which the app can't know beforehand.
  **Decided (2026-11-21):** keep as it is (the current behaviour).

- [x] **P8. Sessions now run longer than the length you chose.** The book's rests are longer than the sample's (2–3 and
  3–4 min on the main lifts), so with the fewest exercises the app allows (`training.yaml` `exercises_by_minutes`:
  45 min → 4, 60 → 5) the estimates are 54–60 min for a 45-minute choice and 60–70 min for 60 minutes (persona file).
  Options: (a) keep it, the book's rests matter more than the clock; (b) allow one exercise fewer when the time is over;
  (c) use the low end of each rest range. The app does (a) now.
  **Decided (2026-11-21):** built (option b). When a session's estimate is over the length you chose, one exercise is dropped, once: the last one that isn't the day's first main lift or a full-body day's leg exercise. The day's reason line says which and why (`training.yaml` `session`: `drop_when_over`). It can leave a day one exercise below the minimum for that length.
- [x] **P9. Training at home lost exercises.** Fixed in the exercise catalogue commit: 7 home versions (band lat
  pulldown, dumbbell pullover, bench dip, dumbbell calf raise, sissy squat, dumbbell leg curl, band face pull), most of
  them the books' own substitutions. The beginner at home now has nothing removed (persona 1).

### LPP (3): Legs/Push/Pull, 16 weeks (two 8-week blocks), 6 days

- [x] **L1. Who gets it:** intermediate and advanced lifters who train 6 days ((3) p. 8; days in the order Legs, Push,
  Pull, Legs, Push, Pull, p. 27). None of the 5 personas trains 6 days, so their plans didn't change.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **L2. %1RM:** 104 of the 704 exercise entries load the main lifts as a % of a one-rep max. The app doesn't know
  anyone's one-rep max, so it shows the effort that % means for those reps (standard RPE chart, Tuchscherer 2008; a
  formula, not from your books). Example: 5 reps at 81% → about RPE 8. Alternative: ask for a one-rep max (or estimate
  it from logged sets) and show kilograms.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **L3. The lighter week:** block 2 starts with a deload week (week 9, (3) p. 85). Its lower sets and effort are
  already in the tables, so the app doesn't lower them again; it only keeps last time's weights that week.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **L4. Supersets:** 72 entries are supersets (see P5: shown one after the other for now).
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **L5. New tag `shoulderElevation`** (shrugs) and **new equipment `exerciseBall` and `abWheel`** (gym only), so
  the Swiss-ball leg curl and the ab-wheel rollout aren't given to people training at home without them.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **L6. Swap rule change:** a substitute that loads different joints now costs 2 points (`training.yaml`
  `substitute_penalty.different_joints`), so a pull-up is swapped for a lat pulldown, not the new one-joint
  "lat pull-in". App setting, not from a book.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- **Video links:** LPP has both clickable and printed links ((3) pp. 101–103). 4 are new: cable pull-through,
  snatch-grip shrug, spider curl, cable upright row. The rest are the same as Fundamentals'.
- **Without a photo:** single-arm lat pull-in, machine lateral raise, single-leg leg press, Smith machine reverse lunge.
- [x] **Close photos, not exact:** barbell floor skull crusher (EZ-bar skull crusher on a bench), seal row (lying
  cambered-bar row), lateral band walk ("monster walk"), dip (chest dip on bars; tagged "machine", as a dip station).
  **Decided (2026-11-21):** keep as it is (the current behaviour).

### Upper/Lower (1): size and strength, 9 weeks, 5 or 6 days

- [x] **U1. Who gets it:** intermediate and advanced lifters training 5–6 days whose goal is strength (it's the strength
  and size program); for muscle on 6 days LPP scores higher. On 5 days it uses the book's order Upper 1, Lower 1,
  Upper 2, Lower 2, Upper 3 ((1) p. 28). Persona 3 (advanced, strength, 5 days) moved to it from Fundamentals.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **U2. Lighter weeks:** weeks 1, 4 and 7 open each 3-week wave with lower %1RM ((1) pp. 11, 60), so week 1's main
  lifts read as about RPE 5 (e.g. 70% for 6 reps). That's the book's ramp-in, already in the tables.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **U3. Weak-point slots:** 36 entries say "pick an exercise for your weak point" ((1) p. 59 table). The app has no
  question for weak points, so it fills each slot with the first option from the book's table that isn't already in the
  session (upper: dumbbell curl, cable lateral raise, cable fly, hammer curl, cable kickback, shrug; lower: standing
  calf raise, seated calf raise, leg extension, lying leg curl, hip abduction, bicycle crunch), with a reason line saying
  it can be swapped. Alternative: a "weak point" question in onboarding.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- [x] **U4. Rep notation** like "10/10" or "7/7/7" (two or three back-to-back parts of one set: complexes and 21s) is
  shown as the book writes it.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- **Video links:** this book prints its own demo videos ((1) pp. 79–82), different ones for some of the same exercises.
  An exercise keeps the first book's video (Fundamentals, then LPP); this book's video was used for the 12 new
  exercises that have one and for 21 older exercises that only had a search link.
- **Without a photo:** standing cable hip abduction, sliding leg curl.
- [x] **Close photos, not exact:** California press (JM press photo), Bulgarian split squat (split squat photo),
  chest-supported machine row ("lever iso row").
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- **Swap change seen here:** for a sore shoulder, the bench press now becomes the new barbell floor press (same bar,
  shorter range) instead of the dumbbell floor press.

### Exercise catalogue (135 exercises)

- Every exercise the programs use is in the catalogue, each with where it comes from (`source`): the program books it's
  in, or "Rafeqi" for the alternatives, warm-up moves, stretches and cardio the app picked itself.
- [x] **E1. Swap rule:** a substitute you can't add weight to (bands, bodyweight) costs 1 point
  (`substitute_penalty.unloaded`), so a gym keeps the cable pulldown for a pull-up and home gets the band. App setting.
  **Decided (2026-11-21):** keep as it is (the current behaviour).
- **Without a photo (11):** foam rolling (added 2026-11-21), cable triceps kickback, single-leg lying leg curl, single-arm lat pull-in, machine lateral
  raise, single-leg leg press, Smith machine reverse lunge, standing cable hip abduction, sliding leg curl, band lat
  pulldown, dumbbell leg curl. The list is fixed in `tests/backend/test_book_programs.py`, so a new one is noticed.

#### Fundamentals exercises

- 35 new exercises, each with its movement tags, muscles, how-to, cues and common mistakes written in my own words
  (EN + AR), the book's substitutions ((4) pp. 27–29) as alternatives, and a Free Exercise DB photo where one exists.
- **Video links:** the Fundamentals book prints its 27 demo-video links as plain text ((4) pp. 88–91, no clickable
  link in the PDF). All 27 were extracted and put on their exercises (8 of them on exercises the catalogue already had:
  back squat, deadlift, leg extension, standing calf raise, bench press, military press, lateral raise, face pull).
  Exercises the book has no video for keep a YouTube search link.
- **Without a photo** (the Free Exercise DB has none): cable triceps kickback (`ex_cable_kickback`), single-leg lying
  leg curl (`ex_single_leg_lying_curl`). The app shows its placeholder for them.
- [x] **Close photos, not exact:** assisted dip uses the dip-machine photo, bicycle crunch the "air bike", single-leg hip
  thrust the single-leg glute bridge, chest-supported T-bar row the lying T-bar row. Say if you'd rather have no photo.
  **Decided (2026-11-21):** keep as it is (the current behaviour).

## Part B3: recipes and foods

The 49 recipes of (7) pp. 4–40 are in `data/catalogue/recipes.yaml` (42 meals and 7 treats), plus 6 Egyptian staples
the book doesn't have (`source: Rafeqi`). Every amount was read **by eye** from the page images
(`data/private/books/07-diet-cheat-recipes/images/`), never from the OCR, which misreads the book's Arabic digits
(٥ as "O", ٠ as "."). Calories and macros are always worked out from the foods table, never typed in. Steps are in our
own words (EN + Egyptian Arabic); the app never shows the book's text. Brand names printed in the book (oil spray,
tomato paste, cheeses, bread, instant coffee, tuna, yogurt) are replaced by generic names everywhere.
The foods table now has 150 foods (52 added for the recipes), all from USDA FoodData Central SR Legacy with their
`fdc_id`; 14 of them are approximate (no USDA or book 5 entry, see F1). Book 5 had none of the missing foods.

### Amounts read with low or medium confidence (the best reading is used)

- [ ] **R1. "IO" = 15 min:** p. 5 (strips marinating), p. 25 (biscuit dough rest), p. 29 (qatayef batter rest), p. 33
  (vegetables: covered, then uncovered), p. 39 (pizza kneading and sauce roasting). The OCR reads "10"; in this font
  ١٥ and a Latin "10" look alike. **Now:** 15 min everywhere (p. 25 prints both kinds of number, and its oven time is
  ٢٠). **Instead:** 10 min.
- [ ] **R2. p. 4, oat bread: baking powder "½ spoon"** (size not printed). **Now:** ½ tbsp = 6 g. **Instead:** ½ tsp = 2 g
  (more usual for 50 g oats). Either way it adds no calories.
- [ ] **R3. p. 4, shawarma: Greek yogurt.** 1 spoon for the chicken, then "the rest of the yogurt" for the garlic sauce,
  with no amount. **Now:** 60 g in all (Rafeqi's estimate). **Instead:** another amount.
- [ ] **R4. p. 10, smoky beef: "a piece of pepper".** **Now:** half a pepper, 60 g. The tomato (no amount) is 1 medium,
  120 g, and the eggplant 150 g (estimates).
- [ ] **R5. p. 11, sausage and liver: section labels.** The label "liver" sits on the paragraph about the minced-beef
  balls (the sausage); the liver is the second paragraph. **Now:** read that way, as one recipe with both and the pasta
  sauce (80 g mince, 80 g liver, 120 g cooked pasta a serving). **Instead:** split it into sausage, liver and pasta.
- [ ] **R6. p. 22, protein pancakes: the leavener is printed twice** ("1 spoon baking powder" and "1 tsp" spelled
  "بيكنج بودر"). **Now:** 1 tsp baking powder (4 g) + 1 tsp baking soda (5 g). Both are a lot for 50 g flour.
  **Instead:** one teaspoon of baking powder only.
- [ ] **R7. p. 24, brownies: oil and baking powder.** Oil is added with no amount: **now** 1 tsp for the tray (1.25 g a
  piece). Baking powder "½ spoon": **now** ½ tsp (2 g); ½ tbsp would be 6 g.
- [ ] **R8. p. 26, cheesecake: the Greek yogurt.** The steps say "a cup" (about 240 g), the nutrition box "one large tub";
  the tub size isn't printed. **Now:** 170 g (the printed 22 g protein fits 170 g yogurt + 2 egg whites). Vanilla
  "1 spoon": **now** 1 tbsp (13 g); probably a teaspoon (4 g).
- [ ] **R9. p. 27, milkshake: "a piece" of areesh cheese.** **Now:** 50 g. Sweetener "3 to 5 sachets": the middle, 4.
- [ ] **R10. p. 28, cupcakes: the oat flour has no amount** (it's the main ingredient). **Now:** 40 g (estimate). Dark
  chocolate "one square in each cup", number of cups not printed: **now** 3 squares (15 g). "One scoop of protein or
  cocoa": **now** the whey (30 g).
- [ ] **R11. p. 29, qatayef: baking powder "½ spoon"** → ½ tsp (2 g). Filling "dates or nuts", no amount: **now** 20 g
  dates.
- [ ] **R12. p. 30, tiramisu: "a tub" of Greek yogurt** → 170 g (tub size not printed).
- [ ] **R13. p. 34, both rice recipes: water "covering the rice by two spoons"** (a depth, not a volume). Water has no
  calories, so the app lists no water amount; the steps say "hot water to just above the rice".
- [ ] **R14. p. 36, tuna salad: "a can of tuna"** → 120 g drained (a common 160 g can). Can size not printed.
- [ ] **R15. p. 38, molokhia: "half a bag"** → 200 g (bags are commonly 400 g). Bag size not printed.
- [ ] **R16. p. 39, pizza: yeast "½ spoon"** → ½ tsp (1.5 g); ½ tbsp would be 4.5 g.
- [ ] **R17. p. 40, lentil soup: the lentils have no amount** (only the heading "lentils:"). **Now:** about 30 g dry
  (75 g cooked), marked `base_amount: rafeqi`.
- [ ] **R18. p. 20, pigeon: "two cloves" of mastic** → 0.2 g.
- [ ] **R19. Smaller readings marked medium:** p. 4 sumac is printed "سماء" (a typo; read as sumac); p. 19 coriander is
  printed "كزبرو"; p. 14 "an onion" = 1 medium (110 g); p. 7 and p. 16 "juice of 1 lemon" = 30 g (Egyptian lemons give
  about 15 g); p. 31 "the greens" (الخضرة) = parsley (which herbs isn't printed); p. 36 sun-dried tomatoes: dry or in oil
  isn't printed (**now** dry, 258 kcal/100 g; in oil would add fat).
- [ ] **R20. Amounts the book leaves out entirely** (vegetables, spices, herbs) use Rafeqi's estimates: the draft's
  suggestion where it made one (e.g. 80 g peppers in the quesadilla, 50 g mushrooms in the omelette, 250 g vegetables
  for the mahshi, 60 g vine leaves), otherwise a default (1 g "pinch" of a spice, 5 g fresh herbs, 30 g onion, 60 g
  tomato, 50 g pepper, 100 g "tomato juice" = blended tomato). They show on the recipe page as "about … g".

### Spoon sizes (the book says "spoon" without saying which)

- [x] **S1.** A plain "spoon" (معلقة/ملعقة) is read as a **tablespoon** (15 ml: dried spice 7 g, dried herbs 4 g, tomato
  paste 16 g, mustard and hot sauce 15 g, Worcestershire 17 g, balsamic 16 g) and "small spoon" as a teaspoon. For the
  leaveners (pp. 4, 22, 24, 29, 39) a teaspoon is more likely (R2, R6, R7, R11, R16). Only the sauces and spices change
  calories, and only by a few kcal.

### Servings and amounts "from your diet plan"

- [ ] **V1. Servings.** The book never prints servings. **Now:** every recipe is 1 serving (written as one person's
  portion; p. 25's printed nutrition matches the whole batch), except the **brownies: 4 pieces** (4 eggs, one tray).
  **Instead:** other servings per recipe.
- [ ] **V2. Batch** (how many servings you cook at once; the cooking time counts once): Rafeqi's choice per recipe. 1 for
  fresh dishes (eggs, salads, sandwiches, pancakes); 2–4 for stews, chicken marinades, rice, soups, lasagna, mahshi and
  vine leaves, matching how long they keep.
- [ ] **V3. "The amount in your diet plan".** (7) p. 62 says to follow your plan's portions, so many recipes print no
  amount for the main protein or carb. Each has a Rafeqi base serving, marked `base_amount: rafeqi`, and the meal planner
  scales the whole recipe in quarter portions anyway (½–2½). Base servings, as eaten: chicken breast 150 g cooked, lean
  beef 120 g cooked, beef mince 120 g cooked (80 g next to the liver), liver 80 g, tilapia 150 g cooked, pigeon 150 g,
  rice 150 g cooked, oat pasta 150 g cooked (lasagna sheets 120 g), pasta 120 g cooked, 2 eggs, 4 egg whites,
  1 tortilla (45 g), 1 bun (60 g), 2 slices oat bread (60 g), oats 40 g, okra 150 g, "any vegetables" 100 g green beans +
  100 g broccoli, lentils 75 g cooked. **Instead:** other base servings.
- [ ] **V4. Raw and cooked.** Recipe grams are "as eaten", like the foods table (cooked meat, rice, pasta and legumes;
  vegetables raw). Printed raw or dry amounts were converted: p. 12 beef 200 g raw → 145 g cooked; p. 19 oat pasta 50 g
  dry → 125 g cooked; p. 40 chickpeas 25 g dry → 55 g cooked. Sautéed mushrooms, grilled eggplant and boiled cauliflower
  use the raw vegetable's values (a few kcal difference).
- [ ] **V5. Recipes that are mostly one food.** The four p. 7 marinades and the p. 8 chicken recipes are chicken and
  spices only, and the p. 34 rice recipes are rice only: the book expects the rest of the plate from your diet plan. The
  planner treats each as a whole meal (the day still meets its calories and protein, but a meal can be "Tandoori chicken
  × 2"). The book gives no cooking method for the marinades (only the video); the app adds "grill, pan-cook or air-fry
  until cooked through" (15 min timer). **Instead:** pair them with a side (rice, bread, salad) as one recipe, or add a
  "side dish" kind.
- [ ] **V6. Alternatives inside a recipe.** p. 21 sambousek "chicken or beef": the chicken version is in the recipe, beef
  is in the steps. p. 14 mahshi "eggplant, zucchini or peppers": zucchini. p. 32 "sweet potato and potato": potato.
  p. 9 "oat bread or baguette": oat bread.

### Printed nutrition vs the app's numbers (worked out from the foods table)

- [ ] **N1. p. 25, oat biscuits** (whole batch): printed 203 kcal, 34 g carbs, 3.5 g fat, 9 g protein. The app: 218 kcal,
  38 g carbs, 3.5 g fat, 9.5 g protein (+7% kcal, from USDA oats at 389 kcal/100 g). Close: confirms the reading.
- [ ] **N2. p. 26, cheesecake** (whole batch): printed 157 kcal, 14 g carbs, 0.3 g fat, 22 g protein. The app: 189 kcal,
  20 g carbs, 1.1 g fat, 25 g protein (+20%). The difference is the 100 g strawberries and 13 g vanilla (the box may
  leave them out) and USDA's fat-free Greek yogurt (59 kcal/100 g). With a teaspoon of vanilla (R8) it's about 185 kcal.
- [ ] **N3. p. 21, sambousek** (printed **per piece**): chicken 84 kcal, 14.5 g carbs, 0.5 g fat, 5.5 g protein; beef
  105 kcal, 14.5 g carbs, 2.6 g fat, 6 g protein. Pieces per tortilla aren't printed, so it can't be matched to a serving.
  The app's serving (1 tortilla, 150 g chicken, 20 g cheddar) is 458 kcal, 28 g carbs, 13 g fat, 56 g protein: far more
  filling than the book's pieces, which hold only about 15 g chicken each. **Instead:** a smaller base amount.

### Foods: proxies and approximate foods

- [ ] **F1. Approximate foods** (no USDA or book 5 entry; the closest generic USDA food, "approximate:" in the source):
  cajun seasoning (chili powder), seven-spice and meat spice mixes (allspice), Italian seasoning and mixed dried herbs
  (oregano), tandoori and biryani mixes (curry powder), fish spice mix (cumin), sumac (paprika), nigella (cumin seed),
  smoked paprika (paprika), mastic (counted as zero), baking powder (counted as zero: the USDA baking-powder rows fail
  the loader's kcal-vs-macros check), oat pasta and oat lasagna sheets (whole-wheat pasta, cooked), chocolate peanut
  butter (peanut butter). All but the oat pasta are used by the gram, so they barely change a meal.
- [ ] **F2. Proxies** (`data/private/b3/foods_notes.md`): baladi bread = whole-wheat pita; white cheese (gebna beida) =
  feta; areesh = 1% cottage cheese (also for the book's 0% areesh); light cream cheese = low-fat cream cheese. New: light
  cheese slices and light cheddar = low-fat cheddar; Egyptian rice and basmati = long-grain white rice, cooked; beef
  fillet and beef cubes = the lean braised beef already in the table (fillet broiled is 194 kcal vs 190); "tomato juice"
  (عصير طماطم) = blended fresh tomato; pigeon = USDA "Dove, cooked (includes squab)"; 0% plain yogurt = low-fat yogurt;
  sweetener sachets = saccharin tabletop sweetener (3.6 kcal a sachet); vanilla = imitation vanilla extract without
  alcohol (the real extract's alcohol calories fail the kcal check).
- [ ] **F3. Fava beans grocery ratio** is 1.0 (canned, ready ful). If you buy dry beans it's about 0.4.
- [ ] **F4. Whey protein and almond milk have no replacements** (role `flavour`): otherwise removing an egg offered
  "16 g whey" or "300 g almond milk". Removing them from a recipe just leaves them out. Oat flour and oats, and chocolate
  peanut butter and peanut butter, are the same food in another form (`base`), so one is never offered as the other's
  replacement (tested).
- [ ] **F5. Worcestershire sauce contains anchovies** but isn't tagged "fish" (17 g of sauce). **Instead:** tag it, which
  drops the beef parcel and the Worcestershire strips for anyone who dislikes fish.
- [ ] **F6. Salt and spices are now ingredients** (1 g, "a pinch"), so they're on the grocery list as monthly staples
  (salt 250 g, cajun 50 g…). Water and broth are left out (no calories; the steps mention them).

### Recipes and how the app uses them

- [ ] **K1. Treats.** The 7 recipes of the book's desserts section (brownies, oat biscuits, cheesecake, strawberry
  milkshake, cupcakes, qatayef, tiramisu) are `kind: treat`. The meal planner never picks a treat, in any pass (also
  when it borrows recipes from other meal times), and neither do meal swaps or the rebalancing snack (tested).
  **No screen lists treats yet**: a treat only shows on its own recipe page (`/api/recipes/<id>`), so nobody can reach
  one from the app today. **Instead:** a "Treats" list, or one planned treat a week (C6, cheat meal).
- [ ] **K2. Borderline kinds.** The two pancakes (pp. 22–23, in the book's pancakes section; the chocolate one has
  chocolate peanut butter) and the pizza (p. 39, "other") are meals. **Instead:** make any of them treats.
- [ ] **K3. Rafeqi recipes kept (not from the books):** ful medames with eggs & baladi bread, koshary, lentil soup with
  bread & grilled chicken, shakshuka, gebna & baladi sandwich, zabadi with banana & oats. The book has no ful, koshary,
  shakshuka, cheese sandwich or yogurt bowl; its own lentil soup (p. 40) is a small blended soup and is in the app too.
  Without them there would be few quick breakfasts and snacks. The 4 other samples (chicken & molokhia, fish & rice,
  kofta & tahini, chicken & potatoes) are gone: the book has its own versions.
- [ ] **K4. Times.** The book's time when printed, else Rafeqi's estimate. Waiting time counts as prep: the pizza
  (15 min kneading + 4 h rise = 255 min) and the hot chickpea cup (2 h soak) are almost never picked for someone with
  30–60 min to cook. **Instead:** leave passive time out of the cooking limit.
- [ ] **K5. The diabetes persona (lactose allergy, 30 min to cook) still has the cooking limit eased**, as before the
  recipes: the only quick dairy-free breakfast is ful (at most 4× a week); the egg dishes take 20 min. The beginner woman
  and the shoulder man, who needed it before, no longer do.
- [ ] **K6. Videos.** Each book recipe keeps its YouTube link (`video_url`, sent as `videoUrl` with the recipe). The recipe
  screen doesn't show it yet (the design has no video button on recipes).

### Other book facts checked by eye

- [ ] **W1. Water, (7) p. 60** (read by eye now): "drink at least **4 litres** of water a day". The app shows about 1 ml per
  kcal ((2) p. 162, decision C7), e.g. 2.5 L for 2,500 kcal; (8) p. 5 says 4.5 L. **Now:** unchanged (C7). **Instead:**
  a 4 L minimum, or mention the book's 4 L in the water tip.
- [ ] **W2. Exchange table, (8) p. 2** (read by eye): carbs swap as 100 g rice = 100 g oat pasta = 100 g freekeh, brown,
  basmati or jasmine rice or quinoa = 400 g sweet potato or potato = 8–9 rice cakes = 5–6 slices brown toast =
  4 whole-wheat tortillas (35 g each). That only works with **dry** grain weights (100 g dry rice ≈ 360 kcal ≈ 400 g raw
  potato). Protein: 100 g of fish, meat, chicken, turkey or liver = 4 eggs = 6–8 egg whites = 1 scoop protein.
  **Now:** no change: the ingredient swap matches by the macro itself (carbs for a carb, protein for a protein; D13),
  which gives the same result in cooked weights.

### Found while working on B3 (not about the books)

- [ ] **B1. The meal optimizer got slow with 55 recipes.** A near-perfect first day has a cost close to 0, where the
  solver's relative gap never closes, so it searched until its 10 s limit (the 5-meal persona took 14 s a week, the
  backend tests hours). **Fixed:** a constant added to the cost makes the 2% gap work as a small absolute tolerance
  (a few kcal), so every day ends on the gap, in under a second, with the same result on any machine (tested).

---

## Part N: portion limits per meal (`data/rules/nutrition.yaml` `meal_parts`)

Since 2026-12-08 every meal is sized by two dials only, its protein food and its carb food (spec
`docs/superpowers/specs/2026-12-08-nutrition-rebuild-design.md` 6.2). Each food moves in kitchen steps between a min and a
max for one meal. The values the FAQ's exchange table (p. 2) gives are used as they are; these are Rafeqi's guesses
(`placeholder: true`). Confirm or change them after a week of use.

- [ ] **N1. Meat and fish in two-protein dishes:** `beef_mince` and `beef_liver` 50–250 g in 25 g steps (50 g so the
  sausage-and-liver pasta can split its protein); `pigeon` 100–250 g cooked.
- [ ] **N2. Turkey slices:** `turkey_breast` 50–200 g in 25 g steps. The spec's 100–250 g is for a cooked breast; the
  catalogue's turkey is smoked slices, which a sandwich uses in smaller amounts.
- [ ] **N3. Tuna:** `tuna` 50–150 g drained, 25 g steps.
- [ ] **N4. Dairy:** `cottage_cheese` 50–150 g (25 g steps; never the old 250 g), `greek_yogurt` 100–250 g (50 g steps).
- [ ] **N5. Beans:** `fava_beans`, `lentils`, `chickpeas` 100–250 g cooked, 25 g steps.
- [ ] **N6. Rice and grains, raw:** `rice_raw`, `basmati_raw`, `jasmine_raw`, `brown_rice_raw`, `freekeh_raw`,
  `quinoa_raw`, `pasta_raw`, `oat_pasta_raw` 25–125 g raw in 25 g steps (the FAQ's unit is 100 g; the max is a guess).
- [ ] **N7. Flours:** `oat_flour` 30–100 g (10 g steps), `whole_wheat_flour` 50–150 g (pizza dough).
- [ ] **N8. Breads:** `oat_bread` 1–3 slices (30 g), `tortilla` 1–2 (45 g), `bun` exactly one (60 g, so a burger's carb
  doesn't move), `baladi_bread` ½–1½ loaves (45 g steps).

New foods added for the meal list (2026-12-08), values from memory of USDA SR Legacy, to check against FoodData Central:

- [ ] **N9.** `kiwi` (168153), `pineapple` (169124), `salmon` (175168, farmed, cooked), `mullet` (173690: the id is the
  least sure), `asparagus` (168389), `hazelnuts` (170581), `cashews` (170162, raw), `pecans` (170182); and the raw carbs
  `rice_raw` (169756), `brown_rice_raw` (169703), `quinoa_raw` (168874), `pasta_raw` (169736), `potato_raw` (170026),
  `sweet_potato_raw` (168482). Approximate entries: `basmati_raw` and `jasmine_raw` use long-grain white rice,
  `freekeh_raw` uses dry bulgur, `oat_pasta_raw` uses dry whole-wheat pasta.

- [ ] **N10. Day accuracy and rebalancing (app settings):** each day within ±50 kcal of the target
  (`meals.calorie_tolerance_kcal`; it was ±5%, about ±100 kcal at 2,000 kcal), and after an ingredient change each dial
  moves at most 2 steps (`ingredients.max_dial_change`) before a snack is suggested instead. Tighter days mean fewer
  meal combinations fit; if swaps start offering few choices, ±75 is the next step.

- [x] **N11. Protein above target at high calories.** The book's diet meals are lean, so when a day needs a lot of
  calories and the carb food is at its maximum (N6: rice and pasta at most 125 g raw a meal), the rest comes from protein.
  Example: an average man building muscle on 3 meals (2,860 kcal, 176 g protein target) gets about 240 g protein a day.
  The planner now prefers less protein when it can, but the real lever is the carb maximums. **Choose:** raise the
  maximum raw rice/pasta for one meal (e.g. 150 or 175 g), or accept the extra protein.
  **Decided (2026-12-08):** keep the maximums as they are (the extra protein is accepted).

## Part F: muscle focus (`data/rules/training.yaml` `focus`)

Built from the approved design (`docs/superpowers/specs/2026-11-22-muscle-focus-design.md`). The rule section is a
**placeholder** apart from one number; each item says what the app does now.

- [ ] **F1. Weekly ceiling: 20 sets per muscle (from a book).** (1) p. 72 and (3) p. 92: 10–20 sets per body part per week
  "for intermediate-advanced trainees". **Now:** the focus never takes the chosen muscle over 20 counted sets a week.
- [ ] **F2. Extra sets, reps and rest (placeholder).** The books don't give a specialization dose. **Now:** the heavy lift is
  3 sets of 4–6 at RPE 8 with 150 s rest on 2 days, the growth exercise 2 sets of 10–15 at RPE 8 with 75 s rest on 1 day:
  8 extra sets a week. The design said "about 6–8".
- [ ] **F3. Block length (placeholder).** 6–8 weeks as the design says. **Now:** Home suggests a decision from week 6; the plan
  stops applying the focus after week 8.
- [ ] **F4. Maintenance volume (placeholder).** No book gives the least sets that keep a muscle. **Now:** other muscles are
  never trimmed below 4 sets a week, nor an exercise below 2 sets.
- [ ] **F5. The experience gate.** (4) p. 87 talks about "beginners and early intermediates" and 10–15 sets; the design says
  intermediate and advanced only. **Now:** beginners are refused with a plain reason (no book quote yet).
- [ ] **F6. Which exercise for which muscle.** The catalogue only knows body regions (arms are one region, calves are
  "shin"), so each muscle lists its own exercises, best first, in the rule. **Instead:** tell me a different first choice
  for any muscle. The exercise must be one the person's equipment and injuries allow and not harder than their level.
- [ ] **F7. When the session is already full.** If no other exercise can give up sets without going under maintenance volume,
  the extra growth exercise is left out of that day (then the heavy lift), and the plan says so. In a 45-minute session of
  the sample program that happens on most days.
- [ ] **F8. Chest and back refusals.** A chest focus is refused only when the chest itself is injured; a shoulder injury just
  filters the pressing exercises (as it does for the whole program). Back counts the upper and lower back.

---

## Part S: external sources for nutrition rules

Every nutrition number was checked against public guidelines, position stands and original papers. The full details
(citations, DOIs, exact quotes, verdicts) and a proposed `sources:` YAML field for "Why this plan" are in
[`docs/research/2026-11-30-nutrition-sources.md`](../docs/research/2026-11-30-nutrition-sources.md). Out of 24 rules
or values: 11 match a source, 4 sit inside a source's range, 6 differ, and 3 have no source (they're app settings).
These are the decisions. **Decided 2026-11-30: the owner said "do every suggestion" for S1–S11** (what was
built is under "Done" below). S12 waits for a copy of the guidelines.

- [ ] **S1. Activity factor without training (also N8).** FAO/WHO/UNU 2004 and EFSA 2013 never go below **1.4** for a
  sedentary adult. The app uses 1.2 / 1.375 / 1.55, so `maintain` eats about 14 % under maintenance until the review
  catches up. **Instead:** 1.4 / 1.6 / 1.8 (EFSA's steps), citing FAO + EFSA, which removes the placeholder.
- [x] **S2. Pregnancy and breastfeeding (safety).** EFSA: +260 kcal (2nd trimester), +500 (3rd) and +500 while
  breastfeeding, on top of maintenance. The app gives maintenance only. **Instead:** no nutrition plan, with "follow
  your doctor or midwife", or ask the stage and add EFSA's extra.
- [x] **S3. Carb floor 50 g.** That's the "prevents ketosis" level (EFSA). The adult RDA is **130 g** (US DRI), and
  carbs are often under the 45 % AMDR with the app's protein. **Instead:** `min_g: 130`, taking the room from fat (to
  20 %) and then protein (to about 1.6 g/kg).
- [x] **S4. Protein above every range at maintenance or in a surplus.** Lean men get 2.5–3.0 g/kg body weight. ISSN
  1.4–2.0, Morton 2018 "no further gain above 1.62", ACSM 1.2–2.0. While dieting the book's slide matches Helms/ISSN
  (2.3–3.1 g/kg lean mass). **Instead:** about 1.6–2.2 g/kg body weight outside a deficit, or keep it as it is (C1) and
  show the sources as context.
- [x] **S5. Kidney disease is not asked (safety).** KDIGO 2024: 0.8 g/kg/day for chronic kidney disease stages 3–5.
  The app's protein is 2–4 times that. **Instead:** a health-check question that sends the person to their doctor and
  doesn't raise protein.
- [x] **S6. The calorie floor can be above maintenance.** A small, older, mostly-sitting woman (50 kg, 150 cm, 60 y)
  has a maintenance of about 1,170 kcal, so "lose fat" gives her 1,400, which is a surplus. **Instead:** cap the floor at
  maintenance and say a dietitian should set her deficit.
- [x] **S7. Ramadan with diabetes (safety).** WHO EMRO and IDF-DAR 2021: people with diabetes need a doctor's fasting
  plan before Ramadan. The app shows only the general health-check line. **Instead:** a specific EN + AR message, plus a
  "drink water between iftar and suhoor" tip on Ramadan days.
- [x] **S8. Beginner surplus 25 %.** Iraki et al. 2019: about 10–20 % for novices and intermediates. **Instead:** 20 %,
  or keep the book's 25 % and add a weekly-gain check (0.25–0.5 % of body weight).
- [x] **S9. Water for small eaters.** 1 ml/kcal gives 1.5 L at 1,400 kcal. IOM's drinks share is about 2.2 L for
  women, and both IOM and EFSA say heat needs more. **Instead:** a minimum of 2.0 L (women) / 2.5 L (men).
- [x] **S10. Healing protein source.** 1.5 g/kg is in ESPEN **2017** ("per kg ideal body weight"), not in the 2025
  update the rule cites. **Instead:** cite 2017 for the number and drop `protein_floor_g_per_kg` from
  `placeholder_fields`. Fibre 30 g is inside IOM/EFSA/WHO (25–38 g) and could cite them.
- [x] **S11. Show the sources in the app?** The proposal is a `sources:` list per rule with a "Matches / Within range /
  Differs" badge on "Why this plan" (research doc section 6). I'd show only matches and ranges until S1–S10 are decided.
- [ ] **S12. Egypt's own guidelines.** The National Nutrition Institute's food-based dietary guidelines exist (FAO
  confirms) but aren't online. A copy from the NNI would be the best local source.

**Done 2026-11-30 (S1–S11, branch `feat/apply-sources`).** Where a decision offered two options, the first (safer) one
was built unless noted:
- S1: `nutrition.activity_standard` is 1.4 / 1.6 / 1.8 (EFSA 2013), `kind: formula`, no longer a placeholder.
- S2: the health step asks the stage when pregnant (1st / 2nd / 3rd trimester, breastfeeding, gave birth and not
  breastfeeding; `profiles.pregnancy_stage`). Calories are maintenance + EFSA's extra (+70 / +260 / +500 / +500 / 0),
  whatever the goal, and the plan always says to follow the doctor or midwife. **The second option was built** (ask
  the stage and add the extra) rather than "no plan", so pregnant and breastfeeding women still get their meals.
  Without a stage (answered before 2026-11-30) calories stay at maintenance and the plan asks for it.
- S3: `carbs.min_g` 130; fat makes room first (to 20 % of calories), then protein (to 1.6 g/kg, `protein_min_g_per_kg`).
  If there's still no room, carbs are what's left and the plan says to ask a dietitian.
- S4: protein is at most 2.2 g per kg of body weight when calories aren't under maintenance
  (`protein.max_g_per_kg_outside_deficit`). In a deficit the book's slide stays (it matches Helms and the ISSN).
- S5: a "Kidney disease" health question (`profiles.kidney_disease`, `safety.kidney`): protein at most 0.8 g/kg
  (KDIGO 2024), and the plan sends the person to their doctor or a kidney dietitian. It counts as a health "yes".
- S6: the calorie floor is never above maintenance; then calories stay at maintenance and the plan says a dietitian
  should set the deficit (`calorie_floor.explain_cap`).
- S7: Ramadan + diabetes adds its own line to the plan (`nutrition.ramadan.diabetes`), and every Ramadan day on the
  Nutrition screen shows the water tip (and the diabetes warning when it applies).
- S8: beginners' surplus is 20 % (buildMuscle and strength). The weekly-gain check (the second option) wasn't built.
- S9: the water guide is never under 2.0 L (women) / 2.5 L (men) (`water.min_l`).
- S10: `recovery.nutrition` cites ESPEN 2017 for 1.5 g/kg and lists EFSA and WHO for the fibre; no
  `placeholder_fields` left.
- S11: every rule in research doc section 6.2 has its `sources` (checked by the rule loader). "Why this plan" shows a
  folded "Checked against N published sources" list with a **Matches** / **Within range** badge, a link and the quote.
  Sources marked `conflicts` (Hall 2008 for 7,700 kcal per kg) stay in the file and are never shown.

---

## Part T: safety and accuracy review (December 2026)

Found by checking the running app and the engine, not the rule values. The owner asked for the three safety problems and
the five accuracy ones to be fixed (branch `fix/nutrition-safety-accuracy`, 2026-12-25). Tests:
`tests/backend/test_nutrition_safety.py`, `test_nutrition_accuracy.py`, `test_engine_review.py`.

Safety:
- [x] **T1. Kidney disease.** "Why this plan" said protein was kept at 72 g while the meals had 137–191 g a day: the
  planner treats protein as a minimum, and the recipes can't go under about 140 g. **Now** no meals or groceries are
  planned; Home, Nutrition and Groceries say to see a kidney dietitian (`safety.kidney.explain_no_meals`).
- [x] **T2. Underweight.** A woman of 45 kg and 170 cm (BMI 15.6) got a fat-loss deficit with no warning. **Now** there is
  never a deficit under a BMI of 18.5, and "Lose fat" can't be chosen (`safety.underweight`; the limit is the CDC's
  "underweight" category, refusing the deficit is Rafeqi's own rule).
- [x] **T3. Health answers.** A pregnancy or kidney answer saved in Profile changed nothing until "Regenerate". **Now** the
  plan is rebuilt at once. Plans made before T1–T3 are fixed the next time the person opens the app.

Accuracy:
- [x] **T4. Activity factor.** With training, the book's low ends (1.2 and 1.5) were under the no-training levels (1.4 and
  1.6), so training 4 days a week gave *fewer* calories. **Now** it's never under the no-training level. Side effect: with
  a sitting day the factor is the same (1.4) for 2–5 training days.
- [x] **T5. The weekly review reacted to noise.** It compared two weekly averages, even of one weigh-in each. **Now** it fits
  a trend to all weigh-ins since the calories last changed and acts only when the gap is at least twice the trend's
  uncertainty: about 4 weeks with daily weigh-ins, 6 with weekly ones. In a 20-week simulation of someone whose plan is
  right, the old rule changed the calories 7–8 times and the new one 0–0.7 times. The price: a wrong plan is also
  corrected more slowly.
- [x] **T6. Meals and macros.** New weights in `nutrition.yaml` `meals.weights`. Average of 8 people: protein over its target
  +31 % → about +15 %, fat under its target −27 % → about −21 %, with fewer different meals (about 16 of 25 instead of
  23). The rest comes from the book recipes, which are lean and high in protein.
- [x] **T7. Pace labels.** "0.25 / 0.5 / 0.75 kg/wk" and "8 kg over 4 months" were fixed texts. **Now** 10 % / 20 % / 20–25 %
  less, a test keeps them equal to the rules, and only "Lose fat" asks for a pace (it did nothing for the other goals).
- [x] **T8. "Regenerate my plan"** went back to the formula's calories and the sign-up weight. **Now** a review also corrects the
  maintenance estimate (`plans.inputs.adjustments.maintenance_offset`), and Regenerate keeps it, along with the replaced
  meals and avoided exercises, and uses the newest logged weight. Calorie changes made by reviews *before* this version
  aren't kept (they came from the noisy rule).

Open, for the owner:
- [ ] **T9. Recomposition** plans expect no weight change, and the review still never adjusts them, whatever the weight does.
- [ ] **T10. Numbers to confirm:** 1 kg of weigh-in noise, twice the uncertainty, 8 weeks at most, ±25 % at most learned. They
  come from the simulation, not from a book.

## Part U: monthly amounts (2026-12-25)

The owner can get 5 kg of chicken, 1 kg of meat and 1 kg of fish a month and is happy with 4 eggs a day, so the food step
asks "How much can you get?" (`nutrition.yaml` `amount_limits`, `engine/amounts.py`; spec
`docs/superpowers/specs/2026-12-25-monthly-amounts-design.md`). Amounts only, no prices.

| # | What | Value | Source / status |
|---|---|---|---|
| U1 | Protein may drop to | 1.6 g per kg of body weight | Morton 2018 (checked for S4); that study is not about dieting, where more may help. **Owner to confirm** |
| U2 | What counts as what | turkey, pigeon → chicken; liver → meat; tuna, shrimp, sardines → fish | Rafeqi's choice |
| U3 | Spread over the week | at most 1.2 × an even day's share, always enough for one meal (180 g as bought) | App setting |
| U4 | Lunch and dinner recipes can stand in for each other | only for people with amounts | App setting: nearly every lunch is chicken, meat or fish |
| U5 | Groceries list limited foods to the next 50 g | instead of 0.5 kg packs | App setting |
| U6 | Whey protein and Greek yogurt | asked for since the five enhancements (cups and scoops a week) | Done, see Part V |
| U7 | Fat and carbs with amounts set | measured with 5 kg chicken, 1 kg meat, 1 kg fish, 4 eggs, 2 yogurt cups and 8 scoops: calories and protein are on target, but carbs are about 35–45% over their target and fat about 30–45% under (about 20–24% of calories; the guideline is 20–35%). Without amounts both are close. | Open: the foods that fill the gap (lentils, beans, bread) are lean. **Owner to decide**: accept, or let the planner add nuts, tahini or olive oil |

## Part V: five enhancements (2026-12-25)

Your calories page, surgery limits that ease off, a simple week, "What changed" and "I ate something else" (spec
`docs/superpowers/specs/2026-12-25-five-enhancements-design.md`). These settings are Rafeqi's own unless a source is named, so the owner should
check them. Tests: `tests/backend/test_calorie_choice.py`, `test_surgery_steps.py`, `test_simple_week.py`,
`test_plan_changes.py`, `test_ate_something_else.py`.

| # | What | Value | Source / status |
|---|---|---|---|
| V1 | The lowest calories a person can choose | 25% under maintenance to lose fat, 10% for other goals; never under the safety floor; steps of 50 kcal (`nutrition.yaml` `calorie_choice`) | 25%: Table 5A of the recomposition guide. 10% and the steps: Rafeqi |
| V2 | Going under the recommended calories with a health answer | needs "My doctor agreed to this"; not possible at all with kidney disease, pregnancy, a low BMI, or in an early recovery stage | Rafeqi safety rule |
| V3 | Surgery: fully protective | until week 6, or until the surgeon clears the person, whichever is later (`safety.yaml` `surgery`) | Rafeqi's own cautious choice, not from a book. **Owner to confirm** |
| V4 | Surgery: easing back, weeks 6–12 | deficit at most 20%, surplus at most 250 kcal, effort 1 RPE lower, loads × 0.92 | Same. **Owner to confirm** |
| V5 | Surgery: question no longer applies | after 26 weeks | Same |
| V6 | One cup of Greek yogurt, one scoop of whey | 180 g, 30 g (`amount_limits.week_units`) | The owner's cup; a usual scoop |
| V7 | Simple week | Sat–Sun, Mon–Tue, Wed–Fri have the same meals (`simple_week.blocks`); a dish is cooked ahead only if its recipe says it keeps | App setting, `placeholder: true` |
| V8 | "What changed" ignores small moves | protein is listed only from 5 g | App setting |
| V9 | "I ate something else" | 15 dishes with estimated portions; small × 0.7, large × 1.4 (`data/catalogue/quick_meals.yaml`) | Portions are Rafeqi's estimates, numbers from the foods table. **Owner to check the portions** |
| V10 | Logged meals and the weekly review | the review uses the lower of the person's own answer and the share of planned meals not logged as something else | Rafeqi: a week eaten off the plan says little about whether its calories are right |

Known limits: in a simple week, swapping a meal changes that one day only. Logging something else never changes the next
meals, on purpose: there's nothing to "make up for".
