"""Tenant-focused runs listing endpoints."""

import logging
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.db import get_db
from ..core.logging import log_exception
from ..core.security import require_admin_user
from ..services.runs_service import list_recent_runs

router = APIRouter(prefix="/runs", tags=["Runs"])
logger = logging.getLogger(__name__)


@router.get("")
async def get_runs(
    response: Response,
    x_tenant_id: str | None = Header(default=None, alias="X-Tenant-Id"),
    page: int = Query(1, ge=1),
    page_size: int = Query(5, ge=1, le=50),
    user: dict = Depends(require_admin_user),
    session: AsyncSession = Depends(get_db),
):
    """List recent runs for a tenant; requires X-Tenant-Id and admin bearer token."""
    if not x_tenant_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="X-Tenant-Id header is required",
        )

    try:
        tenant_uuid = UUID(x_tenant_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid X-Tenant-Id format",
        ) from exc

    limit = page_size
    offset = (page - 1) * page_size

    try:
        runs, total = await list_recent_runs(session, tenant_uuid, limit, offset)
    except Exception as exc:  # pragma: no cover - defensive logging
        log_exception(
            logger,
            "Failed to list runs",
            extra={"action": "GET /runs", "tenant_id": x_tenant_id},
            exc=exc,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list runs",
        ) from exc

    response.headers["Access-Control-Expose-Headers"] = "X-Total-Count"
    response.headers["X-Total-Count"] = str(total)

    items = [
        {
            "id": str(run.id),
            "tenant_id": str(run.tenant_id),
            "status": run.status,
            "filename": run.filename,
            "created_at": run.created_at.isoformat() if run.created_at else None,
            "updated_at": run.updated_at.isoformat() if run.updated_at else None,
        }
        for run in runs
    ]

    return {"items": items, "total": total}

