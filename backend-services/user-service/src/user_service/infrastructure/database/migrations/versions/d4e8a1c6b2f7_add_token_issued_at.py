"""add token_issued_at to users

Revision ID: d4e8a1c6b2f7
Revises: b7c1e4a9d2f3
Create Date: 2026-12-28 20:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'd4e8a1c6b2f7'
down_revision: Union[str, Sequence[str], None] = 'b7c1e4a9d2f3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Store when the current email verification token was issued."""
    op.add_column(
        'users',
        sa.Column(
            'token_issued_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=True,
        ),
    )
    op.execute('UPDATE users SET token_issued_at = created_at')
    op.alter_column(
        'users',
        'token_issued_at',
        nullable=False,
        server_default=sa.text('now()'),
    )


def downgrade() -> None:
    op.drop_column('users', 'token_issued_at')
