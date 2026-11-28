"""Service-layer tests for entity reads and corrections (tasks 1.2, 2.x)."""

import logging

import pytest

from app.database.connection import execute_insert, execute_query
from app.services.entity import (
    EntityNotFoundError,
    InvalidReviewError,
    get_document_detail,
    get_entity,
    get_user_id_for_tenant,
    list_corrections,
    list_entities,
    record_correction,
)
from app.services.tenant import seed_all_tenants


async def _add_document(tenant_id: str, filename: str) -> int:
    return await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
        "VALUES (?, ?, 'txt', 64, 'complete')",
        (tenant_id, filename),
    )


async def _add_entity(
    tenant_id: str, document_id: int, text: str, entity_type: str = "PER"
) -> int:
    return await execute_insert(
        "INSERT INTO extracted_entities "
        "(document_id, tenant_id, matched_text, entity_type, confidence, "
        "start_position, end_position, model_name) "
        "VALUES (?, ?, ?, ?, 0.97, 10, 20, 'dslim/bert-base-NER')",
        (document_id, tenant_id, text, entity_type),
    )


@pytest.mark.asyncio
async def test_list_entities_filter_pagination_and_isolation(inmem_db, settings):
    await seed_all_tenants(settings)
    doc_a = await _add_document("tenantA", "a.txt")
    doc_b = await _add_document("tenantB", "b.txt")
    await _add_entity("tenantA", doc_a, "Alice", "PER")
    await _add_entity("tenantA", doc_a, "Acme", "ORG")
    await _add_entity("tenantB", doc_b, "Bob", "PER")

    all_a = await list_entities("tenantA")
    assert all_a["total"] == 2
    assert len(all_a["entities"]) == 2
    assert all(e["tenant_id"] == "tenantA" for e in all_a["entities"])

    per_a = await list_entities("tenantA", entity_type="PER")
    assert per_a["total"] == 1
    assert per_a["entities"][0]["matched_text"] == "Alice"

    page = await list_entities("tenantA", limit=1, offset=1)
    assert page["total"] == 2
    assert len(page["entities"]) == 1

    only_b = await list_entities("tenantB")
    assert only_b["total"] == 1
    assert only_b["entities"][0]["matched_text"] == "Bob"

    with pytest.raises(ValueError):
        await list_entities("tenantA", entity_type="BADTYPE")


@pytest.mark.asyncio
async def test_entity_and_document_detail_are_tenant_scoped(inmem_db, settings):
    await seed_all_tenants(settings)
    doc_a = await _add_document("tenantA", "a.txt")
    doc_b = await _add_document("tenantB", "b.txt")
    entity_a = await _add_entity("tenantA", doc_a, "Alice")
    await _add_entity("tenantB", doc_b, "Bob")

    assert (await get_entity(entity_a, "tenantA"))["matched_text"] == "Alice"
    assert await get_entity(entity_a, "tenantB") is None
    assert await get_entity(99999, "tenantA") is None

    detail = await get_document_detail(doc_a, "tenantA")
    assert detail["filename"] == "a.txt"
    assert detail["entities_total"] == 1
    assert detail["entities"][0]["matched_text"] == "Alice"
    assert await get_document_detail(doc_a, "tenantB") is None


@pytest.mark.asyncio
async def test_review_appends_corrections_and_preserves_original(inmem_db, settings, caplog):
    await seed_all_tenants(settings)
    doc_id = await _add_document("tenantA", "a.txt")
    entity_id = await _add_entity("tenantA", doc_id, "John Smith")
    user_id = await get_user_id_for_tenant("tenantA", "adminA")
    assert user_id is not None
    assert await get_user_id_for_tenant("tenantB", "adminA") is None

    with caplog.at_level(logging.INFO, logger="app.services.entity"):
        first = await record_correction(entity_id, "tenantA", user_id, "correct")
        second = await record_correction(
            entity_id, "tenantA", user_id, "corrected", "Jane Smith"
        )

    assert first["original_value"] == "John Smith"
    assert first["corrected_value"] is None
    assert first["correction_type"] == "correct"
    assert second["original_value"] == "John Smith"
    assert second["corrected_value"] == "Jane Smith"
    assert second["correction_type"] == "corrected"
    assert second["user_id"] == user_id
    assert second["created_at"] is not None

    unchanged = await get_entity(entity_id, "tenantA")
    assert unchanged["matched_text"] == "John Smith"

    history = await list_corrections(entity_id, "tenantA")
    assert history["total"] == 2
    assert [c["id"] for c in history["corrections"]] == [first["id"], second["id"]]
    assert await list_corrections(entity_id, "tenantB") == {
        "corrections": [],
        "total": 0,
        "limit": 50,
        "offset": 0,
    }

    correction_logs = [
        r for r in caplog.records if getattr(r, "operation", None) == "entity_correction"
    ]
    assert len(correction_logs) == 2
    for record in correction_logs:
        assert record.tenant_id == "tenantA"
        assert record.entity_id == entity_id
        assert record.user_id == user_id
        assert record.correction_type in ("correct", "corrected")
        assert "John Smith" not in record.getMessage()
        assert "Jane Smith" not in record.getMessage()


@pytest.mark.asyncio
async def test_review_rejects_invalid_and_foreign_entities_without_writes(
    inmem_db, settings
):
    await seed_all_tenants(settings)
    doc_b = await _add_document("tenantB", "b.txt")
    entity_b = await _add_entity("tenantB", doc_b, "Bob")
    user_id = await get_user_id_for_tenant("tenantA", "adminA")

    with pytest.raises(InvalidReviewError):
        await record_correction(entity_b, "tenantA", user_id, "corrected", None)
    with pytest.raises(InvalidReviewError):
        await record_correction(entity_b, "tenantA", user_id, "correct", "Other")
    with pytest.raises(InvalidReviewError):
        await record_correction(entity_b, "tenantA", user_id, "unknown")
    with pytest.raises(EntityNotFoundError):
        await record_correction(entity_b, "tenantA", user_id, "correct")

    rows = await execute_query("SELECT COUNT(*) AS cnt FROM entity_corrections")
    assert rows[0]["cnt"] == 0
