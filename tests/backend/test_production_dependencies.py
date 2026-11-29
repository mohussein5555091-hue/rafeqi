"""Production installs only [project].dependencies (`uv run --no-dev` in the Dockerfile), never the dev group. So every
package the app code imports must be a main dependency (or come with one). Found 2026-11-30: app/ai/client.py imports
httpx, which was only in the dev group, and the production server crashed on start."""

import ast
import importlib.metadata as md
import re
import sys
import tomllib
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2] / "backend"
# Installed with a main dependency rather than named in pyproject.toml: numpy comes with scipy.
COMES_WITH = {"numpy": "scipy"}


def _name(requirement: str) -> str:
    return re.split(r"[\[<>=!~ ;]", requirement, maxsplit=1)[0].lower().replace("_", "-")


def test_every_import_in_app_is_a_production_dependency():
    project = tomllib.loads((BACKEND / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    main = {_name(r) for r in project["dependencies"]}
    modules: dict[str, Path] = {}
    for f in (BACKEND / "app").rglob("*.py"):
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else (
                [node.module] if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module else [])
            for n in names:
                modules.setdefault(n.split(".")[0], f)
    dists = md.packages_distributions()
    missing = []
    for module, where in sorted(modules.items()):
        if module in sys.stdlib_module_names or module == "app":
            continue
        if module in COMES_WITH:
            assert COMES_WITH[module] in main, f"{module} is expected to come with {COMES_WITH[module]}"
            continue
        names = {d.lower().replace("_", "-") for d in dists.get(module, [module])}
        if not names & main:
            missing.append(f"{module} (imported in {where.relative_to(BACKEND)}) is not in [project].dependencies")
    assert not missing, "\n".join(missing)
