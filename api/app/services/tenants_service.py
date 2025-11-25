"""
Tenant service for managing tenant operations.
"""
from typing import List, Tuple, Optional
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.exc import IntegrityError

from ..models import Tenant
from ..schemas import TenantCreate, TenantUpdate, TenantOut


class TenantConflictError(Exception):
    """Raised when a tenant operation violates a uniqueness constraint."""


class TenantService:
    """Service for tenant operations."""
    
    @staticmethod
    async def create_tenant(
        db: AsyncSession,
        data: TenantCreate,
        *,
        created_by: Optional[str] = None,
    ) -> Tenant:
        """Create a new tenant with slug generation and provenance tracking."""
        slug_source = data.slug or data.name
        slug = Tenant.generate_slug(slug_source)

        tenant = Tenant(
            name=data.name,
            slug=slug,
            s3_bucket=data.s3_bucket,
            plan_tier=data.plan_tier,
            created_by=created_by,
        )

        db.add(tenant)
        try:
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            orig = getattr(exc, "orig", exc)
            pgcode = getattr(orig, "pgcode", None)
            diag = getattr(orig, "diag", None)
            detail = getattr(diag, "detail", "") if diag else ""
            constraint = getattr(diag, "constraint_name", "") if diag else ""
            if pgcode == "23505" and (
                "slug" in detail.lower() or "slug" in constraint.lower()
            ):
                raise TenantConflictError("slug already exists") from exc
            raise

        await db.refresh(tenant)
        return tenant
    
    @staticmethod
    async def update_tenant(db: AsyncSession, tenant_id: UUID, data: TenantUpdate) -> Tenant:
        """Update an existing tenant."""
        result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
        tenant = result.scalar_one_or_none()
        
        if not tenant:
            raise ValueError("Tenant not found")
        
        # Update fields if provided
        if data.name is not None:
            tenant.name = data.name
        if data.plan_tier is not None:
            tenant.plan_tier = data.plan_tier
        
        await db.commit()
        await db.refresh(tenant)
        return tenant
    
    @staticmethod
    async def list_tenants(
        db: AsyncSession, 
        search: Optional[str] = None, 
        limit: int = 20, 
        offset: int = 0
    ) -> Tuple[List[Tenant], int]:
        """List tenants with optional search."""
        query = select(Tenant)
        count_query = select(func.count(Tenant.id))
        
        if search:
            search_filter = or_(
                Tenant.name.ilike(f"%{search}%"),
                Tenant.slug.ilike(f"%{search}%")
            )
            query = query.where(search_filter)
            count_query = count_query.where(search_filter)
        
        # Get total count
        total_result = await db.execute(count_query)
        total = total_result.scalar()
        
        # Get paginated results
        query = query.offset(offset).limit(limit).order_by(Tenant.created_at.desc())
        result = await db.execute(query)
        tenants = result.scalars().all()
        
        return list(tenants), total
    
    @staticmethod
    async def resolve_identifier(db: AsyncSession, identifier: str) -> Tenant:
        """Resolve tenant by UUID or slug."""
        # Try as UUID first
        try:
            tenant_id = UUID(identifier)
            result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
            tenant = result.scalar_one_or_none()
            if tenant:
                return tenant
        except ValueError:
            # Not a valid UUID, try as slug
            pass
        
        # Try as slug (case-insensitive)
        result = await db.execute(
            select(Tenant).where(func.lower(Tenant.slug) == identifier.lower())
        )
        tenant = result.scalar_one_or_none()
        
        if not tenant:
            raise ValueError(f"Tenant not found: {identifier}")
        
        return tenant
    
    @staticmethod
    async def get_tenant_by_id(db: AsyncSession, tenant_id: UUID) -> Optional[Tenant]:
        """Get tenant by ID."""
        result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
        return result.scalar_one_or_none()
    
    @staticmethod
    async def seed_demo_tenant(db: AsyncSession) -> Tenant:
        """Create demo tenant if it doesn't exist."""
        # Check if demo tenant already exists
        result = await db.execute(
            select(Tenant).where(Tenant.slug == "demo-hospital")
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            return existing
        
        # Create demo tenant
        demo_data = TenantCreate(
            name="Demo Hospital",
            s3_bucket="clearcarehq",
            plan_tier="trial"
        )
        return await TenantService.create_tenant(db, demo_data, created_by="system")
