"""meal_logs, and on profiles: calorie_choice, calorie_doctor_ok, meal_variety, plan_seen_version, surgery_date, surgery_cleared

Revision ID: 9047dddc8a67
Revises: 7c2e91a4b6d0
Create Date: 2026-12-25 20:13:44.706477

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '9047dddc8a67'
down_revision: Union[str, Sequence[str], None] = '7c2e91a4b6d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('meal_logs',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.String(length=36), nullable=False),
    sa.Column('date', sa.Date(), nullable=False),
    sa.Column('slot', sa.String(length=10), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('ate', sa.String(length=40), nullable=False),
    sa.Column('size', sa.String(length=6), nullable=True),
    sa.Column('kcal', sa.Integer(), nullable=False),
    sa.Column('protein_g', sa.Integer(), nullable=False),
    sa.Column('carbs_g', sa.Integer(), nullable=False),
    sa.Column('fat_g', sa.Integer(), nullable=False),
    sa.Column('logged_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_meal_logs_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_meal_logs')),
    sa.UniqueConstraint('user_id', 'date', 'slot', 'position', name=op.f('uq_meal_logs_user_id_date_slot_position'))
    )
    with op.batch_alter_table('meal_logs', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_meal_logs_user_id'), ['user_id'], unique=False)

    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.add_column(sa.Column('meal_variety', sa.String(length=8), server_default='varied', nullable=False))
        batch_op.add_column(sa.Column('calorie_choice', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('calorie_doctor_ok', sa.Boolean(), server_default=sa.false(), nullable=False))
        batch_op.add_column(sa.Column('plan_seen_version', sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column('surgery_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('surgery_cleared', sa.Boolean(), server_default=sa.false(), nullable=False))



def downgrade() -> None:
    """Downgrade schema."""

    with op.batch_alter_table('profiles', schema=None) as batch_op:
        batch_op.drop_column('surgery_cleared')
        batch_op.drop_column('surgery_date')
        batch_op.drop_column('plan_seen_version')
        batch_op.drop_column('calorie_doctor_ok')
        batch_op.drop_column('calorie_choice')
        batch_op.drop_column('meal_variety')

    with op.batch_alter_table('meal_logs', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_meal_logs_user_id'))

    op.drop_table('meal_logs')
