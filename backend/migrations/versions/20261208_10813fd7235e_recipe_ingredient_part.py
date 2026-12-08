"""recipe ingredient part: protein, carb, fibre or fixed (nutrition rebuild, spec 6.1)

Revision ID: 10813fd7235e
Revises: 2666a7b80be6
Create Date: 2026-12-08 17:15:47.852347

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '10813fd7235e'
down_revision: Union[str, Sequence[str], None] = '2666a7b80be6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('recipe_ingredients', schema=None) as batch_op:
        batch_op.add_column(sa.Column('part', sa.String(length=8), server_default='fixed', nullable=False))


def downgrade() -> None:
    with op.batch_alter_table('recipe_ingredients', schema=None) as batch_op:
        batch_op.drop_column('part')
