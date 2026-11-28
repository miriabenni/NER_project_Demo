"""Entity listing, review and correction history endpoints."""

import logging
from typing import Any

from fastapi import APIRouter, Body, HTTPException, Query, Request
from pydantic import ValidationError

from app.api.deps import get_tenant_id_from_request
from app.models.entity import CorrectionInput
from app.services.entity import (
    EntityNotFoundError,
    InvalidReviewError,
    get_entity,
    get_user_id_for_tenant,
    list_corrections,
    list_entities,
    record_correction,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/entities", tags=["entities"])


def _denied(entity_id: int, tenant_id: str) -> None:
    """Log an authorization failure without disclosing cross-tenant data."""
    logger.warning(
        "Entity %s is not accessible to tenant %s",
        entity_id,
        tenant_id,
        extra={
            "operation": "entity_review_denied",
            "tenant_id": tenant_id,
            "entity_id": entity_id,
        },
    )


@router.get("")
async def list_entities_endpoint(
    request: Request,
    type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """List the authenticated tenant's entities, optionally filtered by type."""
    tenant_id = get_tenant_id_from_request(request)
    try:
        return await list_entities(tenant_id, entity_type=type, limit=limit, offset=offset)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/{entity_id}/review")
async def review_entity(
    entity_id: int,
    request: Request,
    payload: dict[str, Any] = Body(...),
) -> dict[str, Any]:
    """Append a review decision for an entity owned by the authenticated tenant."""
    tenant_id = get_tenant_id_from_request(request)
    try:
        review = CorrectionInput.model_validate(payload)
    except ValidationError as exc:
        raise HTTPException(status_code=400, detail="Invalid review request") from exc
    username = getattr(request.state, "username", "")
    user_id = await get_user_id_for_tenant(tenant_id, username)
    if user_id is None:
        raise HTTPException(status_code=401, detail="Unknown user for this tenant")

    try:
        return await record_correction(
            entity_id,
            tenant_id,
            user_id,
            review.action,
            review.corrected_value,
        )
    except InvalidReviewError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except EntityNotFoundError as exc:
        _denied(entity_id, tenant_id)
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{entity_id}/corrections")
async def correction_history(
    entity_id: int,
    request: Request,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
) -> dict[str, Any]:
    """Return the paginated audit history of a tenant-owned entity."""
    tenant_id = get_tenant_id_from_request(request)
    entity = await get_entity(entity_id, tenant_id)
    if entity is None:
        _denied(entity_id, tenant_id)
        raise HTTPException(status_code=404, detail="Entity not found")
    return await list_corrections(entity_id, tenant_id, limit=limit, offset=offset)
