"""The onboarding questionnaire, one model per step. Ranges match the frontend's pickers.
Food and allergy ids must match frontend/src/constants.ts (FOODS, ALLERGIES); tests/backend/test_onboarding.py checks."""

import datetime as dt
from typing import Literal

from pydantic import Field, field_validator, model_validator

from app import clock
from app.schemas.base import ApiModel
from app.schemas.injuries import BodyRegion, InjuryIn

STEPS = ("about", "goal", "training", "injuries", "health", "food", "calories")  # then "review" (frontend only)
FOODS = ("liver", "eggplant", "okra", "fish", "mushrooms", "lentils", "beef", "dairy")
ALLERGIES = ("none", "nuts", "lactose", "gluten", "eggs", "shellfish", "sesame")

Goal = Literal["loseFat", "buildMuscle", "recomp", "strength", "maintain"]
# What the person wants from Rafeqi: a full plan (training + nutrition) or nutrition only (no workout plan).
PlanMode = Literal["full", "nutrition"]
# Nutrition only has no training, so only the goals that don't need it (the others are built by lifting).
GOALS_BY_MODE = {"full": ("loseFat", "buildMuscle", "recomp", "strength"), "nutrition": ("loseFat", "maintain")}
Pace = Literal["gentle", "steady", "faster"]
Experience = Literal["beginner", "intermediate", "advanced"]
Location = Literal["gym", "homeDumbbells", "bodyweight"]
# Outside training: mostly sitting / on my feet part of the day / a physically active job (the recomposition guide's
# activity levels, Table 5B: data/rules/nutrition.yaml activity).
DailyActivity = Literal["sitting", "onFeet", "active"]
# With pregnancy (data/rules/safety.yaml pregnancy): a trimester, breastfeeding, or gave birth and not breastfeeding.
PregnancyStage = Literal["first", "second", "third", "breastfeeding", "postpartum"]


class AboutIn(ApiModel):
    sex: Literal["male", "female"]
    age: int
    height_cm: float = Field(ge=130, le=220)
    weight_kg: float = Field(ge=35, le=250)
    waist_cm: float | None = Field(default=None, ge=50, le=180)

    @field_validator("age")
    @classmethod
    def _adult(cls, v: int) -> int:
        if v < 18:
            raise ValueError("must_be_adult")
        if v > 90:
            raise ValueError("age_out_of_range")
        return v


class GoalIn(ApiModel):
    """`plan_mode` is the step's first question; left out (None) it keeps the saved mode. The goal must suit the mode
    (onboarding.save_step checks it against the mode it ends up with)."""

    plan_mode: PlanMode | None = None
    goal: Goal
    pace: Pace


class GoalOut(ApiModel):
    goal: Goal
    pace: Pace


class ActivityIn(ApiModel):
    """Nutrition only: the training step is just the daily-activity question (it sets the activity factor)."""

    daily_activity: DailyActivity


class TrainingIn(ApiModel):
    experience: Experience
    days_per_week: int = Field(ge=2, le=6)
    session_minutes: Literal[45, 60, 75, 90]
    location: Location
    daily_activity: DailyActivity  # required whenever the step is saved (onboarding, or editing it from Profile)


class TrainingOut(TrainingIn):
    """The saved answers: daily_activity is empty for people who answered before the question existed."""

    daily_activity: DailyActivity | None = None


class InjuriesIn(ApiModel):
    """The full list: regions left out are removed. An empty list means "no injuries"."""

    injuries: list[InjuryIn] = Field(default_factory=list, max_length=10)

    @field_validator("injuries")
    @classmethod
    def _one_per_region(cls, v: list[InjuryIn]) -> list[InjuryIn]:
        regions = [i.region for i in v]
        if len(regions) != len(set(regions)):
            raise ValueError("one_injury_per_region")
        return v


class HealthOut(ApiModel):
    heart_condition: bool
    diabetes: bool
    pregnancy: bool
    recent_surgery: bool
    exercise_medication: bool
    kidney_disease: bool = False  # added 2026-11-30 (data/REVIEW.md S5): older clients leave it out
    pregnancy_stage: PregnancyStage | None = None  # only kept with pregnancy: yes
    # Only kept with recent_surgery: yes. How far the limits have eased depends on them (engine/health.py).
    surgery_date: dt.date | None = None
    surgery_cleared: bool = False


class HealthIn(HealthOut):
    @model_validator(mode="after")
    def _follow_ups_only_with_their_yes(self) -> "HealthIn":
        if not self.pregnancy:
            self.pregnancy_stage = None
        if not self.recent_surgery:
            self.surgery_date, self.surgery_cleared = None, False
        return self

    @field_validator("surgery_date")
    @classmethod
    def _in_the_last_year(cls, v: dt.date | None) -> dt.date | None:
        """(One day of grace: the phone can already be on tomorrow's date.)"""
        if v is not None and not dt.timedelta(days=-1) <= clock.today() - v <= dt.timedelta(days=365):
            raise ValueError("surgery_date_out_of_range")
        return v


