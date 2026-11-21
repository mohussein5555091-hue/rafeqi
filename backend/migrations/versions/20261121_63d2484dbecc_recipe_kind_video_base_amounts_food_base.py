"""recipe kind, video, base amounts, food base

recipes.kind: meal | treat (treats are never put on a plan); recipes.video_url; recipe_ingredients.base_amount
("rafeqi" where the book leaves the amount to the diet plan); foods.base (the same food in another form).

Revision ID: 63d2484dbecc
Revises: 4efa72e27bbd
Create Date: 2026-11-21 01:51:47.167769

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '63d2484dbecc'
down_revision: Union[str, Sequence[str], None] = '4efa72e27bbd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('foods', schema=None) as batch_op:
        batch_op.add_column(sa.Column('base', sa.String(length=60), nullable=True))

    with op.batch_alter_table('recipe_ingredients', schema=None) as batch_op:
        batch_op.add_column(sa.Column('base_amount', sa.String(length=10), nullable=True))

    with op.batch_alter_table('recipes', schema=None) as batch_op:
        batch_op.add_column(sa.Column('kind', sa.String(length=10), server_default='meal', nullable=False))
        batch_op.add_column(sa.Column('video_url', sa.String(length=300), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('recipes', schema=None) as batch_op:
        batch_op.drop_column('video_url')
        batch_op.drop_column('kind')

    with op.batch_alter_table('recipe_ingredients', schema=None) as batch_op:
        batch_op.drop_column('base_amount')

    with op.batch_alter_table('foods', schema=None) as batch_op:
        batch_op.drop_column('base')
