"""Accounts, sessions, questionnaire answers, injuries, pain and weight."""

import datetime as dt
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String, Text, UniqueConstraint, false
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UserOwned, owner, timestamp, uuid_pk


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = uuid_pk()
    email: Mapped[str] = mapped_column(String(254), unique=True)  # stored lowercase
    password_hash: Mapped[str] = mapped_column(String(255))  # argon2id
    first_name: Mapped[str] = mapped_column(String(80))
    last_name: Mapped[str] = mapped_column(String(80), default="")
    language: Mapped[str] = mapped_column(String(2), default="en")  # en | ar
    theme: Mapped[str] = mapped_column(String(6), default="system")  # light | dark | system
    adult_confirmed_at: Mapped[datetime]  # ticked "I'm 18 or older" at sign-up
    created_at: Mapped[datetime] = timestamp()
    last_login_at: Mapped[datetime | None]


class UserSession(Base, UserOwned):
    """One logged-in browser or phone. The cookie holds a random token; only its SHA-256 is stored."""

    __tablename__ = "sessions"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = timestamp()
    expires_at: Mapped[datetime]
    last_seen_at: Mapped[datetime]
    revoked_at: Mapped[datetime | None]  # log out, or password changed on another session
    user_agent: Mapped[str] = mapped_column(String(300), default="")


class LoginAttempt(Base):
    """Failed and successful logins, for rate limiting. No user_id: the email may not be an account."""

    __tablename__ = "login_attempts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    email_hash: Mapped[str] = mapped_column(String(64), index=True)
    ip: Mapped[str] = mapped_column(String(64), index=True)
    success: Mapped[bool] = mapped_column(Boolean)
    attempted_at: Mapped[datetime] = timestamp()


class Profile(Base, UserOwned):
    """Onboarding questionnaire answers. Saved step by step, so every answer can be empty until given."""

    __tablename__ = "profiles"

    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    onboarding_step: Mapped[str] = mapped_column(String(20), default="about")
    completed_at: Mapped[datetime | None]
    sex: Mapped[str | None] = mapped_column(String(6))
    age: Mapped[int | None]
    height_cm: Mapped[float | None]
    weight_kg: Mapped[float | None]
    waist_cm: Mapped[float | None]
    # What the person wants from Rafeqi: "full" (training + nutrition) or "nutrition" (nutrition only: no program).
    plan_mode: Mapped[str] = mapped_column(String(10), default="full", server_default="full")
    goal: Mapped[str | None] = mapped_column(String(20))
    pace: Mapped[str | None] = mapped_column(String(10))
    experience: Mapped[str | None] = mapped_column(String(12))
    days_per_week: Mapped[int | None]
    session_minutes: Mapped[int | None]
    location: Mapped[str | None] = mapped_column(String(20))
    # Daily activity outside training (sitting | onFeet | active): the activity level for calories. Empty for people who
    # answered before the question existed: they count as "on my feet part of the day" until they answer.
    daily_activity: Mapped[str | None] = mapped_column(String(10))
    meals_per_day: Mapped[int | None]
    cooking_minutes: Mapped[int | None]
    dislikes: Mapped[list] = mapped_column(default=list)
    allergies: Mapped[list] = mapped_column(default=list)
    fasting: Mapped[list] = mapped_column(default=list)
    # "How many different meals?": "simple" (a few, repeated: cook once for 2-3 days) or "varied".
    meal_variety: Mapped[str] = mapped_column(String(8), default="varied", server_default="varied")
    # "Your calories": kcal a day the person chose under the recommended ones (None = the recommended), and whether they
    # ticked "my doctor agreed" (needed below the health answers' limit; cleared when a health answer changes).
    calorie_choice: Mapped[int | None]
    calorie_doctor_ok: Mapped[bool] = mapped_column(default=False, server_default=false())
    # The plan version whose changes the person has seen on Home ("What changed").
    plan_seen_version: Mapped[int | None]
    # "How much can you get?": chicken_kg, meat_kg, fish_kg a month as bought, eggs_per_day, yogurt_cups_per_week,
    # whey_scoops_per_week (engine/amounts.py). A missing
    # or null value = no limit. Amounts only, never prices.
    monthly_amounts: Mapped[dict] = mapped_column(default=dict, server_default="{}")
    heart_condition: Mapped[bool | None]
    diabetes: Mapped[bool | None]
    pregnancy: Mapped[bool | None]
    recent_surgery: Mapped[bool | None]
    # With recent_surgery: its date, and "my surgeon said I can train and diet normally". They decide how far the limits
    # have eased (engine/health.py surgery_step).
    surgery_date: Mapped[dt.date | None]
    surgery_cleared: Mapped[bool] = mapped_column(default=False, server_default=false())
    exercise_medication: Mapped[bool | None]
    kidney_disease: Mapped[bool] = mapped_column(default=False, server_default=false())
    # With pregnancy: first | second | third (trimester) | breastfeeding | postpartum. Empty for people who answered
    # before the question existed (the plan then stays at maintenance and asks for it).
    pregnancy_stage: Mapped[str | None] = mapped_column(String(14))
    conservative: Mapped[bool] = mapped_column(default=False)  # any health answer "yes"
    # Equipment the person said isn't available ("Equipment not available" when swapping an exercise). Plans avoid it.
    missing_equipment: Mapped[list] = mapped_column(default=list, server_default="[]")
    disliked_foods: Mapped[list] = mapped_column(default=list, server_default="[]")  # food ids removed with "I don't like it" / "Always"
    # "Choose your split": the program the person picked in Profile (a template id; None = Rafeqi's pick) and the day they
    # picked it. It takes effect from the next week (engine/training.py choice_starts).
    program_choice: Mapped[str | None] = mapped_column(String(60))
    program_choice_since: Mapped[dt.date | None]
    # Muscle focus (engine/focus.py): the muscle the person wants to bring up (training.yaml focus.muscles) and the day the
    # 6–8 week block started. Both empty when there's no focus.
    focus_muscle: Mapped[str | None] = mapped_column(String(12))
    focus_since: Mapped[dt.date | None]
    updated_at: Mapped[datetime] = timestamp()

    __table_args__ = (CheckConstraint("age IS NULL OR age BETWEEN 18 AND 90", name="adult_age"),)


