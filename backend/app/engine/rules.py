"""The rule files (data/rules/*.yaml) and the program templates (data/programs/*.json).

Every rule section with numbers must say where they come from (`source`) and whether they're still placeholders.
`explain()` fills a rule's one-line explanation, in English and Arabic, with the numbers used.

For the "Why this plan" page (app/views/why.py) every rule section that explains something also has:
- `summary`: the rule in plain language ({en, ar}, or one per sub-rule, e.g. goal.summary.loseFat);
- `uses`: the questionnaire answers it reads (Person field names; `checkin` and `swaps` for the weekly check-in and the
  person's own exercise swaps), a list or one list per sub-rule;
- `ref` once it's no longer a placeholder: {book, chapter, page, quote: {en, ar}}, the quote at most 2 sentences.
- `kind: formula` for a standard published formula that isn't from the person's books (e.g. the body-fat estimate): the
  page labels it "Standard formula" with its original source (`ref`), and it doesn't count as "from your books".
- `kind: safety` for Rafeqi's own safety rules (red flags, health flag, pregnancy, recovering-injury loads): deliberately
  conservative, not from a fitness book; `source` says what the rule protects. Labelled "Rafeqi safety rule". It may have a
  `ref` that is a public guideline instead of a book: {org, title, url, date, quote: {en, ar}} (recovery.yaml).
- `sources` (optional): published guidelines and papers the rule was checked against, each saying whether it matches
  (`supports: exact`), sits in its range (`range`) or differs (`conflicts`). "Why this plan" shows the first two only.
"""

import json
import re
from functools import lru_cache
from pathlib import Path

import yaml

from app.config import get_settings
from app.engine.types import Reason

FILES = ("nutrition", "training", "safety", "progression", "recovery")


class RulesError(ValueError):
    pass


ROOT_SECTION = ("progression",)  # files that are one rule section as a whole


def _check_sources(name: str, data: dict) -> list[str]:
    problems = []
    sections = [("(the whole file)", data)] if name in ROOT_SECTION else list(data.items())
    if name == "recovery":  # each stage is a rule section of its own (recovery.stages.R0, …)
        sections += [(f"stages.{k}", s) for k, s in (data.get("stages") or {}).items()]
    for key, section in sections:
        if isinstance(section, dict) and ("placeholder" in section or "explain" in section) and not section.get("source"):
            problems.append(f"{name}.yaml: '{key}' needs a source (book + chapter/page)")
        if isinstance(section, dict) and "explain" in section:
            problems += _check_explain(f"{name}.{key}", section["explain"])
            problems += _check_why(f"{name}.yaml: '{key}'", section)
        if isinstance(section, dict):
            problems += _check_external_sources(f"{name}.yaml: '{key}'", section)
    return problems


def _bilingual_tree(value: object) -> bool:
    """{en, ar}, or a dict of those (one per sub-rule)."""
    if isinstance(value, dict) and ("en" in value or "ar" in value):
        return bool(value.get("en")) and bool(value.get("ar"))
    return isinstance(value, dict) and bool(value) and all(_bilingual_tree(v) for v in value.values())


def _sentences(text: str) -> int:
    text = re.sub(r"(?<=\d)\.(?=\d)", "", text)  # a decimal point (1.6 g, 6.25) doesn't end a sentence
    return len([s for s in text.replace("؟", ".").replace("!", ".").split(".") if s.strip()])


def _check_why(where: str, section: dict) -> list[str]:
    """What the "Why this plan" page needs: a plain-language summary, the answers used, and a book reference once the
    rule is no longer a placeholder."""
    problems = []
    if not _bilingual_tree(section.get("summary")):
        problems.append(f"{where} needs a summary in plain language (en and ar)")
    uses = section.get("uses")
    if not (isinstance(uses, list) or (isinstance(uses, dict) and all(isinstance(u, list) for u in uses.values()))):
        problems.append(f"{where} needs `uses`: the answers it reads (a list, or one list per sub-rule)")
    kind = section.get("kind", "book")
    if kind not in ("book", "formula", "safety"):
        problems.append(f"{where}: kind must be book, formula or safety")
    if kind in ("formula", "safety") and section.get("placeholder") is not False:
        problems.append(f"{where}: a standard formula or a safety rule isn't a placeholder (placeholder: false)")
    if kind == "safety" and "PLACEHOLDER" in section.get("source", ""):
        problems.append(f"{where}: a safety rule's source says what it protects, not PLACEHOLDER")
    if kind == "safety" and section.get("ref"):  # a public guideline, not a book
        ref = section["ref"]
        if not (ref.get("org") and ref.get("title") and ref.get("url") and ref.get("date") and _bilingual_tree(ref.get("quote"))):
            problems.append(f"{where}: a guideline `ref` needs org, title, url, date and a short quote (en and ar)")
        elif any(_sentences(ref["quote"][k]) > 2 for k in ("en", "ar")):
            problems.append(f"{where}: the quote must be 1–2 sentences")
    if section.get("placeholder") is False and kind != "safety":
        ref = section.get("ref") or {}
        if not (ref.get("book") and ref.get("page") and _bilingual_tree(ref.get("quote"))):
            problems.append(f"{where} isn't a placeholder, so it needs `ref` with book, page and a short quote (en and ar)")
        elif any(_sentences(ref["quote"][k]) > 2 for k in ("en", "ar")):
            problems.append(f"{where}: the quote must be 1–2 sentences")
    return problems


SUPPORTS = ("exact", "range", "conflicts")


