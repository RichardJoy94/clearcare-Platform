"""
Authentication provider factory.
Returns the appropriate provider based on configuration.
"""
from typing import Optional
from .base import AuthProvider
from .auth0_provider import Auth0Provider
from .mock_provider import MockProvider
from ..config import settings


def get_auth_provider() -> AuthProvider:
    """
    Get the configured authentication provider.
    
    Returns:
        AuthProvider instance based on AUTH_PROVIDER setting
    """
    if settings.is_auth0_provider:
        return Auth0Provider()
    elif settings.is_mock_provider:
        return MockProvider()
    else:
        raise ValueError(f"Unknown auth provider: {settings.AUTH_PROVIDER}")


# Global provider instance (singleton)
_provider: Optional[AuthProvider] = None


def get_provider() -> AuthProvider:
    """
    Get the global provider instance (singleton pattern).
    
    Returns:
        Cached AuthProvider instance
    """
    global _provider
    if _provider is None:
        _provider = get_auth_provider()
    return _provider
