"""scripts/personas.py (`npm run personas`, writes docs/personas.md): every persona's section renders with the current engine."""

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "personas.py"


def test_every_persona_renders_with_meal_grams_and_the_50_kcal_target():
    spec = importlib.util.spec_from_file_location("personas_script", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for key in mod.PERSONAS:
        text = "\n".join(mod.persona_md(key))
        assert "(±50 kcal)" in text, key
        meals = text.split("### Meals")[1].split("### Grocery")[0]
        days = [line for line in meals.splitlines() if line.startswith("| ") and "-" in line.split("|")[1]]
        assert days and not any("×" in line for line in days), key  # each meal shows its kcal, not a portion factor
