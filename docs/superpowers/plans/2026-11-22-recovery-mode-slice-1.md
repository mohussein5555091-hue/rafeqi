# Recovery mode, slice 1 — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Before the owner's microdiscectomy, Rafeqi can run a clinician-led (path A) recovery for a lumbar
microdiscectomy through stages R0–R2: the surgeon's limits, a daily walking + gentle-exercise plan, a warning-sign
check that locks or holds the plan, healing nutrition, and a "my surgeon cleared me" button.

**Architecture:** A recovery attaches to an existing injury. Stage rules live in `data/rules/recovery.yaml`. A new
engine module `backend/app/engine/recovery.py` builds the week: R0–R1 return a `ProgramPlan` of short rehab days plus
a daily walking `CardioPlan` (so the existing Workouts screens show them); R2 calls the normal `build_program` with
the lumbar restrictions added to the injury and a kg cap. Lower-back loading is a new exercise field `spine_loads`
matched by new vocab restrictions, so the existing injury-swap machinery does the excluding and substituting.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2 + Alembic, pytest; React + TypeScript + Tailwind, Playwright.

**Spec:** `docs/superpowers/specs/2026-11-22-recovery-mode-design.md` (approved 2026-11-21) and its research file
`docs/superpowers/specs/2026-11-22-recovery-research.md`. Read both before any task.

## Global Constraints

- CLAUDE.md applies in full; re-read it. In particular:
  - Every plan number comes from tested engine code, with a `Reason` (EN + AR) naming its rule and source.
  - Every rule section with an `explain` has `summary` (EN + AR) and `uses`.
  - Every user table has `user_id`, every query filters by it, and `tests/backend/test_isolation.py` covers new tables and endpoints.
  - No prices or brands, and no chat.
  - Keep the designed look: existing components and tailwind tokens only; never edit `design/`.
  - Tests never need the books, the real DB, `.env` or an LLM.
- Slice 1 builds only **path A**, **protocol `lumbar_microdiscectomy`**, **stages R0, R1, R2**. The columns for path B,
  the generic protocol and R3–R4 exist now (one migration), but the API refuses `path: "B"`, `protocol: "generic"` and
  clearing past R2 with a 422 and the message "Coming in the next update".
- Recovery rules are `kind: safety` ("Rafeqi safety rule"), `placeholder: false`. Each has a `ref` that is a
  **guideline**: `{org, title, url, date, quote: {en, ar}}` (≤ 2 sentences each, our own words). Numbers that no source
  gives are marked `placeholder: true` **inside the section** (for example `protein_floor_g_per_kg`), with a comment.
- Emergency number shown in the app: **123**. Emergency wording:
  - EN: "These signs can mean something serious that needs a doctor now. Call 123 or go to the nearest hospital, and ask someone to take you — don't drive yourself."
  - AR (Egyptian): "العلامات دي ممكن تكون حاجة خطيرة ومحتاجة دكتور حالًا. اتصل بـ ١٢٣ أو روح أقرب مستشفى، وخلّي حد يوصّلك — ماتسوقش بنفسك."
- Urgent wording:
  - EN: "Please contact your surgeon or doctor today about this. Until then the plan is walking only."
  - AR: "من فضلك كلّم الجرّاح أو الدكتور النهارده بخصوص ده. لحد ما تكلّمهم الخطة مشي بس."
- Typical timings are only ever shown as "typical — ask your surgeon" (EN), "المعتاد — اسأل الجرّاح" (AR).
- Run backend tests directly (npm segfaulted once):
  `uv --directory backend run pytest ../tests/backend -c pyproject.toml --rootdir . -p no:cacheprovider`
  Run them in the background, and stop any run that has had no output for 10 minutes (one hung for hours on 2026-11-21).
- Commit after each task, locally only. Never push.
  End each commit message with `Co-Authored-By: <your model> <noreply@anthropic.com>`.

## Review Focus

1. **Surgery date in the future:** the normal plan runs until that date. On the date, the next build switches to R0
   and rebuilds the current week in place. Test: `test_planned_recovery_switches_on_the_surgery_date` (Task 6).
