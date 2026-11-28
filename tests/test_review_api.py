"""TestClient coverage for the review API and page shell (tasks 3.x, 4.1)."""

import logging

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


def _headers(tenant: str = "tenantA", username: str = "adminA") -> dict[str, str]:
    return {"X-Tenant-ID": tenant, "X-Username": username}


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
async def test_entity_list_endpoint_filter_pagination_and_auth(inmem_db, settings):
    await seed_all_tenants(settings)
    doc_a = await _add_document("tenantA", "a.txt")
    doc_b = await _add_document("tenantB", "b.txt")
    await _add_entity("tenantA", doc_a, "Alice", "PER")
    await _add_entity("tenantA", doc_a, "Acme", "ORG")
    await _add_entity("tenantB", doc_b, "Bob", "PER")

    client = _client(settings)
    all_entities = client.get("/api/entities", headers=_headers())
    assert all_entities.status_code == 200
    assert all_entities.json()["total"] == 2

    filtered = client.get("/api/entities?type=PER", headers=_headers())
    assert filtered.json()["total"] == 1
    assert filtered.json()["entities"][0]["matched_text"] == "Alice"

    paged = client.get("/api/entities?limit=1&offset=1", headers=_headers())
    assert len(paged.json()["entities"]) == 1
    assert paged.json()["total"] == 2

    assert client.get("/api/entities?type=BAD", headers=_headers()).status_code == 400
    assert client.get("/api/entities").status_code == 401

    tenant_b = client.get("/api/entities", headers=_headers("tenantB", "adminB"))
    assert tenant_b.json()["total"] == 1
    assert tenant_b.json()["entities"][0]["matched_text"] == "Bob"


@pytest.mark.asyncio
async def test_review_endpoint_audit_and_cross_tenant_rejection(inmem_db, settings, caplog):
    await seed_all_tenants(settings)
    doc_a = await _add_document("tenantA", "a.txt")
    entity_a = await _add_entity("tenantA", doc_a, "John Smith")

    client = _client(settings)
    response = client.patch(
        f"/api/entities/{entity_a}/review",
        headers=_headers(),
        json={"action": "corrected", "corrected_value": "Jane Smith"},
    )
    assert response.status_code == 200
    record = response.json()
    assert record["original_value"] == "John Smith"
    assert record["corrected_value"] == "Jane Smith"
    assert record["correction_type"] == "corrected"

    rows = await execute_query(
        "SELECT original_value, corrected_value, user_id FROM entity_corrections"
    )
    assert len(rows) == 1
    assert rows[0]["original_value"] == "John Smith"
    assert rows[0]["user_id"] > 0

    assert client.patch(
        f"/api/entities/{entity_a}/review",
        headers=_headers(),
        json={"action": "corrected"},
    ).status_code == 400
    with caplog.at_level(logging.WARNING, logger="app.api.entities"):
        denied = client.patch(
            f"/api/entities/{entity_a}/review",
            headers=_headers("tenantB", "adminB"),
            json={"action": "wrong"},
        )
    assert denied.status_code == 404
    denials = [
        r for r in caplog.records if getattr(r, "operation", None) == "entity_review_denied"
    ]
    assert len(denials) == 1
    assert denials[0].tenant_id == "tenantB"
    assert denials[0].entity_id == entity_a
    assert "John Smith" not in denials[0].getMessage()
    assert client.patch(
        "/api/entities/99999/review", headers=_headers(), json={"action": "wrong"}
    ).status_code == 404


@pytest.mark.asyncio
async def test_review_accepts_correction_type_alias_and_reports_history(inmem_db, settings):
    await seed_all_tenants(settings)
    doc_a = await _add_document("tenantA", "a.txt")
    entity_a = await _add_entity("tenantA", doc_a, "John Smith")

    client = _client(settings)
    first = client.patch(
        f"/api/entities/{entity_a}/review",
        headers=_headers(),
        json={"correction_type": "correct"},
    )
    assert first.status_code == 200
    second = client.patch(
        f"/api/entities/{entity_a}/review",
        headers=_headers(username="userA"),
        json={"action": "corrected", "corrected_value": "Jane Smith"},
    )
    assert second.status_code == 200

    history = client.get(f"/api/entities/{entity_a}/corrections", headers=_headers())
    assert history.status_code == 200
    data = history.json()
    assert data["total"] == 2
    assert [item["correction_type"] for item in data["corrections"]] == [
        "correct",
        "corrected",
    ]
    assert data["corrections"][0]["user_id"] != data["corrections"][1]["user_id"]

    paged = client.get(
        f"/api/entities/{entity_a}/corrections?limit=1&offset=1", headers=_headers()
    )
    assert len(paged.json()["corrections"]) == 1
    assert client.get(
        f"/api/entities/{entity_a}/corrections", headers=_headers("tenantB", "adminB")
    ).status_code == 404


@pytest.mark.asyncio
async def test_document_detail_endpoint_is_tenant_scoped(inmem_db, settings):
    await seed_all_tenants(settings)
    doc_a = await _add_document("tenantA", "a.txt")
    doc_b = await _add_document("tenantB", "b.txt")
    await _add_entity("tenantA", doc_a, "Alice")

    client = _client(settings)
    detail = client.get(f"/api/documents/{doc_a}", headers=_headers())
    assert detail.status_code == 200
    data = detail.json()
    assert data["filename"] == "a.txt"
    assert data["entities_total"] == 1
    assert data["entities"][0]["matched_text"] == "Alice"

    assert client.get(
        f"/api/documents/{doc_a}", headers=_headers("tenantB", "adminB")
    ).status_code == 404
    assert client.get(f"/api/documents/{doc_b}", headers=_headers()).status_code == 404


def test_frontend_shell_served_without_auth_header(settings):
    client = _client(settings)
    response = client.get("/")
    assert response.status_code == 200
    html = response.text
    assert 'id="view-upload"' in html
    assert 'id="view-documents"' in html
    assert 'id="view-review"' in html
    assert "/api/documents/upload" in html
    assert "/api/entities/" in html
    assert "X-Tenant-ID" in html
    assert client.get("/api/entities").status_code == 401
