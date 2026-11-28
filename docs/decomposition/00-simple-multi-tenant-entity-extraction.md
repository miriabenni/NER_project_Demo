# Feature Decomposition: Simple Multi-Tenant Entity Extraction Service

**Format version:** 1
**Requirement:** docs/requirement/simple-multi-tenant-entity-extraction-service.md

## Summary

A modular monolith web service allowing multiple tenants to upload documents (TXT and PDF with text layer) and automatically extract named entities using the pretrained `dslim/bert-base-NER` model. Each tenant operates in data isolation — only their own users, documents and entities are visible. Decomposition covers all 11 confirmed functional requirements across 4 capabilities: project scaffold with data store and stub auth, tenant configuration and document upload, entity extraction, and entity review with full audit trail.

## Source Documents

- Requirement: `docs/requirement/simple-multi-tenant-entity-extraction-service.md`
- Technical Design: `docs/design/simple-multi-tenant-entity-extraction-service.md`
- ADR-001: `docs/adrs/001-backend-framework-python-fastapi.md` — Python with FastAPI
- ADR-002: `docs/adrs/002-model-runtime-huggingface-transformers.md` — Hugging Face Transformers
- ADR-003: `docs/adrs/003-deployment-topology-single-process-local-host.md` — Single Process, Local Host

## Brainstorm Notes

Greenfield project — no existing codebase. All architecture decisions resolved by three ADRs:
- Backend: Python 3.11+ with FastAPI + Uvicorn (ADR-001)
- Model runtime: Hugging Face transformers `pipeline()` API (ADR-002)
- Deployment: single Python process, no Docker, embedded SQLite, manual host deployment (ADR-003)

The TDD proposes exactly 4 capabilities mapping to the BRD limit (FR-011). Dependency chain: CAP-1 (foundation) → CAP-2 (upload) → CAP-3 (extraction) → CAP-4 (review), with CAP-3 and CAP-4 each also depending directly on CAP-1 for shared auth/isolation infrastructure.

UI Design is "no" — no ui-inventory.md. The TDD describes a single-page HTML frontend with vanilla JS, minimal UI covering upload, document list, and entity review. This is included in the capabilities that expose those API surfaces (CAP-2 for upload/list, CAP-4 for review).

Governance rules apply across all capabilities: parameterized-queries-only, tenant-isolation-independent-of-ai-output, no-hardcoded-secrets, auth-check-required, tests-required-for-behavior-change, observability-minimum-for-new-services, collection-endpoints-must-paginate.

---

## CAP-1 — Project Setup

**Depends on:** none (foundation capability)
**Owning service:** —
**Satisfies:** FR-001, FR-010, NFR-OBS-001, NFR-OBS-002
**Governed by:** ADR-001 | ADR-003
**Domain:** `project-setup`

### Summary
Establishes the Python project scaffold, SQLite database schema with all 6 tables and indexes, stub authentication middleware (X-Tenant-ID header), tenant isolation layer, configuration loading, structured logging, health endpoint, and model pre-loading at startup. This is the foundation every other capability builds on.

### Requirements (ADDED)

- **Requirement: SQLite schema initialization**
  - The application SHALL create all database tables and indexes on first run.
  - Scenario: Fresh start creates schema
    - **WHEN** the application starts and `data/entities.db` does not exist
    - **THEN** the database file is created and all 6 tables (tenants, tenant_entity_types, users, documents, extracted_entities, entity_corrections) plus 7 indexes are initialized
  - Scenario: Existing schema is left intact
    - **WHEN** the application starts and `data/entities.db` already exists with valid tables
    - **THEN** no schema modification is attempted and the application proceeds

- **Requirement: Stub authentication middleware**
  - Every HTTP request SHALL carry the `X-Tenant-ID` header, or receive a 401 response.
  - Scenario: Valid tenant header
    - **WHEN** a request includes `X-Tenant-ID: tenantA` and tenantA has configured users
    - **THEN** the middleware injects `tenant_id` and `role` into the request context and the request proceeds to the handler
  - Scenario: Missing header
    - **WHEN** a request does not include the `X-Tenant-ID` header
    - **THEN** the request receives a 401 response and no handler is invoked

