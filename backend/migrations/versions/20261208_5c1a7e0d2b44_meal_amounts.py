"""meal amounts: each planned meal keeps grams per food instead of a portion factor (nutrition rebuild, spec 6.2)

Old plans are converted: amounts = {food: round(recipe grams × portion)}, and planned_amounts the same from
planned_portion when that differs. The kcal and macros already stored with each meal stay as they were.

Revision ID: 5c1a7e0d2b44
Revises: 10813fd7235e
Create Date: 2026-12-08 21:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5c1a7e0d2b44'
down_revision: Union[str, Sequence[str], None] = '10813fd7235e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ITEMS = sa.table('meal_plan_items', sa.column('id', sa.String), sa.column('recipe_id', sa.String),
                 sa.column('portion', sa.Float), sa.column('planned_portion', sa.Float),
                 sa.column('amounts', sa.JSON), sa.column('planned_amounts', sa.JSON))
INGREDIENTS = sa.table('recipe_ingredients', sa.column('id', sa.Integer), sa.column('recipe_id', sa.String),
                       sa.column('food_id', sa.String), sa.column('grams', sa.Float))


def _recipes(bind) -> dict[str, list[tuple[str, float]]]:
    out: dict[str, list[tuple[str, float]]] = {}
    for rid, food, grams in bind.execute(sa.select(INGREDIENTS.c.recipe_id, INGREDIENTS.c.food_id, INGREDIENTS.c.grams)
                                         .order_by(INGREDIENTS.c.id)):
        out.setdefault(rid, []).append((food, grams))
    return out


def _scaled(ings: list[tuple[str, float]], portion: float) -> dict[str, float]:
    out: dict[str, float] = {}
    for food, grams in ings:
        out[food] = out.get(food, 0) + round(grams * portion)
    return out


def upgrade() -> None:
    with op.batch_alter_table('meal_plan_items', schema=None) as batch_op:
        batch_op.add_column(sa.Column('amounts', sa.JSON(), server_default='{}', nullable=False))
        batch_op.add_column(sa.Column('planned_amounts', sa.JSON(), nullable=True))

    bind = op.get_bind()
    recipes = _recipes(bind)
    rows = bind.execute(sa.select(ITEMS.c.id, ITEMS.c.recipe_id, ITEMS.c.portion, ITEMS.c.planned_portion)).all()
    for id_, rid, portion, planned in rows:
        ings = recipes.get(rid, [])
        values = {"amounts": _scaled(ings, portion or 1.0)}
        if planned is not None and planned != portion:
            values["planned_amounts"] = _scaled(ings, planned)
        bind.execute(ITEMS.update().where(ITEMS.c.id == id_).values(**values))

    with op.batch_alter_table('meal_plan_items', schema=None) as batch_op:
        batch_op.drop_column('planned_portion')
        batch_op.drop_column('portion')


def downgrade() -> None:
    with op.batch_alter_table('meal_plan_items', schema=None) as batch_op:
        batch_op.add_column(sa.Column('portion', sa.Float(), server_default='1', nullable=False))
        batch_op.add_column(sa.Column('planned_portion', sa.Float(), nullable=True))

    # Back to one factor per meal: the meal's grams over the recipe's (an approximation once the dials moved foods apart).
    bind = op.get_bind()
    recipes = _recipes(bind)
    for id_, rid, amounts, planned in bind.execute(sa.select(ITEMS.c.id, ITEMS.c.recipe_id, ITEMS.c.amounts, ITEMS.c.planned_amounts)).all():
        base = sum(g for _, g in recipes.get(rid, [])) or 1.0
        portion = round(sum((amounts or {}).values()) / base, 2) or 1.0
        values = {"portion": portion}
        if planned:
            values["planned_portion"] = round(sum(planned.values()) / base, 2)
        bind.execute(ITEMS.update().where(ITEMS.c.id == id_).values(**values))

    with op.batch_alter_table('meal_plan_items', schema=None) as batch_op:
        batch_op.drop_column('planned_amounts')
        batch_op.drop_column('amounts')
