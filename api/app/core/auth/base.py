"""
Base authentication provider interface.
All auth providers must implement this interface.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional


class AuthProvider(ABC):
    """Abstract base class for authentication providers."""
    
    @abstractmethod
    async def verify_token(self, token: str) -> Dict[str, Any]:
        """
        Verify and decode a JWT token.
        
        Args:
            token: JWT token string
            
        Returns:
            Decoded token payload
            
        Raises:
            HTTPException: If token is invalid
        """
        pass
    
    @abstractmethod
    async def get_user_info(self, token: str) -> Dict[str, Any]:
        """
        Get user information from token.
        
        Args:
            token: JWT token string
            
        Returns:
            User information dictionary with 'sub', 'email', etc.
        """
        pass
    
    @abstractmethod
    def extract_tenant_id(self, payload: Dict[str, Any]) -> Optional[str]:
        """
        Extract tenant ID from token payload.
        
        Args:
            payload: Decoded token payload
            
        Returns:
            Tenant ID string or None if not found
        """
        pass
    
    @abstractmethod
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
        pass
    
    @abstractmethod
    async def revoke_token(self, token: str) -> bool:
        """
        Revoke a token (logout).
        
        Args:
            token: Token to revoke
            
        Returns:
            True if successful, False otherwise
        """
        pass
