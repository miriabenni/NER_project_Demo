"""Tenant service — seed test users and query tenant entity types."""

import logging

from app.config import Settings
from app.database.connection import execute_insert, execute_query
from app.models.tenant import TenantEntityType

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