class MonthlyAmounts(ApiModel):
    """How much the person can get: kg a month as bought, eggs a day, cups of Greek yogurt and scoops of whey a week.
    None = no limit, 0 = none."""

    chicken_kg: float | None = Field(default=None, ge=0, le=30)
    meat_kg: float | None = Field(default=None, ge=0, le=30)
    fish_kg: float | None = Field(default=None, ge=0, le=30)
    eggs_per_day: int | None = Field(default=None, ge=0, le=12)
    yogurt_cups_per_week: int | None = Field(default=None, ge=0, le=30)
    whey_scoops_per_week: int | None = Field(default=None, ge=0, le=30)


class FoodIn(ApiModel):
    meals_per_day: int = Field(ge=2, le=5)
    dislikes: list[str] = Field(default_factory=list, max_length=len(FOODS))
    allergies: list[str] = Field(default_factory=list, max_length=len(ALLERGIES))
    fasting: list[Literal["ramadan", "intermittent"]] = Field(default_factory=list, max_length=2)
    cooking_minutes: Literal[15, 30, 60]
    monthly_amounts: MonthlyAmounts | None = None  # added 2026-12-25: left out = the saved amounts stay
    meal_variety: Literal["simple", "varied"] | None = None  # added 2026-12-25: left out = the saved answer stays

    @field_validator("dislikes")
    @classmethod
    def _foods(cls, v: list[str]) -> list[str]:
        if bad := [x for x in v if x not in FOODS]:
            raise ValueError(f"unknown_food: {', '.join(bad)}")
        return list(dict.fromkeys(v))

    @field_validator("allergies")
    @classmethod
    def _allergies(cls, v: list[str]) -> list[str]:
        if bad := [x for x in v if x not in ALLERGIES]:
            raise ValueError(f"unknown_allergy: {', '.join(bad)}")
        if "none" in v and len(v) > 1:
            raise ValueError("none_with_allergies")
        return list(dict.fromkeys(v))

    @field_validator("fasting")
    @classmethod
    def _unique(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


class CaloriesIn(ApiModel):
    """The "Your calories" step: kcal a day under the recommended ones, or None for the recommended calories."""

    calorie_choice: int | None = Field(default=None, ge=0, le=10_000)
    doctor_ok: bool = False


class CalorieOptionOut(ApiModel):
    calories: int
    protein_g: int
    carbs_g: int
    fat_g: int
    weekly_change_kg: float
    needs_doctor: bool


class CalorieOptionsOut(ApiModel):
    """Every number the step may offer, from the recommended calories down to the lowest allowed, worked out by the engine."""

    recommended: int
    maintenance: int
    options: list[CalorieOptionOut]
    locked: Literal["kidney", "pregnancy", "underweight", "recovery"] | None
    choice: int | None  # what is saved now (None = the recommended calories)
    doctor_ok: bool


class InjuryOut(ApiModel):
    id: str
    region: BodyRegion
    side: str
    type: str
    severity: int
    status: str
    painful_movements: list[str]
    restrictions: list[str]


class OnboardingOut(ApiModel):
    """Everything answered so far (null = not answered yet), and where to pick up."""

    step: str  # the next step to show
    completed: bool
    plan_mode: PlanMode  # "full" (training + nutrition) or "nutrition" (no workout plan)
    missing: list[str]  # steps that must be answered before completing
    conservative: bool  # any health answer "yes": lighter loads, lower effort, more rest
    about: AboutIn | None
    goal: GoalOut | None
    training: TrainingOut | None
    activity: ActivityIn | None  # the daily-activity answer on its own (all a nutrition-only person answers there)
    injuries: list[InjuryOut]
    injuries_answered: bool
    health: HealthOut | None
    food: FoodIn | None
    calories: CaloriesIn


class PlanModeIn(ApiModel):
    """Profile & settings, "What you want from Rafeqi": switch between a full plan and nutrition only, in one go.
    To full: the training answers and the injuries list are needed (the questions nutrition only skipped).
    To nutrition only: the goal must be loseFat or maintain; the daily-activity answer can be updated."""

    plan_mode: PlanMode
    goal: Goal
    pace: Pace
    daily_activity: DailyActivity | None = None
    training: TrainingIn | None = None
    injuries: list[InjuryIn] | None = Field(default=None, max_length=10)

    @field_validator("injuries")
    @classmethod
    def _one_per_region(cls, v: list[InjuryIn] | None) -> list[InjuryIn] | None:
        return v if v is None else InjuriesIn._one_per_region(v)
