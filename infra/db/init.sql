-- ClearCare Platform Database Initialization Script
-- This script creates roles, sets up permissions, and enables RLS
-- WARNING: For development only! Adjust for production security requirements

-- UUID/crypto extension for gen_random_uuid()
CREATE EXTENSION IF NOT EXISTS pgcrypto;

-- Create roles
DO $$
BEGIN
    -- Owner role (runs migrations)
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_owner') THEN
        CREATE ROLE app_owner LOGIN PASSWORD 'dev_owner';
        ALTER ROLE app_owner WITH SUPERUSER;
    END IF;
    
    -- Application role (runtime queries)
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'app_role') THEN
        CREATE ROLE app_role LOGIN PASSWORD 'dev_app';
    END IF;
    
    -- Grant app_role to app_owner for migrations
    GRANT app_role TO app_owner;
END$$;

-- Revoke default public schema permissions
REVOKE ALL ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;
REVOKE ALL ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;

-- Grant schema permissions
GRANT USAGE ON SCHEMA public TO app_role;
GRANT CREATE ON SCHEMA public TO app_owner;

-- Grant table permissions to app_role (runtime operations)
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO app_role;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO app_role;

-- Set default privileges for future tables (created by app_owner)
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO app_role;
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT USAGE, SELECT ON SEQUENCES TO app_role;

-- Explicitly grant permissions for critical tables (in case they exist)
-- These will be created by Alembic, but we grant permissions preemptively
DO $$
DECLARE
    t record;
BEGIN
    FOR t IN
        SELECT tablename FROM pg_tables
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format('GRANT SELECT, INSERT, UPDATE, DELETE ON %I TO app_role', t.tablename);
    END LOOP;
END
$$;

-- Ensure app_owner owns alembic_version table (created by migrations)
-- This will be set when alembic creates the table, but we document it here

-- Note: The actual RLS policies are created by Alembic migrations
-- This ensures they're version-controlled and tracked properly

-- Create extension for UUID support (if needed)
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Set default tenant_id GUC parameter
ALTER DATABASE clearcare SET app.tenant_id = '';

COMMIT;