2. **A kg limit lower than every loaded exercise in R2:** exercises are swapped for lighter ones or dropped, but a day
   never ends up empty; it falls back to that stage's rehab moves. Test:
   `test_r2_day_never_empty_under_a_tiny_kg_cap` (Task 4).
3. **After an emergency result:** the plan stays locked across new sessions and a second check on the same day, until
   "a doctor has seen me since" is ticked. Logging a workout while locked returns 409. Test:
   `test_emergency_locks_until_seen_doctor` (Task 6).
4. **Deleting the injury a recovery is attached to** deletes the recovery (FK cascade) and rebuilds the plan back to
   normal. Test: `test_deleting_the_injury_ends_the_recovery` (Task 6).
5. **Arabic:** every new screen works right-to-left with Arabic digits accepted in the limits form. Test:
   the Arabic step in `tests/e2e/specs/recovery.spec.ts` (Task 8).

---

### Task 0: Precondition

- [ ] Wait until PLAN-AI B3 (the recipes) is committed on master and the backend suite is green. The recovery
  migration's `down_revision` must be the head at that point: check it with
  `uv --directory backend run alembic heads`. The B3 migration is `63d2484dbecc` unless B3 adds another one.

### Task 1: Rules, vocabulary and the rule loader

**Files:**
- Create: `data/rules/recovery.yaml`
- Modify: `backend/app/engine/rules.py` (add `"recovery"` to `FILES`, validate guideline refs)
- Modify: `data/vocab/movements.yaml`, `backend/app/vocab.py` (if it validates sections)
- Test: `tests/backend/test_engine_rules.py`, `tests/backend/test_vocab.py`

**Interfaces:**
- Produces: `load_rules()["recovery"]` with these keys:
  - `stages`: `{R0|R1|R2|R3|R4: {name {en, ar}, typical {en, ar}, walking {start_min, step_min_per_week, max_min}, restrictions [vocab ids], max_lift_kg, max_sitting_min, rehab [exercise ids], gym: bool, summary, uses, explain, source, kind, placeholder, ref}}`.
    Values for R0–R2 are copied from spec §5.2. R3 and R4 hold names only and are marked "not used in slice 1".
  - `symptoms`: a list of `{id, en, ar, urgency: urgent|emergency, applies: [all|spine]}`.
    The 10 ids are taken verbatim from spec §5.1: `fever_or_wound`, `calf`, `chest_or_breath`, `worse_constant_pain`,
    `new_numbness_or_weakness`, `saddle_numbness`, `bladder_bowel`, `both_legs`, `new_leg_weakness`, `headache_sitting_up`.
  - `nutrition`: `{maintenance_stages: [R0, R1], activity_level: sitting, protein_floor_g_per_kg: 1.5 (placeholder), fibre_min_g: 30, tip {en, ar}}`.
  - `messages`: `{emergency, urgent, typical_label, coming_soon}`, each `{en, ar}`, with the exact copy from the Global Constraints.
- Produces: vocab `spine_loads`: `{flexionLoaded, rotation, axialLoad, extensionLoaded}` with `{en, ar}` each.
  New `restrictions`:
  - `noBending: {excludes: {spine_loads: [flexionLoaded]}}`
  - `noTwisting: {excludes: {spine_loads: [rotation]}}`
  - `noAxialLoad: {excludes: {spine_loads: [axialLoad]}}`
  - `noLoadedBackExtension: {excludes: {spine_loads: [extensionLoaded]}}`

  None of these uses `joint_of_injury`.

- [ ] **Step 1:** Write the failing tests:
  - `test_recovery_rules_load_and_every_stage_has_why_fields`: R0–R2 each have `summary`, `uses`, a guideline `ref`
    with `org`, `title`, `url` and a bilingual quote.
  - `test_safety_rule_with_book_less_ref_is_accepted_but_ref_without_url_is_rejected`.
  - `test_vocab_has_spine_loads_and_back_restrictions`.
- [ ] **Step 2:** Run them and confirm they fail.
- [ ] **Step 3:** Write `recovery.yaml`. Sources: research file §1–3, citing S1–S12 by organisation, title, URL and date.
  Extend `_check_why` in `rules.py`: a `kind: safety` section may have a `ref`; when it does, the ref needs `org`,
  `title`, `url` and the quote rules. Add the vocab entries. In `backend/app/views/why.py`, pass a guideline ref
  through as `{org, title, url, date, quote}`; the label stays "Rafeqi safety rule". Task 7 shows it on the
  `WhyPlan` screen as "org — title" with the quote.
