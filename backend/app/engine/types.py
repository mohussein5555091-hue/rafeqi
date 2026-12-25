"""Plain inputs and outputs shared by the engine modules."""

import datetime as dt
from dataclasses import dataclass, field

Text = dict[str, str]  # {"en": …, "ar": …}


@dataclass(frozen=True)
class Reason:
    """One line explaining a decision: which rule, from which source, in both languages."""

    rule: str
    en: str
    ar: str
    source: str = ""

    def as_dict(self) -> dict:
        return {"rule": self.rule, "en": self.en, "ar": self.ar, "source": self.source}


@dataclass(frozen=True)
class Health:
    heart_condition: bool = False
    diabetes: bool = False
    pregnancy: bool = False
    recent_surgery: bool = False
    exercise_medication: bool = False
    kidney_disease: bool = False
    # With pregnancy: first | second | third (trimester) | breastfeeding | postpartum (gave birth, not breastfeeding);
    # None when not answered (people who answered before the question existed).
    pregnancy_stage: str | None = None
    # With recent_surgery (engine/health.py surgery_step): None = full protection, "easing", or "done" (no longer counts).
    surgery_step: str | None = None

    def yes(self) -> list[str]:
        """The answers that still make the plan conservative (a surgery long enough ago doesn't)."""
        return [k for k, v in self.__dict__.items() if v is True and not (k == "recent_surgery" and self.surgery_step == "done")]


@dataclass(frozen=True)
class InjuryInfo:
    id: str
    region: str
    status: str = "active"  # active | recovering | resolved
    severity: int = 2
    painful_movements: tuple[str, ...] = ()
    restrictions: tuple[str, ...] = ()
    paused: bool = False  # a red flag paused this area


@dataclass(frozen=True)
class RecoveryInfo:
    """A recovery after surgery or a severe injury (models.account.Recovery), as the engine sees it (engine/recovery.py)."""

    id: str
    injury_id: str
    protocol: str  # lumbar_microdiscectomy | generic
    path: str  # A (the surgeon clears each stage) | B (the app's gates)
    stage: str | None  # R0 … R4; None until a planned recovery starts
    stage_since: dt.date
    start_date: dt.date  # the surgery date (path A)
    limits: dict = field(default_factory=dict, hash=False)  # the clinician's numbers: max_lift_kg, max_sitting_min, …
    hold: str | None = None  # urgent | emergency: a warning sign, until the person ticks they contacted / saw a doctor
    status: str = "active"  # planned | active | finished


@dataclass(frozen=True)
class AmountLimits:
    """How much the person can get (engine/amounts.py): kg a month as bought, eggs a day, cups of Greek yogurt and scoops
    of whey a week. None = no limit, 0 = none."""

    chicken_kg: float | None = None
    meat_kg: float | None = None
    fish_kg: float | None = None
    eggs_per_day: int | None = None
    yogurt_cups_per_week: int | None = None
    whey_scoops_per_week: int | None = None

    def __bool__(self) -> bool:
        return any(v is not None for v in (self.chicken_kg, self.meat_kg, self.fish_kg, self.eggs_per_day, self.yogurt_cups_per_week,
                                           self.whey_scoops_per_week))


