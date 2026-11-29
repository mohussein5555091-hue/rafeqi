"""profiles plan_mode: "full" (training + nutrition) or "nutrition" (nutrition only); existing people are "full"

Revision ID: 0b4a8eb51ea9
Revises: 5cd5a869015a
Create Date: 2026-11-29 21:11:46.816665

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0b4a8eb51ea9'
down_revision: Union[str, Sequence[str], None] = '5cd5a869015a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('plan_mode', sa.String(length=10), server_default='full', nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.drop_column('plan_mode')
