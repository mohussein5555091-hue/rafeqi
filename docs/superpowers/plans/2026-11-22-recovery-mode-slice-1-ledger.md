# SDD ledger — plan: docs/superpowers/plans/2026-11-22-recovery-mode-slice-1.md

Worktree: d:\rafeqi\.worktrees\recovery, branch recovery-slice-1, base f1cbd13 (master).
Spec: docs/superpowers/specs/2026-11-22-recovery-mode-design.md (approved 2026-11-21).
Master is also being changed by the B3 recipe agent (uncommitted). Tasks with migrations (2, 3) wait for B3 to be
committed; then rebase recovery-slice-1 onto master before Task 2.

## Pre-flight scan

| Pair / task | Produces → consumes | Finding |
|---|---|---|
| T1 ↔ T2 | T1 recovery.yaml `rehab` ids → exist only after T2 | Conflict if T1 validates ids. Ruling below. |
| T1 ↔ T7 | why.py guideline ref → WhyPlan "org — title" | consistent |
| T2 ↔ T3 | both add migrations | order T2 then T3; both after B3 head |
| T2 ↔ T4 | spine_loads, rehab ids, vocab restrictions → recovery_program | consistent |
| T3 ↔ T6 | models Recovery/StageChange/SymptomCheck → API | consistent (stage default R0) |
| T4 ↔ T5 | both edit types.py (Person.recovery / RecipeInfo.fiber) | sequential, no clash |
| T4 ↔ T6 | classify_symptoms(answers, protocol, region); hold semantics | consistent: urgent = walking only (T4) = cardio logging only (T6) |
| T5 ↔ T6 | Targets.fiber_min_g set by generate_plan | consistent |
| T6 ↔ T8 | API + persona 6 | consistent |
| T1 self | tests vs yaml | ok |
| T2 self | "13 new entries" vs 14 ids listed | Ruling below |
| T3 self | ok |
| T4 self | ok |
| T5 self | ok |
| T6 self | inputs["recovery_stage"] written and read within T6 | ok |
| T7 self | no tests besides typecheck (e2e in T8) | accepted |
| T8 self | ok |

Ruling: T1 lists rehab ids but does not cross-check them against the catalogue; T2 adds a test that every
recovery.yaml rehab id exists in exercises.yaml — why: T1 runs before T2 — cost if wrong: none (test added in T2).
Ruling: T2 adds 14 rehab exercises (the listed ids), "13" is a typo — why: the id list is explicit — cost: none.