- [ ] **Step 4:** Run `test_engine_rules.py`, `test_vocab.py` and `test_why.py`, and confirm they pass.
- [ ] **Step 5:** Commit: "Recovery mode: stage rules, warning signs and lower-back restrictions".

### Task 2: Lower-back tags on every exercise, and the rehab moves

**Files:**
- Modify: `data/catalogue/exercises.yaml` (a `spine_loads: []` list on every exercise; 13 new entries)
- Modify: `backend/app/engine/types.py` (`ExerciseInfo.spine_loads: tuple[str, ...] = ()`)
- Modify: `backend/app/catalogue.py` (load and validate it against vocab `spine_loads`; save it)
- Modify: `backend/app/models/training.py` (`Exercise.spine_loads` JSON column, default `[]`)
- Modify: `backend/app/engine/injuries.py` (`_matches`: `spine_loads` key matches when the sets overlap)
- Modify: `backend/app/engine/catalogue.py` / `exercises_from_db` (pass `spine_loads` through)
- Create: the Alembic migration, `uv --directory backend run alembic revision --autogenerate -m "exercise spine loads"`
- Test: `tests/backend/test_injury_rules.py`, `tests/backend/test_book_programs.py`, `tests/backend/test_database.py`

**Interfaces:**
- Produces: `ExerciseInfo.spine_loads`. Exercise ids for the rehab moves, used by Task 4:
  `ex_ankle_pumps`, `ex_glute_squeeze`, `ex_quad_set`, `ex_seated_knee_extension`, `ex_deep_tummy_brace`, `ex_log_roll`,
  `ex_bridge_gentle`, `ex_knee_rolls`, `ex_bent_knee_fallout`, `ex_cat_camel`, `ex_bird_dog_gentle`, `ex_knee_plank`,
  `ex_side_plank_knees`, `ex_stick_hip_hinge`.
  All are `type: mobility`, bodyweight, `spine_loads: []`, with how-to, cues and mistakes in our own words (EN + AR),
  `source: Rafeqi` with the leaflet named in `notes`, and a Free Exercise DB image where one exists. The rest go on
  the no-photo list.

- [ ] **Step 1:** Write the failing tests:
  - `test_every_exercise_has_spine_loads_from_the_vocab`.
  - `test_no_bending_rules_out_deadlift_and_bent_row_but_not_leg_press`.
  - `test_no_twisting_rules_out_russian_twist_style_moves`.
  - `test_rehab_moves_exist_and_load_nothing`.
- [ ] **Step 2:** Run them and confirm they fail.
- [ ] **Step 3:** Tag every exercise:
  - `flexionLoaded`: deadlift and RDL variants, good morning, bent-over/T-bar/seated rows with a free bar, sit-ups,
    crunches, hanging and lying leg raises.
  - `axialLoad`: barbell squat variants, standing overhead press, deadlifts, loaded carries, lunges with a bar.
  - `rotation`: twists, wood chops, cable rotations.
  - `extensionLoaded`: back extensions, hyperextensions.

  Leg press, machines with back support, chest-supported rows, cable work while seated with support, and dumbbell
  bench work are `[]`. Record each judgement in a YAML comment that cites the Delavier PDF page from research §6.
  Implement the `_matches` change and the column and migration.
- [ ] **Step 4:** Run the four test files plus the migration test in `test_database.py` (models equal migrations),
  and confirm they pass.
- [ ] **Step 5:** Commit: "Exercises: lower-back load tags and 14 gentle rehab moves".

### Task 3: Recovery tables

**Files:**
- Modify: `backend/app/models/account.py` (three tables, spec §5.1), `backend/app/models/__init__.py`
- Create: the migration, autogenerated: `-m "recoveries, stage changes, symptom checks"`
- Modify: `tests/backend/populate.py` (one row of each), `tests/backend/test_isolation.py` classification
- Test: `tests/backend/test_database.py`, `tests/backend/test_isolation.py`

