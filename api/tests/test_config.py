"""
Tests for configuration management.
"""
import pytest
from unittest.mock import patch

from app.core.config import Settings


def test_schema_version_default():
    """Test that SCHEMA_VERSION has a default value."""
    with patch.dict('os.environ', {
        'SECRET_KEY': 'test-secret',
        'DATABASE_URL': 'postgresql://test:test@localhost/test',
        'AUTH0_DOMAIN': 'test.auth0.com',
        'AUTH0_AUDIENCE': 'test-audience',
        'S3_BUCKET': 'test-bucket'
    }):
        settings = Settings()
        assert hasattr(settings, 'SCHEMA_VERSION')
        assert settings.SCHEMA_VERSION == "initial"


def test_settings_validation():
    """Test that required settings are validated."""
    with pytest.raises(Exception):  # Should fail without required fields
        Settings()
