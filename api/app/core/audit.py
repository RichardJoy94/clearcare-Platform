"""
Minimal audit logging for compliance tracking.
Records key actions (upload, validate, tenant changes) per tenant.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from typing import Optional
import uuid


async def audit_log(
    session: AsyncSession,
    tenant_id: str,
    actor: str,
    action: str,
    resource: Optional[str] = None,
) -> None:
    """
    Create audit log entry.
    
    Args:
        session: Database session (with tenant context)
        tenant_id: Tenant UUID
        actor: User identifier (sub from JWT or email)
        action: Action performed (e.g., "upload.created", "validation.completed")
        resource: Optional resource identifier (e.g., file_id, run_id)
    """
    from ..models import AuditLog
    
    log_entry = AuditLog(
        tenant_id=uuid.UUID(tenant_id),
        actor=actor,
        action=action,
        resource=resource,
        created_at=datetime.utcnow(),
    )
    
    session.add(log_entry)
    # Note: session.commit() is handled by the dependency


def get_actor_from_user(user: dict) -> str:
    """Extract actor identifier from user payload."""
    return user.get("email") or user.get("sub", "unknown")

