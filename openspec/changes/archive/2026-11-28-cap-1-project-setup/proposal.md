# Proposal

## Why

The NER entity extraction service is a greenfield project with no existing codebase. CAP-1 establishes the foundational infrastructure — project scaffold, database schema, stub authentication, tenant isolation, configuration, structured logging, health endpoint, and model pre-loading — that every subsequent capability (upload, extraction, review) depends on. Without this foundation, no other capability can be implemented.

## What Changes

- Create Python project scaffold with FastAPI + Uvicorn
- Create SQLite database schema with 6 tables (tenants, tenant_entity_types, users, documents, extracted_entities, entity_corrections) and 7 indexes
- Implement stub authentication middleware reading `X-Tenant-ID` header
- Implement tenant isolation layer injecting `tenant_id` into every data-access query
- Implement configuration loading from `config.json`
- Implement structured JSON logging for key operations
- Expose `GET /health` readiness endpoint (no auth required)
- Pre-load `dslim/bert-base-NER` NER pipeline at application startup
- Create `main.py` application entry point
- Create `requirements.txt` with all dependencies
- Create test infrastructure with in-memory SQLite for automated tests
- Create initial test files: schema creation, auth middleware, isolation layer

## Capabilities

### New Capabilities

- `project-setup`: Python project scaffold — FastAPI app, configuration loading, structured logging, health endpoint, model pre-loading at startup. Establishes the application entry point and runtime infrastructure.

- `database-schema`: SQLite schema initialization — 6 tables with 7 indexes created on first run, WAL mode, parameterized queries only. Tables: tenants, tenant_entity_types, users, documents, extracted_entities, entity_corrections.

- `tenant-isolation`: Cross-tenant data isolation — every database query includes `tenant_id` as a parameter, enforced at both the middleware layer and the data-access layer. Defense-in-depth satisfying the governance rule `tenant-isolation-independent-of-ai-output`.

### Modified Capabilities

(No existing capabilities — this is a greenfield project.)

## Impact

- New files: `main.py`, `requirements.txt`, `config.json`, `start.sh`
- New directories: `app/api/`, `app/services/`, `app/models/`, `app/middleware/`, `app/database/`, `data/`, `data/uploads/`, `models/`, `static/`, `tests/`, `openspec/`
- New dependencies: fastapi, uvicorn, transformers, torch, pymupdf, aiosqlite, python-multipart, pytest, pytest-asyncio, httpx
- New API surface: `GET /health` (no auth)
- New middleware: StubAuthMiddleware, TenantIsolationMiddleware
- New database: embedded SQLite at `data/entities.db`

## Non-goals

- Document upload (CAP-2)
- Entity extraction (CAP-3)
- Entity review and correction (CAP-4)
- Frontend UI (CAP-2, CAP-4)
- Real authentication (stub only)
- Docker or container deployment (ADR-003)
- External services (no Redis, no message queues)
