# "Nutrition only" plan mode — design

Status: **requested by the owner on 2026-11-29, high priority** (first in the queue, before the AI phase).

## Why
Some people want Rafeqi's Egyptian nutrition plan without a workout plan.

## What to build (the owner's spec)

1. **Onboarding:** a new first question in the goal step, "What do you want from Rafeqi?":
   full plan (training + nutrition) / nutrition only. Saved as `profiles.plan_mode` (`"full"` | `"nutrition"`), with
   an Alembic migration that defaults existing users to `"full"`.
   For nutrition only: skip the training step except `daily_activity`, skip the injuries step, and offer only
   `loseFat` and a new `"maintain"` goal (no `buildMuscle`, strength or recomp, which need training).
2. **Nutrition engine:** with no training, use a standard activity factor from `daily_activity` alone
   (sedentary ≈1.2, lightly active ≈1.375, active ≈1.55). Add it to `data/rules/nutrition.yaml` as
   `placeholder: true` / source "Standard formula", list it in `data/REVIEW.md`, and give it its own reason text for
   "Why this plan". Add the `"maintain"` goal.
3. **plans.py:** `generate_plan` skips `build_program` and `_save_program` for nutrition-only users and writes no
   training or cardio reasons. `run_weekly_review` and `rebuild_plan` must work when there's no `TrainingProgram`.
   Skip effort, sessions and pain logic.
4. **Check-in:** hide the training and injuries steps (`data/checkin_questions.yaml`) for nutrition-only users.
   Body, nutrition, life and note stay.
5. **Frontend:** hide the Workouts tab, the dashboard's workout cards and the workout sections of "Why this plan".
   Every new text in `en.json` and `ar.json`, in Egyptian Arabic like the existing ones.
6. **Profile & settings:** let people switch between modes. Switching to full asks the training and injuries
   questions, then builds a new plan version.

## Tests
Backend: onboarding, plan generation without a program, weekly review without a program, calories.
E2E: nutrition-only onboarding through the first plan. `test_isolation.py` covers any new endpoint.
