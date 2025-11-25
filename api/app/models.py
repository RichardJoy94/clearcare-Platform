"""
SQLAlchemy ORM models for ClearCare Platform.
All tables have tenant_id for Row-Level Security isolation.
"""
from sqlalchemy import Column, String, DateTime, Integer, ForeignKey, Text, BigInteger, text, UniqueConstraint, Index, func
from sqlalchemy.dialects.postgresql import UUID, JSONB, CITEXT
from sqlalchemy.orm import relationship, mapped_column
from datetime import datetime
import uuid
import re

from .core.db import Base


class Tenant(Base):
    """
    Tenant model - represents a hospital or organization.
    Each tenant has isolated data via RLS.
    """
    __tablename__ = "tenants"
    
    id = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    slug = Column(CITEXT(), unique=True, nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    s3_bucket = Column(String(100), nullable=False)
    plan_tier = Column(String(50), default="basic")
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint('slug', name='uq_tenants_slug'),
        Index('idx_tenants_slug', 'slug'),
        Index('idx_tenants_name', 'name'),
    )
    
    # Relationships
    users = relationship("User", back_populates="tenant")
    validations = relationship("Validation", back_populates="tenant")
    files = relationship("File", back_populates="tenant")
    runs = relationship("Run", back_populates="tenant")
    
    @staticmethod
    def generate_slug(name: str) -> str:
        """Generate a kebab-case slug from name, ensuring uniqueness."""
        # Convert to lowercase and replace spaces/special chars with hyphens
        slug = re.sub(r'[^a-z0-9]+', '-', name.lower())
        # Remove leading/trailing hyphens
        slug = slug.strip('-')
        # Ensure it's not empty
        if not slug:
            slug = 'tenant'
        return slug
    
    def __repr__(self):
        return f"<Tenant {self.slug}>"


class User(Base):
    """
    User model - represents users within a tenant.
    Isolated by tenant_id via RLS.
    """
    __tablename__ = "users"
    
    id = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    email = Column(String(255), nullable=False)
    role = Column(String(50), default="member")  # admin, member, viewer
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    
    def __repr__(self):
        return f"<User {self.email}>"


class Validation(Base):
    """
    Validation model - represents a validation run on uploaded data.
    Stores results in JSONB for flexible schema.
    """
    __tablename__ = "validations"
    
    id = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    file_id = Column(UUID(as_uuid=True), ForeignKey("files.id"), nullable=True)
    filename = Column(String(500), nullable=False)
    status = Column(String(50), default="pending")  # pending, running, completed, failed
    summary = Column(JSONB, nullable=True)  # Validation results as JSON
    error_message = Column(Text, nullable=True)
    header_row = Column(Integer, nullable=True)  # Detected header row index (0-based)
    headers_detected = Column(JSONB, nullable=True)  # Detected headers as JSON array
    csv_profile = Column(String(50), nullable=True)  # Detected CSV profile (cms_csv_tall, etc.)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="validations")
    file = relationship("File", back_populates="validation")
    
    def __repr__(self):
        return f"<Validation {self.id} - {self.status}>"


class File(Base):
    """
    File model - represents uploaded files in S3.
    Stores metadata and S3 location.
    """
    __tablename__ = "files"
    
    id = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    s3_key = Column(String(500), nullable=False)
    s3_bucket = Column(String(100), nullable=False)
    content_type = Column(String(100), nullable=False)
    size = Column(BigInteger, nullable=False)
    original_filename = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="files")
    validation = relationship("Validation", back_populates="file", uselist=False)
    
    def __repr__(self):
        return f"<File {self.original_filename}>"


class AuditLog(Base):
    """
    Audit log model - tracks key actions for compliance.
    Isolated by tenant_id via RLS.
    """
    __tablename__ = "audit_logs"
    
    id = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    tenant_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    actor = Column(String(255), nullable=False)  # User email or sub
    action = Column(String(100), nullable=False)  # e.g., "upload.created", "validation.completed"
    resource = Column(String(500), nullable=True)  # Resource ID (file_id, run_id, etc.)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f"<AuditLog {self.action} by {self.actor}>"


class Run(Base):
    """
    Lightweight run record for dashboard recent activity.
    """
    __tablename__ = "runs"

    id = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    tenant_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status = Column(String(32), nullable=False, default="pending")
    filename = Column(String(512), nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
    )
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    tenant = relationship("Tenant", back_populates="runs")

    def __repr__(self) -> str:
        return f"<Run {self.id} status={self.status}>"