def _check_external_sources(where: str, section: dict) -> list[str]:
    """`sources`: published checks next to the book `ref` (data/REVIEW.md Part S). Each has a title, org, year, a doi or
    url, a 1–2 sentence quote in our own words (en and ar), how well it backs the rule (`supports`: exact, range or
    conflicts), and optionally `for` (the sub-rules it is about) and a `note` (en and ar)."""
    sources = section.get("sources")
    if sources is None:
        return []
    if not isinstance(sources, list) or not sources:
        return [f"{where}: `sources` must be a non-empty list"]
    problems = []
    for i, src in enumerate(sources):
        at = f"{where}: sources[{i}]"
        if not isinstance(src, dict):
            problems.append(f"{at} must be a mapping")
            continue
        if not (src.get("title") and src.get("org") and isinstance(src.get("year"), int)):
            problems.append(f"{at} needs a title, org and year")
        if bool(src.get("doi")) == bool(src.get("url")):
            problems.append(f"{at} needs a doi or a url (one of the two)")
        if src.get("doi") and not re.fullmatch(r"10\.\d{4,9}/\S+", str(src["doi"])):
            problems.append(f"{at}: the doi must look like 10.xxxx/…")
        if src.get("url") and not str(src["url"]).startswith("https://"):
            problems.append(f"{at}: the url must start with https://")
        quote = src.get("quote")
        if not (isinstance(quote, dict) and quote.get("en") and quote.get("ar")):
            problems.append(f"{at} needs a quote in en and ar")
        elif any(_sentences(quote[k]) > 2 for k in ("en", "ar")):
            problems.append(f"{at}: the quote must be 1–2 sentences")
        if src.get("supports") not in SUPPORTS:
            problems.append(f"{at}: supports must be exact, range or conflicts")
        if "for" in src and not (isinstance(src["for"], list) and all(isinstance(x, str) for x in src["for"])):
            problems.append(f"{at}: `for` must be a list of sub-rule names")
        if "note" in src and not (isinstance(src["note"], dict) and src["note"].get("en") and src["note"].get("ar")):
            problems.append(f"{at}: the note needs en and ar")
    return problems


def _check_explain(where: str, explain: dict) -> list[str]:
    if "en" in explain or "ar" in explain:
        return [] if explain.get("en") and explain.get("ar") else [f"{where}: explain needs en and ar"]
    problems = []
    for k, v in explain.items():
        problems += _check_explain(f"{where}.{k}", v) if isinstance(v, dict) else [f"{where}.{k}: explain needs en and ar"]
    return problems


@lru_cache
def load_rules() -> dict[str, dict]:
    folder = get_settings().rules_dir
    rules, problems = {}, []
    for name in FILES:
        rules[name] = yaml.safe_load((folder / f"{name}.yaml").read_text(encoding="utf-8")) or {}
        problems += _check_sources(name, rules[name])
    if problems:
        raise RulesError("\n".join(problems))
    return rules


def template_by_id(template_id: str) -> dict | None:
    return next((t for t in load_templates() if t["id"] == template_id), None)


def deload_weeks(t: dict) -> list[int]:
    """The program's lighter weeks: a real program lists them (their lighter sets and effort are in its tables); a
    sample program has one `deload_week` that the screens make lighter (training.yaml `deload`)."""
    return list(t.get("deload_weeks") or ([t["deload_week"]] if t.get("deload_week") else []))


def deload_in_tables(t: dict | None) -> bool:
    return bool(t) and "weeks" in t


def rules_version() -> str:
    r = load_rules()
    return "+".join(f"{n}:v{r[n].get('version', 0)}" for n in FILES)


def explain(section: dict, rule: str, template: dict | None = None, **values) -> Reason:
    """One reason line from a rule section, e.g. explain(rules["nutrition"]["fat"], "nutrition.fat", fat=70, …)."""
    t = template or section["explain"]
    return Reason(rule=rule, en=t["en"].format(**values), ar=t["ar"].format(**values), source=section.get("source", ""))


@lru_cache
def load_templates() -> tuple[dict, ...]:
    folder: Path = get_settings().programs_dir
    templates = []
    for path in sorted(folder.glob("*.json")):
        t = json.loads(path.read_text(encoding="utf-8"))
        keys = {d["key"] for d in t["days"]}
        if "weeks" in t:  # a real program: every week of its tables (scripts/books/programs.py)
            if [w["week"] for w in t["weeks"]] != list(range(1, t["total_weeks"] + 1)):
                raise RulesError(f"{path.name}: weeks must be 1…total_weeks")
            for w in t["weeks"]:
                if set(w["days"]) != keys:
                    raise RulesError(f"{path.name}: week {w['week']} has days {sorted(w['days'])}, expected {sorted(keys)}")
                for day in w["days"].values():
                    for e in day:
                        if not ({"exercise", "sets", "reps", "rest_sec"} <= set(e) and ("rpe" in e or "pct_1rm" in e)):
                            raise RulesError(f"{path.name}: week {w['week']}: {e} needs exercise, sets, reps, rest_sec and rpe or pct_1rm")
        for n, rotation in t["rotation"].items():
            if int(n) not in t["days_per_week"] or not set(rotation) <= keys or len(rotation) != int(n):
                raise RulesError(f"{path.name}: rotation for {n} days doesn't match its days")
        for n, cycle in (t.get("rotate_over_weeks") or {}).items():
            if int(n) not in t["days_per_week"] or not set(cycle) <= keys or len(cycle) <= int(n) or len(set(cycle)) != len(cycle):
                raise RulesError(f"{path.name}: rotate_over_weeks for {n} days must list more of the program's own days than {n}")
        if bad := [d["key"] for d in t["days"] if d.get("kind", "full") not in ("upper", "lower", "full")]:
            raise RulesError(f"{path.name}: day kind must be upper, lower or full ({bad})")
        if not t.get("source"):
            raise RulesError(f"{path.name}: needs a source")
        templates.append(t)
    if not templates:
        raise RulesError(f"no program templates in {folder}")
    return tuple(templates)
