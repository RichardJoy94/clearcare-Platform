"""Add UUID defaults to existing tables

Revision ID: 20251016_uuid_defaults
Revises: 003_performance_indexes
Create Date: 2025-10-16 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '20251016_uuid_defaults'
down_revision: Union[str, None] = '003'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Ensure default for tenants.id
    op.execute("ALTER TABLE tenants ALTER COLUMN id SET DEFAULT gen_random_uuid();")
    
    # Ensure default for users.id
    op.execute("ALTER TABLE users ALTER COLUMN id SET DEFAULT gen_random_uuid();")
    
    # Ensure default for validations.id
    op.execute("ALTER TABLE validations ALTER COLUMN id SET DEFAULT gen_random_uuid();")
    
    # Ensure default for files.id
    op.execute("ALTER TABLE files ALTER COLUMN id SET DEFAULT gen_random_uuid();")
    
    # Ensure default for audit_logs.id
    op.execute("ALTER TABLE audit_logs ALTER COLUMN id SET DEFAULT gen_random_uuid();")


def downgrade() -> None:
    op.execute("ALTER TABLE tenants ALTER COLUMN id DROP DEFAULT;")
    op.execute("ALTER TABLE users ALTER COLUMN id DROP DEFAULT;")
    op.execute("ALTER TABLE validations ALTER COLUMN id DROP DEFAULT;")
    op.execute("ALTER TABLE files ALTER COLUMN id DROP DEFAULT;")
    op.execute("ALTER TABLE audit_logs ALTER COLUMN id DROP DEFAULT;")
