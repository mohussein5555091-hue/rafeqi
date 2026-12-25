# Five enhancements: calories page, surgery steps, simple week, "What changed", "I ate something else"

Owner request (2026-12-25): "I think we need to lower the calories so we can add in the on boarding a page where the user
gets to see how many calories the nutrition plan we contain and adjust it if they want to lower it", then "Yes start in
the 5 enhancements you recommended". Branch `feat/five-enhancements`. Not pushed: the owner decides.

**Why.** The owner's plan went from 2,080 to 2,360 kcal because of one yes/no answer (surgery in the last 6 months), and
nothing on screen said so. The only way out was to answer "no", which also removed the lighter weights. The meals cost too
much and there were too many different ones.

**Rules that don't change.** Every number comes from the engine with a reason (EN + AR); every safety limit still wins; no
prices, costs or brands; no free text; every table has `user_id`.

## Approaches

| Question | Options | Picked |
|---|---|---|
| Who works out the calorie choices? | The browser does the sums; or the backend sends the whole list of allowed choices | Backend list: the numbers shown are the numbers the plan gets |
| What is stored? | A percentage; or the kcal the person chose | The kcal: it is what they saw and picked |
| Surgery | Keep yes/no; or a date + "cleared by the surgeon" that eases off in steps | Date + cleared |
| Simple week | One day repeated 7 times; or 3 blocks of days (2 + 2 + 3) | Blocks: cook once for 2–3 days, and small monthly amounts of fish and meat still fit in one block |
| "Ate something else" | On the planned meal row; or its own table | Own table by real date: the plan repeats and is rebuilt, the log must stay |

## 1. Your calories (and whey and yogurt limits)

- A new step **Your calories** after Food, before Review; also in Profile. Optional: Next without touching it keeps the
  recommended calories.
- Shows the recommended calories, protein/carbs/fat, and the expected weekly change. − / + move through the choices the
  backend sends (`GET /api/onboarding/calories`): 50 kcal apart, from the recommended number down to the lowest allowed.
  Never above the recommended number.
- Lowest allowed: 25% under maintenance when the goal is losing fat, 10% for other goals (`nutrition.yaml
  calorie_choice`), and never past an existing limit (1,400 kcal, fastest weekly loss).
- With a health answer "yes" the limit is 15%. Below it the person must tick "My doctor agreed to this". Changing the
  health answers clears the tick.
- Can't be lowered at all: pregnancy, underweight, kidney disease, the first recovery stages. The page says why.
- `PUT /api/onboarding/calories` refuses anything else (422). After onboarding it rebuilds the plan at once.
- The weekly review still moves calories by the weigh-in trend, from the chosen number; it can raise them.
- **Monthly amounts** get `yogurt_cups_per_week` (Greek yogurt, 180 g a cup) and `whey_scoops_per_week` (30 g).
  Empty = no limit, 0 = none.

## 2. Surgery in steps

- "Surgery in the last 6 months: yes" asks the date and "Has your surgeon said you can train and diet normally?".
- Steps (`safety.yaml surgery`, Rafeqi settings, not from a book):
  - **protect**: under 6 weeks, or not cleared, or no date: today's limits (15%, 85% loads, RPE −1, +30 s);
  - **easing**: cleared and 6–12 weeks: 20%, 92% loads, RPE −1, normal rest;
  - **done**: cleared and 12 weeks, or 26 weeks: the answer stops counting by itself.
- Another health "yes" keeps the full limits. Recovery mode's own limits (lifting, bending) are separate and stay.
- The step is saved with the plan, so moving to the next one rebuilds the plan (as any changed health answer does).

## 3. Simple week

- Food step: "How many different meals?" **A few, repeated** / **Lots of variety** (`profiles.meal_variety`; everyone
  stays on variety until they choose).
- Simple: the week is planned as Sat–Sun, Mon–Tue, Wed–Fri; every day of a block eats the same. Breakfasts and snacks
  prefer ones already used that week. Each block may use its days' share of the monthly amounts.
- Lunch and dinner cards say "Cook for 2 days" on the first day and "Already cooked on Saturday" after it.
- A Ramadan day and an ordinary day never share a block.

## 4. What changed

- After a rebuild, Home shows a card: "Calories 2,080 → 2,360" with the reason, protein, lighter or normal weights, and
  meals re-planned for new amounts. "Got it" hides it (`profiles.plan_seen_version`).
- Compared with the last version the person has seen. Not shown for the first plan, when nothing that matters changed, or
  for a weekly review (it has its own page).

## 5. I ate something else

- On a meal of today or an earlier day of this week: pick from about 12 common dishes (small, medium, large) or
  "Skipped". Numbers come from `data/catalogue/quick_meals.yaml` (grams of foods from the foods table), shown as "about".
- The day then also shows what was really eaten next to the plan. Later meals don't change: no "making up for it".
- The weekly review uses the lower of the person's own answer and the share of meals logged as planned, so calories are
  not cut because a plan that wasn't followed "didn't work".

## Tests

Test-first in pytest for every rule and endpoint (isolation, safety limits, EN + AR), one Playwright spec per feature on
desktop and phone, page-width checks. New settings listed in `data/REVIEW.md` Part V for the owner.
