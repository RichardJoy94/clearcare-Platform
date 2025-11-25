"""Enable RLS and create tenant isolation policies

Revision ID: 002
Revises: 001
Create Date: 2025-10-15 10:05:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Enable RLS on all tenant-scoped tables
    op.execute("ALTER TABLE tenants ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE users ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE files ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE validations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit_logs ENABLE ROW LEVEL SECURITY")
    
    # For development: Don't force RLS on table owner, allows app_owner to bypass RLS for admin operations
    # Uncomment for production security
    # op.execute("ALTER TABLE tenants FORCE ROW LEVEL SECURITY")
    # op.execute("ALTER TABLE users FORCE ROW LEVEL SECURITY")
    # op.execute("ALTER TABLE files FORCE ROW LEVEL SECURITY")
    # op.execute("ALTER TABLE validations FORCE ROW LEVEL SECURITY")
    # op.execute("ALTER TABLE audit_logs FORCE ROW LEVEL SECURITY")
    
    # Create policies (idempotent using DO blocks)
    
    # Tenants: can only see own tenant record
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies 
                WHERE schemaname='public' AND tablename='tenants' AND policyname='tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON tenants
                    USING (id = current_setting('app.tenant_id', true)::uuid)
                    WITH CHECK (id = current_setting('app.tenant_id', true)::uuid);
            END IF;
        END$$;
    """)
    
    # Users: isolated by tenant_id
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies 
                WHERE schemaname='public' AND tablename='users' AND policyname='tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON users
                    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
                    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
            END IF;
        END$$;
    """)
    
    # Files: isolated by tenant_id
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies 
                WHERE schemaname='public' AND tablename='files' AND policyname='tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON files
                    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
                    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
            END IF;
        END$$;
    """)
    
    # Validations: isolated by tenant_id
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies 
                WHERE schemaname='public' AND tablename='validations' AND policyname='tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON validations
                    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
                    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
            END IF;
        END$$;
    """)
    
    # Audit logs: isolated by tenant_id
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_policies 
                WHERE schemaname='public' AND tablename='audit_logs' AND policyname='tenant_isolation'
            ) THEN
                CREATE POLICY tenant_isolation ON audit_logs
                    USING (tenant_id = current_setting('app.tenant_id', true)::uuid)
                    WITH CHECK (tenant_id = current_setting('app.tenant_id', true)::uuid);
            END IF;
        END$$;
    """)


def downgrade() -> None:
    # Drop policies
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON tenants")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON users")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON files")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON validations")
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON audit_logs")
    
    # Disable RLS
    op.execute("ALTER TABLE tenants DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE users DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE files DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE validations DISABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE audit_logs DISABLE ROW LEVEL SECURITY")

