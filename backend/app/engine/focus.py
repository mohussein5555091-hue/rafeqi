"""Muscle focus: one muscle the person wants to bring up, on top of their program (training.yaml `focus`).

For the chosen muscle the week gets one heavy lift (4–6 reps) on two days, early in the session, and one extra growth
exercise (10–15 reps): about 8 extra sets a week, never taking the muscle over the books' weekly ceiling. To keep each
day's length, other exercises give up sets (last exercise first), never below the maintenance volume of their muscles and
never below 2 sets an exercise. If that isn't enough, the growth exercise is left out of that day.

Injuries filter everything (the exercises come from the same checks as the rest of the program). The focus is refused for
a beginner, for an injured area (reason shown), and paused in the recovery stages; it ends after the block's last week.
"""

from app.engine.injuries import allowed, load_cuts, paused_by
from app.engine.health import health_limits
from app.engine.rules import explain, load_rules
from app.engine.training import (
    LEVELS, PlannedDay, PlannedExercise, _reason, deload_volume, fits_cap, fits_equipment, lifting_minutes, refresh_day,
    start_weight, weight_step,
)
from app.engine.types import ExerciseInfo, Person, Reason
from app.vocab import get_vocab


def focus_rules() -> dict:
    return load_rules()["training"]["focus"]


def muscle_options() -> dict[str, dict]:
    return focus_rules()["muscles"]


def refusal(p: Person, muscle: str | None = None) -> str | None:
    """Why the focus can't apply to this person right now: beginner | recovery | injury | ended, or None.
    (A recovery pauses it; an injured area refuses it.)"""
    f = focus_rules()
    muscle = muscle or p.focus_muscle
    if p.experience not in f["levels"]:
        return "beginner"
    if p.recovery is not None and p.recovery.status == "active":
        return "recovery"
    if injured_area(p, muscle) is not None:
        return "injury"
    if muscle == p.focus_muscle and p.focus_muscle and p.focus_week >= f["block_weeks"]["max"]:
        return "ended"
    return None


def injured_area(p: Person, muscle: str):
    """The person's unresolved injury in the muscle's area, or None."""
    regions = set(muscle_options()[muscle]["regions"])
    return next((i for i in p.injuries if i.status != "resolved" and i.region in regions), None)


def _usable(ex_id: str, p: Person, catalogue: dict[str, ExerciseInfo], taken: set[str], max_load_kg: float | None) -> ExerciseInfo | None:
    ex = catalogue.get(ex_id)
    if (ex is None or ex.type != "strength" or ex_id in taken or LEVELS[ex.difficulty] > LEVELS[p.experience]
            or not fits_equipment(ex, p.location, p.missing_equipment) or not allowed(ex, p.injuries, get_vocab())
            or paused_by(ex, p.injuries) is not None or not fits_cap(ex, max_load_kg)):
        return None
    return ex


def _pick(ids: list[str], p: Person, catalogue: dict[str, ExerciseInfo], taken: set[str], max_load_kg: float | None,
          prefer: str | None = None) -> ExerciseInfo | None:
    order = ([prefer] if prefer else []) + [i for i in ids if i != prefer]
    return next((ex for i in order if (ex := _usable(i, p, catalogue, taken, max_load_kg)) is not None), None)


def _days_for(days: list[PlannedDay], m: dict, counts, n: int) -> list[PlannedDay]:
    """The days that carry the heavy lift: days of the muscle's side (or full-body days), those already training it first,
    spread over the week (the first and the one furthest from it)."""
    eligible = [d for d in days if d.kind in (m["side"], "full")]
    training = [d for d in eligible if any(counts(e) for e in d.exercises)]
    pool = training if len(training) >= min(n, len(eligible)) else eligible
    if len(pool) <= n:
        return pool
    chosen = [pool[0]]
    while len(chosen) < n:
        rest = [d for d in pool if d not in chosen]
        chosen.append(max(rest, key=lambda d: (min(abs(d.day_index - c.day_index) for c in chosen), d.day_index)))
    return sorted(chosen, key=lambda d: d.day_index)


