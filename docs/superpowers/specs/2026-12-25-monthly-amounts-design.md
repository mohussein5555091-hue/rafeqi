# Monthly amounts: how much chicken, meat, fish and eggs a person can get

Approved by the owner in chat, 2026-12-25 ("4 is a good number", cottage cheese welcome).

## Why
The plan put 7.3 kg of beef a month in front of someone who can get 5 kg of chicken, 1 kg of meat and 1 kg of fish.
A plan nobody can buy is not a plan. Amounts only: no prices, costs or budgets anywhere (CLAUDE.md rule 4).

## What the person sees
- Food step (and Profile): "How much can you get?": chicken, meat, fish in kg a month (as bought, before cooking) and
  eggs a day. All optional; empty = no limit, 0 = none.
- The week's meals, meal swaps, ingredient replacements, the day's rebalancing and the suggested snack all stay inside it.
- Groceries: "Chicken: 4.9 of 5 kg a month". Why this plan: the rule, and the days whose protein is lower because of it.

## Rules
- Turkey and pigeon count as chicken, liver as meat, tuna/shrimp/salmon as fish. Egg whites count as eggs.
- A week's share = month / 4.3 (the grocery list's own factor). A share too small for one meal gives none that week.
- Spread over the week, so the last days aren't left without.
- Protein aims for the target; with limits it may drop to 1.6 g/kg (Morton 2018), as little as possible, and the plan says
  so. In recovery or pregnancy it aims for the full target. Calories don't change. Never over the amounts: if protein
  can't reach even that, the plan says it is low and what would help.
- With limits, lunch and dinner recipes can stand in for each other (nearly every lunch is chicken, meat or fish).
- Like the other food answers, a change made in Profile takes effect with "Regenerate my plan" (or the next review).

## Approaches considered
1. **Limits inside the optimizer (picked)**: hard constraints on every day; exact; one place.
2. Fewer uses per recipe or ingredient by hand: doesn't add up to kilos, breaks when portions grow.
3. A lower protein target for everybody with limits: loses protein that eggs and dairy could give.

## Parts
`engine/amounts.py` (groups, shares, what meals use) · `nutrition.yaml amount_limits` · `engine/meals.py` (solver limits,
swaps) · `engine/ingredients.py` (replacements, rebalancing, snack) · `profiles.monthly_amounts` + API · food step,
Groceries, Why this plan. Build in that order, tests first.