- **Requirement: Tenant isolation layer**
  - Every database query executed for an authenticated request SHALL include `tenant_id` as a parameter.
  - Scenario: Isolation enforced on document query
    - **WHEN** a tenant A user queries documents through the authenticated data-access layer
    - **THEN** every returned document record has `tenant_id = 'tenantA'`
  - Scenario: Cross-tenant query returns no results
    - **WHEN** a tenant B user attempts to query documents belonging to tenant A via the authenticated data-access layer
    - **THEN** zero records are returned

- **Requirement: Configuration loading**
  - The application SHALL read server configuration from `config.json` (or environment variables) at startup.
  - Scenario: Config loaded successfully
    - **WHEN** `config.json` exists with valid server_port, database_path, upload_dir, max_upload_size_mb, and test_users
    - **THEN** the application initializes with these values and no error is raised

- **Requirement: Health endpoint**
  - The application SHALL expose `GET /health` returning a 200 status indicating readiness.
  - Scenario: Health check when running
    - **WHEN** a request is sent to `GET /health`
    - **THEN** a 200 response is returned (authentication not required for health check)

- **Requirement: Structured logging**
  - The application SHALL emit structured JSON logs for key operations: upload, extraction start/end, extraction errors, and corrections.
  - Scenario: Upload logged
    - **WHEN** a document upload completes successfully
    - **THEN** a structured JSON log entry is emitted with operation type, tenant_id, and document_id

- **Requirement: Model pre-loading at startup**
  - The NER pipeline SHALL be created once during application startup and reused for all extractions.
  - Scenario: Model loaded at startup
    - **WHEN** the application starts
    - **THEN** `pipeline("ner", model="dslim/bert-base-NER")` is executed once and the pipeline object is stored for reuse

### Requirement Coverage
FR-001 (tenant isolation), FR-010 (stub auth). NFR-OBS-001 (structured logging), NFR-OBS-002 (extraction traceability — schema supports it). Covers the data-access layer, auth middleware, schema, config, health endpoint, and model initialization from the TDD architecture.

### Evidence
- `pytest` verifies schema creation on fresh start
- Integration test confirms 401 on missing header, 200 on valid header
- Cross-tenant isolation test confirms zero results for foreign tenant queries
- Log output verified to contain structured JSON with required fields

### Demonstrates Reference Scenarios
RS-002 — Cross-Tenant Isolation Verification: Tenant A uploads documents and extracts entities; Tenant B logs in and cannot see or open Tenant A's documents or entities. The stub auth middleware and tenant isolation layer directly make this scenario demonstrable.

### NFRs
- NFR-OBS-001: Structured JSON logging for key operations (upload, extraction, errors, corrections)
- NFR-OBS-002: Traceability fields (document_id, model_name, extraction_timestamp) present in extracted_entities table

### Constraints
- Python 3.11+ (ADR-001)
- No Docker (ADR-003, requirement §6)
- Embedded SQLite only, WAL mode (TDD)
- Parameterized queries only (governance rule)
- No hardcoded secrets (governance rule)

### Assumptions
- The host machine has Python 3.11+ available (ADR-003 assumption)
- The `data/` and `models/` directories exist or can be created with write permissions (ADR-003)
- Model download from Hugging Face succeeds on first run (~440 MB) (ADR-002)

### Contracts / Interfaces

**Data owned:**
- `tenants` table: id (TEXT PK), created_at (TIMESTAMP)
- `users` table: id (INTEGER PK), username (TEXT), tenant_id (TEXT FK→tenants), role (TEXT CHECK admin|user)
- `tenant_entity_types` table: id (INTEGER PK), tenant_id (TEXT FK), entity_type (TEXT CHECK PER|ORG|LOC|MISC), display_label (TEXT)

