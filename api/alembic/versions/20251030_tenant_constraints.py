"""tenants: add unique constraint and indexes

Revision ID: 20251030_tenant_constraints
Revises: 20251021_header_fields
Create Date: 2025-10-30 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = '20251030_tenant_constraints'
down_revision = '20251021_header_fields'
branch_labels = None
depends_on = None


def upgrade():
    """Add updated_at column and supporting indexes to tenants table."""

    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM information_schema.columns
                WHERE table_name = 'tenants'
                  AND column_name = 'updated_at'
            ) THEN
                ALTER TABLE tenants
                    ADD COLUMN updated_at TIMESTAMPTZ;
                UPDATE tenants
                    SET updated_at = created_at
                    WHERE updated_at IS NULL;
                ALTER TABLE tenants
                    ALTER COLUMN updated_at SET NOT NULL;
            END IF;
        END
        $$;
        """
    )

    op.execute(
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'tenants_slug_key'
            ) THEN
                ALTER TABLE tenants
                    RENAME CONSTRAINT tenants_slug_key TO uq_tenants_slug;
            ELSIF NOT EXISTS (
                SELECT 1
                FROM pg_constraint
                WHERE conname = 'uq_tenants_slug'
            ) THEN
                ALTER TABLE tenants
                    ADD CONSTRAINT uq_tenants_slug UNIQUE (slug);
            END IF;
        END
        $$;
        """
    )

    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_tenants_slug ON tenants (slug)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_tenants_name ON tenants (name)"
    )
    op.execute("ALTER TABLE tenants ENABLE ROW LEVEL SECURITY")


def downgrade():
    """Remove unique constraint and indexes from tenants table."""
    
    # Drop indexes
    try:
        op.drop_index('idx_tenants_name', table_name='tenants')
    except Exception:
        pass
    
    try:
        op.drop_index('idx_tenants_slug', table_name='tenants')
    except Exception:
        pass
    
    # Drop unique constraint
    try:
        op.drop_constraint('uq_tenants_slug', 'tenants', type_='unique')
    except Exception:
        pass
    
    # Drop updated_at column
    try:
        op.drop_column('tenants', 'updated_at')
    except Exception:
        pass
