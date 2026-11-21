"""Recovery mode (slice 1: path A, lumbar microdiscectomy, stages R0–R2): set one up on an injury, edit the surgeon's
limits or the date, clear a stage, the warning-sign check and its holds.

- Every change rebuilds the plan (plans.rebuild_plan, trigger "recovery"); the stage's week comes from
  engine/recovery.py, the numbers from data/rules/recovery.yaml.
- A warning sign sets a hold on the recovery: urgent → walking only, until "I contacted my surgeon / doctor";
  emergency → nothing at all, until "a doctor has seen me since". A later check never lifts or softens a hold.
  While a hold is set the workout endpoints answer 409 recovery_locked (api/training.py).
- Path A never moves stage by itself: only "my surgeon / physio cleared me" does, one stage at a time.
- Another person's recovery id is simply not found (404).
"""

import datetime as dt

from fastapi import APIRouter, HTTPException, status
from pydantic.alias_generators import to_camel
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app import clock
from app.api.deps import CurrentAuth, Db
from app.engine.recovery import REGION_OF, SLICE_1, SPINE_PROTOCOLS, SPINE_REGIONS, classify_symptoms, next_stage, walking_minutes
from app.engine.rules import load_rules
from app.models import Injury, Recovery, RecoveryStageChange, SymptomCheck
from app.plans import ensure_recovery_current, rebuild_plan, recovery_info, unfinished_recovery
from app.schemas.recovery import ClearIn, HoldResolveIn, RecoveryStartIn, RecoveryUpdateIn, SymptomsIn
from app.week import keep_recovery_current

router = APIRouter(prefix="/api/recovery", tags=["recovery"])

# What slice 1 builds; everything else is "coming in the next update".
PROTOCOLS = ("lumbar_microdiscectomy",)
PATHS = ("A",)
KINDS = ("surgery",)


def _rules() -> dict:
    return load_rules()["recovery"]


def _refuse(error: str) -> HTTPException:
    """422 with the bilingual wording from recovery.yaml messages (coming_soon, exclusions)."""
    return HTTPException(422, {"error": error, "message": _rules()["messages"][error]})


def _current(db: Session, user_id: str) -> None:
    """A planned recovery becomes active on its surgery date, and the plan follows (plans.ensure_recovery_current)."""
    ensure_recovery_current(db, user_id, clock.today())


def _recovery(db: Session, user_id: str, recovery_id: str) -> Recovery:
    r = db.scalar(select(Recovery).where(Recovery.id == recovery_id, Recovery.user_id == user_id, Recovery.status != "finished"))
    if r is None:
        raise HTTPException(404, "not_found")
    return r


def _region(db: Session, r: Recovery) -> str:
    inj = db.scalar(select(Injury).where(Injury.id == r.injury_id, Injury.user_id == r.user_id))
    return inj.region if inj else REGION_OF.get(r.protocol, "lowerBack")


def symptom_questions(protocol: str, region: str) -> list[dict]:
    """The warning-sign questions that apply to this recovery, in order (the same filter as check_symptoms): the screen
    asks exactly these, and the answers must name every one."""
    spine = protocol in SPINE_PROTOCOLS or region in SPINE_REGIONS
    return [{"id": q["id"], "text": {"en": q["en"], "ar": q["ar"]}} for q in _rules()["symptoms"]
            if "all" in q["applies"] or (spine and "spine" in q["applies"])]


