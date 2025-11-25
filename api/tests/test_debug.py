"""Tests for debug tenant diagnostics endpoint."""
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.db import get_db
from app.core.security import get_current_user


class FakeResult:
    def __init__(self, scalar_value=None, first_value=None):
        self._scalar_value = scalar_value
        self._first_value = first_value

    def scalar(self):
        return self._scalar_value

    def first(self):
        return self._first_value


class FakeSession:
    async def execute(self, statement):
        sql = str(statement).lower()
        if "current_setting" in sql:
            return FakeResult("test-tenant-guc")
        if "current_user" in sql and "session_user" in sql:
            return FakeResult(first_value=("app_user", "app_user"))
        if "relrowsecurity" in sql:
            return FakeResult(True)
        if "json_agg" in sql:
            return FakeResult([{"policyname": "tenant_rls"}])
        return FakeResult(None)

    async def commit(self):
        return None

    async def rollback(self):
        return None

    async def close(self):
        return None


async def _fake_db():
    session = FakeSession()
    try:
        yield session
    finally:
        await session.close()


async def _fake_user():
    return {
        "sub": "test|user",
        "email": "debug@example.com",
        "https://clearcare.io/role": "admin",
        "_dev_mode": True,
    }


@pytest.fixture
def client():
    app.dependency_overrides[get_db] = _fake_db
    app.dependency_overrides[get_current_user] = _fake_user

    test_client = TestClient(app)
    yield test_client

    app.dependency_overrides.clear()


def test_debug_tenants_status(client):
    response = client.get("/__debug/tenants/status", headers={"X-Tenant-Id": "test-id"})
    assert response.status_code == 200

    payload = response.json()
    assert payload["ok"] is True
    assert payload["headers"]["X-Tenant-Id"] == "test-id"
    assert payload["db"]["rls_enabled"] is True

