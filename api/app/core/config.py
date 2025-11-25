"""
Configuration management for ClearCare Platform API.
Loads settings from environment variables with validation.
"""
from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # Application
    APP_NAME: str = "ClearCare Platform API"
    DEBUG: bool = False
    SECRET_KEY: str
    SCHEMA_VERSION: str = "initial"
    DEFAULT_ROLE: str = "member"
    
    # Database
    DATABASE_URL: str
    DATABASE_URL_MIGRATIONS: str = ""  # Optional: dedicated owner connection for migrations
    DB_APP_ROLE: str = "app_role"
    DB_OWNER_ROLE: str = "app_owner"
    
    # Auth Provider
    AUTH_PROVIDER: str = "auth0"  # auth0 | mock
    
    # Auth0
    AUTH0_DOMAIN: str
    AUTH0_AUDIENCE: str
    AUTH0_ALGORITHMS: List[str] = ["RS256"]
    AUTH0_ISSUER: str = ""  # Computed from domain if empty
    AUTH0_ISSUER_BASE_URL: str = ""  # Optional: full issuer URL
    AUTH0_CLIENT_ID: str = ""  # Optional: for frontend
    AUTH0_CLIENT_SECRET: str = ""  # Optional: for backend
    AUTH_BYPASS_DEV: bool = False  # Optional: bypass auth in dev mode
    DEV_BYPASS_AUTH: str = "true"  # Optional: bypass auth for development
    DEV_RELAX_TENANTS_RLS: bool = True
    
    # Storage Provider
    S3_PROVIDER: str = "MINIO"  # MINIO for dev, AWS for prod
    
    # AWS S3 (when S3_PROVIDER=AWS)
    S3_ACCESS_KEY: str = ""
    S3_SECRET_KEY: str = ""
    S3_REGION: str = "us-east-1"
    S3_BUCKET: str = ""
    S3_KMS_KEY_ID: str = ""  # Optional KMS encryption
    S3_PRESIGNED_URL_EXPIRY: int = 3600  # 1 hour
    S3_CORS_ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    
    # Legacy field names for backward compatibility
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""
    AWS_DEFAULT_REGION: str = "us-east-1"
    
    # MinIO (when S3_PROVIDER=MINIO)
    MINIO_ENDPOINT: str = "http://localhost:9000"
    MINIO_ACCESS_KEY: str = "minioadmin"
    MINIO_SECRET_KEY: str = "minioadmin"
    MINIO_BUCKET: str = "clearcare-uploads"
    
    # CORS
    CORS_ALLOWED_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"
    
    # Upload limits
    MAX_UPLOAD_SIZE_MB: int = 50
    ALLOWED_FILE_TYPES: List[str] = [".csv", ".json", ".xlsx", ".xls"]
    
    class Config:
        env_file = ".env"
        case_sensitive = True
    
    @property
    def cors_origins(self) -> List[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]
    
    @property
    def auth0_issuer_url(self) -> str:
        """Build Auth0 issuer URL."""
        return self.AUTH0_ISSUER or f"https://{self.AUTH0_DOMAIN}/"
    
    @property
    def max_upload_bytes(self) -> int:
        """Convert MB to bytes."""
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    
    @property
    def is_aws_s3(self) -> bool:
        """Check if using AWS S3."""
        return self.S3_PROVIDER.upper() == "AWS"
    
    @property
    def is_minio(self) -> bool:
        """Check if using MinIO."""
        return self.S3_PROVIDER.upper() == "MINIO"
    
    @property
    def storage_bucket(self) -> str:
        """Get the appropriate bucket name based on provider."""
        if self.is_aws_s3:
            return self.S3_BUCKET
        else:
            return self.MINIO_BUCKET
    
    @property
    def is_auth0_provider(self) -> bool:
        """Check if using Auth0 provider."""
        return self.AUTH_PROVIDER.lower() == "auth0"
    
    @property
    def is_mock_provider(self) -> bool:
        """Check if using mock provider."""
        return self.AUTH_PROVIDER.lower() == "mock"
    
    @property
    def s3_region(self) -> str:
        """Get S3 region, preferring S3_REGION over AWS_DEFAULT_REGION."""
        return self.S3_REGION or self.AWS_DEFAULT_REGION
    
    @property
    def s3_cors_origins(self) -> List[str]:
        """Parse S3 CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.S3_CORS_ALLOWED_ORIGINS.split(",") if origin.strip()]


# Global settings instance
settings = Settings()