**Interfaces:**
- Produces these SQLAlchemy models (all `UserOwned`, `uuid_pk`, `owner()`):
  - `Recovery`:
    - `injury_id` FK `injuries.id` with `ondelete=CASCADE`
    - `protocol` String(30), `path` String(1), `kind` String(10) (`surgery` | `injury`), `start_date` date
    - `stage` String(2), `stage_since` date
    - `limits` JSON (keys: `max_lift_kg`, `max_sitting_min`, `walking_min_per_day`, `no_bending_until`,
      `no_twisting_until`, `no_driving_until`, `no_swimming_until`, `physio_exercises_given`)
    - `seen_doctor` bool, `exclusions` JSON list, `status` String(10) (`planned` | `active` | `finished`)
    - `hold` String(10) or null (`urgent` | `emergency`), timestamps
  - `RecoveryStageChange`: `recovery_id` FK cascade, `from_stage`, `to_stage`, `why` String(20), `cleared_by` String(10)
    or null, `at` datetime.
  - `SymptomCheck`: `recovery_id` FK cascade, `date`, `source` String(10), `answers` JSON, `result` String(10),
    `resolved_at` datetime or null.

- [ ] **Step 1:** Run `test_isolation.py::test_every_table_is_classified_and_user_tables_have_user_id` and
  `test_populate_covers_every_user_table` after adding the models. Confirm they fail until `populate.py` covers the
  tables.
- [ ] **Step 2:** Add the models, the migration and the populate rows.
- [ ] **Step 3:** Run `test_database.py` and `test_isolation.py` and confirm they pass. Check the migration both ways:
  `alembic upgrade head`, then `downgrade -1`, then `upgrade head` on a temporary DB, as `test_database.py` does.
- [ ] **Step 4:** Commit: "Recovery: tables for recoveries, stage changes and warning-sign checks".

### Task 4: The recovery engine

**Files:**
- Create: `backend/app/engine/recovery.py`
- Modify: `backend/app/engine/training.py` (`Adjustments.max_load_kg: float | None = None`; `start_weight` and the
  added exercises respect it; an exercise whose start weight would exceed it is swapped through `closest_substitute`
  or dropped, with the reason `training.recovery.kg_cap`)
- Modify: `backend/app/progression.py` (the next target never exceeds `max_load_kg` stored on the program inputs; the
  reason says "held at your surgeon's limit")
- Test: `tests/backend/test_engine_recovery.py` (new)

**Interfaces:**
- Produces:
  - `RecoveryInfo` dataclass in `types.py`, frozen: `id, injury_id, protocol, path, stage, stage_since: date,
    start_date: date, limits: dict, hold: str | None, status`.
  - `Person.recovery: RecoveryInfo | None = None`.
  - `stage_for(r: RecoveryInfo, today: date) -> str`: returns `r.stage`. A planned recovery whose `start_date` is today
    or earlier counts as R0 when its stage was never set.
  - `is_active(r: RecoveryInfo | None, today: date) -> bool`: true when `status != finished` and `start_date <= today`.
  - `walking_minutes(r, today) -> int`: `limits.walking_min_per_day` if given, else
    `min(max_min, start_min + step_min_per_week * whole weeks since stage_since)`.
  - `effective_limits(r) -> dict`: the clinician's numbers replace the stage's numbers in both directions (spec §5.2).
  - `recovery_program(p: Person, catalogue, weeks_done: int, today: date, adjust: Adjustments) -> ProgramPlan`:
    - R0/R1: `template_id = f"recovery_{stage}"`, 7 days (Mon–Sun) of one short session (the stage's `rehab` list,
      2 sets × 10, rest 30 s, `start_weight_kg 0`, `weight_step_kg 0`). `cardio` = `CardioPlan` with a walking
      session every day of `walking_minutes`, intensity `easy`, `steps_per_day 0`. A `hold == "urgent"` keeps the
      walking and removes the rehab sessions. A `hold == "emergency"` returns zero days and no cardio.
    - R2: `build_program(p_with_restrictions, catalogue, adjust=replace(adjust, max_load_kg=limits.max_lift_kg),
      weeks_done=weeks_done)`. Here `p_with_restrictions` is `p` with the recovery's injury given the stage
      `restrictions` (deduplicated with its own) and `status="recovering"`. Any day left with no exercises gets the
      R1 rehab list.
    - Every decision appends a `Reason` with rule `recovery.<stage>` or `recovery.limits.<key>`.
  - `classify_symptoms(answers: dict[str, bool], protocol: str, region: str) -> str`: `"emergency"` if any emergency
    item that applies is true, else `"urgent"` if any urgent item, else `"ok"`. Spine items apply when the protocol is
    `lumbar_microdiscectomy` or the region is `lowerBack`/`upperBack`.
  - `next_stage(r: RecoveryInfo) -> tuple[str | None, str]`: `(next_stage_id or None, waiting_for)`. In slice 1
    `waiting_for` is `"clearance"`, `"hold"` or `"coming_soon"` (from R2).

