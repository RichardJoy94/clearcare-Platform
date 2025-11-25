"""
Auth0 authentication provider implementation.
Handles JWT verification, JWKS caching, and user management.
"""
from typing import Dict, Any, Optional
import httpx
from functools import lru_cache
import time
from fastapi import HTTPException, status
from jose import jwt, JWTError

from .base import AuthProvider
from ..config import settings


class Auth0Provider(AuthProvider):
    """Auth0 authentication provider."""
    
    def __init__(self):
        self._jwks_cache: Dict[str, Any] = {}
        self._jwks_cache_time: float = 0
        self.jwks_cache_ttl = 3600  # 1 hour
    
    async def get_jwks(self) -> Dict[str, Any]:
        """
        Fetch JWKS from Auth0 with caching.
        On kid mismatch, cache is invalidated and refetched.
        """
        current_time = time.time()
        
        # Return cached JWKS if still valid
        if self._jwks_cache and (current_time - self._jwks_cache_time < self.jwks_cache_ttl):
            return self._jwks_cache
        
        # Check if Auth0_DOMAIN is properly configured
        if not settings.AUTH0_DOMAIN or settings.AUTH0_DOMAIN in ["localhost", "dev-placeholder"]:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Auth0 domain not configured for development. Use X-Tenant-Id header instead.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Fetch fresh JWKS
        jwks_url = f"https://{settings.AUTH0_DOMAIN}/.well-known/jwks.json"
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(jwks_url, timeout=10.0)
                response.raise_for_status()
                jwks_data = response.json()
        except httpx.ConnectError as e:
            # DNS or connection errors
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Cannot connect to Auth0. Check AUTH0_DOMAIN (currently: {settings.AUTH0_DOMAIN}). Error: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Failed to fetch JWKS from Auth0: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except Exception as e:
            # Catch-all for other errors (DNS resolution, etc.)
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"Auth0 service error. Domain: {settings.AUTH0_DOMAIN}, Error: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Cache the result
        self._jwks_cache = jwks_data
        self._jwks_cache_time = current_time
        
        return jwks_data
    
    def invalidate_jwks_cache(self):
        """Force JWKS cache refresh (useful on kid mismatch)."""
        self._jwks_cache = {}
        self._jwks_cache_time = 0
    
    async def verify_token(self, token: str) -> Dict[str, Any]:
        """
        Verify JWT token using Auth0 JWKS.
        
        Args:
            token: JWT token string
            
        Returns:
            Decoded token payload
            
        Raises:
            HTTPException: If token is invalid
        """
        try:
            # Get JWKS
            jwks = await self.get_jwks()
            
            # Decode and verify
            payload = jwt.decode(
                token,
                jwks,
                algorithms=settings.AUTH0_ALGORITHMS,
                audience=settings.AUTH0_AUDIENCE,
                issuer=settings.auth0_issuer_url,
            )
            
            return payload
            
        except JWTError as e:
            error_str = str(e)
            
            # If kid not found and we haven't retried yet, invalidate cache and retry
            if "kid" in error_str.lower():
                self.invalidate_jwks_cache()
                try:
                    jwks = await self.get_jwks()
                    payload = jwt.decode(
                        token,
                        jwks,
                        algorithms=settings.AUTH0_ALGORITHMS,
                        audience=settings.AUTH0_AUDIENCE,
                        issuer=settings.auth0_issuer_url,
                    )
                    return payload
                except JWTError:
                    pass  # Fall through to original error
            
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid authentication credentials: {error_str}",
                headers={"WWW-Authenticate": "Bearer"},
            )
    
    async def get_user_info(self, token: str) -> Dict[str, Any]:
        """
        Get user information from token.
        
        Args:
            token: JWT token string
            
        Returns:
            User information dictionary
        """
        payload = await self.verify_token(token)
        return payload
    
    def extract_tenant_id(self, payload: Dict[str, Any]) -> Optional[str]:
        """
        Extract tenant_id from JWT custom claim or Auth0 organization.
        
        Priority:
        1. Custom claim: https://clearcare.io/tenant_id
        2. Auth0 org_id
        3. None
        """
        # Try custom claim
        tenant_id = payload.get("https://clearcare.io/tenant_id")
        if tenant_id:
            return str(tenant_id)
        
        # Try Auth0 organization ID
        org_id = payload.get("org_id")
        if org_id:
            return str(org_id)
        
        return None
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """
        Refresh an access token using refresh token.
        
        Args:
            refresh_token: Refresh token string
            
        Returns:
            New token information
            
        Raises:
            HTTPException: If refresh fails
        """
        if not settings.AUTH0_CLIENT_ID or not settings.AUTH0_CLIENT_SECRET:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="Token refresh not configured. Missing AUTH0_CLIENT_ID or AUTH0_CLIENT_SECRET"
            )
        
        token_url = f"https://{settings.AUTH0_DOMAIN}/oauth/token"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    token_url,
                    json={
                        "grant_type": "refresh_token",
                        "client_id": settings.AUTH0_CLIENT_ID,
                        "client_secret": settings.AUTH0_CLIENT_SECRET,
                        "refresh_token": refresh_token,
                    },
                    timeout=10.0
                )
                response.raise_for_status()
                return response.json()
        except httpx.HTTPError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Token refresh failed: {str(e)}"
            )
    
    async def revoke_token(self, token: str) -> bool:
        """
        Revoke a token (logout).
        
        Args:
            token: Token to revoke
            
        Returns:
            True if successful, False otherwise
        """
        if not settings.AUTH0_CLIENT_ID or not settings.AUTH0_CLIENT_SECRET:
            # If not configured, consider it successful (no-op)
            return True
        
        revoke_url = f"https://{settings.AUTH0_DOMAIN}/oauth/revoke"
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    revoke_url,
                    json={
                        "client_id": settings.AUTH0_CLIENT_ID,
                        "client_secret": settings.AUTH0_CLIENT_SECRET,
                        "token": token,
                    },
                    timeout=10.0
                )
                return response.status_code == 200
        except httpx.HTTPError:
            return False