class Injury(Base, UserOwned):
    __tablename__ = "injuries"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    region: Mapped[str] = mapped_column(String(20))  # e.g. shoulderL
    side: Mapped[str] = mapped_column(String(6))
    type: Mapped[str] = mapped_column(String(12))
    severity: Mapped[int]
    status: Mapped[str] = mapped_column(String(10), default="active")  # active | recovering | resolved
    painful_movements: Mapped[list] = mapped_column(default=list)  # ids from data/vocab/movements.yaml
    restrictions: Mapped[list] = mapped_column(default=list)  # ids from data/vocab/movements.yaml
    since: Mapped[dt.date]
    paused_at: Mapped[datetime | None]  # set by a red flag: the area is paused, see a professional
    created_at: Mapped[datetime] = timestamp()
    updated_at: Mapped[datetime] = timestamp()

    __table_args__ = (CheckConstraint("severity BETWEEN 1 AND 5", name="severity_range"),)


class PainLog(Base, UserOwned):
    __tablename__ = "pain_logs"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    injury_id: Mapped[str | None] = mapped_column(ForeignKey("injuries.id", ondelete="CASCADE"), index=True)
    region: Mapped[str] = mapped_column(String(20))
    pain: Mapped[int]
    sharp_pain: Mapped[bool] = mapped_column(default=False)
    swelling: Mapped[bool] = mapped_column(default=False)
    numbness: Mapped[bool] = mapped_column(default=False)
    worsening: Mapped[bool] = mapped_column(default=False)
    source: Mapped[str] = mapped_column(String(10))  # workout | checkin
    workout_log_id: Mapped[str | None] = mapped_column(ForeignKey("workout_logs.id", ondelete="SET NULL"))
    checkin_id: Mapped[str | None] = mapped_column(ForeignKey("checkins.id", ondelete="SET NULL"))
    logged_at: Mapped[datetime] = timestamp()

    __table_args__ = (CheckConstraint("pain BETWEEN 0 AND 10", name="pain_range"),)


