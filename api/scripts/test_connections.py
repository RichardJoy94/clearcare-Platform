"""
Test script to verify both database connections work correctly.
"""
import asyncio
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parents[1]))

from app.core.config import settings
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text


async def test_connections():
    """Test both database connections."""
    print("Testing database connections...")
    
    # Test runtime connection (app_role)
    print("\n--- Testing Runtime Connection (app_role) ---")
    runtime_engine = create_async_engine(settings.DATABASE_URL)
    async with runtime_engine.begin() as conn:
        # Test basic connectivity
        result = await conn.execute(text("SELECT 1 as test"))
        test_value = result.scalar()
        print(f"✓ Runtime connection works: {test_value}")
        
        # Test current user
        result = await conn.execute(text("SELECT current_user"))
        current_user = result.scalar()
        print(f"✓ Runtime user: {current_user}")
        
        # Test permissions (should have SELECT, INSERT, UPDATE, DELETE)
        try:
            result = await conn.execute(text("SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'"))
            table_count = result.scalar()
            print(f"✓ Can read table info: {table_count} tables")
        except Exception as e:
            print(f"✗ Cannot read table info: {e}")
    
    await runtime_engine.dispose()
    
    # Test migration connection (app_owner)
    migration_url = os.environ.get("DATABASE_URL_MIGRATIONS", settings.DATABASE_URL)
    print(f"\n--- Testing Migration Connection (app_owner) ---")
    print(f"Migration URL: {migration_url}")
    
    migration_engine = create_async_engine(migration_url)
    async with migration_engine.begin() as conn:
        # Test basic connectivity
        result = await conn.execute(text("SELECT 1 as test"))
        test_value = result.scalar()
        print(f"✓ Migration connection works: {test_value}")
        
        # Test current user
        result = await conn.execute(text("SELECT current_user"))
        current_user = result.scalar()
        print(f"✓ Migration user: {current_user}")
        
        # Test permissions (should have CREATE privileges)
        try:
            result = await conn.execute(text("SELECT has_schema_privilege(current_user, 'public', 'CREATE')"))
            can_create = result.scalar()
            print(f"✓ Can create in public schema: {can_create}")
        except Exception as e:
            print(f"✗ Cannot check CREATE privilege: {e}")
    
    await migration_engine.dispose()
    
    print("\n✓ All connection tests completed!")


if __name__ == "__main__":
    asyncio.run(test_connections())
