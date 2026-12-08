"""The migrations match the models, run both ways, and enforce the agreed constraints."""

import datetime as dt
import json

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import IntegrityError

from app.models import Base, CheckIn, Exercise, Injury, LlmCall, Plan, Profile, Recovery, RecoveryStageChange, SymptomCheck, User
from conftest import run_migrations


def test_migrations_match_the_models(db):
    with db.get_bind().connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": False}), Base.metadata)
    assert diff == [], f"Models changed without a migration. Run: uv run alembic revision --autogenerate -m '…'\n{diff}"


def test_seeded_exercises_keep_their_spine_loads(db):
    from app.catalogue import read_exercises, seed_exercises
    from app.config import get_settings
    from app.engine.catalogue import exercises_from_db
    from app.vocab import get_vocab

    seed_exercises(db, read_exercises(get_settings().catalogue_dir / "exercises.yaml", get_vocab()))
    db.commit()
    assert set(db.get(Exercise, "ex_bb_deadlift").spine_loads) == {"flexionLoaded", "axialLoad"}
    assert db.get(Exercise, "ex_leg_press").spine_loads == []
    assert set(exercises_from_db(db)["ex_bb_deadlift"].spine_loads) == {"flexionLoaded", "axialLoad"}


def test_migrations_go_down_and_up_again(tmp_path, db_url):
    # SQLite: a new file. PostgreSQL (RAFEQI_TEST_POSTGRES_URL): this test's own database, taken down to empty first.
    url = db_url if db_url.startswith("postgresql") else f"sqlite:///{(tmp_path / 'roundtrip.db').as_posix()}"
    if url.startswith("postgresql"):
        run_migrations(url, "base", down=True)
    run_migrations(url)
    run_migrations(url, "base", down=True)
    assert set(inspect(create_engine(url)).get_table_names()) == {"alembic_version"}
    run_migrations(url)
    assert set(Base.metadata.tables) <= set(inspect(create_engine(url)).get_table_names())


def _insert(c, table: str, **values) -> None:
    """A row with the given values; every other required column gets a plain value of its type (the schema of that
    revision, read from the database)."""
    from sqlalchemy import MetaData, Table

    t = Table(table, MetaData(), autoload_with=c)
    for col in t.columns:
        if col.name in values or col.nullable or col.server_default is not None or (col.primary_key and col.autoincrement):
            continue
        try:
            py = col.type.python_type
        except NotImplementedError:
            py = dict
        py = dict if py is object else py  # JSON
        values[col.name] = {str: "x", int: 0, float: 0.0, bool: False, dict: {}, list: [],
                            dt.date: dt.date(2026, 11, 28), dt.datetime: dt.datetime(2026, 12, 1)}[py]
    c.execute(t.insert().values(**values))


def test_migration_converts_portions_to_amounts(tmp_path, db_url):
    """Plans saved before 2026-12-08 kept a portion factor; the migration turns it into grams per food."""
    url = db_url if db_url.startswith("postgresql") else f"sqlite:///{(tmp_path / 'amounts.db').as_posix()}"
    if url.startswith("postgresql"):
        run_migrations(url, "base", down=True)
    run_migrations(url, "10813fd7235e")
    eng = create_engine(url)
    with eng.begin() as c:
        _insert(c, "users", id="u1", email="a@b.c")
        for f in ("fa", "fb"):
            _insert(c, "foods", id=f, kcal_100g=100, protein_100g=10, carbs_100g=10, fat_100g=1)
        _insert(c, "recipes", id="r1")
        _insert(c, "recipe_ingredients", recipe_id="r1", food_id="fa", grams=100)
        _insert(c, "recipe_ingredients", recipe_id="r1", food_id="fb", grams=50)
        _insert(c, "plans", id="p1", user_id="u1")
        _insert(c, "meal_plans", id="mp1", user_id="u1", plan_id="p1")
        _insert(c, "meal_plan_items", id="i1", user_id="u1", meal_plan_id="mp1", recipe_id="r1", portion=1.5, planned_portion=1.25, kcal=321)
    run_migrations(url)
    with eng.connect() as c:
        row = c.execute(text("SELECT amounts, planned_amounts, kcal FROM meal_plan_items WHERE id = 'i1'")).one()
    loads = lambda v: json.loads(v) if isinstance(v, str) else v  # noqa: E731 (SQLite gives text, PostgreSQL a dict)
    assert loads(row[0]) == {"fa": 150, "fb": 75}
    assert loads(row[1]) == {"fa": 125, "fb": 62}
    assert row[2] == 321
    assert "portion" not in {col["name"] for col in inspect(eng).get_columns("meal_plan_items")}