- [ ] **Step 1:** Write the failing tests:
  - `test_r0_week_is_daily_walk_and_rehab_no_gym`: every day's exercises are in the R0 rehab list, and every cardio
    session is walking.
  - `test_walking_builds_each_week_and_clinician_minutes_win`.
  - `test_r2_excludes_loaded_bending_twisting_axial_and_keeps_leg_press`.
  - `test_surgeon_kg_limit_replaces_stage_default_both_ways`: 5 kg in R2 gives 5; 10 kg in R1 gives 10.
  - `test_higher_kg_limit_never_unlocks_an_excluded_movement`.
  - `test_r2_day_never_empty_under_a_tiny_kg_cap`.
  - `test_urgent_hold_is_walking_only_and_emergency_is_nothing`.
  - `test_classify_symptoms_each_item`: parametrized over all 10 ids × spine/non-spine.
  - `test_path_a_never_advances_without_clearance`.
  - `test_every_recovery_reason_has_en_and_ar_and_a_rule`.
- [ ] **Step 2:** Run them and confirm they fail.
- [ ] **Step 3:** Implement as specified.
- [ ] **Step 4:** Run `test_engine_recovery.py`, `test_engine_training.py` and `test_progression.py`, and confirm they pass.
- [ ] **Step 5:** Commit: "Recovery engine: R0–R2 weeks, the surgeon's limits, warning-sign levels".

### Task 5: Healing nutrition

**Files:**
- Modify: `backend/app/engine/nutrition.py`:
  - `compute_targets` reads `p.recovery`.
  - In `maintenance_stages`, or while there is a hold, calories are maintenance at the `sitting` activity level,
    whatever the goal, with the reason `recovery.nutrition.maintenance`.
  - Protein is `max(normal, protein_floor_g_per_kg × kg)`, with the reason `recovery.nutrition.protein`.
- Modify: `backend/app/engine/types.py` (`RecipeInfo.fiber: float = 0`), `backend/app/engine/catalogue.py` (fill it
  from foods)
- Modify: `backend/app/engine/meals.py`:
  - `Targets.fiber_min_g: float | None = None`. When it is set, each day's MILP adds `Σ fiber ≥ fiber_min_g`.
  - If that is infeasible, solve again without it and add the reason `recovery.nutrition.fibre_relaxed`.
  - Treats stay excluded.
- Modify: `backend/app/engine/review.py` (no calorie change while in a maintenance stage; the reason says so)
- Test: `tests/backend/test_engine_nutrition.py`, `tests/backend/test_engine_meals.py`, `tests/backend/test_engine_review.py`

- [ ] **Step 1:** Write the failing tests:
  - `test_r0_fat_loss_goal_gets_maintenance_at_sitting_level`.
  - `test_recovery_protein_floor`.
  - `test_fibre_minimum_met_when_feasible_and_relaxed_with_reason_when_not`.
  - `test_review_never_moves_calories_in_r0_r1`.
- [ ] **Step 2:** Run them and confirm they fail.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run the three test files, plus `test_personas.py` (no persona changes), and confirm they pass.
- [ ] **Step 5:** Commit: "Recovery nutrition: maintenance while healing, protein floor, fibre".

### Task 6: Plans and the recovery API

