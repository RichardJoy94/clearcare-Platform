"""
Database configuration with Row-Level Security (RLS) support.
Implements tenant context via PostgreSQL GUC (app.tenant_id).
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
from typing import AsyncGenerator, Optional
from pydantic import BaseModel
from fastapi import Depends, Request, HTTPException
from uuid import UUID
import asyncio
import logging

from .config import settings

logger = logging.getLogger(__name__)

# Create async engine with improved connection management
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=20,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=3600,  # Recycle connections after 1 hour
    pool_reset_on_return='commit',
)

# Session factory
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Base class for models
Base = declarative_base()


class TenantContext(BaseModel):
    """Tenant context for request-scoped operations."""
    tenant_id: str | None = None


async def get_tenant_ctx(request: Request) -> TenantContext:
    """
    Extract tenant context from request.
    Used by session dependency to set RLS GUC.
    Returns TenantContext with tenant_id=None if not provided (won't set RLS GUC).
    """
    # Accept header or query param
    tenant_id = request.headers.get("X-Tenant-Id") or request.query_params.get("tenant_id")
    # Allow None - endpoints that require tenant should check via get_tenant_id_from_user dependency
    return TenantContext(tenant_id=tenant_id)


async def get_tenant_ctx_enhanced(request: Request, db: AsyncSession) -> TenantContext:
    """
    Enhanced tenant context that resolves both UUID and slug identifiers.
    Accepts either X-Tenant-Id header (uuid) or x-tenant-slug header (string).
    """
    from ..services.tenants_service import TenantService
    from ..schemas import TenantCtx
    
    tenant_id_header = request.headers.get("X-Tenant-Id")
    tenant_slug_header = request.headers.get("x-tenant-slug")
    
    # If both provided, check they match
    if tenant_id_header and tenant_slug_header:
        try:
            tenant_id = UUID(tenant_id_header)
            tenant = await TenantService.get_tenant_by_id(db, tenant_id)
            if not tenant or tenant.slug != tenant_slug_header:
                raise HTTPException(
                    status_code=400, 
                    detail="X-Tenant-Id and x-tenant-slug headers do not match"
                )
            return TenantCtx(tenant_id=tenant.id, slug=tenant.slug, name=tenant.name)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid X-Tenant-Id format")
    
    # If only UUID provided
    if tenant_id_header:
        try:
            tenant_id = UUID(tenant_id_header)
            tenant = await TenantService.get_tenant_by_id(db, tenant_id)
            if not tenant:
                raise HTTPException(status_code=404, detail="Tenant not found")
            return TenantCtx(tenant_id=tenant.id, slug=tenant.slug, name=tenant.name)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid X-Tenant-Id format")
    
    # If only slug provided
    if tenant_slug_header:
        try:
            tenant = await TenantService.resolve_identifier(db, tenant_slug_header)
            return TenantCtx(tenant_id=tenant.id, slug=tenant.slug, name=tenant.name)
        except ValueError:
            raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Neither provided - check if tenant is required for this endpoint
    # For now, we'll require it, but this could be made configurable
    raise HTTPException(status_code=400, detail="Missing tenant identifier (X-Tenant-Id or x-tenant-slug header)")


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Request-scoped database session without tenant context.
    Use for operations that don't need RLS or when tenant context is handled separately.
    """
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception as e:
            logger.error(f"Database operation failed: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db_with_tenant(tenant: TenantContext = Depends(get_tenant_ctx)) -> AsyncGenerator[AsyncSession, None]:
    """
    Request-scoped database session with tenant context.
    Sets the tenant GUC for Row-Level Security enforcement.
    """
    async with async_session() as session:
        # Set RLS GUC immediately after session creation
        if tenant.tenant_id:
            await session.execute(
                text("SET LOCAL app.tenant_id = :tenant_id"),
                {"tenant_id": tenant.tenant_id},
            )
        
        try:
            yield session
            await session.commit()
        except Exception as e:
            logger.error(f"Database operation failed for tenant {tenant.tenant_id}: {e}")
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_db_no_tenant() -> AsyncGenerator[AsyncSession, None]:
    """
    Database session without tenant context (for admin operations).
    Use sparingly and only for operations that don't need RLS.
    """
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_admin_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Database session for admin operations that bypass RLS.
    Uses owner connection for tenant management operations.
    """
    # Create a new engine with the owner connection
    from .config import settings
    owner_engine = create_async_engine(
        settings.DATABASE_URL_MIGRATIONS or settings.DATABASE_URL,
        echo=settings.DEBUG,
        pool_pre_ping=True,
    )
    
    async with AsyncSession(owner_engine) as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
            await owner_engine.dispose()


async def init_db():
    """Initialize database tables (for testing only)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Close database connections."""
    await engine.dispose()


async def ensure_dev_tenant_rls_policy() -> None:
    """Install a permissive tenants RLS policy for development if enabled."""
    if not settings.DEV_RELAX_TENANTS_RLS:
        return

    policy_sql = text(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_policies
                WHERE policyname = 'tenants_all_dev'
                  AND schemaname = 'public'
                  AND tablename = 'tenants'
            ) THEN
                CREATE POLICY tenants_all_dev
                ON tenants
                FOR ALL
                TO {settings.DB_APP_ROLE}
                USING (true)
                WITH CHECK (true);
            END IF;
        END
        $$;
        """
    )

    try:
        async with engine.begin() as conn:
            await conn.execute(text("ALTER TABLE tenants ENABLE ROW LEVEL SECURITY"))
            await conn.execute(policy_sql)
        logger.info(
            "DEV tenants RLS policy enabled",
            extra={"extra_fields": {"policy": "tenants_all_dev"}},
        )
    except Exception as exc:
        logger.warning(
            "Failed to install dev tenants RLS policy",
            extra={"extra_fields": {"policy": "tenants_all_dev", "error": str(exc)}},
        )

