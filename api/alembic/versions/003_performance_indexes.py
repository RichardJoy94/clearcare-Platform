"""Add performance indexes for common queries

Revision ID: 003
Revises: 002
Create Date: 2025-10-15 10:10:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '003'
down_revision: Union[str, None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Composite indexes for common query patterns
    op.create_index(
        'idx_validations_tenant_created',
        'validations',
        ['tenant_id', sa.text('created_at DESC')],
        if_not_exists=True
    )
    
    op.create_index(
        'idx_validations_tenant_status_created',
        'validations',
        ['tenant_id', 'status', sa.text('created_at DESC')],
        if_not_exists=True
    )
    
    op.create_index(
        'idx_audit_logs_tenant_created',
        'audit_logs',
        ['tenant_id', sa.text('created_at DESC')],
        if_not_exists=True
    )


def downgrade() -> None:
    op.drop_index('idx_validations_tenant_created', 'validations')
    op.drop_index('idx_validations_tenant_status_created', 'validations')
    op.drop_index('idx_audit_logs_tenant_created', 'audit_logs')

