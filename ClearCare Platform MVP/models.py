## models.py

from sqlalchemy import Column, Integer, String
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from werkzeug.security import generate_password_hash, check_password_hash

Base = declarative_base()

class Tenant(Base):
    """Represents a tenant in the multi-tenant architecture."""
    
    __tablename__ = 'tenants'
    
    id: int = Column(Integer, primary_key=True)
    name: str = Column(String(100), nullable=False)
    url: str = Column(String(200), nullable=False)
    s3_bucket: str = Column(String(100), nullable=False)

    def __init__(self, id: int, name: str, url: str, s3_bucket: str) -> None:
        """Initializes a Tenant instance."""
        self.id = id
        self.name = name
        self.url = url
        self.s3_bucket = s3_bucket


class User(Base):
    """Represents a user in the application."""
    
    __tablename__ = 'users'
    
    id: int = Column(Integer, primary_key=True)
    username: str = Column(String(100), unique=True, nullable=False)
    password_hash: str = Column(String(128), nullable=False)

    def __init__(self, id: int, username: str, password_hash: str) -> None:
        """Initializes a User instance."""
        self.id = id
        self.username = username
        self.password_hash = password_hash

    def set_password(self, password: str) -> None:
        """Sets the password for the user by hashing it."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        """Checks if the provided password matches the stored password hash."""
        return check_password_hash(self.password_hash, password)
