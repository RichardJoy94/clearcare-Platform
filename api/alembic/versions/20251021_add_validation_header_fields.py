"""Add header detection fields to validations table

Revision ID: 20251021_header_fields
Revises: 20251016_rls_fix_v2
Create Date: 2025-10-21 01:14:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '20251021_header_fields'
down_revision: Union[str, None] = '20251016_rls_fix_v2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add header detection fields to validations table
    op.add_column('validations', sa.Column('header_row', sa.Integer(), nullable=True))
    op.add_column('validations', sa.Column('headers_detected', sa.JSON(), nullable=True))
    op.add_column('validations', sa.Column('csv_profile', sa.String(length=50), nullable=True))


def downgrade() -> None:
    # Remove header detection fields from validations table
    op.drop_column('validations', 'csv_profile')
    op.drop_column('validations', 'headers_detected')
    op.drop_column('validations', 'header_row')
