"""Pydantic schemas for tenant-related data."""

from pydantic import BaseModel, Field


class Tenant(BaseModel):
    """A registered tenant."""

    id: str = Field(..., min_length=1, description="Tenant identifier")
    created_at: str | None = Field(None, description="Creation timestamp")


class TenantUser(BaseModel):
    """A user belonging to a tenant."""

    id: int | None = Field(None, description="Database user id")
    username: str = Field(..., min_length=1, description="Username")
    tenant_id: str = Field(..., min_length=1, description="Tenant identifier")
    role: str = Field(..., pattern="^(admin|user)$", description="User role")


class TenantEntityType(BaseModel):
    """An entity type enabled for a tenant."""

    id: int | None = Field(None, description="Database entity type id")
    tenant_id: str = Field(..., min_length=1, description="Tenant identifier")
    entity_type: str = Field(
        ..., pattern="^(PER|ORG|LOC|MISC)$", description="Entity type code"
    )
    display_label: str = Field("", description="Human-readable label")


class TenantConfig(BaseModel):
    """Configuration returned to an authenticated tenant."""

    tenant_id: str
    entity_types: list[TenantEntityType] = []
    max_upload_size_mb: int = 10
