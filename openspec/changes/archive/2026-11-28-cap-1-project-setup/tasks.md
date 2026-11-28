# Tasks

## 1. Project Scaffold

- [x] 1.1 Create directory structure: `app/api/`, `app/services/`, `app/models/`, `app/middleware/`, `app/database/`, `data/`, `data/uploads/`, `models/`, `static/`, `tests/` and verify all directories exist
- [x] 1.2 Create `requirements.txt` with fastapi, uvicorn, transformers, torch, pymupdf, aiosqlite, python-multipart, pytest, pytest-asyncio, httpx and verify `pip install -r requirements.txt` succeeds
- [x] 1.3 Create `config.json` with server_port, database_path, upload_dir, max_upload_size_mb, and test_users (2 tenants with admin and user roles) and verify it parses as valid JSON
- [x] 1.4 Create `start.sh` deployment script that runs `python main.py` and verify it is executable
- [x] 1.5 Create `app/__init__.py` for all packages and verify imports resolve

## 2. Database Layer

- [x] 2.1 Implement `app/database/connection.py` with async connection pool using aiosqlite, WAL mode PRAGMA, and `get_db()` dependency and verify a connection can be obtained and closed
- [x] 2.2 Implement `app/database/schema.py` with SQL for all 6 tables (tenants, tenant_entity_types, users, documents, extracted_entities, entity_corrections) and 7 indexes, plus `init_db()` that creates them on first run and verify schema creation on a fresh in-memory database
- [x] 2.3 Write test `tests/test_schema.py` verifying table creation, WAL mode, and CHECK constraints pass for all tables and indexes

## 3. Configuration and Logging

- [x] 3.1 Implement configuration loading from `config.json` with CLI `--config` override and environment variable fallback, verifying all required keys are present and verify config loads with default file
- [x] 3.2 Implement structured JSON logger that outputs JSON for key operations (upload, extraction, errors, corrections) with tenant_id and document_id fields and verify a log line parses as valid JSON with required fields

## 4. Middleware — Auth and Isolation

- [x] 4.1 Implement `app/middleware/auth.py` StubAuthMiddleware that reads `X-Tenant-ID` header, validates tenant exists in config with users, injects `tenant_id` and `role` into request state, and returns 401 for missing/invalid header; verify 200 for valid header and 401 for missing header
- [x] 4.2 Implement `app/middleware/isolation.py` TenantIsolationMiddleware that wraps data-access methods to inject `tenant_id` parameter into every query; verify that queries always include tenant_id filter
- [x] 4.3 Write test `tests/test_isolation.py` verifying cross-tenant isolation: tenant A queries return only tenant A records, tenant B sees zero of tenant A's records

## 5. Health Endpoint

- [x] 5.1 Create `GET /health` endpoint returning `{"status": "ok"}` with 200 status, exempt from auth middleware, and verify it returns 200 without `X-Tenant-ID` header

## 6. Model Pre-loading

- [x] 6.1 Implement NER pipeline pre-loading at startup: `pipeline("ner", model="dslim/bert-base-NER")` stored in app state, reused for all extractions; verify pipeline object is created during startup and accessible as a shared resource
- [x] 6.2 Verify model loads from `models/` cache on subsequent starts (cached model path configured in transformers)

## 7. Application Entry Point

- [x] 7.1 Create `main.py` that loads config, initializes database schema, pre-loads NER pipeline, sets up middleware stack, registers health endpoint, and starts uvicorn; verify the server starts and health endpoint responds
- [x] 7.2 Write integration test `tests/test_main.py` verifying server startup sequence: config loaded → schema created → model loaded → server running

## 8. Tenant API Foundation

- [x] 8.1 Create `app/models/tenant.py` with Pydantic schemas for Tenant and TenantEntityType and verify schema validation works
- [x] 8.2 Create `app/services/tenant.py` with functions to seed test users from config and to query tenant entity types; verify test users are created at startup
- [x] 8.3 Create `app/api/tenants.py` with `GET /api/tenants/config` endpoint (authenticated) and verify it returns config for the authenticated tenant