def recovery_out(db: Session, r: Recovery, today: dt.date) -> dict:
    """The recovery card (frontend Recovery type): the stage, its typical timing, today's walking, what's allowed and
    not yet, what the next stage waits for, the history of stage changes and the fixed wording."""
    rules = _rules()
    stage = rules["stages"][r.stage]
    info = recovery_info(r)
    nxt, waiting = next_stage(info)
    history = db.scalars(select(RecoveryStageChange).where(RecoveryStageChange.recovery_id == r.id,
                                                           RecoveryStageChange.user_id == r.user_id).order_by(RecoveryStageChange.at))
    return {
        "id": r.id, "injuryId": r.injury_id, "protocol": r.protocol, "path": r.path, "kind": r.kind,
        "startDate": r.start_date.isoformat(), "stage": r.stage, "stageSince": r.stage_since.isoformat(), "status": r.status,
        "limits": {to_camel(k): v for k, v in (r.limits or {}).items()}, "hold": r.hold,
        "stageName": stage["name"], "typical": stage["typical"],
        "walkingMinutes": 0 if r.hold == "emergency" else walking_minutes(info, today),
        "allowed": stage.get("allowed", []), "notYet": stage.get("not_yet", []),
        "next": {"stage": nxt, "waitingFor": waiting},
        "history": [{"from": h.from_stage, "to": h.to_stage, "why": h.why, "clearedBy": h.cleared_by, "at": h.at.isoformat()}
                    for h in history],
        "messages": rules["messages"],
        "symptomQuestions": symptom_questions(r.protocol, _region(db, r)),
        # R0–R1: the healing-nutrition tip for the Nutrition screen (data/rules/recovery.yaml nutrition.tip)
        "nutritionTip": rules["nutrition"]["tip"] if r.status == "active" and r.stage in ("R0", "R1") else None,
    }


@router.get("")
def get_recovery(auth: CurrentAuth, db: Db):
    """The person's recovery that isn't finished (planned or active), or null."""
    uid = auth.user.id
    keep_recovery_current(db, uid)
    r = unfinished_recovery(db, uid)
    return {"recovery": recovery_out(db, r, clock.today()) if r else None}


@router.post("", status_code=status.HTTP_201_CREATED)
def start_recovery(body: RecoveryStartIn, auth: CurrentAuth, db: Db):
    """Sets up a recovery on one of the person's open injuries. Slice 1: path A after a lumbar microdiscectomy, starting
    at R0, R1 or R2 ("what may you do now?"). A surgery date ahead makes it `planned`: the normal plan runs until then."""
    uid, today = auth.user.id, clock.today()
    inj = db.scalar(select(Injury).where(Injury.id == body.injury_id, Injury.user_id == uid, Injury.status != "resolved"))
    if inj is None:
        raise HTTPException(404, "not_found")
    if body.path not in PATHS or body.protocol not in PROTOCOLS or body.kind not in KINDS or body.stage not in SLICE_1:
        raise _refuse("coming_soon")
    if body.exclusions:
        raise _refuse("exclusions")
    if inj.region != REGION_OF[body.protocol]:
        raise HTTPException(422, {"error": "wrong_region", "region": REGION_OF[body.protocol]})
    planned = body.start_date > today
    if planned and body.stage != "R0":
        raise HTTPException(422, {"error": "stage_before_surgery"})
    if unfinished_recovery(db, uid) is not None:  # one at a time (so also never two on the same injury)
        raise HTTPException(409, "recovery_exists")
    now = clock.now()
    r = Recovery(user_id=uid, injury_id=inj.id, protocol=body.protocol, path=body.path, kind=body.kind, start_date=body.start_date,
                 stage=body.stage, stage_since=body.start_date if body.stage == "R0" else today, limits=body.limits.stored(),
                 exclusions=[], status="planned" if planned else "active", created_at=now, updated_at=now)
    db.add(r)
    db.flush()
    if body.stage != "R0":
        db.add(RecoveryStageChange(user_id=uid, recovery_id=r.id, from_stage="R0", to_stage=body.stage, why="user_set", at=now))
    db.flush()
    rebuild_plan(db, uid, "recovery")
    db.commit()
    return recovery_out(db, r, today)


@router.put("/{recovery_id}")
def update_recovery(recovery_id: str, body: RecoveryUpdateIn, auth: CurrentAuth, db: Db):
    """Edits the surgeon's limits (the whole form: fields left out are cleared) and the surgery date, then rebuilds.
    409 recovery_locked while a warning-sign hold is set. The date may move into the future only while the recovery
    is still planned: once it has started, 422 already_started (a later date would switch the stage's plan off)."""
    uid, today = auth.user.id, clock.today()
    r = _recovery(db, uid, recovery_id)
    _current(db, uid)  # a planned recovery whose date has come is active from here on
    if r.hold:  # moving the date could switch the hold plan off: the hold is resolved first
        raise HTTPException(409, "recovery_locked")
    if body.start_date > today and r.status != "planned":
        raise _refuse("already_started")
    if body.start_date > today and r.stage != "R0":
        raise HTTPException(422, {"error": "stage_before_surgery"})
    r.limits, r.start_date, r.updated_at = body.limits.stored(), body.start_date, clock.now()
    if r.stage == "R0":  # R0 starts on the surgery day
        r.stage_since = body.start_date
    r.status = "planned" if body.start_date > today else "active"
    db.flush()
    rebuild_plan(db, uid, "recovery")
    db.commit()
    return recovery_out(db, r, today)


