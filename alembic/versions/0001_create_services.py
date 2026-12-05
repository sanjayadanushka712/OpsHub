"""create services table

Revision ID: 0001
Revises:
Create Date: 2026-12-05

"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Idempotent so it can also be applied to an existing services table.
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS services (
            id SERIAL PRIMARY KEY,
            name VARCHAR NOT NULL UNIQUE,
            url TEXT NOT NULL,
            status VARCHAR NOT NULL DEFAULT 'unknown',
            created_at TIMESTAMPTZ DEFAULT now()
        )
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'services_status_check'
                  AND conrelid = 'services'::regclass
            ) THEN
                ALTER TABLE services
                    ADD CONSTRAINT services_status_check
                    CHECK (status IN ('unknown', 'active', 'offline'));
            END IF;
        END
        $$;
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE IF EXISTS services")
