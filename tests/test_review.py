"""End-to-end review flows: RS-003 audit trail and RS-002 tenant isolation."""

import pytest
from fastapi.testclient import TestClient

from app.api.tenants import set_settings
from app.database.connection import execute_insert, execute_query
from app.middleware.auth import StubAuthMiddleware
from app.services.tenant import seed_all_tenants


def _client(settings) -> TestClient:
    import main as main_module

    app = main_module.create_app()
    app.state.settings = settings
    set_settings(settings)
    app.add_middleware(StubAuthMiddleware, settings=settings)
    return TestClient(app)


def _a(tenant: str, username: str) -> dict[str, str]:
    return {"X-Tenant-ID": tenant, "X-Username": username}


async def _seed_documents() -> tuple[int, int]:
    doc_a = await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
        "VALUES ('tenantA', 'a.txt', 'txt', 64, 'complete')"
    )
    doc_b = await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
        "VALUES ('tenantB', 'b.txt', 'txt', 64, 'complete')"
    )
    for tenant, document, text, entity_type in (
        ("tenantA", doc_a, "John Smith", "PER"),
        ("tenantA", doc_a, "Acme Corp", "ORG"),
        ("tenantB", doc_b, "Secret Person", "PER"),
    ):
        await execute_insert(
            "INSERT INTO extracted_entities "
            "(document_id, tenant_id, matched_text, entity_type, confidence, "
            "start_position, end_position, model_name) "
            "VALUES (?, ?, ?, ?, 0.97, 0, 10, 'dslim/bert-base-NER')",
            (document, tenant, text, entity_type),
        )
    return doc_a, doc_b


@pytest.mark.asyncio
async def test_rs003_correction_audit_trail(inmem_db, settings):
    """A correction keeps the original value and records who made it, when."""
    await seed_all_tenants(settings)
    doc_a, _ = await _seed_documents()
    client = _client(settings)

    listed = client.get("/api/entities?type=PER", headers=_a("tenantA", "userA"))
    assert listed.status_code == 200
    entity = next(
        item for item in listed.json()["entities"] if item["matched_text"] == "John Smith"
    )

    review = client.patch(
        f"/api/entities/{entity['id']}/review",
        headers=_a("tenantA", "userA"),
        json={"action": "corrected", "corrected_value": "Jane Smith"},
    )
    assert review.status_code == 200
    correction = review.json()
    assert correction["original_value"] == "John Smith"
    assert correction["corrected_value"] == "Jane Smith"
    assert correction["correction_type"] == "corrected"
    assert correction["created_at"] is not None
    users = await execute_query(
        "SELECT id FROM users WHERE tenant_id = 'tenantA' AND username = 'userA'"
    )
    assert correction["user_id"] == users[0]["id"]

    unchanged = client.get(f"/api/documents/{doc_a}", headers=_a("tenantA", "userA"))
    assert unchanged.status_code == 200
    assert any(
        item["matched_text"] == "John Smith"
        for item in unchanged.json()["entities"]
    )

    history = client.get(
        f"/api/entities/{entity['id']}/corrections", headers=_a("tenantA", "userA")
    )
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert history.json()["corrections"][0]["original_value"] == "John Smith"


@pytest.mark.asyncio
async def test_rs002_cross_tenant_isolation_on_review_surfaces(inmem_db, settings):
    """Tenant B cannot list, review, open or read the audit trail of tenant A data."""
    await seed_all_tenants(settings)
    doc_a, _ = await _seed_documents()
    client = _client(settings)

    tenant_a_entities = client.get("/api/entities", headers=_a("tenantA", "adminA"))
    assert tenant_a_entities.json()["total"] == 2
    entity_a = next(
        item
        for item in tenant_a_entities.json()["entities"]
        if item["matched_text"] == "John Smith"
    )

    tenant_b_entities = client.get("/api/entities", headers=_a("tenantB", "adminB"))
    assert tenant_b_entities.json()["total"] == 1
    assert all(
        item["tenant_id"] == "tenantB" for item in tenant_b_entities.json()["entities"]
    )

    assert client.patch(
        f"/api/entities/{entity_a['id']}/review",
        headers=_a("tenantB", "adminB"),
        json={"action": "wrong"},
    ).status_code == 404
    assert client.get(
        f"/api/entities/{entity_a['id']}/corrections", headers=_a("tenantB", "adminB")
    ).status_code == 404
    assert client.get(
        f"/api/documents/{doc_a}", headers=_a("tenantB", "adminB")
    ).status_code == 404

    corrections = await execute_query("SELECT COUNT(*) AS cnt FROM entity_corrections")
    assert corrections[0]["cnt"] == 0
