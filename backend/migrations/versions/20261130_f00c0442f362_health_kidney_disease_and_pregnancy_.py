"""health: kidney disease and pregnancy stage (data/REVIEW.md Part S, S2 and S5)

Revision ID: f00c0442f362
Revises: 3d668b31a46f
Create Date: 2026-11-30 09:58:25.612183

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f00c0442f362'
down_revision: Union[str, Sequence[str], None] = '3d668b31a46f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema. Existing people answered "no" to kidney disease (it wasn't asked) and have no pregnancy stage."""
    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('kidney_disease', sa.Boolean(), server_default=sa.false(), nullable=False))
        batch_op.add_column(sa.Column('pregnancy_stage', sa.String(length=14), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.drop_column('pregnancy_stage')
        batch_op.drop_column('kidney_disease')
