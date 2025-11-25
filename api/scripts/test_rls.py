"""
Test script to verify RLS is working correctly.
"""
import asyncio
import sys
from pathlib import Path
import uuid

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parents[1]))

from app.core.db import async_session
from app.models import Tenant, Validation
from sqlalchemy import text, select


async def test_rls():
    """Test RLS enforcement."""
    print("Testing Row-Level Security (RLS)...")
    
    # Use owner connection for test setup
    import os
    from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
    from app.core.config import settings
    
    # Get owner connection URL
    owner_url = os.environ.get("DATABASE_URL_MIGRATIONS", settings.DATABASE_URL)
    owner_engine = create_async_engine(owner_url)
    owner_session = async_sessionmaker(owner_engine, class_=AsyncSession, expire_on_commit=False)
    
    async with owner_session() as session:
        # Create two test tenants (let Postgres generate IDs)
        tenant1 = Tenant(
            slug="test-tenant-1",
            name="Test Tenant 1",
            s3_bucket="test-bucket-1",
        )
        
        tenant2 = Tenant(
            slug="test-tenant-2", 
            name="Test Tenant 2",
            s3_bucket="test-bucket-2",
        )
        
        session.add(tenant1)
        session.add(tenant2)
        await session.flush()
        
        # Create test validations for each tenant (let Postgres generate IDs)
        validation1 = Validation(
            tenant_id=tenant1.id,
            filename="test1.csv",
            status="completed",
        )
        
        validation2 = Validation(
            tenant_id=tenant2.id,
            filename="test2.csv", 
            status="completed",
        )
        
        session.add(validation1)
        session.add(validation2)
        await session.commit()
        
        print(f"✓ Created test data:")
        print(f"  Tenant 1: {tenant1.id}")
        print(f"  Tenant 2: {tenant2.id}")
        
        # Test 1: No tenant context - should see no validations
        print("\n--- Test 1: No tenant context ---")
        await session.execute(text("SET LOCAL app.tenant_id = ''"))
        result = await session.execute(select(Validation))
        validations = result.scalars().all()
        print(f"Validations visible: {len(validations)} (expected: 0)")
        assert len(validations) == 0, "RLS should block all validations without tenant context"
        
        # Test 2: Tenant 1 context - should see only tenant 1 validations
        print("\n--- Test 2: Tenant 1 context ---")
        await session.execute(text(f"SET LOCAL app.tenant_id = '{tenant1.id}'"))
        result = await session.execute(select(Validation))
        validations = result.scalars().all()
        print(f"Validations visible: {len(validations)} (expected: 1)")
        assert len(validations) == 1, "Should see only tenant 1 validations"
        assert validations[0].tenant_id == tenant1.id, "Should be tenant 1 validation"
        
        # Test 3: Tenant 2 context - should see only tenant 2 validations
        print("\n--- Test 3: Tenant 2 context ---")
        await session.execute(text(f"SET LOCAL app.tenant_id = '{tenant2.id}'"))
        result = await session.execute(select(Validation))
        validations = result.scalars().all()
        print(f"Validations visible: {len(validations)} (expected: 1)")
        assert len(validations) == 1, "Should see only tenant 2 validations"
        assert validations[0].tenant_id == tenant2.id, "Should be tenant 2 validation"
        
        # Test 4: Invalid tenant context - should see no validations
        print("\n--- Test 4: Invalid tenant context ---")
        fake_tenant_id = uuid.uuid4()
        await session.execute(text(f"SET LOCAL app.tenant_id = '{fake_tenant_id}'"))
        result = await session.execute(select(Validation))
        validations = result.scalars().all()
        print(f"Validations visible: {len(validations)} (expected: 0)")
        assert len(validations) == 0, "Should see no validations for invalid tenant"
        
        # Cleanup
        await session.execute(text("SET LOCAL app.tenant_id = ''"))
        await session.delete(validation1)
        await session.delete(validation2)
        await session.delete(tenant1)
        await session.delete(tenant2)
        await session.commit()
        
        print("\n✓ All RLS tests passed!")
        print("✓ Tenant isolation is working correctly")


if __name__ == "__main__":
    asyncio.run(test_rls())
