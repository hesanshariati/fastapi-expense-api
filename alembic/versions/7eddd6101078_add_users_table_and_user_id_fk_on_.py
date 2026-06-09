"""add users table and user_id fk on expenses

Revision ID: 7eddd6101078
Revises: f7ea70b63dfd
Create Date: 2026-06-09 10:40:18.996142

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '7eddd6101078'
down_revision: Union[str, None] = 'f7ea70b63dfd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('username', sa.String(length=50), nullable=False),
        sa.Column('hashed_password', sa.String(length=200), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('username'),
    )
    # SQLite doesn't support ALTER TABLE ADD FOREIGN KEY, so we use batch mode
    # to rebuild the expenses table with the new column and FK constraint.
    with op.batch_alter_table('expenses') as batch_op:
        batch_op.add_column(sa.Column('user_id', sa.Integer(), nullable=False, server_default='0'))
        batch_op.create_foreign_key('fk_expenses_user_id', 'users', ['user_id'], ['id'])


def downgrade() -> None:
    with op.batch_alter_table('expenses') as batch_op:
        batch_op.drop_constraint('fk_expenses_user_id', type_='foreignkey')
        batch_op.drop_column('user_id')
    op.drop_table('users')
