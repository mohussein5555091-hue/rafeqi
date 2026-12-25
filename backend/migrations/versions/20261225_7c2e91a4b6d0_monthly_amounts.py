"""profiles.monthly_amounts: how much chicken, meat, fish (kg a month) and eggs (a day) the person can get

Revision ID: 7c2e91a4b6d0
Revises: 5c1a7e0d2b44
Create Date: 2026-12-25 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c2e91a4b6d0'
down_revision: Union[str, Sequence[str], None] = '5c1a7e0d2b44'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('monthly_amounts', sa.JSON(), server_default='{}', nullable=False))


def downgrade() -> None:
    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.drop_column('monthly_amounts')