@dataclass(frozen=True)
class Person:
    """The questionnaire answers the engine needs."""

    sex: str
    age: int
    height_cm: float
    weight_kg: float
    goal: str
    pace: str
    experience: str | None
    days_per_week: int | None
    session_minutes: int | None
    location: str | None
    meals_per_day: int
    cooking_minutes: int
    health: Health = field(default_factory=Health)
    dislikes: tuple[str, ...] = ()
    allergies: tuple[str, ...] = ()
    fasting: tuple[str, ...] = ()
    injuries: tuple[InjuryInfo, ...] = ()
    missing_equipment: tuple[str, ...] = ()  # "Equipment not available" from an exercise swap
    disliked_foods: tuple[str, ...] = ()  # food ids removed from meals with "I don't like it" / "Always"
    daily_activity: str | None = None  # sitting | onFeet | active; None (not answered yet) counts as onFeet
    waist_cm: float | None = None  # latest waist (check-in, else onboarding): body fat from Relative Fat Mass
    recovery: RecoveryInfo | None = None  # an unfinished recovery (engine/recovery.py decides its weeks)
    program_choice: str | None = None  # a program the person chose (template id); None = Rafeqi's pick. Only set once it's in force
    program_choice_on: dt.date | None = None  # the day they chose it
    # "full" (training + nutrition) or "nutrition" (nutrition only: no program, so experience, days_per_week,
    # session_minutes and location are None and the activity factor comes from daily_activity alone)
    plan_mode: str = "full"
    focus_muscle: str | None = None  # the muscle to bring up (training.yaml focus.muscles), None = no focus
    monthly_amounts: AmountLimits | None = None  # how much chicken, meat, fish and eggs they can get
    calorie_choice: int | None = None  # "Your calories": kcal a day the person chose, under the recommended ones
    calorie_doctor_ok: bool = False  # …and ticked "my doctor agreed" (needed below the health answers' limit)
    meal_variety: str = "varied"  # "simple": a few meals, repeated (engine/meals.py blocks) | "varied"
    focus_week: int = 0  # whole weeks of the focus block done when this plan's week starts

    @property
    def conservative(self) -> bool:
        return bool(self.health.yes())

    @property
    def avoided_food_tags(self) -> set[str]:
        return set(self.dislikes) | (set(self.allergies) - {"none"})


@dataclass(frozen=True)
class ExerciseInfo:
    id: str
    name: Text
    pattern: str
    joints: tuple[str, ...]
    rom: str
    equipment: tuple[str, ...]
    difficulty: str
    type: str = "strength"  # strength | cardio | mobility | stretch
    muscles: tuple[str, ...] = ()  # primary muscles (body regions)
    spine_loads: tuple[str, ...] = ()  # how it loads the lower back (vocab spine_loads); the back limits match on it


@dataclass(frozen=True)
class RecipeInfo:
    id: str
    name: Text
    slots: tuple[str, ...]
    prep_min: int
    cook_min: int
    batch: int
    tags: frozenset[str]
    kcal: float  # per serving
    protein: float
    carbs: float
    fat: float
    ingredients: tuple[tuple[str, float], ...]  # (food_id, grams per serving)
    essential: frozenset[str] = frozenset()  # food ids that make the dish (removing one means swapping the meal)
    per100: tuple[tuple[float, float, float, float], ...] = ()  # each ingredient's kcal, protein, carbs, fat per 100 g
    fiber100: tuple[float, ...] = ()  # each ingredient's fibre per 100 g
    fiber: float = 0  # grams per serving, from the foods' fibre per 100 g
    kind: str = "meal"  # meal | treat | retired: only a meal is ever put on a plan
    parts: tuple[str, ...] = ()  # each ingredient's part (protein, carb, fibre, fixed), same order as ingredients
    family: str = "plate"  # the meal illustration's dish family
    fridge_days: int = 1  # cooked today, it can still be eaten this many days later


@dataclass(frozen=True)
class FoodInfo:
    """A food from the catalogue, per 100 g, with its role in a meal (protein, eggsDairy, legume, carb, fat, vegetable,
    fruit, flavour) and its dislike/allergy tags."""

    id: str
    name: Text
    role: str
    tags: frozenset[str]
    kcal: float
    protein: float
    carbs: float
    fat: float
    buy_ratio: float = 1.0  # grams bought per gram in the recipe (cooked chicken → raw), from the grocery mapping
    base: str | None = None  # the same food in another form (oat flour → oats): never offered as its replacement

    @property
    def base_food(self) -> str:
        return self.base or self.id


@dataclass(frozen=True)
class GroceryItemInfo:
    id: str
    name: Text
    category: str
    shelf_life: str
    unit: str
    pack_size: float
    grams_per_unit: float


def week_dates(start: dt.date) -> list[dt.date]:
    return [start + dt.timedelta(days=i) for i in range(7)]