**API Surface (indicative):**
- `GET /health` — health/readiness check (no auth required)

**Middleware interfaces:**
- `StubAuthMiddleware`: reads X-Tenant-ID header, validates against tenant user table, injects tenant_id + role into request context
- `TenantIsolationMiddleware`: wraps data-access methods, injects tenant_id parameter into every query

### Implementation Notes
- The auth middleware must validate that the tenant exists and has at least one configured user; otherwise 401.
- The isolation layer is a defense-in-depth measure: even if a business-layer method forgets to filter by tenant_id, the wrapper adds it. This satisfies the governance rule `tenant-isolation-independent-of-ai-output`.
- Model pre-loading blocks startup for ~5 seconds on first run (download + load). Subsequent restarts load from local `models/` cache.
- SQLite WAL mode must be enabled: `PRAGMA journal_mode=WAL`.

### Out of scope for this capability
- Document upload, extraction, entity review — covered by CAP-2 through CAP-4
- Frontend UI — covered by CAP-2 and CAP-4
- Tenant entity type configuration UI — covered by CAP-2

---

## CAP-2 — Tenant Configuration & Document Upload

**Depends on:** CAP-1
**Owning service:** —
**Satisfies:** FR-002, FR-003, FR-004, BR-001, BR-002, BR-003, BR-004, NFR-PERF-002
**Governed by:** ADR-001
**Domain:** `tenant-config-upload`

### Summary
Enables tenant administrators to configure which entity types (PER, ORG, LOC, MISC) their tenant extracts and assign custom display labels. Enables tenant users to upload TXT and PDF documents with validation (file type, size ≤10 MB) and view document lists with processing status. Includes the document upload endpoint and the document listing endpoint with pagination.

### Requirements (ADDED)

- **Requirement: Tenant entity type configuration**
  - A tenant admin SHALL be able to select which entity types (PER, ORG, LOC, MISC) are extracted for their tenant.
  - Scenario: Admin enables specific entity types
    - **WHEN** a tenant admin submits a configuration with entity types ["ORG", "PER"]
    - **THEN** those entity types are recorded in tenant_entity_types for that tenant, and the response confirms the active types
  - Scenario: Admin sets display label
    - **WHEN** a tenant admin sets display_label "Company" for entity_type "ORG"
    - **THEN** the tenant_entity_types record reflects the display label for that tenant
  - Scenario: Invalid entity type rejected
    - **WHEN** a tenant admin submits a configuration containing an entity type not in {"PER", "ORG", "LOC", "MISC"}
    - **THEN** a 400 response is returned with a validation error

- **Requirement: Role-based authorization for tenant config**
  - Only users with admin role SHALL be permitted to modify tenant entity type configuration.
  - Scenario: User role rejected
    - **WHEN** a tenant user with role "user" attempts to PUT tenant config
    - **THEN** a 403 response is returned

- **Requirement: Document upload with validation**
  - A tenant user SHALL be able to upload a TXT file or a PDF with a text layer. Files over 10 MB or in other formats are refused with a clear message.
  - Scenario: Valid TXT upload
    - **WHEN** a tenant user uploads a 5 MB TXT file via POST /api/documents/upload
    - **THEN** a 201 response is returned with the document ID, filename, and "uploaded" status
  - Scenario: Valid PDF upload
    - **WHEN** a tenant user uploads a 5 MB PDF with text layer via POST /api/documents/upload
    - **THEN** a 201 response is returned with the document ID, filename, and "uploaded" status
  - Scenario: Oversized file rejected
    - **WHEN** a tenant user uploads a 12 MB TXT file
    - **THEN** a 400 response is returned with an error message about file size limit
  - Scenario: Unsupported format rejected
    - **WHEN** a tenant user uploads a DOCX file
    - **THEN** a 400 response is returned with an error message about unsupported format

