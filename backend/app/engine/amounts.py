"""How much chicken, meat, fish, eggs, Greek yogurt and whey a person can get (the food step's "How much can you get?").

Chicken, meat and fish are kg a month as bought (before cooking: a food's grams × its grocery ratio); eggs are a number
a day, Greek yogurt cups and whey scoops a week. Which food counts as what is in data/rules/nutrition.yaml `amount_limits.groups`. Amounts only: no prices.
"""

from dataclasses import asdict

from app.engine.rules import load_rules
from app.engine.types import AmountLimits, FoodInfo

__all__ = ["AmountLimits", "day_caps", "fits", "group_of", "left_over", "limited_groups", "month_grams", "used", "week_counts", "week_share"]

EPS = 0.5  # g (and far less than one egg): rounding, never a real portion


def _rules() -> dict:
    return load_rules()["nutrition"]["amount_limits"]


def group_of(food_id: str) -> str | None:
    """chicken | meat | fish | eggs | yogurt | whey, or None for a food without a limit."""
    return next((g for g, foods in _rules()["groups"].items() if food_id in foods), None)


def bought(food_id: str, grams: float, foods: dict[str, FoodInfo]) -> tuple[str, float] | None:
    """(group, amount): grams as bought, or a number of eggs."""
    g = group_of(food_id)
    if g is None:
        return None
    return (g, grams / _rules()["egg_grams"][food_id]) if g == "eggs" else (g, grams * foods[food_id].buy_ratio)


def used(meals: list[dict[str, float]], foods: dict[str, FoodInfo]) -> dict[str, float]:
    """What these meals ({food: grams}) take from each group."""
    out: dict[str, float] = {}
    for meal in meals:
        for food_id, grams in meal.items():
            if (b := bought(food_id, grams, foods)) is not None:
                out[b[0]] = out.get(b[0], 0.0) + b[1]
    return out


def month_grams(limits: AmountLimits) -> dict[str, float]:
    return {k.removesuffix("_kg"): v * 1000 for k, v in asdict(limits).items() if k.endswith("_kg") and v is not None}


def week_counts(limits: AmountLimits) -> dict[str, int]:
    """The limits that are counted by the week: {"yogurt": cups, "whey": scoops}."""
    return {g: v for g, v in (("yogurt", limits.yogurt_cups_per_week), ("whey", limits.whey_scoops_per_week)) if v is not None}


def limited_groups(limits: AmountLimits) -> set[str]:
    """The groups with a limit in grams (every one but the eggs)."""
    return set(month_grams(limits)) | set(week_counts(limits))


def week_share(limits: AmountLimits | None) -> dict[str, float]:
    """Grams as bought for one week, for each group with a limit (the grocery list's own weeks per month)."""
    if limits is None:
        return {}
    factor = load_rules()["nutrition"]["grocery"]["monthly_factor"]
    units = _rules()["week_units"]
    return {g: v / factor for g, v in month_grams(limits).items()} | {g: float(n * units[g]) for g, n in week_counts(limits).items()}


def fits(amount: dict[str, float], caps: dict[str, float] | None) -> bool:
    """Whether these amounts are inside the caps (a group without a cap is free)."""
    return all(v <= caps[g] + (0.01 if g == "eggs" else EPS) for g, v in amount.items() if g in caps) if caps else True


def left_over(limits: AmountLimits | None, week_meals: list[dict[str, float]], day_meals: list[dict[str, float]],
              foods: dict[str, FoodInfo]) -> dict[str, float]:
    """What one more meal may still take: the week's share minus `week_meals` (every other meal of the week), and the
    day's eggs minus `day_meals` (the other meals of that day). Never under 0; empty without limits."""
    if limits is None:
        return {}
    gone = used(week_meals, foods)
    out = {g: max(0.0, v - gone.get(g, 0.0)) for g, v in week_share(limits).items()}
    if limits.eggs_per_day is not None:
        out["eggs"] = max(0.0, limits.eggs_per_day - used(day_meals, foods).get("eggs", 0.0))
    return out


def day_caps(limits: AmountLimits | None, left: dict[str, float], days_left: int) -> dict[str, float]:
    """What one day may take, so the week's last days aren't left without: `day_spread` times an even share of what is
    left, but always enough for one meal."""
    if limits is None:
        return {}
    r = _rules()
    one_meal = r["one_meal_g"]
    caps = {g: min(v, max(v / days_left * r["day_spread"], one_meal.get(g, one_meal["default"]))) for g, v in left.items()}
    if limits.eggs_per_day is not None:
        caps["eggs"] = float(limits.eggs_per_day)
    return caps
