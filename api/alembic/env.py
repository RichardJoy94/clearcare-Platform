"""
Alembic environment configuration for async SQLAlchemy.
"""
from logging.config import fileConfig
import asyncio
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context

# Import your models and settings
import sys
import os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parents[1]))

from app.core.config import settings
from app.core.db import Base
from app import models  # Import to register models

# this is the Alembic Config object
config = context.config

# Choose migration URL: dedicated owner connection if available, else fallback to runtime URL
migration_url = os.environ.get("DATABASE_URL_MIGRATIONS", settings.DATABASE_URL)
config.set_main_option("sqlalchemy.url", migration_url)

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Model metadata
target_metadata = Base.metadata


def grant_permissions(connection: Connection) -> None:
    """Grant permissions to app_role for all tables after migrations."""
    try:
        # Grant permissions on all existing tables
        sql = """
            DO $$
            DECLARE
                t record;
            BEGIN
                FOR t IN
                    SELECT tablename FROM pg_tables
                    WHERE schemaname = 'public'
                LOOP
                    EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON ' || quote_ident(t.tablename) || ' TO app_role';
                END LOOP;
            END
            $$;
        """
        connection.exec_driver_sql(sql)
        print("Permissions granted to app_role")
    except Exception as e:
        print(f"Warning: Could not grant permissions: {e}")
        # Don't fail migrations if this fails
        pass


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=target_metadata)

    with context.begin_transaction():
        context.run_migrations()
    
    # Grant permissions to app_role after migrations
    grant_permissions(connection)


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode (async)."""
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    import selectors
    import sys
    
    # Fix for Windows ProactorEventLoop issue
    if sys.platform == "win32":
        asyncio.run(run_async_migrations(), loop_factory=asyncio.SelectorEventLoop)
    else:
        asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

