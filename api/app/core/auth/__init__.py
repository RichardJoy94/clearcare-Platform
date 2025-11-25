"""
Authentication provider modules.
Supports Auth0 and mock providers via factory pattern.
"""
from .base import AuthProvider
from .factory import get_auth_provider

__all__ = ["AuthProvider", "get_auth_provider"]
