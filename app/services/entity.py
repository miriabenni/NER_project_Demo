"""Tenant-scoped entity read and review services.

Every statement binds the authenticated tenant id as a parameter. Entity and
document lookups require both the resource id and the tenant id, so a foreign
or unknown id yields no row; no existence information crosses a tenant
boundary.
"""

import logging
from typing import Any

from app.database.connection import execute_insert, execute_query
from app.models.entity import ENTITY_TYPES

logger = logging.getLogger(__name__)

CORRECTION_ACTIONS: tuple[str, ...] = ("correct", "wrong", "corrected")

ENTITY_COLUMNS = (
    "id, document_id, tenant_id, matched_text, entity_type, confidence, "
    "start_position, end_position, model_name, extraction_timestamp"
)
CORRECTION_COLUMNS = (
    "id, entity_id, tenant_id, original_value, corrected_value, "
    "correction_type, user_id, created_at"
)
DOCUMENT_COLUMNS = (
    "id, tenant_id, filename, format, size_bytes, upload_timestamp, "
    "processing_status, error_message"
)


class EntityNotFoundError(LookupError):
    """The entity (or its owning document) is not visible to this tenant."""


class InvalidReviewError(ValueError):
    """The requested review action or value combination is invalid."""


def _bounded_limit(limit: int) -> int:
    """Clamp a page size to the API contract (1..100)."""
    return min(max(1, limit), 100)


def validate_entity_type(entity_type: str | None) -> None:
    """Reject a type filter outside the supported allowlist."""
    if entity_type is not None and entity_type not in ENTITY_TYPES:
        raise ValueError(f"Unsupported entity type: {entity_type}")


def validate_review(action: str, corrected_value: str | None) -> None:
    """Validate a review action before any write occurs."""
    if action not in CORRECTION_ACTIONS:
        raise InvalidReviewError(f"Unsupported review action: {action}")
    if action == "corrected":
        if corrected_value is None or not corrected_value.strip():
            raise InvalidReviewError("corrected_value is required for action 'corrected'")
    elif corrected_value is not None:
        raise InvalidReviewError("corrected_value is only allowed for action 'corrected'")


async def list_entities(
    tenant_id: str,
    entity_type: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """List a tenant's extracted entities, optionally filtered by type."""
    validate_entity_type(entity_type)
    limit = _bounded_limit(limit)

    where = "tenant_id = ?"
    params: list[Any] = [tenant_id]
    if entity_type is not None:
        where += " AND entity_type = ?"
        params.append(entity_type)

    count_rows = await execute_query(
        f"SELECT COUNT(*) AS cnt FROM extracted_entities WHERE {where}",
        tuple(params),
    )
    total = count_rows[0]["cnt"] if count_rows else 0
    rows = await execute_query(
        f"SELECT {ENTITY_COLUMNS} FROM extracted_entities WHERE {where} "
        "ORDER BY id DESC LIMIT ? OFFSET ?",
        tuple([*params, limit, offset]),
    )
    return {
        "entities": [dict(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


async def get_entity(entity_id: int, tenant_id: str) -> dict[str, Any] | None:
    """Return an entity only when it belongs to the given tenant."""
    rows = await execute_query(
        f"SELECT {ENTITY_COLUMNS} FROM extracted_entities WHERE id = ? AND tenant_id = ?",
        (entity_id, tenant_id),
    )
    return dict(rows[0]) if rows else None


async def list_corrections(
    entity_id: int,
    tenant_id: str,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """List the audit history of an entity, scoped to the owning tenant."""
    limit = _bounded_limit(limit)
    count_rows = await execute_query(
        "SELECT COUNT(*) AS cnt FROM entity_corrections "
        "WHERE entity_id = ? AND tenant_id = ?",
        (entity_id, tenant_id),
    )
    total = count_rows[0]["cnt"] if count_rows else 0
    rows = await execute_query(
        f"SELECT {CORRECTION_COLUMNS} FROM entity_corrections "
        "WHERE entity_id = ? AND tenant_id = ? "
        "ORDER BY id ASC LIMIT ? OFFSET ?",
        (entity_id, tenant_id, limit, offset),
    )
    return {
        "corrections": [dict(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


async def get_document_detail(
    document_id: int,
    tenant_id: str,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any] | None:
    """Return a tenant's document metadata plus its entities (paginated)."""
    limit = _bounded_limit(limit)
    rows = await execute_query(
        f"SELECT {DOCUMENT_COLUMNS} FROM documents WHERE id = ? AND tenant_id = ?",
        (document_id, tenant_id),
    )
    if not rows:
        return None

    detail = dict(rows[0])
    entities = await list_entities_for_document(document_id, tenant_id, limit, offset)
    detail.update(entities)
    return detail


async def list_entities_for_document(
    document_id: int,
    tenant_id: str,
    limit: int = 50,
    offset: int = 0,
) -> dict[str, Any]:
    """List a document's entities with the owning tenant bound to both reads."""
    limit = _bounded_limit(limit)
    count_rows = await execute_query(
        "SELECT COUNT(*) AS cnt FROM extracted_entities "
        "WHERE document_id = ? AND tenant_id = ?",
        (document_id, tenant_id),
    )
    total = count_rows[0]["cnt"] if count_rows else 0
    rows = await execute_query(
        f"SELECT {ENTITY_COLUMNS} FROM extracted_entities "
        "WHERE document_id = ? AND tenant_id = ? "
        "ORDER BY id ASC LIMIT ? OFFSET ?",
        (document_id, tenant_id, limit, offset),
    )
    return {
        "entities": [dict(row) for row in rows],
        "entities_total": total,
        "entities_limit": limit,
        "entities_offset": offset,
    }


async def get_user_id_for_tenant(tenant_id: str, username: str) -> int | None:
    """Resolve a username to the user id within the authenticated tenant."""
    rows = await execute_query(
        "SELECT id FROM users WHERE username = ? AND tenant_id = ?",
        (username, tenant_id),
    )
    return rows[0]["id"] if rows else None


async def record_correction(
    entity_id: int,
    tenant_id: str,
    user_id: int,
    action: str,
    corrected_value: str | None = None,
) -> dict[str, Any]:
    """Append a correction record without ever modifying the extracted entity.

    ``original_value`` is read from the tenant-scoped entity row on the server;
    a client cannot supply or alter it.
    """
    validate_review(action, corrected_value)

    entity = await get_entity(entity_id, tenant_id)
    if entity is None:
        raise EntityNotFoundError(f"Entity {entity_id} is not available to this tenant")

    stored_value = corrected_value if action == "corrected" else None
    correction_id = await execute_insert(
        "INSERT INTO entity_corrections "
        "(entity_id, tenant_id, original_value, corrected_value, correction_type, user_id) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (entity_id, tenant_id, entity["matched_text"], stored_value, action, user_id),
    )

    logger.info(
        "Entity %s reviewed by tenant %s: %s",
        entity_id,
        tenant_id,
        action,
        extra={
            "operation": "entity_correction",
            "tenant_id": tenant_id,
            "entity_id": entity_id,
            "user_id": user_id,
            "correction_type": action,
        },
    )

    rows = await execute_query(
        f"SELECT {CORRECTION_COLUMNS} FROM entity_corrections "
        "WHERE id = ? AND tenant_id = ?",
        (correction_id, tenant_id),
    )
    return dict(rows[0])
