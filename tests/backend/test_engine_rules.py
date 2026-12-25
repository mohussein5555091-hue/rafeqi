"""The rule files and program templates: every rule says where it comes from, placeholders are marked, and the
program templates only use exercises from the catalogue."""

import json
from pathlib import Path

import pytest
import yaml

from app.config import get_settings
from app.engine.rules import FILES, RulesError, _check_sources, _sentences, load_rules, load_templates, rules_version
from engine_fixtures import exercise_catalogue


def test_rule_files_load_and_every_rule_has_a_source():
    rules = load_rules()
    assert set(rules) == set(FILES)
    for name in ("nutrition", "training", "safety"):
        for key, section in rules[name].items():
            if isinstance(section, dict) and ("placeholder" in section or "explain" in section):
                assert section["source"], f"{name}.{key}"
    assert rules_version().startswith("nutrition:v1")


def test_placeholders_are_clearly_marked():
    """A rule no book supports yet says so; the ones taken from the books (Phase B1) have a book reference."""
    rules = load_rules()
    marked = [f"{n}.{k}" for n in ("nutrition", "training", "safety") for k, s in rules[n].items()
              if isinstance(s, dict) and s.get("placeholder")]
    assert {"training.start_load", "training.cooldown", "nutrition.ramadan"} <= set(marked)
    safety = {f"{n}.{k}" for n in ("nutrition", "training", "safety") for k, s in rules[n].items()
              if isinstance(s, dict) and s.get("kind") == "safety"}
    assert safety == {"safety.red_flags", "safety.conservative", "safety.pregnancy", "safety.kidney", "safety.underweight", "safety.surgery", "training.injury_load", "training.recovery"}
    assert all(rules[k.split(".")[0]][k.split(".")[1]]["source"].startswith("Rafeqi safety rule") for k in safety)
    from_books = {"nutrition.activity", "nutrition.goal", "nutrition.protein", "nutrition.fat", "nutrition.carbs", "nutrition.water",
                  "safety.calorie_floor", "safety.max_weekly_loss", "training.cardio", "training.warmup", "training.deload"}
    assert not from_books & set(marked)
    for key in from_books:
        n, k = key.split(".")
        assert rules[n][k]["ref"]["book"] and rules[n][k]["ref"]["page"], key
    for n in ("nutrition", "training", "safety"):
        for k, s in rules[n].items():
            if isinstance(s, dict) and s.get("placeholder"):
                assert "PLACEHOLDER" in s["source"], f"{n}.{k}: placeholder sources start with PLACEHOLDER"


def test_a_decimal_point_is_not_the_end_of_a_sentence():
    assert _sentences("Eat 1.2–1.6 g per pound. Fat is 6.25 here.") == 2
    assert _sentences("نسبة ١٫٢ هنا. وكمان جملة؟") == 2


def test_a_rule_without_a_source_is_refused():
    assert _check_sources("nutrition", {"fat": {"placeholder": True, "min_g_per_kg": 1}}) == [
        "nutrition.yaml: 'fat' needs a source (book + chapter/page)"]
    assert "explain needs en and ar" in _check_sources("x", {"y": {"source": "s", "explain": {"en": "only English"}}})[0]


def test_program_templates_only_use_catalogue_exercises():
    catalogue = exercise_catalogue()
    for t in load_templates():
        assert t["placeholder"] is True and "PLACEHOLDER" in t["source"]
        for day in t["days"]:
            for ex in day["exercises"]:
                assert ex["exercise"] in catalogue, f"{t['id']}: {ex['exercise']}"


def test_a_template_with_a_broken_rotation_is_refused(tmp_path, monkeypatch):
    bad = json.loads((get_settings().programs_dir / "sample_full_body.json").read_text(encoding="utf-8"))
    bad["rotation"]["3"] = ["A", "B", "C"]
    (tmp_path / "bad.json").write_text(json.dumps(bad), encoding="utf-8")
    monkeypatch.setattr(get_settings(), "programs_dir", tmp_path)
    load_templates.cache_clear()
    try:
        with pytest.raises(RulesError, match="rotation for 3 days"):
            load_templates()
    finally:
        load_templates.cache_clear()


def test_a_template_that_rotates_over_weeks_must_name_real_days(tmp_path, monkeypatch):
    base = json.loads((Path(__file__).resolve().parents[2] / "data" / "programs" / "fundamentals_full_body.json").read_text(encoding="utf-8"))
    assert base["rotate_over_weeks"] == {"2": ["1", "2", "3"]}
    for bad in ({"2": ["1", "2", "9"]}, {"3": ["1", "2", "3"]}, {"2": ["1", "2"]}):
        doc = dict(base, rotate_over_weeks=bad)
        (tmp_path / "bad.json").write_text(json.dumps(doc), encoding="utf-8")
        monkeypatch.setattr(get_settings(), "programs_dir", tmp_path)
        load_templates.cache_clear()
        try:
            with pytest.raises(RulesError, match="rotate_over_weeks"):
                load_templates()
        finally:
            load_templates.cache_clear()


def test_schedules_cover_every_answerable_number_of_days():
    tr = load_rules()["training"]
    for days in range(2, 7):
        assert len(tr["schedules"][days]) == days and "fri" not in tr["schedules"][days]


