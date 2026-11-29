# Muscle focus: implementation plan

Spec: `docs/superpowers/specs/2026-11-22-muscle-focus-design.md` (approved). Built on `feat/muscle-focus`.

## Decisions (the spec leaves these to the builder)
- **Where it lives:** `backend/app/engine/focus.py` (pure, tested) called from `build_program` after the days are fitted.
  Rule section `focus` in `data/rules/training.yaml` (placeholder: true; only the weekly cap, 10-20 sets, is from a
  book: Upper/Lower p. 72). Every placeholder number is listed in `data/REVIEW.md` Part F.
- **Muscles are body regions in the catalogue** (no biceps vs triceps), so each focus muscle lists in the rule: `regions`
  (injury check, set counting), `patterns` (which movement patterns count as its sets), `side` (upper or lower days),
  and ordered `strength` / `growth` exercise ids. The engine takes the first that fits equipment, injuries and level.
- **Weekly extra:** heavy lift 3 x 4-6 on 2 days (early, right after the day's first main lift) + growth 2 x 10-15 on
  1 day = 8 sets. Capped so the muscle's weekly sets stay at 20 or fewer.
- **Trim:** if a day runs over the chosen length, sets are taken (last exercise first, never the focus work, never
  below 2 sets per exercise) from exercises whose body regions stay at or above maintenance volume in the week.
  If it still doesn't fit, the growth exercise is left out.
- **Refusals** (reason shown, plan unchanged): beginner, an injury in the muscle's regions, recovery stages R0-R2
  (paused, not refused), no equipment fits.
- **Block:** `profiles.focus_muscle`, `focus_since`. `person.focus_week` = whole weeks since `focus_since` at the plan's
  week start. Home suggests ending at 6+ weeks; the engine stops applying it after 8 weeks.
- **API:** `GET/PUT /api/me/focus` (new file `api/focus.py`); PUT rebuilds the plan (meals kept). Session exercises get
  `swap: {kind: "focus", muscle}` -> a "Focus" badge. Why page gets a "focus" group.
- **Frontend:** Profile row -> `/profile/focus` picker; Home card for the active focus / end-of-block suggestion.

## Steps (TDD, each: failing test, code, pass)
1. Rule + loader checks (`test_engine_rules`).
2. Engine tests `tests/backend/test_engine_focus.py` (the spec list), then `engine/focus.py` + `Person` fields.
3. Model + migration + `person_for` / `generate_plan` wiring.
4. API + isolation tests (`test_focus_api.py`, `test_isolation.py`).
5. Why page group, session badge.
6. Frontend + i18n EN/AR + e2e `focus.spec.ts`.
7. Docs: PLAN.md "Added since", REVIEW.md, CLAUDE.md untouched (coordinator).
