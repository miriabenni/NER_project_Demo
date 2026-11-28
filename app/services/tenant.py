"""Tenant service — seed test users and manage tenant entity type configuration."""

import logging
from typing import Any

from app.config import Settings
from app.database.connection import execute_insert, execute_query, execute_write
from app.models.tenant import TenantConfig, TenantConfigUpdate, TenantEntityType, VALID_ENTITY_TYPES

logger = logging.getLogger(__name__)


async def seed_tenants_and_users(settings: Settings) -> None:
    """Create tenant records and seed test users from config on first run.

    This is called during startup for the greenfield project.
    """
    for tenant_id, users in settings.test_users.items():
        # Insert tenant record if not exists
        await execute_insert(
            "INSERT OR IGNORE INTO tenants (id) VALUES (?)",
            (tenant_id,),
        )

        # Seed users
        for user_cfg in users:
            try:
                await execute_insert(
                    "INSERT INTO users (username, tenant_id, role) VALUES (?, ?, ?)",
                    (user_cfg["username"], tenant_id, user_cfg["role"]),
                )
            except Exception as e:
                # Duplicate key is fine — user already seeded
                logger.debug(
                    "User already exists: %s@%s: %s",
                    user_cfg["username"],
                    tenant_id,
                    e,
                )

    logger.info("Seeded tenants and users from config")


async def seed_default_entity_types(tenant_id: str) -> None:
    """Insert default entity types (PER, ORG, LOC, MISC) for a tenant if not present."""
    types = [
        ("PER", "Person"),
        ("ORG", "Organisation"),
        ("LOC", "Location"),
        ("MISC", "Miscellaneous"),
    ]
    for etype, label in types:
        await execute_insert(
            "INSERT OR IGNORE INTO tenant_entity_types (tenant_id, entity_type, display_label) "
            "VALUES (?, ?, ?)",
            (tenant_id, etype, label),
        )


async def get_tenant_entity_types(tenant_id: str) -> list[TenantEntityType]:
    """Query entity types for a tenant (with tenant_id filter)."""
    rows = await execute_query(
        "SELECT id, tenant_id, entity_type, display_label "
        "FROM tenant_entity_types WHERE tenant_id = ?",
        (tenant_id,),
    )
    return [TenantEntityType(**row) for row in rows]


async def seed_all_tenants(settings: Settings) -> None:
    """Full startup seed: tenants, users, and default entity types."""
    await seed_tenants_and_users(settings)
    for tenant_id in settings.test_users.keys():
        await seed_default_entity_types(tenant_id)
    logger.info("Seeded all tenants with entity types")


async def get_tenant_config(tenant_id: str) -> TenantConfig:
    """Get tenant entity type configuration."""
    entity_types = await get_tenant_entity_types(tenant_id)
    return TenantConfig(tenant_id=tenant_id, entity_types=entity_types)


async def update_tenant_config(tenant_id: str, config_update: TenantConfigUpdate) -> TenantConfig:
    """Update tenant entity type configuration (admin only).

    Replaces all existing entity types with the new configuration.
    Uses parameterized queries for defense-in-depth.
    """
    # Delete existing entity types for this tenant
    await execute_write(
        "DELETE FROM tenant_entity_types WHERE tenant_id = ?",
        (tenant_id,),
    )

    # Insert new entity types
    for item in config_update.entity_types:
        await execute_insert(
            "INSERT INTO tenant_entity_types (tenant_id, entity_type, display_label) "
            "VALUES (?, ?, ?)",
            (tenant_id, item["entity_type"], item["display_label"]),
        )

    logger.info(
        "Updated entity types for tenant %s: %s",
        tenant_id,
        [item["entity_type"] for item in config_update.entity_types],
    )

    # Return the updated config
    entity_types = await get_tenant_entity_types(tenant_id)
    return TenantConfig(tenant_id=tenant_id, entity_types=entity_types)


async def get_user_role(tenant_id: str, username: str) -> str | None:
    """Get the role of a user within a tenant.

    Returns None if the user is not found.
    """
    rows = await execute_query(
        "SELECT role FROM users WHERE tenant_id = ? AND username = ?",
        (tenant_id, username),
    )
    if rows:
        return rows[0]["role"]
    return None
