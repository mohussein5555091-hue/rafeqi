"""The MILP solver (scipy's HiGHS) is only called through app.engine.solver, one call at a time: concurrent solves from
the API's worker threads corrupted memory on Windows and crashed or froze the server (2026-11-30)."""

import re
import threading
import time
from pathlib import Path

from app.engine import solver

APP = Path(__file__).resolve().parents[2] / "backend" / "app"


def test_nothing_calls_scipy_milp_directly():
    direct = [str(f.relative_to(APP)) for f in APP.rglob("*.py") if f.name != "solver.py"
              and re.search(r"from scipy\.optimize import[^\n]*\bmilp\b|optimize\.milp\(", f.read_text(encoding="utf-8"))]
    assert not direct, f"call app.engine.solver.milp instead: {direct}"


def test_solves_never_overlap(monkeypatch):
    running, most = 0, 0
    guard = threading.Lock()

    def slow_solve(*_a, **_k):
        nonlocal running, most
        with guard:
            running += 1
            most = max(most, running)
        time.sleep(0.02)
        with guard:
            running -= 1
        return "ok"

    monkeypatch.setattr(solver, "_milp", slow_solve)
    threads = [threading.Thread(target=solver.milp) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=10)
    assert most == 1
