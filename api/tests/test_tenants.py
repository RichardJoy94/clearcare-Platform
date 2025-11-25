"""API tests for tenant management endpoints."""
from datetime import datetime
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError

from app.main import app
from app.core.security import require_admin_user, get_current_user
from app.core.db import get_db
from app.models import Tenant
from app.schemas import TenantCreate
from app.services.tenants_service import TenantService
from app.core.audit import audit_log, get_actor_from_user


class FakeDiag:
    def __init__(self, detail: str, constraint: str):
        self.detail = detail
        self.constraint_name = constraint
        self.message_primary = "duplicate key value violates unique constraint"


class FakePgError(Exception):
    def __init__(self, detail: str, constraint: str):
        super().__init__(detail)
        self.pgcode = "23505"
        self.diag = FakeDiag(detail, constraint)


class FakeResult:
    def __init__(self, scalar_value=None, first_value=None):
        self._scalar_value = scalar_value
        self._first_value = first_value

    def scalar(self):
        return self._scalar_value

    def first(self):
        return self._first_value


class FakeDB:
    async def execute(self, statement, params=None):
        text = str(statement).lower()
        if "current_setting" in text:
            return FakeResult("test-tenant")
        if "current_user" in text and "session_user" in text:
            return FakeResult(first_value=("app_role", "app_role"))
        if "relrowsecurity" in text:
            return FakeResult(True)
        if "json_agg" in text:
            return FakeResult([{"policyname": "tenant_isolation"}])
        return FakeResult(None)

    async def rollback(self):
        return None

    async def commit(self):
        return None

    async def close(self):
        return None


@pytest.fixture
def tenant_client(monkeypatch):
    state = {"items": []}

    async def fake_list(db, search=None, limit=20, offset=0):
        total = len(state["items"])
        return state["items"][offset : offset + limit], total

    async def fake_create(db, data: TenantCreate, *, created_by=None):
        slug = Tenant.generate_slug(data.slug or data.name)
        for tenant in state["items"]:
            if tenant.slug == slug:
                raise IntegrityError(
                    "duplicate key value violates unique constraint",
                    {},
                    FakePgError("Key (slug)=() already exists.", "uq_tenants_slug_lower"),
                )

        now = datetime.utcnow()
        tenant = SimpleNamespace(
            id=uuid4(),
            name=data.name,
            slug=slug,
            plan_tier=data.plan_tier or "trial",
            created_at=now,
            updated_at=now,
            created_by=created_by,
        )
        state["items"].append(tenant)
        return tenant

    async def fake_seed(db):
        return None

    async def fake_audit_log(*args, **kwargs):
        return None

    monkeypatch.setattr(TenantService, "list_tenants", fake_list)
    monkeypatch.setattr(TenantService, "create_tenant", fake_create)
    monkeypatch.setattr(TenantService, "seed_demo_tenant", fake_seed, raising=False)
    monkeypatch.setattr("app.core.audit.audit_log", fake_audit_log, raising=False)
    monkeypatch.setattr(
        "app.core.audit.get_actor_from_user",
        lambda user: user.get("sub", "unknown"),
        raising=False,
    )

    async def fake_db():
        db = FakeDB()
        try:
            yield db
        finally:
            await db.close()

    app.dependency_overrides[get_db] = fake_db
    app.dependency_overrides[require_admin_user] = lambda: {
        "sub": "auth0|admin",
        "email": "admin@example.com",
        "https://clearcare.io/role": "admin",
    }

    client = TestClient(app)
    try:
        yield client, state
    finally:
        app.dependency_overrides.clear()


def test_tenants_list_empty_then_seeded(tenant_client):
    client, state = tenant_client

    response = client.get("/tenants")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 0
    assert payload["items"] == []

    create_payload = {
        "name": "Demo Hospital",
        "slug": None,
        "s3_bucket": "clearcarehq",
        "plan_tier": "trial",
    }
    response = client.post("/tenants", json=create_payload)
    assert response.status_code == 201

    response = client.get("/tenants")
    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["slug"] == "demo-hospital"


def test_tenants_create_conflict_on_slug(tenant_client):
    client, state = tenant_client

    payload = {
        "name": "Test Clinic",
        "slug": "test-clinic",
        "s3_bucket": "clearcarehq",
        "plan_tier": "trial",
    }
    first = client.post("/tenants", json=payload)
    assert first.status_code == 201

    conflict = client.post("/tenants", json=payload)
    assert conflict.status_code == 409
    assert "slug" in conflict.json()["detail"]


def test_tenants_requires_admin(monkeypatch):
    async def fake_db():
        yield FakeDB()

    async def reject_admin():
        raise HTTPException(status_code=403, detail="Admin required")

    app.dependency_overrides[get_db] = fake_db
    app.dependency_overrides[require_admin_user] = reject_admin

    client = TestClient(app)
    try:
        response = client.get("/tenants")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.clear()