- **Requirement: Document listing**
  - A tenant user SHALL be able to see all their tenant's documents and the processing status of each.
  - Scenario: List documents
    - **WHEN** a tenant user queries GET /api/documents with limit and offset
    - **THEN** a paginated list of documents is returned with filename, processing_status, and a total count
  - Scenario: Only tenant's documents returned
    - **WHEN** a tenant B user queries GET /api/documents
    - **THEN** only documents with tenant_id matching tenant B are returned

- **Requirement: Paginated document listing**
  - The document listing endpoint SHALL support pagination with limit and offset parameters.
  - Scenario: Default pagination
    - **WHEN** a tenant user queries GET /api/documents without limit/offset parameters
    - **THEN** the response returns up to 50 items with total count
  - Scenario: Custom pagination
    - **WHEN** a tenant user queries GET /api/documents?limit=10&offset=20
    - **THEN** the response returns items 21-30 with total count

### Requirement Coverage
FR-002 (tenant entity type selection), FR-003 (upload with validation), FR-004 (document list with status). BR-001 (file types), BR-002 (size limit), BR-003 (entity types available), BR-004 (only enabled types extracted). NFR-PERF-002 (file size validation). Covers tenant config endpoints, upload endpoint, document listing endpoint, and upload validation from the TDD.

### Evidence
- Upload endpoint returns 201 for valid files, 400 for oversized/invalid format
- Document list shows correct processing status (uploaded/extracting/complete/error)
- Tenant entity type config stored and retrievable
- Cross-tenant document isolation verified

### Demonstrates Reference Scenarios
RS-001 — Tenant Setup and Document Extraction: Admin turns on ORG and PER; User uploads a text file. The tenant configuration and upload endpoints make the first two steps of this reference scenario directly demonstrable.

### NFRs
- NFR-PERF-002: File upload endpoint rejects files >10 MB with 400 status

### Constraints
- Accepted file types: TXT and PDF with text layer only (BR-001)
- Maximum file size: 10 MB (BR-002)
- Entity types: PER, ORG, LOC, MISC only (BR-003)
- Admin role required for tenant configuration (SEC-003)

### Assumptions
- The upload directory (`data/uploads/`) exists and is writable
- PDF files have a text layer (no OCR capability)
- A "typical 10-page document" is approximately 50-100 KB of text

### Contracts / Interfaces

**Data owned:**
- `documents` table: id (INTEGER PK), tenant_id (TEXT FK), filename (TEXT), format (TEXT CHECK txt|pdf), size_bytes (INTEGER), upload_timestamp (TIMESTAMP), processing_status (TEXT CHECK uploaded|extracting|complete|error), storage_path (TEXT), error_message (TEXT)

**API Surface (indicative):**
- `GET /api/tenants/{tenant_id}/config` — get tenant entity type configuration
- `PUT /api/tenants/{tenant_id}/config` — set tenant entity type config (admin only)
- `POST /api/documents/upload` — upload a TXT or PDF file (multipart/form-data)
- `GET /api/documents` — list tenant's documents (paginated: limit/offset)

### Implementation Notes
- PDF text extraction uses PyMuPDF (`fitz`). If `fitz` fails to extract text, the file may be a scanned/image PDF — return a 400 error.
- The upload endpoint dispatches a background extraction task after creating the Document record. This is implemented in CAP-3; CAP-2 queues the task via an asyncio queue.
- File storage path is `data/uploads/{tenant_id}/{filename}` to prevent filename collisions across tenants.
- Pagination: default limit 50, maximum 100. Response includes `total` count. Governance rule `collection-endpoints-must-paginate`.

### Out of scope for this capability
- Entity extraction — covered by CAP-3
- Entity review and correction — covered by CAP-4
- Frontend UI for document list — covered by CAP-4 (the UI is a single page that covers all views)

---

## CAP-3 — Entity Extraction

