"""Admin: plan everyone's meals again from today on, with the current meal catalogue and planner.

    npm run meals:replan

Run it after the meals change (a new catalogue, a new planner), so people don't wait for next week's plan. Past days
and meals already marked eaten stay as they were; the targets don't change (app/replan.py). Back up first:
npm run backup. It prints only how many meals and people it changed, nothing about anyone.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import select  # noqa: E402

from app import clock  # noqa: E402
from app.db import SessionLocal  # noqa: E402
from app.engine.meals import NoMealPlan  # noqa: E402
from app.models import Plan  # noqa: E402
from app.replan import replan_from  # noqa: E402


def main() -> int:
    meals = people = failed = 0
    with SessionLocal() as db:
        user_ids = sorted(set(db.scalars(select(Plan.user_id).where(Plan.status == "active"))))
        for user_id in user_ids:
            try:
                n = replan_from(db, user_id, clock.today())
            except NoMealPlan:
                db.rollback()
                failed += 1
                continue
            db.commit()
            if n:
                meals += n
                people += 1
    print(f"{meals} meals replanned for {people} people")
    if failed:
        print(f"{failed} people kept their meals: nothing fits their targets with the current meals")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
