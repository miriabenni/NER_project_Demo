# Tasks

## 1. Dependencies

- [x] 1.1 Add `pymupdf` and `python-multipart` to requirements.txt and verify installation succeeds with `pip install -r requirements.txt`
- [x] 1.2 Verify `fitz` import works from `pymupdf` and `UploadFile` import works from `fastapi`

## 2. Pydantic Models

- [x] 2.1 Implement `TenantConfig` and `TenantConfigUpdate` schemas in `app/models/tenant.py` with entity_types (list of PER/ORG/LOC/MISC) and display_labels mapping, verified by schema validation tests
- [x] 2.2 Implement `DocumentUpload` and `DocumentListResponse` schemas in `app/models/document.py` with filename, format, size_bytes, processing_status, and pagination fields, verified by schema validation tests

## 3. Tenant Config Service

- [x] 3.1 Implement `TenantConfigService` in `app/services/tenant.py` with methods `get_config(tenant_id)` and `update_config(tenant_id, config)`, using parameterized queries, verified by unit tests covering valid/invalid entity types
- [x] 3.2 Add entity type validation (must be in {PER, ORG, LOC, MISC}) returning 400 on invalid type, verified by test with invalid entity type

## 4. Tenant Config API

- [x] 4.1 Implement GET `/api/tenants/{tenant_id}/config` endpoint in `app/api/tenants.py` returning active entity types with display labels, verified by integration test returning 200 with correct config
- [x] 4.2 Implement PUT `/api/tenants/{tenant_id}/config` endpoint with admin-only authorization (403 for non-admin), verified by integration tests for both admin (200) and user (403) roles
- [x] 4.3 Verify entity type validation rejects invalid types with 400, confirmed by integration test

## 5. Document Service

- [x] 5.1 Implement `DocumentService` in `app/services/document.py` with method `save_document(tenant_id, filename, content, format)` that writes file to `data/uploads/{tenant_id}/` and creates DB record, verified by unit test confirming file on disk and DB record
- [x] 5.2 Implement `list_documents(tenant_id, limit, offset)` returning paginated results with total count, verified by unit test with multiple documents
- [x] 5.3 Implement `extract_text(file_path, format)` using standard read for TXT and `fitz` for PDF, returning text content, verified by unit tests for both formats
- [x] 5.4 Implement `validate_pdf_has_text_layer(file_path)` using `fitz` to check PDF has extractable text, returning boolean, verified by test with text-layer PDF returning True

## 6. Document API

- [x] 6.1 Implement POST `/api/documents/upload` endpoint in `app/api/documents.py` with multipart file handling, size validation (≤10 MB), format validation (txt/pdf only), and PDF text layer check, verified by integration tests for valid TXT (201), valid PDF (201), oversized file (400), unsupported format (400)
- [x] 6.2 Implement GET `/api/documents` endpoint with default pagination (limit=50, max=100), tenant isolation, and total count in response, verified by integration test confirming pagination and tenant isolation
- [x] 6.3 Register the documents router in `main.py`'s `create_app()` function and verify both endpoints are accessible via health-check-style request

## 7. Tests

- [x] 7.1 Add unit tests for tenant config service in `tests/test_tenant_config.py` covering entity type validation, config CRUD, and role checks, verified by `pytest tests/test_tenant_config.py -v`
- [x] 7.2 Add integration tests for document upload in `tests/test_upload.py` covering valid TXT, valid PDF, oversized rejection, format rejection, and text layer check, verified by `pytest tests/test_upload.py -v`
- [x] 7.3 Add integration tests for document listing in `tests/test_documents.py` covering pagination, tenant isolation, and status fields, verified by `pytest tests/test_documents.py -v`
- [x] 7.4 Add integration tests for tenant config endpoints in `tests/test_tenant_config_api.py` covering GET config, PUT config, admin-only enforcement, verified by `pytest tests/test_tenant_config_api.py -v`

## 8. Integration Verification

- [x] 8.1 Run full test suite `pytest tests/ -v` and confirm all tests pass including CAP-1 baseline tests and new CAP-2 tests
