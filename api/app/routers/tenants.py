"""
Tenant management endpoints.
"""
import logging
import re
from typing import Optional, Dict, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import DBAPIError

from ..core.audit import audit_log, get_actor_from_user
from ..core.db import get_db
from ..core.logging import log_exception
from ..core.security import require_admin_user, get_user_logging_context
from ..services.tenants_service import TenantService, TenantConflictError
from ..schemas import (
    TenantCreate,
    TenantUpdate,
    TenantOut,
    TenantListResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tenants", tags=["Tenants"])


def _extract_conflict_column(detail: Optional[str]) -> Optional[str]:
    if not detail:
        return None
    match = re.search(r"Key \((.*?)\)=", detail)
    if match:
        return match.group(1)
    return None


def _extract_db_error_info(error: Exception) -> Dict[str, Any]:
    info: Dict[str, Any] = {"code": None, "message": str(error), "detail": None}
    if isinstance(error, DBAPIError):
        orig = getattr(error, "orig", None)
        info["code"] = getattr(orig, "pgcode", None)
        diag = getattr(orig, "diag", None)
        if diag is not None:
            info["message"] = getattr(diag, "message_primary", info["message"])
            info["detail"] = getattr(diag, "detail", None)
            constraint = getattr(diag, "constraint_name", None)
            if constraint:
                info["constraint"] = constraint
    return info


def _map_tenant_error(error: Exception, default_detail: str) -> HTTPException:
    info = _extract_db_error_info(error)
    code = (info.get("code") or "").upper()
    message = (info.get("message") or "").lower()
    detail = info.get("detail") or ""

    if code == "42501" or "permission denied" in message:
        return HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="RLS denied on tenants (missing admin or policy).",
        )

    if code == "23505":
        column = _extract_conflict_column(detail) or info.get("constraint")
        if column and "slug" in column:
            conflict_detail = "slug already exists."
        else:
            conflict_detail = "Tenant already exists."
        return HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=conflict_detail,
        )

    return HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail=f"{default_detail}. Run GET /__debug/tenants/status for diagnostics.",
    )


async def _log_tenant_db_exception(
    action: str,
    *,
    request: Request,
    user: Dict[str, Any],
    db: AsyncSession,
    error: Exception,
) -> None:
    info = _extract_db_error_info(error)

    tenant_ctx_value = None
    db_user_context: Dict[str, Any] = {}

    try:
        tenant_ctx_result = await db.execute(
            text("SELECT current_setting('app.tenant_id', true)")
        )
        tenant_ctx_value = tenant_ctx_result.scalar()
    except Exception as ctx_error:
        logger.debug("Failed to fetch tenant context: %s", ctx_error)

    try:
        db_user_result = await db.execute(
            text("SELECT current_user, session_user")
        )
        row = db_user_result.first()
        if row:
            db_user_context = {
                "current_user": row[0],
                "session_user": row[1],
            }
    except Exception as user_error:
        logger.debug("Failed to fetch database user context: %s", user_error)

    extra = {
        "action": action,
        "user": get_user_logging_context(user, request),
        "headers": {
            "X-Tenant-Id": request.headers.get("X-Tenant-Id"),
            "x-tenant-slug": request.headers.get("x-tenant-slug"),
        },
        "tenant_ctx": tenant_ctx_value,
        "db_user": db_user_context,
        "db_error": info,
    }

    log_exception(logger, f"{action} failed", request=request, extra=extra, exc=error)


@router.post("", response_model=TenantOut, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    request: Request,
    tenant_data: TenantCreate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin_user),
):
    """
    Create a new tenant (admin only).

    This endpoint does not require `X-Tenant-Id` headers; it manages tenants globally.
    """
    try:
        tenant = await TenantService.create_tenant(
            db,
            tenant_data,
            created_by=user.get("sub"),
        )

        try:
            await audit_log(
                db,
                str(tenant.id),
                get_actor_from_user(user),
                "tenant.created",
                str(tenant.id),
            )
        except Exception as audit_error:
            logger.warning(
                "Failed to create audit log for tenant creation: %s", audit_error
            )

        return tenant

    except TenantConflictError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except HTTPException:
        raise
    except Exception as error:
        await db.rollback()
        await _log_tenant_db_exception(
            "POST /tenants",
            request=request,
            user=user,
            db=db,
            error=error,
        )
        raise _map_tenant_error(error, "Failed to create tenant") from error


@router.get("", response_model=TenantListResponse)
async def list_tenants(
    request: Request,
    search: Optional[str] = Query(None, description="Search by name or slug"),
    limit: int = Query(20, ge=1, le=100, description="Number of results per page"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin_user),
):
    """
    List tenants with optional search (admin only).

    This endpoint does not require `X-Tenant-Id` headers; it manages tenants globally.
    """
    try:
        tenants, total = await TenantService.list_tenants(db, search, limit, offset)
        return TenantListResponse(items=tenants, total=total)
    except HTTPException:
        raise
    except Exception as error:
        await db.rollback()
        await _log_tenant_db_exception(
            "GET /tenants",
            request=request,
            user=user,
            db=db,
            error=error,
        )
        raise _map_tenant_error(error, "Failed to list tenants") from error


@router.get("/resolve/{identifier}", response_model=TenantOut)
async def resolve_tenant(
    identifier: str,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin_user),
):
    """
    Resolve tenant by UUID or slug (admin only).
    """
    try:
        tenant = await TenantService.resolve_identifier(db, identifier)
        return tenant
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except Exception as error:
        log_exception(
            logger,
            "Error resolving tenant",
            request=None,
            extra={"action": "GET /tenants/resolve", "identifier": identifier},
            exc=error,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resolve tenant",
        ) from error


@router.patch("/{tenant_id}", response_model=TenantOut)
async def update_tenant(
    tenant_id: UUID,
    tenant_update: TenantUpdate,
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin_user),
):
    """
    Update tenant (admin only).
    """
    try:
        tenant = await TenantService.update_tenant(db, tenant_id, tenant_update)

        try:
            await audit_log(
                db,
                str(tenant.id),
                get_actor_from_user(user),
                "tenant.updated",
                str(tenant.id),
            )
        except Exception as audit_error:
            logger.warning("Failed to create audit log for tenant update: %s", audit_error)

        return tenant

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except Exception as error:
        log_exception(
            logger,
            "Error updating tenant",
            extra={"action": "PATCH /tenants", "tenant_id": str(tenant_id)},
            exc=error,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update tenant",
        ) from error


@router.post("/seed", response_model=TenantOut)
async def seed_tenant(
    db: AsyncSession = Depends(get_db),
    user: dict = Depends(require_admin_user),
):
    """
    Create demo tenant if it doesn't exist (dev helper).
    """
    try:
        tenant = await TenantService.seed_demo_tenant(db)
        return tenant
    except Exception as error:
        log_exception(
            logger,
            "Error seeding tenant",
            extra={"action": "POST /tenants/seed"},
            exc=error,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to seed tenant",
        ) from error