"""Tests for tenant config service — entity type validation and config CRUD."""

import pytest
from app.config import Settings
from app.services.tenant import get_tenant_config, update_tenant_config
from app.models.tenant import TenantConfigUpdate, VALID_ENTITY_TYPES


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
async def test_get_tenant_config_returns_default_types(inmem_db, settings):
    """GET config returns all 4 default entity types seeded at startup."""
    from app.services.tenant import seed_all_tenants
    await seed_all_tenants(settings)

    config = await get_tenant_config("tenantA")

    assert config.tenant_id == "tenantA"
    assert len(config.entity_types) == 4
    types = {et.entity_type for et in config.entity_types}
    assert types == VALID_ENTITY_TYPES


@pytest.mark.asyncio
async def test_update_config_replaces_entity_types(inmem_db, settings):
    """PUT config replaces all entity types with the new set."""
    from app.services.tenant import seed_all_tenants
    await seed_all_tenants(settings)

    update = TenantConfigUpdate(
        entity_types=[
            {"entity_type": "ORG", "display_label": "Company"},
            {"entity_type": "PER", "display_label": "Person"},
        ]
    )

    config = await update_tenant_config("tenantA", update)

    assert config.tenant_id == "tenantA"
    assert len(config.entity_types) == 2
    types = {et.entity_type for et in config.entity_types}
    assert types == {"ORG", "PER"}


@pytest.mark.asyncio
async def test_update_config_invalid_entity_type_rejected(inmem_db, settings):
    """Invalid entity type in update is rejected by schema validation."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        TenantConfigUpdate(
            entity_types=[
                {"entity_type": "INVALID", "display_label": "Bad"},
            ]
        )


@pytest.mark.asyncio
async def test_update_config_duplicate_entity_type_rejected(inmem_db, settings):
    """Duplicate entity type in update is rejected by schema validation."""
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        TenantConfigUpdate(
            entity_types=[
                {"entity_type": "PER", "display_label": "Person"},
                {"entity_type": "PER", "display_label": "Another Person"},
            ]
        )


@pytest.mark.asyncio
async def test_get_user_role_admin(inmem_db, settings):
    """get_user_role returns 'admin' for admin users."""
    from app.services.tenant import seed_all_tenants, get_user_role
    await seed_all_tenants(settings)

    role = await get_user_role("tenantA", "admin_a")

    assert role == "admin"


@pytest.mark.asyncio
async def test_get_user_role_user(inmem_db, settings):
    """get_user_role returns 'user' for regular users."""
    from app.services.tenant import seed_all_tenants, get_user_role
    await seed_all_tenants(settings)

    role = await get_user_role("tenantA", "user_a")

    assert role == "user"


@pytest.mark.asyncio
async def test_get_user_role_unknown(inmem_db, settings):
    """get_user_role returns None for unknown users."""
    from app.services.tenant import seed_all_tenants, get_user_role
    await seed_all_tenants(settings)

    role = await get_user_role("tenantA", "unknown")

    assert role is None
