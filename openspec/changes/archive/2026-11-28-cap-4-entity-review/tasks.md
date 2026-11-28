# Tasks

## 1. Review schemas and tenant-scoped entity reads

- [x] 1.1 Extend `app/models/entity.py` with a review request schema that accepts `action` (alias `correction_type`), restricts it to `correct|wrong|corrected`, and requires a non-empty `corrected_value` only for `corrected`; verify with schema tests covering all three valid actions, the alias, and rejection of invalid actions and mismatched values
- [x] 1.2 Implement tenant-scoped reads in a new `app/services/entity.py` — `list_entities(tenant_id, entity_type, limit, offset)`, `get_entity(entity_id, tenant_id)`, `list_corrections(entity_id, tenant_id, limit, offset)`, `get_document_detail(document_id, tenant_id)` and `get_user_id_for_tenant(tenant_id, username)` — using only parameterized statements, an allowlisted type filter and `total`-bearing pagination; verify with async tests against the `inmem_db` fixture that include cross-tenant rows and assert zero leakage

## 2. Additive correction persistence and audit logging

- [x] 2.1 Implement `record_correction(entity_id, tenant_id, user_id, action, corrected_value)` in `app/services/entity.py`: derive `original_value` from the tenant-scoped entity row on the server, append a new `entity_corrections` row in one transaction, never update `extracted_entities`, and reject `corrected` without a value plus `correct|wrong` with a value; verify with tests asserting the correction fields, unchanged matched_text after repeated reviews, and no write on invalid input
- [x] 2.2 Emit a structured JSON log entry on every successful correction with `operation`, `tenant_id`, `entity_id`, `user_id` and `correction_type` and no entity text, and a warning on failed authorization; verify by capturing log records and asserting the emitted fields and absence of matched/corrected text
- [x] 2.3 Verify every new service statement binds `tenant_id` (and `entity_id`/`user_id`) as a parameter and that cross-tenant entity, correction and document lookups return no rows, by running the service tests with tenant A and tenant B records side by side

## 3. API endpoints and application wiring

- [x] 3.1 Add `app/api/entities.py` with `GET /api/entities` (`type` filter plus `limit`/`offset`, 400 on invalid type), `PATCH /api/entities/{id}/review` (validation, 404 for foreign/unknown entities, 401 for unresolved user) and `GET /api/entities/{id}/corrections` (paginated, 404 for foreign entities); verify with `TestClient` integration tests for each endpoint
- [x] 3.2 Add `GET /api/documents/{id}` to `app/api/documents.py` returning document metadata plus its extracted entities with tenant ownership enforced; verify with `TestClient` tests for a complete document and a cross-tenant 403/404
- [x] 3.3 Register the entities router and a `GET /` route serving `static/index.html` in `main.py`, and exempt only the static shell path (`/`) from stub auth alongside the existing `/static/` and `/health` exemptions; verify by asserting `GET /` returns 200 without an `X-Tenant-ID` header while `/api/entities` still returns 401 without it

## 4. Single-page frontend

- [x] 4.1 Replace the `static/index.html` placeholder with one vanilla-JS page providing upload, document list and entity review views, sending tenant and username headers on every API call and offering the three review actions; verify with a test asserting the served page contains all three views and the API calls they use, with no build step required

## 5. Integration verification

- [x] 5.1 Add `tests/test_review.py` covering RS-003 (correction audit trail with user, timestamp and preserved original) and RS-002 (cross-tenant entity listing, review, history and document-detail isolation), with all records created in the per-test `inmem_db` fixture; verify by running that test file with `pytest`
- [x] 5.2 Run the full suite `pytest tests/ -v` and confirm the new review tests pass alongside every CAP-1, CAP-2 and CAP-3 test
