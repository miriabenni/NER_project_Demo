"""Tests for document listing — pagination and tenant isolation."""

import pytest
from fastapi.testclient import TestClient
from app.config import Settings
from app.services.tenant import seed_all_tenants
from app.services.document import save_document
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
            "tenantB": [
                {"username": "admin_b", "role": "admin"},
            ],
        },
    })


@pytest.mark.asyncio
async def test_list_documents_default_pagination(inmem_db, settings):
    """List documents returns up to 50 items with total count."""
    import main as main_module

    await seed_all_tenants(settings)

    # Upload 3 documents for tenantA
    for i in range(3):
        await save_document("tenantA", f"doc{i}.txt", f"Content {i}".encode(), "txt", settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.get(
        "/api/documents",
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 3
    assert len(data["documents"]) == 3


@pytest.mark.asyncio
async def test_list_documents_custom_pagination(inmem_db, settings):
    """Custom limit and offset work correctly."""
    import main as main_module

    await seed_all_tenants(settings)

    # Upload 5 documents
    for i in range(5):
        await save_document("tenantA", f"doc{i}.txt", f"Content {i}".encode(), "txt", settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.get(
        "/api/documents?limit=2&offset=1",
        headers={
            "X-Tenant-ID": "tenantA",
            "X-Username": "admin_a",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 5
    assert len(data["documents"]) == 2


@pytest.mark.asyncio
async def test_list_documents_tenant_isolation(inmem_db, settings):
    """Tenant B only sees their own documents."""
    import main as main_module

    await seed_all_tenants(settings)

    # Upload documents for both tenants
    await save_document("tenantA", "docA.txt", b"Content A", "txt", settings)
    await save_document("tenantA", "docA2.txt", b"Content A2", "txt", settings)
    await save_document("tenantB", "docB.txt", b"Content B", "txt", settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.get(
        "/api/documents",
        headers={
            "X-Tenant-ID": "tenantB",
            "X-Username": "admin_b",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["documents"]) == 1
    assert data["documents"][0]["filename"] == "docB.txt"


@pytest.mark.asyncio
async def test_list_documents_empty_tenant(inmem_db, settings):
    """Tenant with no documents returns empty list with total 0."""
    import main as main_module

    await seed_all_tenants(settings)

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)

    client = TestClient(app)
    response = client.get(
        "/api/documents",
        headers={
            "X-Tenant-ID": "tenantB",
            "X-Username": "admin_b",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 0
    assert len(data["documents"]) == 0
