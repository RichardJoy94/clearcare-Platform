"""
Developer database utilities.

Usage examples:

    python -m app.scripts.dev_db reset-db
    python -m app.scripts.dev_db install-dev-policies
    python -m app.scripts.dev_db seed-default-tenant --name "Demo Hospital"
    python -m app.scripts.dev_db dev-reset
"""

from __future__ import annotations

import argparse
import asyncio
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, create_async_engine

from ..core.config import settings
from ..core.db import async_session, ensure_dev_tenant_rls_policy
from ..models import Run, Tenant
from ..schemas import TenantCreate
from ..services.tenants_service import TenantService

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
REQUIRED_EXTENSIONS: tuple[str, ...] = ("uuid-ossp", "pgcrypto", "citext")


def run_alembic_upgrade() -> None:
    """Run alembic upgrade head."""
    cmd = ["alembic", "-c", str(ALEMBIC_INI), "upgrade", "head"]
    subprocess.run(cmd, check=True, cwd=PROJECT_ROOT)


async def ensure_extensions(engine: AsyncEngine | None = None) -> None:
    """Ensure required database extensions exist."""
    created_engine = False
    target_engine = engine
    if target_engine is None:
        target_engine = create_async_engine(
            settings.DATABASE_URL_MIGRATIONS or settings.DATABASE_URL,
            isolation_level="AUTOCOMMIT",
        )
        created_engine = True

    try:
        async with target_engine.begin() as conn:
            for extension in REQUIRED_EXTENSIONS:
                await conn.execute(
                    text(f'CREATE EXTENSION IF NOT EXISTS "{extension}";')
                )
    finally:
        if created_engine and target_engine is not None:
            await target_engine.dispose()


async def reset_db() -> None:
    """Drop and recreate the public schema, then apply migrations."""
    engine: AsyncEngine = create_async_engine(
        settings.DATABASE_URL_MIGRATIONS or settings.DATABASE_URL,
        isolation_level="AUTOCOMMIT",
    )

    drop_sql = text("DROP SCHEMA IF EXISTS public CASCADE;")
    create_sql = text("CREATE SCHEMA public;")

    async with engine.begin() as conn:
        await conn.execute(drop_sql)
        await conn.execute(create_sql)

    await ensure_extensions(engine)
    await engine.dispose()

    run_alembic_upgrade()


async def install_dev_policies() -> None:
    """Install development RLS policies when enabled."""
    await ensure_extensions()
    await ensure_dev_tenant_rls_policy()


async def seed_default_tenant(name: str = "Demo Hospital", slug: Optional[str] = None) -> None:
    """Ensure the demo tenant exists."""
    slug_source = slug or name
    desired_slug = Tenant.generate_slug(slug_source)
    async with async_session() as session:  # type: AsyncSession
        tenant_row = await session.execute(
            text("SELECT id FROM tenants WHERE lower(slug) = :slug LIMIT 1"),
            {"slug": desired_slug.lower()},
        )
        tenant_id = tenant_row.scalar()

        if tenant_id is None:
            data = TenantCreate(
                name=name,
                slug=desired_slug,
                s3_bucket=settings.storage_bucket or "clearcarehq",
                plan_tier="trial",
            )
            tenant = await TenantService.create_tenant(
                session,
                data,
                created_by="dev_db_script",
            )
            tenant_id = tenant.id

        run_exists = await session.execute(
            select(Run.id).where(Run.tenant_id == tenant_id).limit(1)
        )
        if not run_exists.scalar():
            session.add(
                Run(
                    tenant_id=tenant_id,
                    status="success",
                    filename="sample.csv",
                )
            )
            await session.commit()


async def run_sequence(name: str) -> None:
    if name == "reset-db":
        await reset_db()
    elif name == "install-dev-policies":
        await install_dev_policies()
    elif name == "seed-default-tenant":
        await seed_default_tenant()
    else:
        raise ValueError(f"Unknown sequence {name}")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Manage development database state.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("reset-db", help="Drop/recreate schema and run migrations.")
    subparsers.add_parser(
        "install-dev-policies",
        help="Install permissive dev RLS policy if enabled.",
    )
    seed = subparsers.add_parser(
        "seed-default-tenant",
        help="Seed the default demo tenant.",
    )
    seed.add_argument(
        "--name",
        default="Demo Hospital",
        help="Name for the default tenant (default: Demo Hospital).",
    )
    seed.add_argument(
        "--slug",
        default=None,
        help="Optional slug to enforce; defaults to generated slug from name.",
    )

    reset = subparsers.add_parser(
        "dev-reset",
        help="Reset DB, install dev policies, and seed the default tenant.",
    )
    reset.add_argument(
        "--name",
        default="Demo Hospital",
        help="Name for the default tenant (default: Demo Hospital).",
    )
    reset.add_argument(
        "--slug",
        default=None,
        help="Optional slug to enforce; defaults to generated slug from name.",
    )

    return parser


async def main_async(args: argparse.Namespace) -> None:
    if args.command == "reset-db":
        await reset_db()
    elif args.command == "install-dev-policies":
        await install_dev_policies()
    elif args.command == "seed-default-tenant":
        await seed_default_tenant(args.name, args.slug)
    elif args.command == "dev-reset":
        await reset_db()
        await install_dev_policies()
        await seed_default_tenant(args.name, args.slug)
    else:
        raise ValueError(f"Unhandled command {args.command}")


def main(argv: Optional[list[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()