**Depends on:** CAP-1, CAP-2
**Owning service:** —
**Satisfies:** FR-005, FR-006, FR-009, BR-004, BR-008, NFR-PERF-001
**Governed by:** ADR-002
**Domain:** `entity-extraction`

### Summary
Processes uploaded documents in the background using the pre-loaded NER pipeline. Reads document text (TXT or PDF via PyMuPDF), runs the `dslim/bert-base-NER` model, filters results to only the entity types enabled by the tenant, and persists extracted entities with all required attributes (matched text, type, confidence, position, model name, timestamp). Updates document processing status from "uploaded" → "extracting" → "complete" or "error".

### Requirements (ADDED)

- **Requirement: Automatic extraction on upload**
  - Upon upload, entities SHALL be extracted automatically without further user action.
  - Scenario: Extraction triggered after upload
    - **WHEN** a document upload completes with status "uploaded"
    - **THEN** a background extraction task is dispatched and the document status transitions to "extracting"
  - Scenario: No user trigger needed
    - **WHEN** a tenant user uploads a document
    - **THEN** extracted entities appear in the database without the user invoking any extraction endpoint

- **Requirement: Entity type filtering by tenant config**
  - Only entity types the tenant has enabled SHALL be kept during extraction.
  - Scenario: Filtered extraction
    - **WHEN** a tenant has enabled entity types ["ORG", "PER"] and a document contains PER, ORG, LOC, and MISC entities
    - **THEN** only PER and ORG entities are stored; LOC and MISC entities are discarded

- **Requirement: Entity persistence with full attributes**
  - Each extracted entity SHALL record: the text it matched, its type, model confidence, position in document, and which model found it.
  - Scenario: Entity stored with all six attributes
    - **WHEN** the model identifies an entity "John Smith" as PER with confidence 0.97 at position 152-162
    - **THEN** an extracted_entities record is created with matched_text="John Smith", entity_type="PER", confidence=0.97, start_position=152, end_position=162, and model_name="dslim/bert-base-NER"

- **Requirement: Extraction traceability**
  - Every extraction SHALL record which document, model and time it came from, so results can be traced.
  - Scenario: Traceability from entity to source
    - **WHEN** querying an extracted entity record
    - **THEN** the record contains document_id, model_name, and extraction_timestamp, all non-NULL

- **Requirement: Document status transition**
  - After extraction completes successfully, the document's processing_status SHALL be updated to "complete".
  - Scenario: Successful extraction
    - **WHEN** all entities from a document are extracted and stored
    - **THEN** the document's processing_status is updated from "extracting" to "complete"
  - Scenario: Extraction error
    - **WHEN** an error occurs during extraction (model failure, file read error)
    - **THEN** the document's processing_status is updated to "error" and error_message is populated

- **Requirement: Extraction performance target**
  - Extraction of a typical 10-page document SHALL complete within 30 seconds.
  - Scenario: 30-second target met
    - **WHEN** a 10-page document (~50-100 KB text) is processed
    - **THEN** extraction completes in ≤30 seconds on a host with ≥4 CPU cores and ≥4 GB RAM

### Requirement Coverage
FR-005 (automatic extraction), FR-006 (entity attributes), FR-009 (traceability). BR-004 (only enabled entity types extracted), BR-008 (extraction traceability). NFR-PERF-001 (30-second target). Covers the background extraction pipeline, NER model integration, entity persistence, and per-tenant filtering from the TDD.

### Evidence
- Background task processes uploaded documents and updates status to "complete"
- Entity records in database contain all 6 required attributes
- Only enabled entity types present for each tenant's entities
- Timing measurement confirms ≤30 seconds for representative documents

### Demonstrates Reference Scenarios
RS-001 — Tenant Setup and Document Extraction: User sees extracted entities with their positions and confidence scores. The extraction capability makes the entity extraction and display part of this scenario directly demonstrable.

### NFRs
- NFR-PERF-001: Extraction time ≤30 seconds for a typical 10-page document (measured end-to-end from upload completion to entities stored)

