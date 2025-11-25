"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from uuid import UUID


# Tenant schemas
class TenantBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    s3_bucket: str = Field(..., min_length=1, max_length=100)
    plan_tier: str = Field(default="trial")


class TenantCreate(TenantBase):
    slug: Optional[str] = Field(None, min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")


class TenantUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    plan_tier: Optional[str] = None


class TenantOut(BaseModel):
    id: UUID
    name: str
    slug: str
    plan_tier: str
    created_at: datetime
    updated_at: datetime
    created_by: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class TenantResolve(BaseModel):
    identifier: str = Field(..., description="UUID or slug to resolve")


class TenantCtx(BaseModel):
    """Tenant context for request-scoped operations."""
    tenant_id: UUID
    slug: str
    name: str


class TenantListResponse(BaseModel):
    items: List[TenantOut]
    total: int


# Legacy schemas for backward compatibility
class TenantResponse(TenantBase):
    id: UUID
    slug: str
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# User schemas
class UserBase(BaseModel):
    email: EmailStr
    role: str = Field(default="member", pattern=r"^(admin|member|viewer)$")


class UserCreate(UserBase):
    tenant_id: UUID


class UserResponse(UserBase):
    id: UUID
    tenant_id: UUID
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# File schemas
class FileMetadata(BaseModel):
    id: UUID
    s3_key: str
    s3_bucket: str
    content_type: str
    size: int
    original_filename: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class UploadResponse(BaseModel):
    file_id: UUID
    run_id: UUID
    message: str


# Validation schemas
class ValidationRunBase(BaseModel):
    filename: str
    status: str


class ValidationRunDetail(ValidationRunBase):
    id: UUID
    tenant_id: UUID
    file_id: Optional[UUID]
    summary: Optional[Dict[str, Any]]
    error_message: Optional[str]
    header_row: Optional[int] = None
    headers_detected: Optional[List[str]] = None
    csv_profile: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime]
    
    model_config = ConfigDict(from_attributes=True)


class ValidationRunList(BaseModel):
    total: int
    page: int
    page_size: int
    runs: List[ValidationRunDetail]


class ValidationOptions(BaseModel):
    profile_hint: Optional[str] = Field(None, description="Optional hint: 'cms_csv_tall', 'cms_csv_wide', or 'cms_json'")
    strict: bool = Field(default=True, description="Fail on any schema/header mismatch")

class ValidationRequest(BaseModel):
    # Either file_id (preferred) or run_id (to re-run an existing)
    file_id: Optional[UUID] = None
    run_id: Optional[UUID] = None
    options: ValidationOptions = ValidationOptions()

class ValidationQueued(BaseModel):
    run_id: UUID
    status: str = "queued"

class ValidationIssue(BaseModel):
    row: Optional[int] = None
    column: Optional[str] = None
    code: str
    message: str
    rule: str
    severity: Literal["error", "warning", "info"]
    context: Optional[Dict[str, Any]] = None

class ValidationProfile(BaseModel):
    format: Literal["CSV_TALL", "CSV_WIDE", "JSON"]
    header_row: Optional[int] = None
    columns: Optional[List[str]] = None

class ValidationSummary(BaseModel):
    file_id: Optional[str] = None
    run_id: Optional[str] = None
    profile: Optional[ValidationProfile] = None
    totals: Dict[str, int] = Field(default_factory=dict)  # {"total": 0, "errors": 0, "warnings": 0, "infos": 0}
    by_severity: Dict[str, int] = Field(default_factory=dict)  # {"error": 0, "warning": 0, "info": 0}
    by_rule: Dict[str, int] = Field(default_factory=dict)  # {"rule_name": count}
    records_checked: int = 0

class ValidationResult(BaseModel):
    ok: bool
    summary: ValidationSummary
    issues: List[ValidationIssue] = []
    run_id: Optional[UUID] = None

# Legacy schemas for backward compatibility
class ValidationCheck(BaseModel):
    model_config = ConfigDict(extra="allow")  # Allow additional fields
    
    rule: str
    status: str  # "pass" or "fail"
    message: Optional[str] = None

class FailingRow(BaseModel):
    row_number: int
    rule: str
    field: Optional[str] = None
    value: Optional[str] = None
    message: Optional[str] = None
    column_values: Optional[Dict[str, Any]] = None


# Legacy validation result for backward compatibility
class LegacyValidationResult(BaseModel):
    ok: bool
    counts: Dict[str, int]
    findings: List[Dict[str, Any]]
    preamble: Optional[str]
    schema_version: Optional[str]


# KPI/Analytics schemas
class KPIStats(BaseModel):
    total_uploads: int
    total_validations: int
    pass_rate: float
    recent_uploads: List[ValidationRunDetail]
    top_errors: List[Dict[str, Any]]


# Health check
class HealthResponse(BaseModel):
    status: str
    timestamp: datetime
    database: str
    version: str

