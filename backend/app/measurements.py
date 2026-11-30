"""Body measurements (cm): the check-in's (on `checkins`) and the ones added from the Progress tab (body_measurements).
A check-in's measurements count from the day it was sent. "The latest" of each is the newest of the two."""

import datetime as dt

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import clock
from app.engine.checkin import load_questions
from app.models import BodyMeasurement, CheckIn

KEYS = ("waist", "hips", "chest", "arm", "thigh")


def ranges() -> dict[str, tuple[float, float]]:
    """The allowed range of each measurement: the check-in's own (data/checkin_questions.yaml), so both agree."""
    qs = {q["id"]: q for q in load_questions()["questions"]}
    return {k: (qs[f"{k}_cm"]["min"], qs[f"{k}_cm"]["max"]) for k in KEYS}


def record_measurements(db: Session, user_id: str, day: dt.date, values: dict[str, float | None]) -> BodyMeasurement:
    """Insert or replace that day's measurements (what's sent replaces the day: a value left out is cleared)."""
    row = db.scalar(select(BodyMeasurement).where(BodyMeasurement.user_id == user_id, BodyMeasurement.date == day))
    if row is None:
        row = BodyMeasurement(user_id=user_id, date=day)
        db.add(row)
    for k in KEYS:
        setattr(row, f"{k}_cm", values.get(k))
    row.updated_at = clock.now()
    db.flush()
    return row


def measurements_between(db: Session, user_id: str) -> list[BodyMeasurement]:
    return list(db.scalars(select(BodyMeasurement).where(BodyMeasurement.user_id == user_id).order_by(BodyMeasurement.date)))


def checkin_date(ci: CheckIn) -> dt.date:
    return ci.submitted_at.date() if ci.submitted_at else ci.week_start


def all_measurements(db: Session, user_id: str) -> list[dict]:
    """Every measurement entry, oldest first: {id, date, source ('checkin' | 'manual'), and only what was measured}.
    On the same day an added one comes after the check-in's, so it's the newer."""
    out = []
    for ci in db.scalars(select(CheckIn).where(CheckIn.user_id == user_id, CheckIn.status == "submitted")):
        row = {k: getattr(ci, f"{k}_cm") for k in KEYS if getattr(ci, f"{k}_cm") is not None}
        if row:
            out.append({"id": ci.id, "date": checkin_date(ci), "source": "checkin", **row})
    for m in measurements_between(db, user_id):
        row = {k: getattr(m, f"{k}_cm") for k in KEYS if getattr(m, f"{k}_cm") is not None}
        if row:
            out.append({"id": m.id, "date": m.date, "source": "manual", **row})
    out.sort(key=lambda x: (x["date"], x["source"] == "manual"))
    return out


def latest_measurements(db: Session, user_id: str) -> dict[str, float]:
    """The newest value of each measurement, from either place."""
    latest: dict[str, float] = {}
    for entry in all_measurements(db, user_id):
        latest.update({k: entry[k] for k in KEYS if k in entry})
    return latest