### Constraints
- Model `dslim/bert-base-NER` used as-is without modification, conversion or fine-tuning (ADR-002, requirement §2)
- No OCR — PDFs must have a text layer (requirement out of scope)
- Pre-loaded model at startup, reused for all extractions (TDD)
- In-process asyncio task queue (TDD, ADR-001)

### Assumptions
- The host machine has at least 4 CPU cores and 4 GB RAM (TDD extraction performance section)
- A "typical 10-page document" is approximately 50-100 KB of text (~10-20K tokens)
- CPU inference with bert-base processes in approximately 2-8 seconds (TDD)
- Concurrent extraction tasks are serialised through the thread pool (ADR-001 consequence)

### Contracts / Interfaces

**Data owned:**
- `extracted_entities` table: id (INTEGER PK), document_id (INTEGER FK), tenant_id (TEXT), matched_text (TEXT), entity_type (TEXT CHECK PER|ORG|LOC|MISC), confidence (REAL), start_position (INTEGER), end_position (INTEGER), model_name (TEXT), extraction_timestamp (TIMESTAMP)

**API Surface (indicative):**
- No new public endpoints; extraction is a background process triggered by CAP-2's upload endpoint

**Events consumed:**
- Background extraction task dispatched by CAP-2's upload handler via asyncio queue

**Events published:**
- Document status updated to "extracting" then "complete" or "error"

### Implementation Notes
- The extraction task runs in a separate thread via `asyncio.to_thread()` or a thread executor to work around the Python GIL for CPU-bound model inference (ADR-001 consequence).
- PyMuPDF (`fitz`) extracts text from PDF files; for TXT files, standard file read is used.
- Entity positions are character offsets in the document text (start_position, end_position).
- Duplicate entities from the model (overlapping spans) should be deduplicated — keep the highest-confidence match.
- The background queue processes one document at a time per tenant to avoid contention, but may process multiple tenants in parallel.

### Out of scope for this capability
- Entity review and correction — covered by CAP-4
- Frontend UI — covered by CAP-4
- Document upload — covered by CAP-2
- Model training, fine-tuning, or selection — out of scope entirely

---

## CAP-4 — Entity Review

**Depends on:** CAP-1, CAP-3
**Owning service:** —
**Satisfies:** FR-007, FR-008, BR-006, BR-007, NFR-OBS-002
**Governed by:** ADR-001
**Domain:** `entity-review`

### Summary
Enables tenant users to view extracted entities for their documents (filterable by entity type), mark each entity as correct, wrong, or corrected to a different value, and provides the correction audit trail. The original entity value is never lost when a correction is made. Includes the entity listing endpoint, the entity review endpoint, the correction history endpoint, the document detail endpoint, and the single-page HTML frontend that covers all views (upload, document list, entity review).

### Requirements (ADDED)

- **Requirement: Entity listing with filters**
  - A tenant user SHALL be able to see extracted entities for their documents, filterable by entity type.
  - Scenario: List entities with type filter
    - **WHEN** a tenant user queries GET /api/entities?type=PER
    - **THEN** only entities with entity_type="PER" belonging to that tenant are returned
  - Scenario: List entities without filter
    - **WHEN** a tenant user queries GET /api/entities without a type parameter
    - **THEN** all extracted entities belonging to that tenant are returned
  - Scenario: Only tenant's entities returned
    - **WHEN** a tenant B user queries GET /api/entities
    - **THEN** only entities with tenant_id matching tenant B are returned

- **Requirement: Paginated entity listing**
  - The entity listing endpoint SHALL support pagination with limit and offset parameters.
  - Scenario: Default pagination
    - **WHEN** a tenant user queries GET /api/entities without limit/offset parameters
    - **THEN** the response returns up to 50 items with total count

