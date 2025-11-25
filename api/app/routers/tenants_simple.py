"""
Simple tenant management endpoints for testing without database.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from typing import List
import uuid
from datetime import datetime

from ..core.security import require_admin_user
from ..schemas import TenantResponse

router = APIRouter(prefix="/tenants", tags=["Tenants"])


@router.get("", response_model=List[TenantResponse])
async def list_tenants(
    request: Request,
    user: dict = Depends(require_admin_user),
):
    """
    List all tenants (admin only) - MOCK VERSION for testing.
    """
    # Return mock tenant data
    mock_tenants = [
        TenantResponse(
            id=uuid.UUID("12345678-1234-1234-1234-123456789012"),
            name="Test Tenant 1",
            slug="test-tenant-1",
            s3_bucket="test-bucket-1",
            plan_tier="basic",
            created_at=datetime.utcnow()
        ),
        TenantResponse(
            id=uuid.UUID("87654321-4321-4321-4321-210987654321"),
            name="Test Tenant 2", 
            slug="test-tenant-2",
            s3_bucket="test-bucket-2",
            plan_tier="premium",
            created_at=datetime.utcnow()
        )
    ]
    return mock_tenants


@router.post("", response_model=TenantResponse, status_code=status.HTTP_201_CREATED)
async def create_tenant(
    tenant_data: dict,
    request: Request,
    user: dict = Depends(require_admin_user),
):
    """
    Create a new tenant (admin only) - MOCK VERSION for testing.
    """
    # Return mock created tenant
    return TenantResponse(
        id=uuid.uuid4(),
        name=tenant_data.get("name", "New Tenant"),
        slug=tenant_data.get("slug", "new-tenant"),
        s3_bucket=tenant_data.get("s3_bucket", "new-bucket"),
        plan_tier=tenant_data.get("plan_tier", "basic"),
        created_at=datetime.utcnow()
    )

