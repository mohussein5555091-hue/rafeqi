# "Nutrition only" plan mode Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** People can choose a nutrition-only plan (no workouts) at onboarding or in Profile, and every screen keeps working for them.

**Architecture:** `profiles.plan_mode` ("full" | "nutrition") is saved with the goal step. `Person.plan_mode` tells the
engine: nutrition-only uses a standard activity factor from `daily_activity` alone and never builds a program.
`this_week` returns a `Week` whose `program` may be `None`; training endpoints answer 409 `nutrition_only`. The
frontend reads `user.planMode` and hides the training parts. Switching modes in Profile is one atomic endpoint
(`PUT /api/me/plan-mode`) that saves the answers and builds a new plan version.

**Tech Stack:** FastAPI, SQLAlchemy 2, Alembic, pytest; React + TS, Playwright.

**Spec:** `docs/superpowers/specs/2026-11-29-nutrition-only-design.md`

## Global Constraints

- `plan_mode` values: `"full"` | `"nutrition"`; migration default `"full"` for existing rows (server_default).
- Nutrition only: goals `loseFat` and `maintain` only; full mode: `loseFat`, `buildMuscle`, `recomp`, `strength` (not `maintain`).
- Standard factors: sitting 1.2, onFeet 1.375, active 1.55; `placeholder: true`, `source: "Standard formula"`; listed in `data/REVIEW.md`.
- No prices or brands; every number from engine code with an EN + AR reason; every new endpoint in `test_isolation.py`.
- Arabic in Egyptian Arabic like the existing `ar.json`; `design/` untouched.

## Review Focus

- A full user who switches to nutrition while holding an unfinished recovery: plan still builds (recovery nutrition rules apply, no program). Test in Task 3.
- A nutrition-only user calling training endpoints (`/api/workouts/week`, `/api/swaps`, `/api/me/equipment`): 409 `nutrition_only`, never a 500. Test in Task 4.
- A nutrition-only user adding an injury from the Injuries page: plan rebuilds without a program. Test in Task 4.
- Resume point `injuries` saved earlier in full mode, then the goal step switched to nutrition: onboarding skips injuries. Test in Task 1.
- Check-in sent with the frontend's default training answers by a nutrition-only user: those answers are dropped, not refused. Test in Task 5.

---

### Task 1: plan_mode in the profile and onboarding

**Files:** Modify `backend/app/models/account.py`, `backend/app/schemas/onboarding.py`, `backend/app/onboarding.py`,
`backend/app/api/onboarding.py`; create one migration in `backend/migrations/versions/`; test `tests/backend/test_onboarding.py`.

**Interfaces:** Produces `Profile.plan_mode: str`, `GoalIn.plan_mode: Literal["full","nutrition"] | None` (None = keep),
`ActivityIn {daily_activity}`, `PUT /api/onboarding/activity`, `OnboardingOut.plan_mode`, `onboarding.steps_for(mode) -> tuple`.

- [ ] Tests: `test_nutrition_only_is_saved_with_the_goal`, `test_nutrition_only_offers_only_lose_fat_and_maintain`
  (buildMuscle → 422; maintain in full → 422), `test_nutrition_only_skips_training_and_injuries` (activity step → step
  "health"; missing excludes injuries; training answered by daily_activity alone; complete works),
  `test_old_resume_point_skips_injuries_in_nutrition_mode`.
- [ ] Run, see them fail; implement; migration via autogenerate from 447ec248664a; run, pass; commit.

### Task 2: engine — standard activity factor and the maintain goal

**Files:** `data/rules/nutrition.yaml` (`activity_standard` section, `goal.maintain` sub-rule), `data/REVIEW.md`,
`backend/app/engine/types.py` (`Person.plan_mode = "full"`), `backend/app/engine/nutrition.py`; test `tests/backend/test_engine_nutrition.py`.

- [ ] Tests: `test_nutrition_only_uses_the_standard_activity_factor` (sitting/onFeet/active → 1.2/1.375/1.55, maintenance = round(bmr×f, -1),
  reason rule `nutrition.activity_standard`), `test_maintain_eats_at_maintenance` (rule `nutrition.goal.maintain`).
- [ ] Implement `activity_factor(p)` branch on `p.plan_mode == "nutrition"`; commit.

### Task 3: plans.py without a program

**Files:** `backend/app/plans.py`, `backend/app/week.py`; test `tests/backend/test_nutrition_only.py` (new).

- [ ] Tests: plan has `program is None`, no `training`/`cardio` reasons, meals and grocery present; weekly review
  without a program; `rebuild_plan` without a program; with an active recovery.
- [ ] `generate_plan`/`_new_version_keeping_meals` skip the program when `person.plan_mode == "nutrition"`;
  `run_weekly_review` passes empty `program_exercise_ids`, `sessions_planned=0`, no efforts; `Week.program: TrainingProgram | None`,
  week number = weeks since the first plan + 1.

### Task 4: endpoints for nutrition-only users

**Files:** `backend/app/api/training.py` (`training_week` → 409 `nutrition_only`), `backend/app/api/me.py`
(`PUT /api/me/plan-mode`, equipment 409), `backend/app/views/body.py`, `backend/app/ai/tasks.py` (template); tests in
`tests/backend/test_nutrition_only.py`, `tests/backend/test_isolation.py`.

- [ ] Tests: training endpoints 409; injuries add/list work; `/api/plan/why` has no training groups; Home's calls work;
  switch to nutrition (goal check, new version, no program); switch to full (needs training + injuries, builds program).

### Task 5: check-in without training and injuries

**Files:** `data/checkin_questions.yaml` (`nutrition_only_skip`), `backend/app/engine/checkin.py` (`questions_for(mode)`),
`backend/app/api/body.py`, `backend/app/views/body.py`.

- [ ] Tests: questions endpoint drops the training/injuries steps and `days_available`; a check-in with the draft's
  default training answers is accepted and runs the review.

### Task 6: frontend

**Files:** `frontend/src/types.ts`, `constants.ts`, `data/api.ts`, `components/Layout.tsx`, `screens/onboarding/Onboarding.tsx`,
`screens/onboarding/PlanScreens.tsx`, `screens/home/Dashboard.tsx`, `screens/plan/WhyPlan.tsx`, `screens/checkin/CheckIn.tsx`,
`screens/review/ReviewAndProgress.tsx` (Profile row + `PlanModeScreen`), `App.tsx`, `i18n/en.json`, `i18n/ar.json`.

- [ ] Typecheck; e2e `tests/e2e/specs/nutrition-only.spec.ts`: onboarding → plan ready → Home without workout cards, no
  Workouts tab, Why page without training groups, Arabic check; Profile switch to full and back.

### Task 7: docs

- [ ] `docs/PLAN.md` "Added since", CLAUDE.md/README status line; full backend loop file by file; commit.