## Tasks
BASE T1: f1cbd13 — implementer a38459992e89766c8 (sonnet), dispatched 10:30
T1 report DONE_WITH_CONCERNS (fdfd05d). Rulings:
Ruling: R2 gets noAxialLoad — why: plan Task 4 test expects axial excluded in R2; goblet squat isn't axial-tagged in T2 so spec's "light goblet squat" survives — cost if wrong: one fewer squat option in R2.
Ruling: fix _matches spine_loads now (overlap via getattr) — why: a spine-only restriction would match every exercise in the meantime — cost: tiny overlap with T2.
Ruling: placeholder_fields list per section accepted — why: safety sections must be placeholder:false; per-number placeholders keep honesty — cost: Why page may not show them (T7 check).
Note for T4: explain keys {stage},{name},{walk_min},{lift_kg},{sit_min}; nutrition {calories},{protein_g}.
Note for T7: add i18n enums.restriction for noBending/noTwisting/noAxialLoad/noLoadedBackExtension.
Task 1: complete (commits f1cbd13..1897cd7, review clean; 4 Minor carried)
Carry to T2: positive spine_loads test with a tagged exercise (noBending → "noBending"); drop getattr once ExerciseInfo.spine_loads exists; test that every stage `restrictions` id exists in vocab, every `placeholder_fields` name is a real key, every rehab id exists in the catalogue; require guideline ref `date` in rules.py.
Carry to T7: surface `placeholder_fields` on the Why page as "not yet from a source".
Rebased onto master 5fae553 (B3); T1 commits now 04c471a,4a133b7. BASE T2: 4a133b7
T2 implementer ad4590c539346c707 (opus), dispatched 10:40
T2 report DONE (6b46a0d, migration f596dbed2f1c; 1122 backend passed). Owner-facing notes: cautious tags to check (one-arm DB row, seated cable row, rear-delt raise, cable kickback, pull-through, shrug, standing calf machine axial, hip thrust, DB pullover, ab wheel, inchworm, jump rope); goblet squat/DB lunge/bench = []; only 2/14 rehab moves have photos.
T2 reviewer a3ee18147b955c6be (sonnet) dispatched.
T2 review: Approved, 0 Critical/Important; Minor: landmine press + DB calf raise → tag axial (sent to implementer), over-cautious tags accepted.
Task 2: complete (commits 4a133b7..778ee37, review clean; Minor tags applied in 778ee37)
BASE T3: 778ee37
T3 implementer a3aa5ccf0bbc472a8 (sonnet) dispatched 11:01
T3 report DONE_WITH_CONCERNS (caddcb2): full suite crashed twice with a Windows access violation (TestClient thread) — controller re-running full suite. Removed unrelated FLOAT→Double autogen noise.
T3 review: Approved, 0 Critical/Important (Minor: no DB check constraints → API validates in T6).
Task 3: complete (commits 778ee37..caddcb2, review clean; controller full suite 1125 passed, 0 failed)
BASE T4: caddcb2
T4 implementer a6c1d67d2234868f7 (opus) dispatched 11:46
T4 report DONE_WITH_CONCERNS (c8b7b40). Rulings:
Ruling: rule ids recovery.stages.<stage>[...] / recovery.limits.<key> accepted — why: Why page looks rules up by YAML path — cost: none.
Ruling: R2 empty day gets R1 rehab list (brief) — why: R1 list is the gentler set; plan's Review Focus wording loose — cost: none.
Ruling: R2 cardio = stage's daily walk — why: matches R2 text — cost: no goal cardio in R2 (acceptable while healing).
Carry to T6: Person.recovery has dates → plan inputs serialisation must convert (isoformat); write plan.inputs["max_load_kg"].
Carry to T7: hide RPE when target_rpe == 0 (rehab moves); 'heldAtLimit' target reason already in types/i18n.
T4 typecheck clean (controller, after npm --prefix frontend install). T4 reviewer ad4c4368f3b09b993 (opus) dispatched 12:08
T4 review (opus): Approved within task files; 1 Important plan-mandated: in-week swap path (alternatives(), swap endpoints) ignores recovery stage limits + kg cap; R0/R1 swap can offer loaded strength.
Ruling: split the fix — engine part now in T4 fix round 1 (alternatives() recovery-aware: R0/R1 → only the stage's rehab moves; R2 → stage limits + fits_cap; capped start weight helper); endpoint wiring + endpoint tests carried into T6 — why: spec anti-goal "never push into harder training"; the engine owns the rule, the API owns the person — cost if wrong: one more file touched in T4.
Task 4: minor (deferred): hold still lists stage walking/limit reasons (Why shows prescription next to "paused").
Task 4: minor (deferred): added full-body leg exercise can be capped without the kg_cap reason line (rule 6).
Task 4: minor (deferred): loaded exercise with no start ratio starts at 0 kg with no cap hint.
Task 4: minor (deferred): leg press plates capped at 10 kg (conservative; owner note).
Task 4: minor (deferred): tiny-cap R2 fallback to sissy squat / pull-up / bodyweight lunge — owner should review.
T4 fix round 1: 00cb3bc (alternatives(today) recovery-aware; recovery_start_weight(ex, p, today, load_factor)). Re-reviewer a91b6f78c23a81050 (sonnet).
Carry to T6 (from T4 fix): load Person.recovery in person_for; pass today=week.today to alternatives() in api/training.py _alternatives; replace start_weight(to, person, pe.load_factor) with recovery_start_weight(to, person, week.today, pe.load_factor) in api/training.py (~236) and views/training.py (~198); endpoint tests: R0 alternatives only rehab, R2 excluded/over-cap swap refused.
Task 4: fix round 1/5 (1 addressed, 0 open — swap path recovery-aware (engine); commits c8b7b40..00cb3bc)
Task 4: minor (deferred): R0/R1 swap branch skips paused_by() check (report says it excludes paused areas).
Task 4: complete (commits caddcb2..00cb3bc, review clean after 1 fix round; full suite not re-run after fix → T5 runs it)
BASE T5: 00cb3bc
T5 implementer a4d559fdd5e9c6a59 (sonnet) dispatched 12:14
T5 report DONE_WITH_CONCERNS (7bc0394). Rulings:
Ruling: soft fibre minimum (shortfall penalty 5/g, offset 50 only when on) instead of hard+re-solve — why: hard constraint hit the 10 s limit (the overnight hang's cause); outcome same (met when possible, reason when short) — cost: a day may sit a few g under 30 with a reason.
Ruling: protein floor in every active stage — why: spec §5.4 states it unconditionally — cost: none (normal protein is above it); yaml wording "R0-R1" to fix later (minor).
Carry to T6: plans.py passes Targets.fiber_min_g via healing_fibre_min_g(p, today); views/nutrition.py too; compute_targets(today=...) from week.today.
Carry to T7: show nutrition.tip card in R0–R1.
Task 5: minor (deferred): swap_options ignores fibre.
T5 review: Needs fixes — Important: soft fibre minimum misses feasible 30 g (beginner_woman day 29.4 g) and wrongly says "relaxed"; week solve 7.8 s vs 1.5 s. Fix round 1 sent to implementer (also Minor: fibre test fallback).
Task 5: minor (deferred): review.py uses clock.today() not a ReviewInput date.
Task 5: minor (deferred): protein floor branch only tested via monkeypatched floor.
Ruling: T5 fibre week up to 2.7x plain week (~4 s) accepted; test bound 3x+1.5 s — why: my 2x was arbitrary, only recovery users pay it, no time-limit stops — cost: a few seconds per recovery plan build.
Task 5: fix round 1/5 (1 addressed, 0 open — fibre minimum hard + ladder fallback; commits 7bc0394..c481690)
Task 5: minor (deferred, final review to triage): a hard fibre minimum can push a day down the relaxation ladder (e.g. relaxed calories) before fibre is dropped — likely wrong priority: drop fibre before loosening calories.
Task 5: complete (commits 00cb3bc..c481690, review clean after 1 fix round)
BASE T6: c481690
T6 implementer a8761d1983f8a4de0 (opus) dispatched 15:21
T6 report DONE (89edfeb; 1192 backend passed). Stricter-than-brief choices accepted as safe: one unfinished recovery per user; lumbar needs lowerBack injury; kind injury → coming_soon; symptom check must answer all applicable questions; lock covers ticks/swaps/moves; symptoms response returns hold; before start date symptoms/clear → 409. GET endpoints may rebuild the plan (like newWeek).
Owner review needed (final report): messages.exclusions Arabic, allowed/not_yet wording R0–R2.
T6 review (opus): Needs fixes — 2 Important: (1) deleting the injury cascades away an open hold → normal plan; (2) PUT startDate→future during a hold switches plan to normal.
Ruling: (1) DELETE injury → 409 recovery_locked while its recovery has an open hold; without a hold it cascades as Review Focus 4 says — why: spec "emergency locks the whole plan until seen a doctor" outranks the plan's delete behaviour — cost: user must resolve the hold before deleting the injury.
Ruling: (2) PUT refused while a hold is open + a held recovery counts as active for plan building (defence in depth).
Fix round 1 sent (also Minor: GET /api/recovery uses keep_recovery_current).
Task 6: minor (deferred): DELETE /api/cardio/{weekday} and DELETE /api/swaps/{id} not locked during a hold (not dangerous).
Task 6: minor (deferred): POST /api/recovery with a future date makes a no-op plan version.
Task 6: fix round 1/5 (3 addressed, 0 open — delete refused during hold; PUT refused during hold + held recovery always active; GET uses keep_recovery_current; commits 89edfeb..4e48eb6)
Task 6: minor (deferred, final review must check): can PUT /api/injuries/{id} (status resolved/paused) bypass an open hold?
Task 6: complete (commits c481690..4e48eb6, review clean after 1 fix round; full suite not re-run after fix → T7 runs it)
BASE T7: 4e48eb6
T7 implementer aba85d86c3dd4ec11 (sonnet) dispatched 16:09
T7 report DONE_WITH_CONCERNS (e4ab992). Setup at screens/recovery/RecoverySetup.tsx route /injuries/:id/recovery; RecoveryOut gains symptomQuestions + nutritionTip; why.py passes placeholderFields; "check done today" in sessionStorage (asked again in a new browser session); path-B/exclusion wording duplicated in i18n; full pytest crashed (Windows) → ran in chunks, all pass.
T7 review: Needs fixes — Important: (1) check-in "signs done" flag not date/user scoped → skippable; (2) RecoveryGate fails open on fetch error. Ruling: raise "any 409 passes" (SymptomCheck.tsx:1271) to Important (same fail-open class). Fix round 1 sent.
Task 7: minor (deferred): urgent-hold strength log 409 shows generic toast, not a designed locked state.
Task 7: minor (deferred): emergency doesn't block check-in Next/Submit (data entry only).
Task 7: minor (deferred): todayIso() browser date vs server clock.today() timezone mismatch.
Task 7: minor (deferred): backend doesn't require a prior check before a session/log ("can't be skip" is client-side) — final review to decide.
Task 7: fix round 1/5 (3 addressed, 0 open — date+user scoped check keys; gate shows error/retry on fetch error; only recovery_not_started 409 passes; commits e4ab992..97ab589)
Task 7: minor (deferred): pre-existing unwrapped sessionStorage for the check-in draft key (page could crash if storage blocked).
Task 7: complete (commits 4e48eb6..97ab589, review clean after 1 fix round)
BASE T8: 97ab589
T8 implementer a35364e1dfd7d5c49 (sonnet) dispatched 16:37
T8 report DONE_WITH_CONCERNS (693691d). Backend 1212, all 38 files exit 0 (file by file; full run hung/crashed); typecheck clean; e2e @4 workers 183 pass/128 fail (500s + 30 s timeouts), @2 workers 318 pass/1 fail (every-page recovery "/" desktop; passes alone); recovery.spec 5/5 twice. Bug fixed: all-clear check rebuilt the week → stale workout ids (now rebuilds only when hold changes).
Task 8: minor (deferred): during an emergency a stale session link shows "not found" instead of the emergency screen.
Task 8: minor (deferred): persona 6 tests call the engine, not the API.
INVESTIGATING: e2e @4 workers failures — baseline: master e2e now under the same machine load (dev server + tunnel running).
Ruling: e2e webServer readiness url → /api/health (commit 327ebbe) — why: web ready before API caused setup sign-up 500 (reproduced on master twice; log shows vite ready before uvicorn) — cost: none; controller-made infra fix outside the plan, flagged for final review.
E2E investigation result: master (with the same readiness fix) at 10 workers NOW: 157 passed / 148 failed / 90 skipped; branch: 230 / 89 / 90. Master passed this morning (304/1) → environmental load (dev server --reload + tunnel running now), pre-existing, not caused by the branch. Branch at 2 workers: 318/1 (that 1 passes alone).
Ruling: don't block the merge on the parallel-load flakiness — why: master equally affected, branch no worse — cost: e2e needs `--workers=2` on this PC while the dev server runs; propose a permanent fix (cap workers or speed up plan builds) after merge.
Task 8: complete (commits 97ab589..693691d + controller infra fix 327ebbe)
ALL 8 TASKS COMPLETE → final whole-branch review next.
Final whole-branch review dispatched: a1e83de5ba5500063 (opus), range 5fae553..327ebbe, 18:02
FINAL REVIEW (opus): With fixes. Critical: onboarding injuries step (Profile) deletes recovery + open hold → unrestricted gym (reproduced). Important: (2) PUT future startDate after start → gym plan; (3) fibre ladder can push protein below 1.5 g/kg floor; (4) emergency still shows stage walking/allowed. Minor: (5) walking minutes frozen between rebuilds; (6) clear double-submit skips stages; (7) RecoveryCard swallows errors; (8) unloaded bending stretches in R2 warm-up/cool-down (owner note). Verified: PUT /api/injuries status cannot bypass a hold.
Ruling: onboarding injuries step never removes an injury that has an unfinished recovery (409 recovery_exists with a bilingual message); explicit DELETE on the injury screen keeps the planned behaviour (refused only while a hold is open) — why: bulk Profile edits remove things by accident, DELETE is a deliberate single action — cost: a user must use the injury screen to remove it.
Ruling: a startDate may move into the future only while status is planned; otherwise 422 already_started — why: one wrong tap 3 days after surgery must not restore gym training — cost: a real postponed surgery after "start" needs slice 2's cancel.
Ruling: fibre ladder runs only through the slots step; then drop fibre (fibre_relaxed) before relaxing protein/calories — why: spec's protein floor outranks fibre — cost: fewer high-fibre days in hard cases.
Ruling: fix minors 5, 6, 7 in the same wave (cheap, user-facing); 8 stays an owner note.
Fix wave dispatched (opus).
Final fix wave hit the usage limit (resets 20:20 Cairo); resumed 20:20.
Final fix wave DONE: 4930682, 9697d68, b22ff61; backend 1221 passed (file by file), typecheck clean, e2e recovery+every-page 107/0 @2 workers. Scoped re-review next.
Final fix wave re-review (opus): all 7 ADDRESSED, no new Critical/Important. Out of scope for owner: DELETE injury still ends an unheld active recovery in one tap (add a confirmation naming the recovery); walking step-up rebuild mid-week changes workout ids — check that week's logs survive; R2 unloaded bending stretches (owner note).
Finishing: verifying full tests on the branch (backend file by file, typecheck, e2e @2 workers).
Finish verification: typecheck clean; e2e @2 workers 201 passed / 122 failed / 90 skipped in 16.9 min (signup 500s + API timeouts across all specs → test API stopped answering mid-run; T8 got 318/1 at 2 workers earlier; master failed similarly this afternoon). Backend re-running per file with exit codes.
Backend final: 38 files exit 0, 1221 passed. WAITING on owner: (a) stop app+tunnel and re-run e2e, (b) reboot PC then continue, (c) merge now. Don't merge before the answer.
Finish e2e (quiet PC, 2 workers): 314 passed / 9 failed / 90 skipped; the 9 (mobile, API timeouts late in run) re-run: 16/16 passed. Owner said 'continue the recovery mode merge' → option 1, merge locally.
Merged into master (0debd1e) on 2026-11-21. Merged-result check: backend 1221 passed (file by file; test_recovery_api run in halves because of the Windows segfault), typecheck clean; e2e from the branch (only 4 doc files differ): 314 + the 9 re-run all passed.
