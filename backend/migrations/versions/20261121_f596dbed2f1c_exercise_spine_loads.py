"""exercise spine loads

exercises.spine_loads: how an exercise loads the lower back (vocab spine_loads: flexionLoaded, rotation, axialLoad,
extensionLoaded), [] when none. Recovery mode's back limits (noBending, noTwisting, …) match on it.

Revision ID: f596dbed2f1c
Revises: 63d2484dbecc
Create Date: 2026-11-21 10:46:22.844226

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f596dbed2f1c'
down_revision: Union[str, Sequence[str], None] = '63d2484dbecc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('exercises', schema=None) as batch_op:
        batch_op.add_column(sa.Column('spine_loads', sa.JSON(), server_default='[]', nullable=False))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('exercises', schema=None) as batch_op:
        batch_op.drop_column('spine_loads')