**Files:**
- Modify: `backend/app/plans.py`:
  - `person_for` loads the user's non-finished recovery into `Person.recovery`.
  - `generate_plan` uses `recovery_program` instead of `build_program` when `is_active(person.recovery, today)`, and
    passes `Targets.fiber_min_g` in the maintenance stages.
  - `ensure_recovery_current(db, user_id, today)`: if a recovery is active but the current plan's
    `inputs["recovery_stage"]` differs from its stage (including None), call
    `rebuild_plan(db, user_id, "recovery")`, keeping meals when the targets are unchanged.
- Create: `backend/app/api/recovery.py`, `backend/app/schemas/recovery.py`, and register them in `backend/app/main.py`.
- Modify: `backend/app/api/training.py`. When the recovery's `hold` is `emergency`, the endpoints that log or finish a
  workout or log cardio return 409 `{"detail": "recovery_locked"}`. With `urgent`, only cardio logging is allowed.
  Call `ensure_recovery_current` in `GET /api/plan`, `GET /api/workouts/week` and the dashboard view.
- Test: `tests/backend/test_recovery_api.py` (new), `tests/backend/test_isolation.py` (`BY_ID` entries for every new
  `{recovery_id}` route; `SELF_ONLY` for `GET /api/recovery`)

**Interfaces (all camelCase JSON, like the rest of the API):**
- `GET /api/recovery`: `{recovery: RecoveryOut | null}`. `RecoveryOut` is
  `{id, injuryId, protocol, path, kind, startDate, stage, stageSince, status, limits, hold, stageName, typical, walkingMinutes, allowed: [text], notYet: [text], next: {stage | null, waitingFor}, history: [{from, to, why, clearedBy, at}], messages}`.
- `POST /api/recovery`: body `{injuryId, protocol, path, kind, startDate, stage, limits, exclusions}`.
  - 422 for path B, the generic protocol, a stage past R2, or `exclusions` that is not empty. With exclusions the
    message reads "Spinal fusion, multi-level or revision surgery, a spinal-fluid leak, infection or weakness before
    surgery: please follow your surgeon's plan; Rafeqi can't time these stages yet." in EN and AR.
  - 409 if the injury already has an unfinished recovery.
  - Sets `status` to `planned` or `active` from `start_date` and rebuilds the plan.
- `PUT /api/recovery/{id}`: updates `limits` and `startDate`, then rebuilds.
- `POST /api/recovery/{id}/clear`: body `{clearedBy: surgeon|physio|doctor}`. Moves up one stage and logs a
  `RecoveryStageChange` with `why=clearance`. Returns 409 while a hold is set, and 422 "coming soon" from R2. Rebuilds.
- `POST /api/recovery/{id}/symptoms`: body `{source: session|checkin, answers}`. Stores a `SymptomCheck`, sets `hold`
  when the result isn't ok (path A keeps its stage), rebuilds, and returns `{result, message}`.
- `POST /api/recovery/{id}/hold/resolve`: body `{tick: contacted|seenDoctor}`.
  - `contacted` clears an `urgent` hold.
  - `seenDoctor` clears either kind of hold.
  - Sets `resolved_at`, then rebuilds.

- [ ] **Step 1:** Write the failing tests:
  - `test_create_recovery_and_r0_plan_has_no_gym`.
  - `test_planned_recovery_switches_on_the_surgery_date`: set the fixed clock before the date, then on the date.
  - `test_clear_moves_r0_r1_r2_then_coming_soon`.
  - `test_emergency_locks_until_seen_doctor`: covers the same-day second check and the 409 on a workout log.
  - `test_urgent_allows_walking_only_until_contacted`.
  - `test_deleting_the_injury_ends_the_recovery`.
  - `test_path_b_generic_exclusions_refused_in_slice_1`.
  - Isolation: user B gets 404 on every `{recovery_id}` route belonging to A.
- [ ] **Step 2:** Run them and confirm they fail.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Run `test_recovery_api.py`, `test_isolation.py` and `test_plans.py`, then the full backend suite.
  Confirm everything passes.
- [ ] **Step 5:** Commit: "Recovery API: set up, clear a stage, warning-sign check, holds".

### Task 7: Screens

