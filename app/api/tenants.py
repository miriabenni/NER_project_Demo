"""Tenant configuration API endpoints."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from starlette.requests import Request

from app.config import Settings
from app.models.tenant import TenantConfig, TenantConfigUpdate
from app.services.tenant import get_tenant_config, get_user_role, update_tenant_config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/tenants", tags=["tenants"])


def get_tenant_id_from_request(request: Request) -> str:
    """Extract tenant_id from authenticated request state.

    Raises 401 if tenant_id is not present (auth middleware should have rejected).
    """
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=401, detail="Authentication required")
    return tenant_id


def get_username_from_request(request: Request) -> str:
    """Extract username from authenticated request state."""
    username = getattr(request.state, "username", "")
    return username


@router.get("/config")
async def get_config_endpoint(request: Request) -> TenantConfig:
    """Get configuration for the authenticated tenant.

    Returns tenant_id, enabled entity types, and upload limits.
    """
    tenant_id = get_tenant_id_from_request(request)
    config = await get_tenant_config(tenant_id)
    logger.info("Retrieved tenant config for tenant %s", tenant_id)
    return config


@router.put("/config")
async def update_config_endpoint(
    request: Request,
    config_update: TenantConfigUpdate,
    settings: Settings = Depends(lambda: _get_settings()),
) -> TenantConfig:
    """Update tenant entity type configuration (admin only).

    Replaces all existing entity types with the new configuration.
    Only users with admin role may update configuration.
    """
    tenant_id = get_tenant_id_from_request(request)
    username = get_username_from_request(request)

    # Check admin role
    role = await get_user_role(tenant_id, username)
    if role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Only admin users may update tenant configuration",
        )

    config = await update_tenant_config(tenant_id, config_update)
    logger.info(
        "Updated tenant config for tenant %s by user %s",
        tenant_id,
        username,
    )
    return config


# Module-level settings reference (set during app creation)
_settings: Settings | None = None


def _get_settings() -> Settings:
    """Get the current settings instance."""
    if _settings is None:
        raise HTTPException(
            status_code=500,
            detail="Application settings not initialized",
        )
    return _settings


def set_settings(settings: Settings) -> None:
    """Set the settings instance (called during app creation)."""
    global _settings
    _settings = settings