def test_safety_names_every_body_area():
    s = load_rules()["safety"]
    from app.engine.checkin import REGIONS
    assert set(s["region_joints"]) == REGIONS == set(s["region_names"])


def test_checkin_questions_file_is_valid():
    from app.engine.checkin import load_questions
    data = load_questions()
    assert [q["id"] for q in data["questions"] if q.get("red_flag")] == ["sharp_pain", "swelling", "numbness"]
    raw = yaml.safe_load((get_settings().rules_dir.parent / "checkin_questions.yaml").read_text(encoding="utf-8"))
    assert raw == data


# ── Recovery rules (data/rules/recovery.yaml) ───────────────────────────────────
def test_recovery_rules_load_and_every_stage_has_why_fields():
    rec = load_rules()["recovery"]
    assert list(rec["stages"]) == ["R0", "R1", "R2", "R3", "R4"]
    for stage in ("R0", "R1", "R2"):
        s = rec["stages"][stage]
        assert s["kind"] == "safety" and s["placeholder"] is False
        assert s["summary"]["en"] and s["summary"]["ar"] and isinstance(s["uses"], list)
        ref = s["ref"]
        assert ref["org"] and ref["title"] and ref["url"].startswith("https://") and ref["date"]
        assert ref["quote"]["en"] and ref["quote"]["ar"]
        assert {"start_min", "step_min_per_week", "max_min"} <= set(s["walking"])
        assert s["rehab"] and s["max_lift_kg"] and s["max_sitting_min"]
    assert [rec["stages"][k]["gym"] for k in ("R0", "R1", "R2")] == [False, False, True]
    assert {"R3", "R4"} <= set(rec["stages"]) and all(rec["stages"][k]["name"]["en"] for k in ("R3", "R4"))
    ids = [s["id"] for s in rec["symptoms"]]
    assert ids == ["fever_or_wound", "calf", "chest_or_breath", "worse_constant_pain", "new_numbness_or_weakness",
                   "saddle_numbness", "bladder_bowel", "both_legs", "new_leg_weakness", "headache_sitting_up"]
    assert {s["urgency"] for s in rec["symptoms"]} == {"urgent", "emergency"}
    assert all(s["en"] and s["ar"] and s["applies"] in (["all"], ["spine"]) for s in rec["symptoms"])
    assert set(rec["messages"]) == {"emergency", "urgent", "typical_label", "coming_soon", "exclusions", "already_started"}
    assert all(rec["stages"][k]["allowed"] and rec["stages"][k]["not_yet"] for k in ("R0", "R1", "R2"))
    assert rec["nutrition"]["maintenance_stages"] == ["R0", "R1"]
    assert "123" in rec["messages"]["emergency"]["en"]


def test_safety_rule_with_book_less_ref_is_accepted_but_ref_without_url_is_rejected():
    ref = {"org": "NHS", "title": "Back pain", "url": "https://www.nhs.uk/conditions/back-pain/", "date": "2026",
           "quote": {"en": "Stay active.", "ar": "خليك نشيط."}}
    section = {"kind": "safety", "placeholder": False, "source": "Rafeqi safety rule: x", "uses": [],
               "summary": {"en": "a", "ar": "ب"}, "explain": {"en": "a", "ar": "ب"}, "ref": ref}
    assert _check_sources("recovery", {"stop": section}) == []
    no_url = {**section, "ref": {k: v for k, v in ref.items() if k != "url"}}
    assert any("url" in p for p in _check_sources("recovery", {"stop": no_url}))
    long_quote = {**section, "ref": {**ref, "quote": {"en": "One. Two. Three.", "ar": "ا. ب. ج."}}}
    assert any("1–2 sentences" in p for p in _check_sources("recovery", {"stop": long_quote}))
    # stages are checked too, one level down
    assert any("url" in p for p in _check_sources("recovery", {"stages": {"R0": no_url}}))


def test_guideline_ref_needs_a_date():
    ref = {"org": "NHS", "title": "Back pain", "url": "https://www.nhs.uk/conditions/back-pain/",
           "quote": {"en": "Stay active.", "ar": "خليك نشيط."}}
    section = {"kind": "safety", "placeholder": False, "source": "Rafeqi safety rule: x", "uses": [],
               "summary": {"en": "a", "ar": "ب"}, "explain": {"en": "a", "ar": "ب"}, "ref": ref}
    assert any("date" in p for p in _check_sources("recovery", {"stop": section}))
    assert _check_sources("recovery", {"stop": {**section, "ref": {**ref, "date": "2025-03"}}}) == []


def test_recovery_stages_point_at_real_restrictions_fields_and_rehab_moves():
    from app.vocab import get_vocab

    rec = load_rules()["recovery"]
    restrictions = get_vocab().ids("restrictions")
    catalogue = {e["id"] for e in yaml.safe_load((get_settings().catalogue_dir / "exercises.yaml").read_text(encoding="utf-8"))["exercises"]}
    sections = {f"stages.{k}": s for k, s in rec["stages"].items()} | {"nutrition": rec["nutrition"]}
    for where, s in sections.items():
        assert set(s.get("restrictions", [])) <= restrictions, where
        assert set(s.get("placeholder_fields", [])) <= set(s) - {"placeholder_fields"}, where
        assert set(s.get("rehab", [])) <= catalogue, where
    assert all(rec["stages"][k]["rehab"] for k in ("R0", "R1", "R2"))