class Recovery(Base, UserOwned):
    """A recovery (after surgery or an injury) attached to an injury. Slice 1 builds path A, lumbar_microdiscectomy, R0-R2."""

    __tablename__ = "recoveries"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    injury_id: Mapped[str] = mapped_column(ForeignKey("injuries.id", ondelete="CASCADE"), index=True)
    protocol: Mapped[str] = mapped_column(String(30))  # lumbar_microdiscectomy | generic
    path: Mapped[str] = mapped_column(String(1))  # A | B
    kind: Mapped[str] = mapped_column(String(10))  # surgery | injury
    start_date: Mapped[dt.date]  # surgery date, or the day path B starts
    stage: Mapped[str] = mapped_column(String(2))  # R0 to R4
    stage_since: Mapped[dt.date]
    limits: Mapped[dict] = mapped_column(default=dict)  # clinician limits form, every key optional
    seen_doctor: Mapped[bool] = mapped_column(default=False)  # path B
    exclusions: Mapped[list] = mapped_column(default=list)  # fusion, multi_level, revision, ... -> clearance only
    status: Mapped[str] = mapped_column(String(10), default="planned")  # planned | active | finished
    hold: Mapped[str | None] = mapped_column(String(10))  # urgent | emergency, set by a warning-sign check
    created_at: Mapped[datetime] = timestamp()
    updated_at: Mapped[datetime] = timestamp()


class RecoveryStageChange(Base, UserOwned):
    __tablename__ = "recovery_stage_changes"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    recovery_id: Mapped[str] = mapped_column(ForeignKey("recoveries.id", ondelete="CASCADE"), index=True)
    from_stage: Mapped[str] = mapped_column(String(2))
    to_stage: Mapped[str] = mapped_column(String(2))
    why: Mapped[str] = mapped_column(String(20))  # clearance | path_b_gate | regressed_warning | user_set
    cleared_by: Mapped[str | None] = mapped_column(String(10))  # surgeon | physio | doctor
    at: Mapped[datetime] = timestamp()


class SymptomCheck(Base, UserOwned):
    __tablename__ = "symptom_checks"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    recovery_id: Mapped[str] = mapped_column(ForeignKey("recoveries.id", ondelete="CASCADE"), index=True)
    date: Mapped[dt.date]
    source: Mapped[str] = mapped_column(String(10))  # session | checkin
    answers: Mapped[dict] = mapped_column(default=dict)  # {question id: true/false}
    result: Mapped[str] = mapped_column(String(10))  # ok | urgent | emergency
    resolved_at: Mapped[datetime | None]


class WeightLog(Base, UserOwned):
    """One weight per person per day. The check-in weight writes here too (source = checkin)."""

    __tablename__ = "weight_logs"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    date: Mapped[dt.date]
    weight_kg: Mapped[float]
    source: Mapped[str] = mapped_column(String(8))  # daily | checkin
    created_at: Mapped[datetime] = timestamp()
    updated_at: Mapped[datetime] = timestamp()

    __table_args__ = (
        UniqueConstraint("user_id", "date"),
        CheckConstraint("weight_kg BETWEEN 30 AND 300", name="weight_range"),
        CheckConstraint("source IN ('daily', 'checkin')", name="source_values"),
    )


class BodyMeasurement(Base, UserOwned):
    """Measurements (cm) added from the Progress tab between check-ins: one row per person per day, only what was
    measured. The check-in keeps its own on `checkins`; the newest of the two is "the latest" (app/measurements.py)."""

    __tablename__ = "body_measurements"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    date: Mapped[dt.date]
    waist_cm: Mapped[float | None]
    hips_cm: Mapped[float | None]
    chest_cm: Mapped[float | None]
    arm_cm: Mapped[float | None]
    thigh_cm: Mapped[float | None]
    created_at: Mapped[datetime] = timestamp()
    updated_at: Mapped[datetime] = timestamp()

    __table_args__ = (UniqueConstraint("user_id", "date"),)



class Feedback(Base, UserOwned):
    """"Send feedback" from Profile & settings: a short message to the people running the app (not to the AI; it is
    never sent to any model). Read with `npm run feedback`."""

    __tablename__ = "feedback"

    id: Mapped[str] = uuid_pk()
    user_id: Mapped[str] = owner()
    message: Mapped[str] = mapped_column(Text)
    page: Mapped[str] = mapped_column(String(120), default="")  # where they were in the app
    app_version: Mapped[str] = mapped_column(String(20), default="")
    created_at: Mapped[datetime] = timestamp()

    __table_args__ = (CheckConstraint("length(message) BETWEEN 1 AND 1000", name="message_length"),)
