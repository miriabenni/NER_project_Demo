"""Pydantic schemas for tenant-related data."""

from pydantic import BaseModel, Field, field_validator

VALID_ENTITY_TYPES = {"PER", "ORG", "LOC", "MISC"}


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


class TenantConfigUpdate(BaseModel):
    """Request body for updating tenant entity type configuration.

    Admin users submit this to select which entity types to extract
    and assign display labels for their tenant.
    """

    entity_types: list[dict] = Field(
        ...,
        min_length=1,
        max_length=4,
        description="List of entity type configs, each with entity_type and display_label",
    )

    @field_validator("entity_types")
    @classmethod
    def check_entity_types(cls, v: list[dict]) -> list[dict]:
        """Each entry must have a valid entity_type key in {PER, ORG, LOC, MISC}."""
        seen = set()
        for item in v:
            etype = item.get("entity_type")
            if etype not in VALID_ENTITY_TYPES:
                raise ValueError(
                    f"Invalid entity_type '{etype}'. Must be one of {sorted(VALID_ENTITY_TYPES)}"
                )
            if etype in seen:
                raise ValueError(f"Duplicate entity_type '{etype}'")
            seen.add(etype)
            if "display_label" not in item:
                raise ValueError(f"Missing display_label for entity_type '{etype}'")
        return v
