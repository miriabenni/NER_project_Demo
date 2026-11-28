# Design

## Context

Greenfield project. No existing codebase. All architecture decisions resolved by three ADRs:
- ADR-001: Python 3.11+ with FastAPI + Uvicorn (async)
- ADR-002: Hugging Face transformers `pipeline()` API
- ADR-003: Single Python process, no Docker, embedded SQLite, manual host deployment

See proposal.md for motivation. This design covers how to implement the foundation capability (CAP-1) that every other capability builds on.

## Goals / Non-Goals

**Goals:**
- Working application scaffold with `main.py` entry point that starts a FastAPI server
- SQLite database with all 6 tables and 7 indexes created on first run
- Stub auth middleware reading `X-Tenant-ID` header
- Tenant isolation layer injecting `tenant_id` into every query
- Configuration from `config.json`
- Structured JSON logging
- Health endpoint at `GET /health` (no auth)
- NER model pre-loaded at startup
- Test infrastructure with in-memory SQLite

**Non-Goals:**
- Document upload endpoints (CAP-2)
- Entity extraction pipeline (CAP-3)
- Entity review endpoints (CAP-4)
- Frontend UI (CAP-2, CAP-4)

## Decisions

### 1. Module layout — `app/` package with sub-packages

The application code is organized under `app/` with sub-packages: `api/`, `services/`, `models/`, `middleware/`, `database/`. This matches the TDD directory structure and keeps related code grouped by concern.

**Alternatives considered:** flat file layout (rejected — becomes unwieldy as capabilities grow), domain-driven folders (overkill for a single monolith).

### 2. Async SQLite via `aiosqlite`

All database access uses `aiosqlite` for async operations, consistent with the async FastAPI framework. Schema initialization uses `PRAGMA journal_mode=WAL` for concurrent read/write support.

**Alternatives considered:** synchronous `sqlite3` (would block the event loop), PostgreSQL (out of scope per ADR-003).

### 3. Config from `config.json` with command-line override

Server configuration is read from `config.json` at startup, with `--config` CLI flag to specify a different file. Environment variables are supported as fallback for individual settings.

**Alternatives considered:** environment-only (less convenient for local dev), YAML config (unnecessary dependency).

### 4. Test infrastructure with in-memory SQLite

Tests use `file::memory:?cache=shared` SQLite connections, sharing the same in-memory database across test modules within a single test run. Each test file initializes the schema on its own connection.

**Alternatives considered:** temporary file-based SQLite (slower, leaves artifacts), separate DB per test (isolated but slower schema creation).

### 5. Middleware composition order

The middleware stack is: TenantIsolationMiddleware → StubAuthMiddleware → route handlers. Auth runs first to reject unauthenticated requests; isolation runs on the data-access layer below, adding `tenant_id` to queries as defense-in-depth.

**Alternatives considered:** FastAPI dependency injection for tenant context (rejected — middleware is simpler for the stub auth pattern and works at the connection level).

### 6. Model loading at startup vs lazy load

The NER pipeline is created during `main.py` startup, before the server begins accepting requests. This blocks startup by ~5 seconds on first run (download + load) but ensures zero-latency extraction on the first request.

**Alternatives considered:** lazy loading on first extraction (first request experiences ~5s delay, poor UX).

## Risks / Trade-offs

[Risk: Large model download (~440 MB) on first startup] → Mitigation: Pre-download is documented in deployment plan; model cached in `models/` for subsequent starts.

[Risk: Single-process deployment limits to one instance] → Mitigation: Acceptable for this project's scope (ADR-003); scaling is out of scope.

[Risk: SQLite WAL file growth] → Mitigation: Regular `VACUUM` can be run manually; not automated in this capability.

[Risk: Stub auth is not production security] → Mitigation: Documented as stub only; real auth is out of scope. The isolation layer still enforces tenant boundaries at the data level.

## Migration Plan

No migration needed — greenfield project. The application creates its schema on first run. Deployment is:

1. `pip install -r requirements.txt`
2. `python main.py` (or `python main.py --config config.json`)
3. On first run: schema created, model downloaded and cached, server starts

## Open Questions

None. All decisions are resolved by ADRs or the technical design document.
