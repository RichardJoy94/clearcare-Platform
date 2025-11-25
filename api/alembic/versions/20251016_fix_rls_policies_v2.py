"""Fix RLS policies to properly handle empty tenant_id

Revision ID: 20251016_rls_fix_v2
Revises: 20251016_rls_fix
Create Date: 2025-10-16 11:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '20251016_rls_fix_v2'
down_revision: Union[str, None] = '20251016_rls_fix'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Drop existing policies
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON tenants")
    op.execute("DROP POLICY IF EXISTS user_tenant_isolation ON users")
    op.execute("DROP POLICY IF EXISTS file_tenant_isolation ON files")
    op.execute("DROP POLICY IF EXISTS validation_tenant_isolation ON validations")
    op.execute("DROP POLICY IF EXISTS audit_tenant_isolation ON audit_logs")
    
    # Create new policies that properly handle empty tenant_id using CASE
    op.execute("""
        CREATE POLICY tenant_isolation ON tenants
            USING (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE id = current_setting('app.tenant_id', true)::uuid
                END
            )
            WITH CHECK (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE id = current_setting('app.tenant_id', true)::uuid
                END
            );
    """)
    
    op.execute("""
        CREATE POLICY user_tenant_isolation ON users
            USING (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            )
            WITH CHECK (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            );
    """)
    
    op.execute("""
        CREATE POLICY file_tenant_isolation ON files
            USING (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            )
            WITH CHECK (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            );
    """)
    
    op.execute("""
        CREATE POLICY validation_tenant_isolation ON validations
            USING (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            )
            WITH CHECK (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            );
    """)
    
    op.execute("""
        CREATE POLICY audit_tenant_isolation ON audit_logs
            USING (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            )
            WITH CHECK (
                CASE 
                    WHEN current_setting('app.tenant_id', true) = '' THEN true
                    ELSE tenant_id = current_setting('app.tenant_id', true)::uuid
                END
            );
    """)


def downgrade() -> None:
    # Drop the new policies
    op.execute("DROP POLICY IF EXISTS tenant_isolation ON tenants")
    op.execute("DROP POLICY IF EXISTS user_tenant_isolation ON users")
    op.execute("DROP POLICY IF EXISTS file_tenant_isolation ON files")
    op.execute("DROP POLICY IF EXISTS validation_tenant_isolation ON validations")
    op.execute("DROP POLICY IF EXISTS audit_tenant_isolation ON audit_logs")
    
    # Recreate the previous policies
    op.execute("""
        CREATE POLICY tenant_isolation ON tenants
            USING (
                current_setting('app.tenant_id', true) = '' OR
                id = current_setting('app.tenant_id', true)::uuid
            )
            WITH CHECK (
                current_setting('app.tenant_id', true) = '' OR
                id = current_setting('app.tenant_id', true)::uuid
            );
    """)
    
    op.execute("""
        CREATE POLICY user_tenant_isolation ON users
            USING (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            )
            WITH CHECK (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            );
    """)
    
    op.execute("""
        CREATE POLICY file_tenant_isolation ON files
            USING (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            )
            WITH CHECK (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            );
    """)
    
    op.execute("""
        CREATE POLICY validation_tenant_isolation ON validations
            USING (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            )
            WITH CHECK (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            );
    """)
    
    op.execute("""
        CREATE POLICY audit_tenant_isolation ON audit_logs
            USING (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            )
            WITH CHECK (
                current_setting('app.tenant_id', true) = '' OR
                tenant_id = current_setting('app.tenant_id', true)::uuid
            );
    """)
