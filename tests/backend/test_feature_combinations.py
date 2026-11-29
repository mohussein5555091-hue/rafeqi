"""The features built side by side on 2026-11-29, used together: "nutrition only", "choose your split" and "muscle focus".
Each was tested on its own branch; these check they still agree once merged. The test persona (test_plans.onboarded):
intermediate, 4 days at the gym, a left shoulder injury; the clock starts on Monday 2026-09-28, so a split chosen then
starts on Saturday 2026-10-03."""

from sqlalchemy import func, select

from app.models import Plan, Profile, TrainingProgram
from test_onboarding import INJURIES, TRAINING
from test_plans import catalogue, onboarded  # noqa: F401  (fixtures)
from test_screens_api import planned, week  # noqa: F401  (fixtures)

CHOSEN = "sample_full_body"
# Quads, not chest: the persona's left shoulder leaves only the floor press for chest, and the full-body days already use
# it after the injury swaps, so a chest focus is (rightly) skipped there with its reason.


def active_program(db, user_id) -> TrainingProgram | None:
    plan = db.scalar(select(Plan).where(Plan.user_id == user_id, Plan.status == "active"))
    return db.scalar(select(TrainingProgram).where(TrainingProgram.plan_id == plan.id))


def focus_exercises(c) -> list[dict]:
    program = c.get("/api/plan").json()["program"]
    return [e for d in (program or {}).get("days", []) for e in d["exercises"] if e["swapKind"] == "focus"]


def to_nutrition(c):
    r = c.put("/api/me/plan-mode", json={"planMode": "nutrition", "goal": "loseFat", "pace": "steady", "dailyActivity": "active"})
    assert r.status_code == 200, r.text


def test_split_and_focus_together_next_week(planned, db, clock):  # noqa: F811
    c = planned.client
    assert c.put("/api/me/focus", json={"muscle": "quads"}).status_code == 200
    assert c.put("/api/me/program", json={"programId": CHOSEN}).status_code == 200
    # This week: Rafeqi's pick, with the focus.
    assert active_program(db, planned.id).template_id != CHOSEN and focus_exercises(c)
    # Next week: the chosen split, and the focus is still applied to it.
    clock.advance(days=5)
    assert c.get("/api/workouts/week").status_code == 200
    db.expire_all()
    assert active_program(db, planned.id).template_id == CHOSEN
    assert focus_exercises(c), "the focus must follow the person onto the split they chose"
    reasons = c.get("/api/plan").json()["reasons"]["training"]
    assert {"training.template_choice.user", "training.focus.week"} <= {r["rule"] for r in reasons}


def test_switching_to_nutrition_only_with_a_pending_split_and_a_focus(planned, db, clock):  # noqa: F811
    c = planned.client
    c.put("/api/me/focus", json={"muscle": "quads"})
    c.put("/api/me/program", json={"programId": CHOSEN})
    count = lambda: db.scalar(select(func.count()).select_from(TrainingProgram).where(TrainingProgram.user_id == planned.id))  # noqa: E731
    built = count()
    to_nutrition(c)
    db.expire_all()
    assert active_program(db, planned.id) is None
    for path in ("/api/me/focus", "/api/me/program", "/api/workouts/week"):
        assert c.get(path).status_code == 409, path
    plan = c.get("/api/plan").json()
    assert plan["program"] is None and "training" not in plan["reasons"]
    # The week the split would have started: still no program, and the plan still works.
    clock.advance(days=5)
    for path in ("/api/plan", "/api/meals/week", "/api/meals/day/2026-10-03", "/api/injuries", "/api/reviews", "/api/weights"):  # what Home loads
        assert c.get(path).status_code == 200, path
    db.expire_all()
    assert active_program(db, planned.id) is None
    assert count() == built  # no program was built after the switch


def test_back_to_full_keeps_the_split_and_the_focus(planned, db, clock):  # noqa: F811
    c = planned.client
    c.put("/api/me/focus", json={"muscle": "quads"})
    c.put("/api/me/program", json={"programId": CHOSEN})
    to_nutrition(c)
    clock.advance(days=5)  # the split is in force now
    r = c.put("/api/me/plan-mode", json={"planMode": "full", "goal": "buildMuscle", "pace": "steady",
                                         "training": TRAINING | {"daysPerWeek": 3}, "injuries": INJURIES["injuries"]})
    assert r.status_code == 200, r.text
    db.expire_all()
    p = db.get(Profile, planned.id)
    assert (p.plan_mode, p.program_choice, p.focus_muscle) == ("full", CHOSEN, "quads")
    assert active_program(db, planned.id).template_id == CHOSEN
    assert focus_exercises(c)
    assert c.get("/api/me/focus").json()["muscle"] == "quads"