def _build(ex: ExerciseInfo, sets: int, spec: dict, p: Person, deload: bool, max_load_kg: float | None, reasons: list[Reason]) -> PlannedExercise:
    tr = load_rules()["training"]
    rpe, rest = spec["rpe"], spec["rest_sec"]
    if deload:
        sets, rpe = deload_volume(sets, rpe)
    factor = 1.0
    for cut in load_cuts(ex, p.injuries, get_vocab()):
        factor *= cut.factor
    if p.conservative:
        c = health_limits(p)["training"]
        factor *= c["load_factor"]
        rpe, rest = rpe - c["rpe_minus"], rest + c["extra_rest_sec"]
    factor = max(tr["injury_load"]["min_load_factor"], round(factor, 3))
    kg = start_weight(ex, p, factor, max_load_kg)
    if kg:
        reasons.append(explain(tr["start_load"], "training.start_load", kg=kg, ratio=tr["start_load"]["ratio"][ex.id]))
    return PlannedExercise(exercise_id=ex.id, position=0, sets=sets, reps=spec["reps"], rest_sec=rest, target_rpe=rpe, weight_step_kg=weight_step(ex),
                           start_weight_kg=kg, load_factor=factor, swap_kind="focus", reasons=reasons)


def apply_focus(days: list[PlannedDay], p: Person, catalogue: dict[str, ExerciseInfo], *, deload: bool = False,
                max_load_kg: float | None = None) -> list[Reason]:
    """Adds the focus work to the week's days in place, trims other exercises to keep each day's length, and returns the
    plan-level reasons (what was added, or why nothing was)."""
    f = focus_rules()
    m = f["muscles"].get(p.focus_muscle or "")
    if m is None:
        return []
    ex_rules, muscle = f["explain"], m["name"]

    def refused(code: str, **v) -> list[Reason]:
        return [_reason("training.focus.refused", f["source"], ex_rules["refused"][code], muscle=muscle, **v)]

    why = refusal(p)
    if why == "injury":
        regions = load_rules()["safety"]["region_names"]
        return refused("injury", area=regions[injured_area(p, p.focus_muscle).region])
    if why == "ended":
        return refused("ended", weeks=f["block_weeks"]["max"])
    if why:
        return refused(why)

    def counts(e: PlannedExercise) -> bool:
        ex = catalogue[e.exercise_id]
        return ex.pattern in m["patterns"] and bool(set(ex.muscles) & set(m["regions"]))

    before = sum(e.sets for d in days for e in d.exercises if counts(e))
    st, gr = f["strength"], f["growth"]
    carriers = _days_for(days, m, counts, st["days"])
    if not carriers:
        return refused("noday")

    # The heavy lift (the same on every day it can be), the growth exercise on the last of those days.
    plan: list[tuple[PlannedDay, ExerciseInfo, str]] = []
    heavy_id = None
    for d in carriers:
        taken = {e.exercise_id for e in d.exercises}
        ex = _pick(m["strength"], p, catalogue, taken, max_load_kg, prefer=heavy_id)
        if ex is not None:
            heavy_id = heavy_id or ex.id
            plan.append((d, ex, "heavy"))
    grow_day = carriers[-1]
    taken = {e.exercise_id for e in grow_day.exercises} | {ex.id for d, ex, _ in plan if d is grow_day}
    grow = _pick(m["growth"], p, catalogue, taken, max_load_kg)
    if grow is not None:
        plan.append((grow_day, grow, "growth"))
    if not plan:
        return refused("nothing")

    # Sets: the spec's, cut so the muscle stays within the weekly ceiling (growth first, then the heavy lift's sets).
    sets = [st["sets"] if kind == "heavy" else gr["sets"] for _, _, kind in plan]
    room = max(0, f["max_weekly_sets"] - before)
    wanted = sum(sets)
    cut_order = [i for i, (_, _, k) in enumerate(plan) if k == "growth"] + [i for i, (_, _, k) in reversed(list(enumerate(plan))) if k == "heavy"]
    while sum(sets) > room:
        sets[next(i for i in cut_order if sets[i] > 0)] -= 1
    reasons: list[Reason] = []
    extra = sum(sets)
    if extra < wanted:
        reasons.append(_reason("training.focus.capped", f["source"], ex_rules["capped"], muscle=muscle, before=before, extra=extra, cap=f["max_weekly_sets"]))
    if not extra:
        return reasons or refused("nothing")

    added: list[tuple[PlannedDay, PlannedExercise, str]] = []
    touched: dict[int, tuple[PlannedDay, int]] = {}
    for (day, ex, kind), n in zip(plan, sets):
        if not n:
            continue
        pe = _build(ex, n, st if kind == "heavy" else gr, p, deload, max_load_kg, [])
        if kind == "heavy":
            first = catalogue[day.exercises[0].exercise_id].pattern if day.exercises else ""
            day.exercises.insert(1 if day.kind == "full" and m["side"] != "lower" and first in ("squat", "hinge", "lunge") else 0, pe)
        else:
            day.exercises.append(pe)
        added.append((day, pe, kind))
        touched[day.day_index] = (day, day.est_minutes)  # the day's length before the extras (kept if it's longer than the chosen one)

    # Keep each day's length, in this order: other exercises give up sets (last exercise first), then the growth exercise
    # goes, then a whole accessory exercise, then the heavy lift loses a set. Always above maintenance volume.
    weekly = _weekly(days, catalogue)
    floor, least = f["maintenance_sets"], f["min_sets_per_exercise"]
    leg_patterns = set(load_rules()["training"]["full_body_legs"]["patterns"])
    for day, was in touched.values():
        refresh_day(day, p, catalogue)
        budget = max(p.session_minutes, was)
        trimmed: dict[str, tuple[PlannedExercise, int]] = {}
        removed: list[tuple[PlannedExercise, int]] = []

        def minutes() -> int:
            return round(day.warmup_minutes + lifting_minutes(day.exercises) + day.cooldown["minutes"])

        def others() -> list[PlannedExercise]:
            return [x for x in day.exercises if x.swap_kind != "focus" and not counts(x)]

        def room(x: PlannedExercise, n: int) -> bool:
            return all(weekly.get(r, 0) - n >= floor for r in catalogue[x.exercise_id].muscles)

        while minutes() > budget:
            cut = next((x for x in reversed(others()) if x.sets > least and room(x, 1)), None)
            growth = next((x for _, x, k in added if k == "growth" and x in day.exercises), None)
            keep = {x.exercise_id for x in others()[:1]} | ({x.exercise_id for x in others() if catalogue[x.exercise_id].pattern in leg_patterns}
                                                               if day.kind == "full" else set())
            whole = next((x for x in reversed(others()) if x.exercise_id not in keep and room(x, x.sets)), None)
            heavy = next((x for _, x, k in added if k == "heavy" and x in day.exercises and x.sets > least), None)
            lone = next((x for _, x, k in added if k == "heavy" and x in day.exercises), None)
            if cut is not None:
                trimmed.setdefault(cut.exercise_id, (cut, cut.sets))
                cut.sets -= 1
                for r in catalogue[cut.exercise_id].muscles:
                    weekly[r] -= 1
            elif growth is not None:
                day.exercises.remove(growth)
                reasons.append(_reason("training.focus.dropped", f["source"], ex_rules["dropped"], muscle=muscle, day=day.name, minutes=p.session_minutes))
            elif whole is not None:
                day.exercises.remove(whole)
                removed.append((whole, whole.sets))
                for r in catalogue[whole.exercise_id].muscles:
                    weekly[r] -= whole.sets
            elif heavy is not None:
                heavy.sets -= 1
            elif lone is not None:  # last resort: this day goes without the extra work
                day.exercises.remove(lone)
                reasons.append(_reason("training.focus.dropped", f["source"], ex_rules["dropped"], muscle=muscle, day=day.name, minutes=p.session_minutes))
            else:
                break
        for e, start in trimmed.values():
            e.reasons.append(_reason("training.focus.trimmed", f["source"], ex_rules["trimmed"], name=catalogue[e.exercise_id].name, day=day.name,
                                     before=start, after=e.sets, minutes=p.session_minutes))
        day.reasons += [_reason("training.focus.trimmed", f["source"], ex_rules["trimmed"], name=catalogue[e.exercise_id].name, day=day.name,
                                before=n, after=0, minutes=p.session_minutes) for e, n in removed]
        refresh_day(day, p, catalogue)

    # What stayed, explained with the final sets.
    final = [(d, e, k) for d, e, k in added if e in d.exercises]
    for d, e, k in final:
        spec = st if k == "heavy" else gr
        e.reasons.insert(0, _reason("training.focus." + k, f["source"], ex_rules[k], name=catalogue[e.exercise_id].name, day=d.name, sets=e.sets,
                                    reps=spec["reps"], muscle=muscle))
    kept = sum(e.sets for _, e, _ in final)
    if not kept:
        return reasons + refused("nothing")
    return [_reason("training.focus.week", f["source"], ex_rules["week"], muscle=muscle, extra=kept, before=before, after=before + kept,
                    cap=f["max_weekly_sets"])] + reasons


def _weekly(days: list[PlannedDay], catalogue: dict[str, ExerciseInfo]) -> dict[str, int]:
    """Body region → the week's sets that work it as a primary muscle."""
    out: dict[str, int] = {}
    for d in days:
        for e in d.exercises:
            for r in catalogue[e.exercise_id].muscles:
                out[r] = out.get(r, 0) + e.sets
    return out
