# Choose your split: implementation plan

Spec: `docs/superpowers/specs/2026-11-22-choose-split-design.md` (approved by the owner).

**Goal:** Profile → "Your program" lets a person pick one of the five book programs (or go back to Rafeqi's pick). The
switch takes effect from next week.

## Decisions (how the spec's open points are built)

- **Storage:** `profiles.program_choice` (template id, null = automatic) and `profiles.program_choice_since` (the Saturday
  the choice starts: the next week). One migration.
- **Engine** (`engine/training.py`): `Person.program_choice`; `choose_template` returns the chosen template with the
  reason `training.template_choice.user` (`explain_user` in `data/rules/training.yaml`) and `uses` gains
  `program_choice`. An unknown id falls back to the automatic choice. Days: the closest the program offers.
  New helpers `typical_session_minutes(template)` and `program_options(person)` (cards).
- **Next week, not this one** (`plans.py`): `generate_plan` only passes the choice to the engine when
  `program_choice_since <= the plan's week start`. While it is still pending, the current week keeps its old
  days (`days_per_week` of the current plan). The program week restarts at 1 from `program_choice_since`
  (`plans.program_origin`, also used by `week.program_week_number`). `week._needs_new_week` also rebuilds when the plan
  was built with another choice than the one now in force (trigger `newWeek`).
- **Recovery:** `recovery_program` clears the choice for R0-R2 (it applies again from R3).
- **API:** `GET /api/me/program` (cards, current, pending) and `PUT /api/me/program` (`{programId|null}`): validates
  the id and the person's location, sets `since` = next Saturday, updates `days_per_week` to the closest the program
  offers. Neither endpoint takes an id, so both are SELF_ONLY in `test_isolation.py`.
- **Frontend:** a "Your program" row in Profile → `/profile/program` (cards, a confirm sheet with the days note and the
  books' advice for beginners). Existing components only; works when there is no program.
- **Texts:** EN + Egyptian Arabic in `en.json` / `ar.json`; the program style lines live in `training.yaml`.

## Tasks (test first)

1. Engine tests then code: chosen template wins, reason, unknown id falls back, days, session minutes.
2. Migration + model + `person_for`.
3. Plans tests: switch applies from next week, not this one; back to automatic; program week restarts; recovery ignores.
4. API tests (switch, days update, automatic, 422s, isolation) then `api/program.py` + schemas.
5. Frontend screen, i18n, `types.ts`, `api.ts`; typecheck.
6. E2E spec (`tests/e2e/specs/choose-split.spec.ts`): English and Arabic. Docs (PLAN.md "Added since", README note).
