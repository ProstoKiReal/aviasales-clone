"""add outbox table

Revision ID: b7c1e4a9d2f3
Revises: 9c2f4e8a1b7d
Create Date: 2026-12-27 18:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = 'b7c1e4a9d2f3'
down_revision: Union[str, Sequence[str], None] = '9c2f4e8a1b7d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'outbox',
        sa.Column('id', sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column('queue', sa.String(length=255), nullable=False),
        sa.Column('payload', sa.LargeBinary(), nullable=False),
        sa.Column(
            'headers',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
        sa.Column(
            'attempts_count',
            sa.BigInteger(),
            server_default='0',
            nullable=False,
        ),
        sa.Column(
            'deliveries_count',
            sa.BigInteger(),
            server_default='0',
            nullable=False,
        ),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'next_attempt_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=False,
        ),
        sa.Column(
            'first_attempt_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column(
            'last_attempt_at',
            sa.DateTime(timezone=True),
            nullable=True,
        ),
        sa.Column('acquired_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('acquired_token', sa.UUID(), nullable=True),
        sa.Column('timer_id', sa.String(length=255), nullable=True),
        sa.CheckConstraint(
            '(acquired_token IS NULL) = (acquired_at IS NULL)',
            name='outbox_lease_ck',
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        'outbox_leased_idx',
        'outbox',
        ['queue', 'next_attempt_at', 'id'],
        postgresql_where=sa.text('acquired_token IS NOT NULL'),
    )
    op.create_index(
        'outbox_pending_idx',
        'outbox',
        ['queue', 'next_attempt_at', 'id'],
        postgresql_where=sa.text('acquired_token IS NULL'),
    )
    op.create_index(
        'outbox_timer_id_uq',
        'outbox',
        ['queue', 'timer_id'],
        unique=True,
        postgresql_where=sa.text('timer_id IS NOT NULL'),
    )


def downgrade() -> None:
    op.drop_index('outbox_timer_id_uq', table_name='outbox')
    op.drop_index('outbox_pending_idx', table_name='outbox')
    op.drop_index('outbox_leased_idx', table_name='outbox')
    op.drop_table('outbox')
