"""
Authentication security module using provider pattern.
Supports Auth0 and mock providers via factory.
"""
import logging
from dataclasses import dataclass
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional, Dict, Any, Iterable

from .config import settings
from .auth.factory import get_provider

security = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)


@dataclass
class DevUser(dict):
    email: str
    role: str
    tenant_id: Optional[str]
    dev_mode: bool = True

    def __post_init__(self) -> None:
        payload: Dict[str, Any] = {
            "sub": "dev|bypass",
            "email": self.email,
            "https://clearcare.io/role": self.role,
        }
        if self.tenant_id:
            payload["https://clearcare.io/tenant_id"] = self.tenant_id
        if self.dev_mode:
            payload["_dev_mode"] = True
        super().__init__(payload)


async def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Dict[str, Any]:
    """
    FastAPI dependency to extract and validate current user from JWT.
    
    Uses the configured auth provider (Auth0 or Mock) to verify tokens.
    
    Returns:
        User payload with 'sub', 'email', and optional tenant info
    """
    # Get the configured auth provider
    provider = get_provider()
    
    # Require authorization in production or if not using mock provider
    if not credentials and not settings.is_mock_provider:
        if settings.DEBUG and _is_truthy(settings.DEV_BYPASS_AUTH):
            logger.warning(
                "DEV_BYPASS_AUTH enabled - allowing unauthenticated request",
            )
            return {
                "sub": "dev|bypass",
                "email": "dev-bypass@clearcare.local",
                "https://clearcare.io/role": "admin",
                "_dev_mode": True,
            }
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # For mock provider, allow X-Tenant-Id header as fallback
    if settings.is_mock_provider and not credentials:
        tenant_id = request.headers.get("X-Tenant-Id")
        if tenant_id:
            # Create a mock user for dev mode
            return {
                "sub": "dev|user123",
                "email": "dev@local",
                "https://clearcare.io/role": "admin",
                "https://clearcare.io/tenant_id": tenant_id,
                "_dev_mode": True,
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authentication credentials or X-Tenant-Id header",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    # Verify token using the configured provider
    token = credentials.credentials
    
    try:
        payload = await provider.verify_token(token)
        return payload
    except HTTPException as e:
        # If it's an Auth0 configuration issue and we're in debug mode, 
        # provide a more helpful error message
        if settings.DEBUG and str(e).find("Auth0 domain not configured") != -1:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Auth0 not configured for development. Clear Authorization header or add X-Tenant-Id header.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        raise
    except Exception as e:
        # Catch any other exceptions and return proper 401
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Authentication failed: {str(e)}",
            headers={"WWW-Authenticate": "Bearer"},
        )


def _is_truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _normalize_list(value: Any) -> Iterable[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [part.strip() for part in value.split() if part.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def has_admin_privileges(user: Optional[Dict[str, Any]]) -> bool:
    if _is_truthy(settings.DEV_BYPASS_AUTH):
        return True
    if not user:
        return False

    if user.get("_dev_mode"):
        return True

    primary_role = (
        user.get("https://clearcare.io/role")
        or user.get("role")
        or settings.DEFAULT_ROLE
    )
    if isinstance(primary_role, str) and primary_role.lower() == "admin":
        return True

    roles_claim = (
        user.get("https://clearcare.io/roles")
        or user.get("roles")
        or []
    )
    for role in _normalize_list(roles_claim):
        if role.lower() == "admin":
            return True

    permissions_claim = (
        user.get("https://clearcare.io/permissions")
        or user.get("permissions")
        or []
    )
    for permission in _normalize_list(permissions_claim):
        if permission.lower() == "tenants:manage":
            return True

    return False


def require_admin_user(
    request: Request,
    user: Dict[str, Any] = Depends(get_current_user),
) -> Dict[str, Any]:
    if has_admin_privileges(user):
        return user

    logger.warning(
        "Admin access required",
        extra={
            "extra_fields": {
                "user": get_user_logging_context(user, request),
                "reason": "admin_guard_failed",
            }
        },
    )
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Admin access required to manage tenants.",
    )


def requires_role(*allowed_roles: str):
    """
    Dependency factory for role-based access control.
    
    Usage:
        @router.post("/admin/tenants")
        async def create_tenant(user=Depends(requires_role("admin"))):
            ...
    """
    async def role_checker(
        user: Dict[str, Any] = Depends(get_current_user)
    ) -> Dict[str, Any]:
        if has_admin_privileges(user):
            return user

        # Extract role from custom claim or default to "member"
        user_role = (
            user.get("https://clearcare.io/role")
            or user.get("role")
            or settings.DEFAULT_ROLE
        )
        
        # Dev mode users have all permissions
        if user.get("_dev_mode"):
            return user
        
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Insufficient permissions. Required roles: {allowed_roles}",
            )
        
        return user
    
    return role_checker


