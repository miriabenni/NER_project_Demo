"""Tests for tenant config API endpoints — GET and PUT with role checks."""

import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.services.tenant import seed_all_tenants
from app.api.tenants import set_settings
from app.middleware.auth import StubAuthMiddleware


@pytest.fixture
def settings():
    return Settings({
        "server_port": 8000,
        "database_path": "data/entities.db",
        "upload_dir": "data/uploads",
        "max_upload_size_mb": 10,
        "model_name": "dslim/bert-base-NER",
        "test_users": {
            "tenantA": [
                {"username": "admin_a", "role": "admin"},
                {"username": "user_a", "role": "user"},
            ],
        },
    })


@pytest.mark.asyncio
async def test_get_config_returns_entity_types(inmem_db, settings):
    """GET /api/tenants/config returns the tenant's entity types."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.get(
        "/api/tenants/config",
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["tenant_id"] == "tenantA"
    assert len(data["entity_types"]) == 4


@pytest.mark.asyncio
async def test_put_config_admin_success(inmem_db, settings):
    """PUT /api/tenants/config with admin role returns 200."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.put(
        "/api/tenants/config",
        json={
            "entity_types": [
                {"entity_type": "ORG", "display_label": "Company"},
                {"entity_type": "PER", "display_label": "Person"},
            ]
        },
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["entity_types"]) == 2


@pytest.mark.asyncio
async def test_put_config_user_rejected(inmem_db, settings):
    """PUT /api/tenants/config with user role returns 403."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.put(
        "/api/tenants/config",
        json={
            "entity_types": [
                {"entity_type": "ORG", "display_label": "Company"},
            ]
        },
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "user_a",
        },
    )

    assert response.status_code == 403
    assert "admin" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_put_config_invalid_entity_type_rejected(inmem_db, settings):
    """PUT with invalid entity type returns 422 validation error."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.put(
        "/api/tenants/config",
        json={
            "entity_types": [
                {"entity_type": "INVALID", "display_label": "Bad"},
            ]
        },
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 422
