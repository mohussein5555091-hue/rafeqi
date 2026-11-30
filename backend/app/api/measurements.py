"""Body measurements added from the Progress tab, any day (the weekly check-in has its own)."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app import clock
from app.api.deps import CurrentAuth, Db
from app.measurements import KEYS, measurements_between, record_measurements
from app.models import BodyMeasurement
from app.schemas.measurements import MeasurementIn, MeasurementOut

router = APIRouter(prefix="/api/measurements", tags=["measurements"])


@router.get("", response_model=list[MeasurementOut])
def list_measurements(auth: CurrentAuth, db: Db):
    return measurements_between(db, auth.user.id)


@router.post("", response_model=MeasurementOut)
def add_measurements(body: MeasurementIn, auth: CurrentAuth, db: Db):
    """Saves that day's measurements (today unless a date is given). Sending the same day again replaces it."""
    row = record_measurements(db, auth.user.id, body.date or clock.today(), {k: getattr(body, f"{k}_cm") for k in KEYS})
    db.commit()
    return row


@router.delete("/{measurement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_measurements(measurement_id: str, auth: CurrentAuth, db: Db):
    row = db.scalar(select(BodyMeasurement).where(BodyMeasurement.id == measurement_id, BodyMeasurement.user_id == auth.user.id))
    if row is None:
        raise HTTPException(404, "not_found")
    db.delete(row)
    db.commit()
