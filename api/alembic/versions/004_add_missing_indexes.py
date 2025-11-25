"""Add missing indexes for files table and unique constraints

Revision ID: 004
Revises: 20251021_header_fields
Create Date: 2025-10-29 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '004'
down_revision: Union[str, None] = '20251021_header_fields'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add missing indexes for files table
    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_files_tenant_created ON files (tenant_id, created_at DESC)"
    )

    op.execute(
        "CREATE INDEX IF NOT EXISTS idx_files_tenant_s3_key ON files (tenant_id, s3_key)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS idx_files_tenant_created")
    op.execute("DROP INDEX IF EXISTS idx_files_tenant_s3_key")