- **Requirement: Entity review — mark correct/wrong/corrected**
  - A tenant user SHALL be able to mark each entity as correct, wrong, or corrected to a different value.
  - Scenario: Mark as correct
    - **WHEN** a tenant user sends PATCH /api/entities/{id}/review with action "correct"
    - **THEN** an entity_corrections record is created with correction_type="correct" and the original value preserved
  - Scenario: Mark as wrong
    - **WHEN** a tenant user sends PATCH /api/entities/{id}/review with action "wrong"
    - **THEN** an entity_corrections record is created with correction_type="wrong" and corrected_value=NULL
  - Scenario: Correct to different value
    - **WHEN** a tenant user sends PATCH /api/entities/{id}/review with action "corrected" and corrected_value="Jane Smith"
    - **THEN** an entity_corrections record is created with correction_type="corrected", original_value="John Smith", and corrected_value="Jane Smith"

- **Requirement: Original value preserved on correction**
  - The original entity value SHALL never be lost when a correction is made.
  - Scenario: Original value retrievable after correction
    - **WHEN** a correction is made on an entity with matched_text "John Smith"
    - **THEN** the entity_corrections record contains original_value="John Smith", which remains retrievable

- **Requirement: Audit trail — user and timestamp**
  - Each correction SHALL record the identity of the person who made it and the timestamp.
  - Scenario: Correction has user and timestamp
    - **WHEN** a correction is made by user_id=1 at 2026-11-27T10:35:00Z
    - **THEN** the entity_corrections record contains user_id=1 and created_at="2026-11-27T10:35:00Z"

- **Requirement: Correction history endpoint**
  - A tenant user SHALL be able to retrieve the full correction history for an entity.
  - Scenario: Correction history returned
    - **WHEN** a tenant user queries GET /api/entities/{id}/corrections
    - **THEN** a paginated list of all corrections for that entity is returned with original_value, corrected_value, correction_type, user_id, and created_at

- **Requirement: Entity authorization check**
  - A tenant user SHALL only be able to review entities belonging to their tenant's documents.
  - Scenario: Cross-tenant review rejected
    - **WHEN** a tenant B user attempts to PATCH an entity belonging to tenant A
    - **THEN** a 403 or 404 response is returned

- **Requirement: Document detail with entities**
  - A tenant user SHALL be able to open a document and see its extracted entities.
  - Scenario: Document detail includes entities
    - **WHEN** a tenant user queries GET /api/documents/{id} for a document with status "complete"
    - **THEN** the response includes the document metadata and its extracted entities

- **Requirement: Single-page frontend**
  - The application SHALL serve a single HTML page at `GET /` that provides upload, document list, and entity review views.
  - Scenario: Frontend served
    - **WHEN** a browser requests GET /
    - **THEN** the single-page HTML application is returned (authentication may be deferred to JS)

### Requirement Coverage
FR-007 (review with filters and correct/wrong/corrected), FR-008 (original value preserved, audit trail). BR-006 (original value preserved), BR-007 (correction records user and timestamp). NFR-OBS-002 (traceability). Covers the entity listing endpoint, entity review endpoint, correction history endpoint, document detail endpoint, and single-page HTML frontend from the TDD.

### Evidence
- Entity list returns correct filtered results for authenticated tenant
- Correction records contain original_value, corrected_value, correction_type, user_id, created_at
- Original entity matched_text is unchanged after corrections
- Cross-tenant review attempts are rejected
- Frontend page serves correctly at GET /

### Demonstrates Reference Scenarios
RS-001 — Tenant Setup and Document Extraction: User sees extracted entities with their positions and confidence scores. The entity listing and document detail endpoints directly support this.
RS-003 — Entity Correction Audit Trail: User corrects an entity; the correction is stored with who made it and when. The correction endpoint and entity_corrections table directly make this scenario demonstrable.

### NFRs
- NFR-OBS-002: Traceability — every entity record includes document_id, model_name, extraction_timestamp (verifiable via query)