def get_tenant_id_dependency():
    """Factory function to create tenant_id dependency with Request injection."""
    async def _get_tenant_id(
        request: Request,
        user: Dict[str, Any] = Depends(get_current_user)
    ) -> str:
        """
        Extract tenant_id from authenticated user or X-Tenant-Id header.
        
        Priority:
        1. X-Tenant-Id header (fallback for SPAs where tenant is selected in UI)
        2. Custom claim in JWT token
        3. Raises 403 if tenant_id is not present in either
        """
        provider = get_provider()
        
        # First try to get from token
        tenant_id = provider.extract_tenant_id(user)
        tenant_source = None
        
        # If not in token, check X-Tenant-Id header (common for SPAs)
        if not tenant_id:
            header_tenant = request.headers.get("X-Tenant-Id")
            if header_tenant:
                # Validate it's a UUID format
                try:
                    from uuid import UUID
                    UUID(header_tenant)  # Validate format
                    tenant_id = header_tenant
                    tenant_source = "header"
                except ValueError:
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail=f"Invalid X-Tenant-Id format: {header_tenant}",
                    )
            else:
                slug_header = request.headers.get("x-tenant-slug")
                if slug_header:
                    logger.info(
                        "Tenant slug supplied without tenant ID",
                        extra={"tenant_source": "slug_header", "tenant_slug": slug_header},
                    )
        
        if tenant_id and tenant_source is None:
            tenant_source = "claim"
        
        if tenant_id and tenant_source:
            logger.info(
                "Tenant context resolved",
                extra={"tenant_source": tenant_source, "tenant_id": tenant_id},
            )
        
        # If still not found, raise 403
        if not tenant_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tenant context found. Provide X-Tenant-Id header or ensure token includes tenant_id claim.",
            )
        
        return tenant_id
    
    return _get_tenant_id


# For backward compatibility, keep the old function name
get_tenant_id_from_user = get_tenant_id_dependency()


def get_user_logging_context(
    user: Optional[Dict[str, Any]],
    request: Optional[Request] = None,
) -> Dict[str, Any]:
    """Extract logging-friendly context from the user payload and request."""
    if not user:
        return {}

    role = (
        user.get("https://clearcare.io/role")
        or user.get("role")
        or settings.DEFAULT_ROLE
    )
    permissions = (
        user.get("https://clearcare.io/permissions")
        or user.get("permissions")
        or []
    )
    scope = user.get("scope")

    context: Dict[str, Any] = {
        "sub": user.get("sub"),
        "email": user.get("email"),
        "role": role,
        "permissions": permissions,
        "tenant_id": user.get("https://clearcare.io/tenant_id"),
        "dev_mode": user.get("_dev_mode", False),
        "aud": user.get("aud") or user.get("audience"),
    }

    if scope:
        context["scope"] = scope
        context["scopes"] = [token.strip() for token in scope.split() if token.strip()]

    if request is not None:
        context["tenant_header"] = request.headers.get("X-Tenant-Id")
        context["tenant_slug_header"] = request.headers.get("x-tenant-slug")

    return context


async def refresh_user_token(refresh_token: str) -> Dict[str, Any]:
    """
    Refresh a user's access token.
    
    Args:
        refresh_token: Refresh token string
        
    Returns:
        New token information
    """
    provider = get_provider()
    return await provider.refresh_token(refresh_token)


async def revoke_user_token(token: str) -> bool:
    """
    Revoke a user's token (logout).
    
    Args:
        token: Token to revoke
        
    Returns:
        True if successful, False otherwise
    """
    provider = get_provider()
    return await provider.revoke_token(token)