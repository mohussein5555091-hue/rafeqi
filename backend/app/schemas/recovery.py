"""Recovery mode request bodies (camelCase JSON). The database has no check constraints on these columns, so every
allowed value is checked here (Literal types). Slice 1 refuses path B, the generic protocol, stages past R2 and the
exclusions in app/api/recovery.py, with the wording from data/rules/recovery.yaml `messages`."""

import datetime as dt
from typing import Literal

from pydantic import Field

from app.schemas.base import ApiModel

Protocol = Literal["lumbar_microdiscectomy", "generic"]
Path = Literal["A", "B"]
Kind = Literal["surgery", "injury"]
Stage = Literal["R0", "R1", "R2", "R3", "R4"]
Exclusion = Literal["fusion", "multi_level", "revision", "csf_leak", "infection", "prior_weakness"]
ClearedBy = Literal["surgeon", "physio", "doctor"]
SymptomSource = Literal["session", "checkin"]
HoldTick = Literal["contacted", "seenDoctor"]


class RecoveryLimitsIn(ApiModel):
    """The clinician's limits form; every field optional. Stored with snake_case keys (engine/recovery.py reads them)."""

    max_lift_kg: float | None = Field(default=None, ge=0, le=100)
    no_bending_until: dt.date | None = None
    no_twisting_until: dt.date | None = None
    max_sitting_min: int | None = Field(default=None, ge=1, le=600)
    no_driving_until: dt.date | None = None
    no_swimming_until: dt.date | None = None
    walking_min_per_day: int | None = Field(default=None, ge=1, le=300)
    physio_exercises_given: bool | None = None

    def stored(self) -> dict:
        """The JSON saved in recoveries.limits: only the fields given, dates as YYYY-MM-DD."""
        return self.model_dump(mode="json", exclude_none=True)


class RecoveryStartIn(ApiModel):
    injury_id: str = Field(max_length=36)
    protocol: Protocol
    path: Path
    kind: Kind
    start_date: dt.date
    stage: Stage = "R0"
    limits: RecoveryLimitsIn = Field(default_factory=RecoveryLimitsIn)
    exclusions: list[Exclusion] = Field(default_factory=list, max_length=6)


class RecoveryUpdateIn(ApiModel):
    limits: RecoveryLimitsIn = Field(default_factory=RecoveryLimitsIn)
    start_date: dt.date


class ClearIn(ApiModel):
    cleared_by: ClearedBy
    from_stage: Stage  # the stage the screen showed: if the recovery has moved since (a double tap), 409 stage_changed


class SymptomsIn(ApiModel):
    source: SymptomSource
    answers: dict[str, bool] = Field(max_length=30)  # {question id (recovery.yaml symptoms): yes/no}


class HoldResolveIn(ApiModel):
    tick: HoldTick
