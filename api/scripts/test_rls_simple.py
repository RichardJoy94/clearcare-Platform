"""
Simple test to verify RLS policies work with empty tenant_id.
"""
import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parents[1]))

from app.core.db import async_session
from sqlalchemy import text

async def test_rls_simple():
    """Test RLS with empty tenant_id."""
    print("Testing RLS with empty tenant_id...")
    
    async with async_session() as session:
        # Set empty tenant_id
        await session.execute(text("SET LOCAL app.tenant_id = ''"))
        result = await session.execute(text("SELECT current_setting('app.tenant_id', true)"))
        guc_value = result.scalar()
        print(f"✓ GUC value: '{guc_value}'")
        
        # Test if we can query tenants with empty tenant_id
        try:
            result = await session.execute(text("SELECT count(*) FROM tenants"))
            count = result.scalar()
            print(f"✓ Tenant count: {count}")
        except Exception as e:
            print(f"✗ Error querying tenants: {e}")
        
        # Test with a valid UUID
        await session.execute(text("SET LOCAL app.tenant_id = '00000000-0000-0000-0000-000000000000'"))
        result = await session.execute(text("SELECT current_setting('app.tenant_id', true)"))
        guc_value = result.scalar()
        print(f"✓ GUC value with UUID: '{guc_value}'")
        
        try:
            result = await session.execute(text("SELECT count(*) FROM tenants"))
            count = result.scalar()
            print(f"✓ Tenant count with UUID: {count}")
        except Exception as e:
            print(f"✗ Error querying tenants with UUID: {e}")

if __name__ == "__main__":
    asyncio.run(test_rls_simple())
