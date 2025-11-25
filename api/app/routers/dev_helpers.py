from fastapi import APIRouter, Depends, Request

from ..core.config import settings
from ..core.security import get_current_user, _is_truthy

router = APIRouter(prefix="/dev", tags=["Dev Helpers"])


@router.get("/swagger-helpers")
async def swagger_helpers(
    request: Request,
    user: dict = Depends(get_current_user),
):
    tenant_header = request.headers.get("X-Tenant-Id", "") or ""
    header_name = "X-Tenant-Id"
    auth_header = request.headers.get("Authorization") or ""

    if _is_truthy(settings.DEV_BYPASS_AUTH):
        bearer = "Bearer DEV"
        status = "DEV bypass active – using synthetic bearer token."
    else:
        bearer = auth_header
        status = "Bearer copied from incoming request." if bearer else "No bearer token detected."

    return {
        "bearer": bearer,
        "headerName": header_name,
        "tenantHeader": tenant_header,
        "dev_mode": bool(user.get("_dev_mode")),
        "user": {
            "email": user.get("email"),
            "role": user.get("https://clearcare.io/role", "member"),
        },
        "status": status,
    }


