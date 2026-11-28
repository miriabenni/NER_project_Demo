# Design

## Context

CAP-1 established the project scaffold with FastAPI, SQLite schema (all 6 tables including `tenant_entity_types` and `documents`), stub auth middleware, tenant isolation layer, structured logging, health endpoint, and model pre-loading. The database tables for tenant entity types and documents exist but no endpoints or services populate or query them.

## Goals / Non-Goals

**Goals:**
- Implement tenant entity type configuration endpoints (GET/PUT) with admin-only write access
- Implement document upload endpoint with file type and size validation
- Implement paginated document listing endpoint with tenant isolation
- Integrate PyMuPDF for PDF text extraction validation
- Wire new endpoints into the existing FastAPI router with auth middleware

**Non-Goals:**
- Entity extraction processing (background task implementation — CAP-3)
- Entity review and correction endpoints (CAP-4)
- Frontend UI implementation (CAP-4)
- OCR for scanned PDFs

## Decisions

### 1. Single tenant_config endpoint with PUT for full replacement
The PUT endpoint replaces the entire entity type configuration for a tenant. This is simpler than individual enable/disable endpoints and matches the admin workflow of selecting a set of types at once.

**Alternatives considered:**
- PATCH per-entity-type endpoints: More flexible but more complex routing and state management.
- Separate enable/disable endpoints: Requires more endpoints and partial state tracking.

### 2. Inline file validation in upload handler
File size and format validation happens synchronously in the upload handler before the document record is created. This avoids storing rejected files.

**Alternatives considered:**
- Async validation after storage: Wastes disk space for rejected files.

### 3. PyMuPDF text layer check at upload time
For PDF uploads, we use `fitz.open()` and `page.get_text()` to verify the PDF has a text layer. If all pages return empty text, the file is rejected as a scanned PDF.

**Alternatives considered:**
- Defer text layer check to extraction time: Delays rejection, wastes extraction resources.

### 4. File storage path: `data/uploads/{tenant_id}/{filename}`
Files are stored in tenant-scoped subdirectories to prevent filename collisions across tenants and simplify cleanup.

### 5. Document record created before background dispatch
The document record is created with status "uploaded" before the extraction task is dispatched. This ensures the document appears in listings immediately. CAP-3's extraction task then transitions status to "extracting" and "complete"/"error".

## Risks / Trade-offs

[Risk] Large file uploads block the event loop during validation → **Mitigation**: Use `python-multipart` which streams multipart data; file size check uses a running byte counter that rejects before full read.

[Risk] Filename collisions across tenants → **Mitigation**: Each tenant gets its own subdirectory under `data/uploads/`.

[Risk] SQLite concurrent writes from multiple upload requests → **Mitigation**: SQLite WAL mode handles concurrent readers; writes are serialized. For a single-process deployment, contention is low.

[Risk] PDF text extraction at upload time adds latency → **Mitigation**: The text layer check only reads enough to verify text exists; it does not extract full text for NER. Full extraction happens in CAP-3's background task.

## Migration Plan

No migration needed. The `tenant_entity_types` and `documents` tables already exist from CAP-1 schema. This capability adds:
- New API endpoints (non-breaking additions)
- New service modules
- New dependencies (`pymupdf`, `python-multipart`)
- New router registration in `main.py`

Rollback: Revert the commit; endpoints disappear. No data migration required.

## Open Questions

None — all technical decisions are resolved by existing ADRs and the TDD.
