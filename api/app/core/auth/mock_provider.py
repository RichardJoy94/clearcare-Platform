"""
Mock authentication provider for testing and development.
Generates deterministic mock tokens and user data.
"""
import os
import time
import hashlib
from typing import Dict, Any, Optional
from fastapi import HTTPException, status

from .base import AuthProvider
from ..config import settings


class MockProvider(AuthProvider):
    """Mock authentication provider for testing."""
    
    def __init__(self):
        # Mock users from environment variables
        self.mock_users = self._load_mock_users()
        self.token_cache: Dict[str, Dict[str, Any]] = {}
    
    def _load_mock_users(self) -> Dict[str, Dict[str, Any]]:
        """Load mock users from environment variables."""
        users = {}
        
        # Default mock users
        default_users = {
            "admin": {
                "sub": "mock|admin",
                "email": "admin@clearcare.io",
                "name": "Admin User",
                "https://clearcare.io/role": "admin",
                "https://clearcare.io/tenant_id": "f8bdeae0-e18f-4d6e-ab18-b18159401fbe"
            },
            "member": {
                "sub": "mock|member",
                "email": "member@clearcare.io", 
                "name": "Member User",
                "https://clearcare.io/role": "member",
                "https://clearcare.io/tenant_id": "f8bdeae0-e18f-4d6e-ab18-b18159401fbe"
            }
        }
        
        # Load from environment if available
        mock_users_env = os.getenv("MOCK_USERS", "")
        if mock_users_env:
            try:
                import json
                users = json.loads(mock_users_env)
            except (json.JSONDecodeError, ValueError):
                users = default_users
        else:
            users = default_users
        
        return users
    
    def _generate_mock_token(self, user_key: str) -> str:
        """Generate a deterministic mock token."""
        timestamp = str(int(time.time()))
        token_data = f"mock-token-{user_key}-{timestamp}"
        token_hash = hashlib.sha256(token_data.encode()).hexdigest()[:32]
        return f"mock.{token_hash}.{timestamp}"
    
    def _parse_mock_token(self, token: str) -> Optional[str]:
        """Parse mock token to extract user key."""
        if not token.startswith("mock."):
            return None
        
        try:
            parts = token.split(".")
            if len(parts) != 3:
                return None
            
            # For testing, accept any properly formatted mock token
            # Cache the token for future use
            self.token_cache[token] = {
                "user_key": "admin",
                "created_at": time.time()
            }
            return "admin"  # Default to admin for testing
        except (ValueError, IndexError):
            return None
    
    async def verify_token(self, token: str) -> Dict[str, Any]:
        """
        Verify mock token and return payload.
        
        Args:
            token: Mock token string
            
        Returns:
            Decoded token payload
            
        Raises:
            HTTPException: If token is invalid
        """
        user_key = self._parse_mock_token(token)
        if not user_key or user_key not in self.mock_users:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid mock token",
                headers={"WWW-Authenticate": "Bearer"},
            )
        
        # Cache the token for future use
        self.token_cache[token] = self.mock_users[user_key].copy()
        
        return self.mock_users[user_key].copy()
    
    async def get_user_info(self, token: str) -> Dict[str, Any]:
        """
        Get user information from token.
        
        Args:
            token: Mock token string
            
        Returns:
            User information dictionary
        """
        return await self.verify_token(token)
    
    def extract_tenant_id(self, payload: Dict[str, Any]) -> Optional[str]:
        """
        Extract tenant_id from token payload.
        
        Args:
            payload: Decoded token payload
            
        Returns:
            Tenant ID string or None if not found
        """
        return payload.get("https://clearcare.io/tenant_id")
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """
        Refresh an access token using refresh token.
        For mock provider, this just returns a new token.
        
        Args:
            refresh_token: Refresh token string
            
        Returns:
            New token information
        """
        # For mock provider, we can generate a new token
        # In practice, you might want to validate the refresh token
        user_key = self._parse_mock_token(refresh_token)
        if not user_key or user_key not in self.mock_users:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid refresh token"
            )
        
        new_token = self._generate_mock_token(user_key)
        return {
            "access_token": new_token,
            "token_type": "Bearer",
            "expires_in": 3600
        }
    
    async def revoke_token(self, token: str) -> bool:
        """
        Revoke a token (logout).
        For mock provider, this removes from cache.
        
        Args:
            token: Token to revoke
            
        Returns:
            True if successful, False otherwise
        """
        if token in self.token_cache:
            del self.token_cache[token]
        return True
    
    def create_mock_token(self, user_key: str = "admin") -> str:
        """
        Create a mock token for a specific user.
        Useful for testing.
        
        Args:
            user_key: Key of the mock user to create token for
            
        Returns:
            Mock token string
        """
        if user_key not in self.mock_users:
            raise ValueError(f"Unknown mock user: {user_key}")
        
        return self._generate_mock_token(user_key)
    
    def get_available_users(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all available mock users.
        
        Returns:
            Dictionary of available mock users
        """
        return self.mock_users.copy()
