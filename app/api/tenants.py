"""Tenant configuration API endpoints."""

import logging
from fastapi import APIRouter, Depends, HTTPException
from starlette.requests import Request

from app.config import Settings
from app.database.connection import execute_query
from app.models.tenant import TenantConfig
from app.services.tenant import get_tenant_entity_types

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


@router.get("/config")
async def get_tenant_config(request: Request, settings: Settings = Depends(lambda x: settings_dep)) -> TenantConfig:
    """Get configuration for the authenticated tenant.

    Returns tenant_id, enabled entity types, and upload limits.
    """
    tenant_id = get_tenant_id_from_request(request)
    entity_types = await get_tenant_entity_types(tenant_id)
    return TenantConfig(
        tenant_id=tenant_id,
        entity_types=entity_types,
        max_upload_size_mb=settings.max_upload_size_mb,
    )


# Module-level settings reference (set during app creation)
settings_dep: Settings = Settings({})
