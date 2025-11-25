"""Service helpers for tenant run listings."""
from __future__ import annotations

from typing import List, Tuple
from uuid import UUID

from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import Run


async def list_recent_runs(
    session: AsyncSession,
    tenant_id: UUID,
    limit: int,
    offset: int,
) -> Tuple[List[Run], int]:
    """Fetch recent runs for a tenant with pagination."""
    query = (
        select(Run)
        .where(Run.tenant_id == tenant_id)
        .order_by(desc(Run.created_at))
        .offset(offset)
        .limit(limit)
    )
    rows_result = await session.execute(query)
    rows = rows_result.scalars().all()

    total = await session.scalar(
        select(func.count()).select_from(Run).where(Run.tenant_id == tenant_id)
    )

    return rows, total or 0

