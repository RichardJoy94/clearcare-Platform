"""
Debug endpoints for tenant diagnostics.
"""
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.db import get_db
from ..core.security import get_current_user, get_user_logging_context

router = APIRouter(prefix="/__debug/tenants", tags=["Debug"])


async def _scalar_or_none(result) -> Optional[Any]:
    if result is None:
        return None
    return result.scalar()


@router.get("/status")
async def tenants_status(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    header_tenant = request.headers.get("X-Tenant-Id")
    slug_header = request.headers.get("x-tenant-slug")

    tenant_ctx = None
    db_user_context: Dict[str, Optional[str]] = {}
    rls_enabled: Optional[bool] = None
    policies: Any = []

    try:
        ctx_result = await db.execute(
            text("SELECT current_setting('app.tenant_id', true)")
        )
        tenant_ctx = ctx_result.scalar()
    except Exception:
        tenant_ctx = None

    try:
        user_result = await db.execute(text("SELECT current_user, session_user"))
        row = user_result.first()
        if row:
            db_user_context = {"current_user": row[0], "session_user": row[1]}
    except Exception:
        db_user_context = {}

    try:
        rls_result = await db.execute(
            text("SELECT relrowsecurity FROM pg_class WHERE relname = 'tenants' LIMIT 1")
        )
        rls_value = rls_result.scalar()
        rls_enabled = bool(rls_value) if rls_value is not None else None
    except Exception:
        rls_enabled = None

    try:
        policies_result = await db.execute(
            text("SELECT json_agg(p) FROM pg_policies p WHERE p.tablename = 'tenants'")
        )
        policies = policies_result.scalar() or []
    except Exception:
        policies = []

    return {
        "ok": True,
        "user": get_user_logging_context(user, request),
        "headers": {
            "X-Tenant-Id": header_tenant,
            "x-tenant-slug": slug_header,
        },
        "tenant_ctx": tenant_ctx,
        "db": {
            "current_user": db_user_context,
            "rls_enabled": rls_enabled,
            "policies": policies,
        },
    }

