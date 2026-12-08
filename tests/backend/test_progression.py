"""Each exercise gets one exact target from last time (data/rules/progression.yaml); "Done as planned" saves exactly it."""

import datetime as dt
import json

import pytest

from app.config import get_settings
from app.models import WorkoutLog
from app.progression import load_rules, next_target
from app.workouts import ExerciseResult, finish_workout, last_result
from populate import ensure_catalogue

CASES = json.loads((get_settings().rules_dir / "progression_cases.json").read_text(encoding="utf-8"))["cases"]


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_worked_examples(case):
    if case["last"] and "perSet" in case["last"]:
        last = ExerciseResult.from_sets([tuple(s) for s in case["last"]["perSet"]], case["last"]["struggled"])
    else:
        last = case["last"] and ExerciseResult(sets=case["last"]["sets"], reps=case["last"]["reps"],
                                               weight_kg=case["last"]["weightKg"], struggled=case["last"]["struggled"])
    t = next_target(case["sets"], case["reps"], case["step"], case["start"], last)
    want = case["target"]
    assert (t.sets, t.reps, t.weight_kg, t.reason) == (want["sets"], want["reps"], want["weightKg"], want["reason"])


def test_rules_file_is_valid():
    assert load_rules()["reps_per_step"] >= 1


def test_bad_rules_are_refused(tmp_path, monkeypatch):
    (tmp_path / "progression.yaml").write_text("version: 1\nreps_per_step: 0\n", encoding="utf-8")
    monkeypatch.setattr(get_settings(), "rules_dir", tmp_path)
    load_rules.cache_clear()
    try:
        with pytest.raises(ValueError, match="reps_per_step"):
            load_rules()
    finally:
        load_rules.cache_clear()


def test_done_as_planned_three_sessions_in_a_row(make_user, db, clock):
    """Tapping "Done as planned" every week walks up the range, then adds weight."""
    user_id = make_user().id
    ensure_catalogue(db)
    seen = []
    for week in range(4):
        log = WorkoutLog(user_id=user_id, week_number=week + 1, date=dt.date(2026, 9, 28) + dt.timedelta(weeks=week))
        db.add(log)
        db.flush()
        target = next_target(3, "8–10", 2.5, 20, last_result(db, user_id, "ex_test", before_log=log))
        finish_workout(db, log, effort=7, planned={"ex_test": target.as_result()})
        seen.append((target.reps, target.weight_kg, target.reason))
        clock.advance(weeks=1)
    assert seen == [(8, 20, "start"), (9, 20, "addReps"), (10, 20, "addReps"), (8, 22.5, "addWeight")]


def test_target_is_held_at_the_surgeons_limit():
    """Recovery: the target never goes over the lifting limit (per implement: half of it per dumbbell), and says so."""
    from app.progression import session_target

    top = ExerciseResult(sets=3, reps=12, weight_kg=4.0)
    assert next_target(3, "8–12", 2, 4, top).reason == "addWeight"                        # no limit: up a step
    held = next_target(3, "8–12", 2, 4, top, max_weight_kg=5)                           # 10 kg limit, dumbbells
    assert (held.weight_kg, held.reps, held.reason) == (4.0, 12, "heldAtLimit")
    assert next_target(3, "8–12", 2, 4, ExerciseResult(sets=3, reps=9, weight_kg=4.0), max_weight_kg=5).reason == "addReps"
    # Over the limit already (a new, lower limit): back down to the heaviest step within it.
    assert next_target(3, "8–12", 2.5, 20, ExerciseResult(sets=3, reps=9, weight_kg=20.0), max_weight_kg=10).weight_kg == 10
    assert next_target(3, "8–12", 5, 30, None, max_weight_kg=12).weight_kg == 10                # the start weight too
    # A new plan version's first session (load ratio, ± a step) is capped the same way.
    t = session_target(3, "8–12", 5, 10, ExerciseResult(sets=3, reps=12, weight_kg=10.0), last_in_this_program=False,
                       weight_offset_kg=5, max_weight_kg=10)
    assert (t.weight_kg, t.reason) == (10, "heldAtLimit")
    assert session_target(3, "8–12", 5, 30, None, last_in_this_program=False, max_weight_kg=10).weight_kg == 10


def test_max_reps_starts_without_a_number_then_beats_last_time():
    """"max" (as many as you can, e.g. pull-ups in the Upper/Lower program) used to crash the workout pages."""
    assert next_target(3, "max", 0, 0, None).reason == "start"
    t = next_target(3, "max", 0, 0, ExerciseResult(sets=3, reps=8, weight_kg=0, struggled=False))
    assert (t.sets, t.reps, t.weight_kg, t.reason) == (3, 9, 0, "addReps")
