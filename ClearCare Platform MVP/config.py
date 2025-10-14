## config.py

import os

class Config:
    """Configuration class for the Flask application."""
    
    # General settings
    SECRET_KEY: str = os.environ.get('SECRET_KEY', 'default_secret_key')
    DEBUG: bool = os.environ.get('DEBUG', 'False').lower() in ('true', '1', 't')
    
    # Database settings
    SQLALCHEMY_DATABASE_URI: str = os.environ.get('DATABASE_URL', 'sqlite:///site.db')
    SQLALCHEMY_TRACK_MODIFICATIONS: bool = False
    
    # AWS S3 settings
    S3_BUCKET: str = os.environ.get('S3_BUCKET', 'default-bucket-name')
    S3_ACCESS_KEY: str = os.environ.get('S3_ACCESS_KEY', 'your_access_key')
    S3_SECRET_KEY: str = os.environ.get('S3_SECRET_KEY', 'your_secret_key')
    
    # Flask-Login settings
    LOGIN_VIEW: str = 'auth.login'
    
    # Other settings can be added here as needed
