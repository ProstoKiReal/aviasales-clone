"""rename legacy roleenum to userroleenum

Revision ID: 8f3c1d2e4a5b
Revises: fcbe36430916
Create Date: 2026-12-21 18:45:00.000000

"""

from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "8f3c1d2e4a5b"
down_revision: Union[str, Sequence[str], None] = "fcbe36430916"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Rename the legacy enum type created by earlier versions of the initial migration."""
    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = current_schema() AND t.typname = 'roleenum'
            ) AND NOT EXISTS (
                SELECT 1
                FROM pg_type t
                JOIN pg_namespace n ON n.oid = t.typnamespace
                WHERE n.nspname = current_schema() AND t.typname = 'userroleenum'
            ) THEN
                ALTER TYPE roleenum RENAME TO userroleenum;
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    """The legacy type name is not restored: fresh databases use userroleenum from the start."""
    pass
