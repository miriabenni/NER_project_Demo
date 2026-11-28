"""Integration tests for application startup and health endpoint."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.database.schema import TABLES, INDEXES
from app.database.connection import get_connection, init_connection_pool
from main import create_app, ner_pipeline


@pytest.mark.asyncio
async def test_health_endpoint_without_auth(inmem_db, settings):
    """GET /health returns 200 without X-Tenant-ID header."""
    app = create_app()
    app.state.settings = settings

    # Initialize schema for the in-memory DB
    conn = await get_connection()
    try:
        for sql in TABLES:
            await conn.execute(sql)
        for sql in INDEXES:
            await conn.execute(sql)
        await conn.commit()
    finally:
        await conn.close()

    # Add auth middleware
    from app.middleware.auth import StubAuthMiddleware
    app.add_middleware(StubAuthMiddleware, settings=settings)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"


@pytest.mark.asyncio
async def test_health_endpoint_with_auth(inmem_db, settings):
    """GET /health returns 200 even with X-Tenant-ID header."""
    app = create_app()
    app.state.settings = settings

    # Initialize schema
    conn = await get_connection()
    try:
        for sql in TABLES:
            await conn.execute(sql)
        for sql in INDEXES:
            await conn.execute(sql)
        await conn.commit()
    finally:
        await conn.close()

    from app.middleware.auth import StubAuthMiddleware
    app.add_middleware(StubAuthMiddleware, settings=settings)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health", headers={"X-Tenant-ID": "tenantA"})
        assert response.status_code == 200
        body = response.json()
        assert body["status"] == "ok"


@pytest.mark.asyncio
async def test_protected_endpoint_requires_auth(inmem_db, settings):
    """Protected endpoints return 401 without X-Tenant-ID."""
    app = create_app()
    app.state.settings = settings

    # Initialize schema
    conn = await get_connection()
    try:
        for sql in TABLES:
            await conn.execute(sql)
        for sql in INDEXES:
            await conn.execute(sql)
        await conn.commit()
    finally:
        await conn.close()

    from app.middleware.auth import StubAuthMiddleware
    from app.api.tenants import settings_dep as _sd
    import app.api.tenants as tenants_module
    tenants_module.settings_dep = settings

    app.add_middleware(StubAuthMiddleware, settings=settings)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/tenants/config")
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_protected_endpoint_rejects_unknown_tenant(inmem_db, settings):
    """Protected endpoints return 401 for unknown tenant."""
    app = create_app()
    app.state.settings = settings

    # Initialize schema
    conn = await get_connection()
    try:
        for sql in TABLES:
            await conn.execute(sql)
        for sql in INDEXES:
            await conn.execute(sql)
        await conn.commit()
    finally:
        await conn.close()

    from app.middleware.auth import StubAuthMiddleware
    from app.api.tenants import settings_dep as _sd
    import app.api.tenants as tenants_module
    tenants_module.settings_dep = settings

    app.add_middleware(StubAuthMiddleware, settings=settings)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(
            "/api/tenants/config",
            headers={"X-Tenant-ID": "unknown_tenant"},
        )
        assert response.status_code == 401


@pytest.mark.asyncio
async def test_config_loads_successfully():
    """Config loads from config.json with all required keys."""
    from app.config import load_config
    import json

    settings = load_config("config.json")
    assert settings.server_port == 8000
    assert settings.database_path == "data/entities.db"
    assert settings.upload_dir == "data/uploads"
    assert settings.max_upload_size_mb == 10
    assert settings.model_name == "dslim/bert-base-NER"
    assert "tenantA" in settings.test_users
    assert "tenantB" in settings.test_users


@pytest.mark.asyncio
async def test_logging_produces_valid_json():
    """Log lines parse as valid JSON with required fields."""
    import json
    import logging
    from app.logging_config import JSONFormatter

    logger = logging.getLogger("test_json")
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

    # Capture the output
    import io
    stream = io.StringIO()
    handler.stream = stream

    logger.info("Test log message", extra={"tenant_id": "tenantA", "document_id": 42})

    line = stream.getvalue().strip()
    entry = json.loads(line)

    assert entry["level"] == "INFO"
    assert entry["message"] == "Test log message"
    assert entry["tenant_id"] == "tenantA"
    assert entry["document_id"] == 42
    assert "timestamp" in entry