**Files:**
- Modify: `frontend/src/types.ts` (the `Recovery` type mirroring `RecoveryOut`), `frontend/src/data/api.ts`
  (`getRecovery`, `startRecovery`, `updateRecovery`, `clearStage`, `checkSymptoms`, `resolveHold`)
- Modify: `frontend/src/screens/injuries/InjuryScreens.tsx`. On an injury, add the "This is serious / I'm having
  surgery" button, which opens the setup:
  - procedure (only microdiscectomy is enabled; the others say "next update");
  - date;
  - "has a surgeon told you what you may do?" (no → explains that path B is coming and to ask the surgeon);
  - the exclusion questions;
  - the limits form, using the existing typed number inputs that accept Arabic digits;
  - "what may you do now?" → stage.
- Modify: `frontend/src/screens/home/Dashboard.tsx`. Add a recovery card:
  - stage name, today's walking minutes, "allowed" and "not yet", and the typical label;
  - the "My surgeon / physio cleared me" button with a who-cleared choice;
  - the history list.
- Create: `frontend/src/screens/recovery/SymptomCheck.tsx`. It contains:
  - the yes/no list and the one-tap "None of these";
  - `EmergencyScreen`: full screen, 123 as a `tel:123` link, the exact copy;
  - `UrgentNotice`.

  The check is shown before any recovery-day session opens in `WorkoutScreens.tsx`, and at the top of the check-in in
  `CheckIn.tsx` when a recovery is active. Locked or held states render from `GET /api/recovery`.
- Modify: `frontend/src/screens/plan/WhyPlan.tsx`. When a ref has `org` instead of `book`, show "org — title" and the
  quote.
- Modify: `frontend/src/i18n/en.json`, `frontend/src/i18n/ar.json` (every string)

- [ ] **Step 1:** Build the screens with existing components (`Card`, `Button`, `Form` inputs, `Feedback`) and tokens.
  No new colours or fonts.
- [ ] **Step 2:** `npm run typecheck`. Expected: no errors.
- [ ] **Step 3:** Commit: "Recovery screens: setup, Home card, warning-sign check, emergency and urgent screens".

### Task 8: Persona 6, browser test, docs

**Files:**
- Modify: `tests/backend/personas.py`, `tests/backend/test_personas.py`. Persona 6: man, 34, 82 kg, 178 cm,
  intermediate, 4 gym days, goal `recomp`, lower-back injury, microdiscectomy on a fixed date, path A, limits
  `{max_lift_kg: 5, max_sitting_min: 20}`. Check that before the date he gets the gym plan with back restrictions, and
  on the date R0. Also check R1 and R2 after clearances: no `flexionLoaded`, `axialLoad` or `rotation` exercise, and no
  load above 5 kg.
- `npm run personas` (rewrites `docs/personas.md`)
- Create: `tests/e2e/specs/recovery.spec.ts`. Use `freshUser`:
  1. add a lower-back injury;
  2. start a recovery with the date = `RAFEQI_TODAY`;
  3. Home shows R0 and the walking minutes;
  4. open the day's session → symptom check → "None of these" → session opens;
  5. a second run answers "trouble peeing" → emergency screen with `tel:123`;
  6. tick "seen a doctor" → unlocked;
  7. clear to R1 → the card shows R1;
  8. switch the language to Arabic → the card and the check render RTL.
- Modify: `tests/e2e/specs/every-page.spec.ts` (the new screens are included in the no-price/brand scan)
- Modify: `README.md` Status, `CLAUDE.md` "Current phase", `docs/PLAN.md` "Added since" (a short recovery-mode entry
  pointing to the spec), `docs/database.md` (the three tables)

- [ ] **Step 1:** Write the persona 6 test and the e2e spec. Run them and confirm they fail where the screens or
  behaviour are missing.
- [ ] **Step 2:** Fix whatever they find.
- [ ] **Step 3:** Run the full backend suite, `npm run typecheck` and `npm run test:e2e`. Expected: all pass. Report
  the exact counts.
- [ ] **Step 4:** Commit: "Recovery mode slice 1: persona 6, browser test, docs".

## Slice 2 (not in this plan)

Path B with its gates and doctor banner; the generic protocol; R3–R4; editing and cancelling from Injuries beyond the
limits; the full "Why this plan" view of stages. Plan it after slice 1 ships.