### Constraints
- Admin role not required for review (both admin and user roles can review)
- Original entity value is immutable; corrections create separate audit records
- Entity review requires authenticated tenant context (stub auth)

### Assumptions
- Users review entities shortly after extraction completes (no batch review tool needed)
- A single correction per entity per user is the typical case (but multiple corrections are supported)

### Contracts / Interfaces

**Data owned:**
- `entity_corrections` table: id (INTEGER PK), entity_id (INTEGER FK), tenant_id (TEXT), original_value (TEXT), corrected_value (TEXT), correction_type (TEXT CHECK correct|wrong|corrected), user_id (INTEGER FK), created_at (TIMESTAMP)

**API Surface (indicative):**
- `GET /` — serve the single-page UI
- `GET /api/documents/{id}` — get document detail + entities
- `GET /api/entities` — list tenant's extracted entities (paginated, filterable by type)
- `PATCH /api/entities/{id}/review` — review entity (correct/wrong/corrected)
- `GET /api/entities/{id}/corrections` — get correction history for an entity (paginated)

### Implementation Notes
- The correction workflow is additive: the original entity record is never modified. Each correction appends a new record to entity_corrections.
- The PATCH endpoint must validate that the entity belongs to the authenticated tenant's documents before allowing review.
- The single-page frontend uses vanilla JavaScript with fetch() for API calls. No build tooling, no framework.
- Pagination: default limit 50, maximum 100. Response includes `total` count. Governance rule `collection-endpoints-must-paginate`.
- The frontend needs to handle three views: upload form, document list, entity review — all within one page with client-side view switching.

### Out of scope for this capability
- Batch correction of multiple entities at once
- Export of entities or corrections
- Annotation tools or model management
- Reports or dashboards

---

## Cross-Cutting Concerns

**Tenant isolation enforcement:** Every capability that accesses data must pass through the tenant isolation layer established in CAP-1. This is a governance requirement (`tenant-isolation-independent-of-ai-output`) and must be verified in tests for every new endpoint.

**Parameterized queries:** All SQL across all capabilities must use parameterized queries. No string concatenation into queries. This is a governance requirement (`parameterized-queries-only`).

**Authentication check:** Every protected operation must check authorization before acting. CAP-1's stub auth middleware enforces the tenant context; CAP-2 adds role-based authorization for admin-only operations; CAP-3 and CAP-4 validate tenant ownership of resources.

**Structured logging:** All capabilities must emit structured JSON logs for their key operations. CAP-1 establishes the logging infrastructure; CAP-2 logs upload events, CAP-3 logs extraction start/end/errors, CAP-4 logs correction events.

**Pagination:** All collection endpoints (document list, entity list, correction history) must support pagination with limit/offset parameters. Default limit 50, maximum 100, response includes total count. This is a governance requirement (`collection-endpoints-must-paginate`).

**Tests required:** Every behavioral change in every capability must ship with tests. Unit tests for middleware and validation logic; integration tests for full flows (upload-to-extraction, cross-tenant isolation, correction audit trail). Test data uses in-memory SQLite with self-cleaning test markers.

---

## Dependency Order (Suggested Implementation Sequence)

Wave 1 (no prerequisites): CAP-1
Wave 2 (depends on Wave 1): CAP-2
Wave 3 (depends on Wave 1 and Wave 2): CAP-3
Wave 4 (depends on Wave 1 and Wave 3): CAP-4

---

## Summary Table

| ID | Capability | Depends on | Service | FRs |
| --- | --- | --- | --- | --- |
| CAP-1 | Project Setup | — | — | FR-001, FR-010 |
| CAP-2 | Tenant Configuration & Document Upload | CAP-1 | — | FR-002, FR-003, FR-004 |
| CAP-3 | Entity Extraction | CAP-1, CAP-2 | — | FR-005, FR-006, FR-009 |
| CAP-4 | Entity Review | CAP-1, CAP-3 | — | FR-007, FR-008 |
