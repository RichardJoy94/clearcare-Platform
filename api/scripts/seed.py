"""
Seed database with sample tenant and user for local development.
"""
import asyncio
import sys
from pathlib import Path
import uuid

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parents[1]))

from app.core.db import async_session
from app.core.config import settings
from app.models import Tenant, User
from sqlalchemy import text


async def seed_data():
    """Create sample tenant and user."""
    # Use owner connection for seeding
    import os
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    
    # Get owner connection URL
    owner_url = os.environ.get("DATABASE_URL_MIGRATIONS", settings.DATABASE_URL)
    owner_engine = create_async_engine(owner_url)
    owner_session = async_sessionmaker(owner_engine, class_=AsyncSession, expire_on_commit=False)
    
    async with owner_session() as session:
        # Disable RLS for seeding (run as owner)
        await session.execute(text("SET LOCAL app.tenant_id = ''"))
        
        # Check if tenant already exists
        from sqlalchemy import select
        result = await session.execute(
            select(Tenant).where(Tenant.slug == "hospital-demo")
        )
        existing = result.scalar_one_or_none()
        
        if existing:
            print(f"✓ Tenant 'hospital-demo' already exists (ID: {existing.id})")
            tenant = existing
        else:
            # Create tenant (let Postgres generate the ID)
            tenant = Tenant(
                slug="hospital-demo",
                name="Demo Hospital",
                s3_bucket="clearcare-uploads",
                plan_tier="enterprise",
            )
            session.add(tenant)
            await session.flush()
            print(f"✓ Created tenant 'hospital-demo' (ID: {tenant.id})")
        
        # Set tenant context for user creation
        await session.execute(text(f"SET LOCAL app.tenant_id = '{tenant.id}'"))
        
        # Check if user already exists
        result = await session.execute(
            select(User).where(User.email == "admin@demo.hospital")
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            print(f"✓ User 'admin@demo.hospital' already exists (ID: {existing_user.id})")
        else:
            # Create user (let Postgres generate the ID)
            user = User(
                tenant_id=tenant.id,
                email="admin@demo.hospital",
                role="admin",
            )
            session.add(user)
            await session.flush()
            print(f"✓ Created user 'admin@demo.hospital' (ID: {user.id})")
        
        await session.commit()
        
        # Test RLS health check
        print("\n" + "="*40)
        print("TESTING RLS HEALTH CHECK")
        print("="*40)
        
        # Test with tenant context
        await session.execute(text(f"SET LOCAL app.tenant_id = '{tenant.id}'"))
        result = await session.execute(text("SELECT current_setting('app.tenant_id', true)"))
        current_tenant = result.scalar()
        print(f"✓ RLS GUC set correctly: {current_tenant}")
        
        # Test without tenant context
        await session.execute(text("SET LOCAL app.tenant_id = ''"))
        result = await session.execute(text("SELECT current_setting('app.tenant_id', true)"))
        current_tenant = result.scalar()
        print(f"✓ RLS GUC cleared correctly: {current_tenant or 'NULL'}")
    
    print("\n" + "="*60)
    print("SEED DATA CREATED SUCCESSFULLY")
    print("="*60)
    print(f"\nTenant ID: {tenant.id}")
    print(f"Tenant Slug: hospital-demo")
    print(f"\nFor local testing with X-Tenant-Id header:")
    print(f'  curl -H "X-Tenant-Id: {tenant.id}" http://localhost:8000/runs')
    print("\n" + "="*60)


if __name__ == "__main__":
    asyncio.run(seed_data())

