"""Add created_by to tenants and ensure slug uniqueness.

Revision ID: 20251109_tenants_admin_improvements
Revises: 20251030_tenant_constraints
Create Date: 2025-11-09 00:00:00.000000
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "20251109_tenant_admin"
down_revision: Union[str, None] = "20251030_merge_heads"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute('CREATE EXTENSION IF NOT EXISTS "citext";')

    with op.batch_alter_table("tenants") as batch_op:
        batch_op.add_column(
            sa.Column("created_by", sa.String(length=255), nullable=True),
        )
        batch_op.alter_column(
            "slug",
            type_=postgresql.CITEXT(),
            existing_nullable=False,
            postgresql_using="slug::citext",
        )
    op.execute(
        "UPDATE tenants SET created_by = COALESCE(created_by, 'system') WHERE created_by IS NULL"
    )
    op.execute("ALTER TABLE tenants ENABLE ROW LEVEL SECURITY")


def downgrade() -> None:
    with op.batch_alter_table("tenants") as batch_op:
        batch_op.alter_column(
            "slug",
            type_=sa.String(length=100),
            existing_nullable=False,
            postgresql_using="slug::varchar(100)",
        )
        batch_op.drop_column("created_by")
    op.execute('DROP EXTENSION IF EXISTS "citext"')

