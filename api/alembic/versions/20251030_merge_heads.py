"""Merge multiple heads into a single head

Revision ID: 20251030_merge_heads
Revises: 004, 20251030_tenant_constraints
Create Date: 2025-10-30 05:50:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = "20251030_merge_heads"
down_revision: Union[str, Sequence[str], None] = ("004", "20251030_tenant_constraints")
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Pure merge point; no runtime changes required.
    pass


def downgrade() -> None:
    # Downgrading across a merge point is not supported
    pass


