"""add profiles table

Revision ID: e5a9c2d7f1b4
Revises: d4e8a1c6b2f7
Create Date: 2026-12-30 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'e5a9c2d7f1b4'
down_revision: Union[str, Sequence[str], None] = 'd4e8a1c6b2f7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create user profiles."""
    op.create_table(
        'profiles',
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('bio', sa.Text(), server_default='', nullable=False),
        sa.Column('location', sa.String(length=100), nullable=True),
        sa.Column('avatar_key', sa.String(length=512), nullable=True),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('user_id'),
    )


def downgrade() -> None:
    """Drop user profiles."""
    op.drop_table('profiles')
