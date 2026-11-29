"""PostgreSQL (production, Render) refuses text longer than a String(n) column; SQLite (the tests, a PC) doesn't check.
So this seeds the whole catalogue into the test database and checks every text value against its column's limit, the
way PostgreSQL would. Found 2026-11-30: exercises.source was String(200) and the first production start failed."""

from sqlalchemy import String, select

import app.models  # noqa: F401  (registers every table)
from app.models.base import Base
from test_plans import catalogue  # noqa: F401  (fixture: seeds exercises and the food catalogue)


def test_every_seeded_text_fits_its_column(db, catalogue):  # noqa: F811
    too_long = []
    for table in Base.metadata.sorted_tables:
        limited = [c for c in table.columns if isinstance(c.type, String) and c.type.length]
        if not limited:
            continue
        for row in db.execute(select(*limited)).all():
            for col, value in zip(limited, row):
                if isinstance(value, str) and len(value) > col.type.length:
                    too_long.append(f"{table.name}.{col.name}: {len(value)} > {col.type.length} ({value[:40]}…)")
    assert not too_long, "\n".join(too_long)
