import datetime as dt

from pydantic import model_validator

from app import clock
from app.schemas.base import ApiModel


class MeasurementIn(ApiModel):
    date: dt.date | None = None  # defaults to today
    waist_cm: float | None = None
    hips_cm: float | None = None
    chest_cm: float | None = None
    arm_cm: float | None = None
    thigh_cm: float | None = None

    @model_validator(mode="after")
    def _check(self) -> "MeasurementIn":
        from app.measurements import KEYS, ranges  # reads the questions file
        values = {k: getattr(self, f"{k}_cm") for k in KEYS}
        if all(v is None for v in values.values()):
            raise ValueError("no_measurements")
        for k, (lo, hi) in ranges().items():
            if values[k] is not None and not lo <= values[k] <= hi:
                raise ValueError(f"{k}_out_of_range")
        # One day of slack for time zones (Cairo is ahead of UTC), as for weights.
        if self.date is not None and self.date > clock.today() + dt.timedelta(days=1):
            raise ValueError("date_in_future")
        return self


class MeasurementOut(ApiModel):
    id: str
    date: dt.date
    waist_cm: float | None
    hips_cm: float | None
    chest_cm: float | None
    arm_cm: float | None
    thigh_cm: float | None