def test_no_units_budget_or_price_columns():
    columns = {f"{t.name}.{c.name}" for t in Base.metadata.tables.values() for c in t.c}
    for banned in ("units", "budget", "price", "cost_egp", "brand"):
        hits = [c for c in columns if banned in c.split(".")[1] and c != "foods.units"]  # foods.units = portion sizes
        assert not hits, hits


@pytest.mark.parametrize("model,make", [
    (Plan, lambda uid, v: Plan(user_id=uid, version=v, trigger="onboarding", calories=1, maintenance_calories=1,
                               protein_g=1, carbs_g=1, fat_g=1)),
])
def test_plan_versions_are_unique_per_user(make_user, db, model, make):
    u = make_user()
    db.add(make(u.id, 1))
    db.commit()
    db.add(make(u.id, 1))
    with pytest.raises(IntegrityError):
        db.commit()
    db.rollback()
    db.add(make(u.id, 2))
    db.commit()


def test_one_checkin_per_user_per_week(make_user, db):
    a, b = make_user(), make_user()
    week = dt.date(2026, 9, 26)
    db.add_all([CheckIn(user_id=a.id, week_number=3, week_start=week), CheckIn(user_id=b.id, week_number=3, week_start=week)])
    db.commit()  # different users, same week: fine
    db.add(CheckIn(user_id=a.id, week_number=3, week_start=week))
    with pytest.raises(IntegrityError):
        db.commit()


def test_checkin_note_is_at_most_300_characters(make_user, db):
    u = make_user()
    db.add(CheckIn(user_id=u.id, week_number=1, week_start=dt.date(2026, 9, 26), note="x" * 301))
    with pytest.raises(IntegrityError):
        db.commit()


def test_profile_age_must_be_adult(make_user, db):
    u = make_user()
    db.get(Profile, u.id).age = 17
    with pytest.raises(IntegrityError):
        db.commit()


def test_deleting_an_injury_deletes_its_recovery_and_children(make_user, db):
    u = make_user()
    today = dt.date(2026, 10, 5)
    inj = Injury(user_id=u.id, region="lowerBack", side="both", type="disc", severity=3, since=today)
    db.add(inj)
    db.flush()
    rec = Recovery(user_id=u.id, injury_id=inj.id, protocol="lumbar_microdiscectomy", path="A", kind="surgery",
                   start_date=today, stage="R0", stage_since=today)
    db.add(rec)
    db.flush()
    db.add_all([RecoveryStageChange(user_id=u.id, recovery_id=rec.id, from_stage="R0", to_stage="R1", why="clearance"),
                SymptomCheck(user_id=u.id, recovery_id=rec.id, date=today, source="session", result="ok")])
    db.commit()
    db.execute(Injury.__table__.delete().where(Injury.id == inj.id))  # the database does the cascading
    db.commit()
    db.expire_all()
    assert [db.query(m).count() for m in (Recovery, RecoveryStageChange, SymptomCheck)] == [0, 0, 0]


def test_llm_call_keeps_its_row_when_user_is_deleted(make_user, db):
    u = make_user()
    db.add(LlmCall(user_id=u.id, task="weekly_review", model="m"))
    db.commit()
    db.delete(db.get(User, u.id))
    db.commit()
    db.expire_all()
    calls = db.query(LlmCall).all()
    assert len(calls) == 1 and calls[0].user_id is None


def test_text_columns_are_long_enough_for_their_values():
    """SQLite never checks VARCHAR lengths; PostgreSQL does. Values the code writes must fit (found by running the
    suite on PostgreSQL: RAFEQI_TEST_POSTGRES_URL)."""
    from app.engine.rules import rules_version
    from app.models import ProgramExercise

    assert len(rules_version()) <= Plan.__table__.c.rules_version.type.length
    kinds = ("swapped", "added", "equipment", "review", "user")
    assert max(map(len, kinds)) <= ProgramExercise.__table__.c.swap_kind.type.length
    triggers = ("onboarding", "checkin", "regenerate", "injury", "swap", "pain", "equipment")
    assert max(map(len, triggers)) <= Plan.__table__.c.trigger.type.length
