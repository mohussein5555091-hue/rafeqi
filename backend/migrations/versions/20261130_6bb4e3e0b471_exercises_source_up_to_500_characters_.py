"""exercises.source up to 500 characters (PostgreSQL refused the longer book sources)

Revision ID: 6bb4e3e0b471
Revises: 3998b2be8dad
Create Date: 2026-11-30 00:46:43.962887

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6bb4e3e0b471'
down_revision: Union[str, Sequence[str], None] = '3998b2be8dad'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table('exercises', schema=None) as batch_op:
        batch_op.alter_column('source',
               existing_type=sa.VARCHAR(length=200),
               type_=sa.String(length=500),
               existing_nullable=False)



def downgrade() -> None:
    """Downgrade schema. The longer book sources are cut to 200 characters first (PostgreSQL refuses to shrink the column
    over them); `npm run db:seed` writes them again in full after the next upgrade."""
    op.execute("UPDATE exercises SET source = substr(source, 1, 200) WHERE length(source) > 200")
    with op.batch_alter_table('exercises', schema=None) as batch_op:
        batch_op.alter_column('source',
               existing_type=sa.String(length=500),
               type_=sa.VARCHAR(length=200),
               existing_nullable=False)

