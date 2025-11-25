"""
Tenant resolution middleware.
Extracts tenant_id from JWT claim, X-Tenant-Id header (dev), or Host subdomain.
Sets request.state.tenant_id for downstream use.
"""
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response, JSONResponse
from typing import Callable
import re

from ..core.config import settings
from ..core.auth.factory import get_provider


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Middleware to resolve tenant_id and set it in request.state.
    
    Resolution order:
    1. JWT custom claim (if Authorization header present)
    2. X-Tenant-Id header (DEV mode only)
    3. Host subdomain mapping (if configured)
    
    The resolved tenant_id is stored in request.state.tenant_id
    for use by downstream dependencies and the RLS GUC hook.
    """
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        tenant_id = None
        
        # Skip tenant resolution for health checks
        if request.url.path in ["/healthz", "/health", "/docs", "/openapi.json"]:
            return await call_next(request)
        
        # 1. DEV MODE: Check if using mock provider and skip JWT validation
        using_mock_provider = settings.is_mock_provider
        
        if using_mock_provider:
            # Always try X-Tenant-Id header first in mock mode
            tenant_id = request.headers.get("X-Tenant-Id")
        
        # 2. Try to extract from JWT only if not using mock provider
        if not tenant_id and not using_mock_provider:
            auth_header = request.headers.get("Authorization")
            if auth_header and auth_header.startswith("Bearer "):
                token = auth_header.split(" ")[1]
                try:
                    provider = get_provider()
                    payload = await provider.verify_token(token)
                    tenant_id = provider.extract_tenant_id(payload)
                except Exception:
                    # Let the security dependency handle auth errors
                    pass
        
        # 3. Try to extract from Host subdomain
        if not tenant_id:
            host = request.headers.get("Host", "")
            tenant_id = self._extract_tenant_from_host(host)
        
        # Store tenant_id in request state
        request.state.tenant_id = tenant_id
        
        # Continue processing
        response = await call_next(request)
        return response
    
    def _extract_tenant_from_host(self, host: str) -> str | None:
        """
        Extract tenant slug from subdomain.
        
        Examples:
            hospital-a.clearcare.io -> hospital-a
            hospital-b.localhost:8000 -> hospital-b
        """
        # Remove port if present
        host = host.split(":")[0]
        
        # Pattern: {tenant}.{domain}.{tld} or {tenant}.localhost
        pattern = r"^([a-z0-9-]+)\."
        match = re.match(pattern, host)
        
        if match:
            return match.group(1)
        
        return None

