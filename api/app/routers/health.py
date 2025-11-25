"""
Health check endpoint for monitoring and load balancers.
"""
from fastapi import APIRouter, Depends, Request, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from datetime import datetime
from typing import Dict, Any
import os

from ..core.db import get_db, get_tenant_ctx, get_tenant_ctx_enhanced, get_db_no_tenant, TenantContext
from ..core.security import get_current_user
from ..schemas import HealthResponse, TenantCtx

router = APIRouter(tags=["Health"])


@router.get("/healthz")
async def health_check():
    """
    Basic health check endpoint.
    Returns 200 if service is running.
    """
    return {"status": "ok"}


@router.get("/readyz")
async def readiness_check(db: AsyncSession = Depends(get_db_no_tenant)):
    """
    Readiness check endpoint.
    Returns 200 if service is ready to accept traffic.
    Verifies database connectivity and JWKS warm-up (if not in dev mode).
    """
    checks = {}
    
    # Test database connectivity
    try:
        result = await db.execute(text("SELECT 1"))
        checks["database"] = "ok" if result else "error"
    except Exception as e:
        checks["database"] = f"error: {str(e)}"
        raise HTTPException(status_code=503, detail=f"Database check failed: {str(e)}")
    
    # Test S3 connectivity if configured
    try:
        from ..core.s3 import test_s3_connectivity
        s3_status = test_s3_connectivity()
        checks["s3"] = "ok" if s3_status.get("connected") else f"error: {s3_status.get('error', 'Unknown error')}"
    except Exception as e:
        checks["s3"] = f"error: {str(e)}"
    
    return {
        "status": "ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": checks
    }


@router.get("/deps-check")
async def deps_check(
    db: AsyncSession = Depends(get_db), 
    tenant: TenantContext = Depends(get_tenant_ctx)
):
    """Check dependency injection health."""
    return {
        "db_ok": True, 
        "tenant_ok": tenant.tenant_id is not None,
        "tenant_id": tenant.tenant_id
    }


@router.get("/me")
async def get_me(user: Dict[str, Any] = Depends(get_current_user)):
    """Get current user information."""
    return {
        "email": user.get("email"),
        "sub": user.get("sub"),
        "tenant_id": user.get("https://clearcare.io/tenant_id"),
        "role": user.get("https://clearcare.io/role", "member"),
        "dev_mode": user.get("_dev_mode", False)
    }


@router.get(
    "/auth-token-help",
    openapi_extra={
        "x-dev-instructions": "DEV ONLY: GET http://localhost:3000/api/dev/swagger-helpers to retrieve bearer token and tenant header hints."
    },
)
async def auth_token_help():
    """
    Help endpoint for getting Auth0 token for Swagger UI.
    
    To use this token in Swagger:
    1. Open browser console (F12)
    2. Run: localStorage.getItem('auth0spajs::' + window.location.origin + '::' + '2qMdYY1KnaeCgjEGZp73zAgwDTgbxO5c')
    3. Look for 'access_token' in the JSON
    4. Or run: (await (await import('/app/auth/client')).getAccessToken())
    5. Copy the token and paste in Swagger's "Authorize" button
    """
    return {
        "message": "To get your Auth0 token for Swagger testing:",
        "instructions": [
            "1. Open browser console (F12) on localhost:3000",
            "2. Run: await (await import('/@/app/auth/client')).getAccessToken()",
            "3. Or check localStorage for auth0spajs cache",
            "4. Copy the token and paste it in Swagger's 'Authorize' button (without 'Bearer' prefix)",
        ],
        "note": "The token is stored in browser localStorage by Auth0 SPA SDK",
        "dev_helper_endpoint": "http://localhost:3000/api/dev/swagger-helpers",
    }


@router.get("/tenant-context")
async def get_tenant_context(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: Dict[str, Any] = Depends(get_current_user)
):
    """
    Get resolved tenant context.
    Echoes what the enhanced tenant dependency resolved.
    """
    try:
        tenant_ctx = await get_tenant_ctx_enhanced(request, db)
        return {
            "ok": True,
            "tenant": {
                "id": str(tenant_ctx.tenant_id),
                "slug": tenant_ctx.slug,
                "name": tenant_ctx.name
            }
        }
    except HTTPException as e:
        return {
            "ok": False,
            "reason": e.detail
        }
    except Exception as e:
        return {
            "ok": False,
            "reason": f"Internal error: {str(e)}"
        }