@router.post("/{recovery_id}/clear")
def clear_stage(recovery_id: str, body: ClearIn, auth: CurrentAuth, db: Db):
    """"My surgeon / physio cleared me": one stage up, logged with who cleared it. 409 while a warning-sign hold is
    set or before the surgery date; 422 "coming soon" past R2 (slice 1). The body names the stage it moves from: if the
    recovery is no longer at that stage (a second tap, another tab), 409 stage_changed and nothing moves."""
    uid, today = auth.user.id, clock.today()
    r = _recovery(db, uid, recovery_id)
    _current(db, uid)
    if r.status != "active":
        raise HTTPException(409, "recovery_not_started")
    if body.from_stage != r.stage:
        raise HTTPException(409, "stage_changed")
    nxt, waiting = next_stage(recovery_info(r))
    if waiting == "hold":
        raise HTTPException(409, "hold")
    if nxt is None:
        raise _refuse("coming_soon")
    now = clock.now()
    db.add(RecoveryStageChange(user_id=uid, recovery_id=r.id, from_stage=r.stage, to_stage=nxt, why="clearance",
                               cleared_by=body.cleared_by, at=now))
    r.stage, r.stage_since, r.updated_at = nxt, today, now
    db.flush()
    rebuild_plan(db, uid, "recovery")
    db.commit()
    return recovery_out(db, r, today)


@router.post("/{recovery_id}/symptoms")
def check_symptoms(recovery_id: str, body: SymptomsIn, auth: CurrentAuth, db: Db):
    """The warning-sign check (before a recovery session, or in the weekly check-in). Every question that applies to
    this recovery must be answered. Not ok → a hold (path A keeps its stage); a hold only ever gets stricter here."""
    uid, today = auth.user.id, clock.today()
    r = _recovery(db, uid, recovery_id)
    _current(db, uid)
    if r.status != "active":
        raise HTTPException(409, "recovery_not_started")
    region = _region(db, r)
    needed = {q["id"] for q in symptom_questions(r.protocol, region)}
    unknown, missing = set(body.answers) - needed, needed - set(body.answers)
    if unknown or missing:
        raise HTTPException(422, {"error": "invalid_answers", "unknown": sorted(unknown), "missing": sorted(missing)})
    result = classify_symptoms(body.answers, r.protocol, region)
    db.add(SymptomCheck(user_id=uid, recovery_id=r.id, date=today, source=body.source, answers=dict(body.answers), result=result))
    before = r.hold
    if result != "ok" and r.hold != "emergency":
        r.hold, r.updated_at = result, clock.now()
    db.flush()
    if r.hold != before:  # an "all clear" must not rebuild the week: the open screen's workout ids would stop existing
        rebuild_plan(db, uid, "recovery")
    db.commit()
    return {"result": result, "message": _rules()["messages"][result] if result != "ok" else None, "hold": r.hold}


@router.post("/{recovery_id}/hold/resolve")
def resolve_hold(recovery_id: str, body: HoldResolveIn, auth: CurrentAuth, db: Db):
    """Lifts a warning-sign hold: "I contacted my surgeon / doctor" lifts an urgent one; only "a doctor has seen me
    since" lifts an emergency. The open warning-sign checks are marked resolved."""
    uid, today = auth.user.id, clock.today()
    r = _recovery(db, uid, recovery_id)
    if r.hold is None:
        raise HTTPException(409, "no_hold")
    if r.hold == "emergency" and body.tick != "seenDoctor":
        raise HTTPException(409, "needs_seen_doctor")
    now = clock.now()
    r.hold, r.updated_at = None, now
    db.execute(update(SymptomCheck).where(SymptomCheck.recovery_id == r.id, SymptomCheck.user_id == uid, SymptomCheck.result != "ok",
                                          SymptomCheck.resolved_at.is_(None)).values(resolved_at=now))
    db.flush()
    rebuild_plan(db, uid, "recovery")
    db.commit()
    return recovery_out(db, r, today)

