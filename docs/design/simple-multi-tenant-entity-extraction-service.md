# Simple Multi-Tenant Entity Extraction Service — Technical Design

## Overview

A modular monolith web service that allows multiple tenants to upload documents (TXT and PDF with text layer) and automatically extract named entities (person, organisation, location, miscellaneous) using the pretrained `dslim/bert-base-NER` model from Hugging Face. Each tenant operates in data isolation: only their own users, documents and entities are visible. The service runs directly on the host — no Docker, no external database server — using an embedded SQLite database and a Python FastAPI backend with a single-page HTML frontend.

## Background / Context

This is a greenfield initiative: no existing system to replace or modify. Staff across multiple tenants currently read contracts, letters and reports by hand to extract named entities. This is slow and inconsistent. The proposed system automates extraction using a pretrained NER model and adds a review-and-correct workflow for tenant users.

### Codebase Discovery Findings

This project is greenfield — no prior IRIS runs, no existing application code, no deployment artifacts, no existing design documents or ADRs. The repository currently contains only the `.git` directory, `.iris/` (pipeline bookkeeping), `.gitignore`, and the requirement document at `docs/requirement/simple-multi-tenant-entity-extraction-service.md`. All design decisions are unconstrained by prior implementation choices.

### Governance Baseline

The InCode governance baseline (`baseline-policy.json`) imposes the following non-overridable rules relevant to this design:

**Architecture:**
- `boundary-decision-requires-adr`: A new service boundary, persistence choice, integration style, or deployment-topology change requires an approved ADR. This design creates a new service boundary and makes multiple persistence/integration decisions — all documented in companion ADRs.
- `shared-database-requires-explicit-adr`: Shared-database access across service boundaries requires an ADR. (Not applicable — this is a single-service modular monolith, no cross-service database sharing.)

**Security:**
- `tenant-isolation-independent-of-ai-output`: Tenant isolation predicates are enforced by the data-access layer independently of any AI-generated query or agent output. An agent cannot widen its own data scope.
- `parameterized-queries-only`: All SQL uses parameterized queries; no string concatenation into queries.
- `no-hardcoded-secrets`: No credentials or secrets hardcoded in source code.
- `auth-check-required`: Every protected operation checks authorization before acting.

**Coding:**
- `tests-required-for-behavior-change`: Every behavioral change ships with tests.
- `observability-minimum-for-new-services`: Structured logs for key operations and failure paths; health/readiness check exposed.
- `collection-endpoints-must-paginate`: API endpoints returning collections must paginate.

## Goals

1. Automate named entity extraction from uploaded documents, reducing manual reading time for tenant staff.
2. Provide per-tenant entity type configuration, so each tenant extracts only the entity types relevant to them.
3. Deliver a review-and-correct workflow with full audit trail (who changed what, when, from what to what).
4. Enforce strict tenant data isolation: no tenant can see or access another tenant's data.
5. Keep the system simple to operate: single process, embedded database, no containers, no external services beyond the pretrained model.

## Non-Goals

- Model training, fine-tuning, or model selection (the model is fixed as `dslim/bert-base-NER`).
- OCR or image processing (only text-layer PDFs and TXT files).
- Real authentication (OIDC, passwords, tokens) — stub auth only.
- Row-level security (RLS) or separate schemas/databases per tenant — isolation via `tenant_id` on every query.
- Docker or any container-based deployment.
- Annotation tools, model management, chatbot, reports, dashboards.
- DOCX, CSV, or other file formats.

## Proposed Design

### Architecture

The system is a **modular monolith**: a single Python process that serves HTTP requests, processes documents and runs the NER model, and reads/writes an embedded SQLite database. No separate services, message queues, or external databases.

```
┌─────────────────────────────────────────────────────────┐
│                   Single Python Process                 │
│                                                         │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │  FastAPI  │  │  Document     │  │  Entity         │  │
│  │  Server   │  │  Processor   │  │  Review         │  │
│  │  (HTTP)   │  │  (background  │  │  (CRUD + audit) │  │
│  │           │  │   thread pool)│  │                │  │
│  └────┬─────┘  └──────┬───────┘  └───────┬──────────┘  │
│       │               │                    │             │
│  ┌────▼───────────────▼──────────────────▼──────────┐  │
│  │              Stub Auth Middleware                 │  │
│  │         (X-Tenant-ID header → user context)       │  │
│  └─────────────────────┬────────────────────────────┘  │
│                        │                                │
│  ┌─────────────────────▼────────────────────────────┐  │
│  │            Tenant Isolation Layer                 │  │
│  │        (injects tenant_id into every query)       │  │
│  └─────────────────────┬────────────────────────────┘  │
│                        │                                │
│  ┌─────────────────────▼────────────────────────────┐  │
│  │           SQLite (WAL mode, local file)          │  │
│  └──────────────────────────────────────────────────┘  │
│                                                         │
│  ┌──────────────────────────────────────────────────┐  │
│  │  Hugging Face Transformers Pipeline              │  │
│  │  (dslim/bert-base-NER, pre-loaded at startup)    │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
         │
         │ HTTP (port 8000, local host)
         ▼
   Client Browser
```

### Capability Decomposition (4 capabilities)

The requirement limits decomposition to at most 4 capabilities. The design maps the four in-scope workstreams to four capabilities:

| Capability | ID | Description | Depends On |
| --- | --- | --- | --- |
| Project Setup | CAP-001 | Python project scaffold, SQLite schema initialization, stub auth middleware, configuration loading | — |
| Tenant Config & Upload | CAP-002 | Tenant entity type selection, display label management, document upload (TXT/PDF) with validation | CAP-001 |
| Entity Extraction | CAP-003 | Background task processing, NER model integration, entity persistence, per-tenant filtering | CAP-001, CAP-002 |
| Entity Review | CAP-004 | Entity listing with filters, correction workflow, audit trail (original value, corrected value, user, timestamp) | CAP-001, CAP-003 |

### Technology Stack (Architect-selected, per requirement)

| Area | Selection | Rationale |
| --- | --- | --- |
| Backend | Python 3.11+ with FastAPI | Native NER ecosystem, async support, minimal boilerplate, built-in OpenAPI docs |
| Frontend | Single HTML page with vanilla JavaScript | Meets "minimal single page" requirement with zero build tooling; no framework needed |
| Model Runtime | Hugging Face `transformers` library | Native format for `dslim/bert-base-NER`; `pipeline()` API for simple inference |
| Database | SQLite with WAL mode | Mandated embedded database; WAL mode allows concurrent reads during writes |
| PDF extraction | PyMuPDF (`fitz`) | Fast, reliable text extraction from PDFs with text layer |
| Document queue | In-process `asyncio` task queue | Simplest mechanism; fits single-process, no-external-service constraint |

### Authentication Design (Stub)

Stub authentication uses the `X-Tenant-ID` request header. The header value is matched against hardcoded test users stored in the SQLite `users` table. Each user record carries `tenant_id`, `username`, and `role` (admin or user). The middleware:

1. Reads `X-Tenant-ID` from the request header.
2. Looks up users for that tenant in the hardcoded user table.
3. If the header is missing or the tenant has no configured users, returns 401.
4. Injects `tenant_id` and `role` into the request context for downstream use.

No password, no token, no session state. The header is the sole authentication mechanism. This satisfies FR-010 and SEC-001.

### Tenant Isolation Enforcement

Every database query includes `tenant_id` as a parameter. The tenant isolation layer (shown in the architecture diagram) wraps the data-access methods and injects `tenant_id` from the request context. This is a defense-in-depth measure: even if a business-layer method forgets to filter, the data-access wrapper adds it. This satisfies the governance rule `tenant-isolation-independent-of-ai-output` and SEC-002.

### Document Processing Flow

1. User uploads a file via the upload endpoint (`POST /api/documents/upload`).
2. Upload endpoint validates: file type (TXT or PDF with text layer), file size (≤10 MB), and tenant context.
3. On success, a `Document` record is created with status `uploaded`.
4. The upload handler dispatches an extraction task to the in-process background queue.
5. A background worker picks up the task: reads the file, extracts text, runs the NER pipeline, stores extracted entities, and marks the document as `complete`.
6. The user views the document list (`GET /api/documents`), which shows processing status.
7. The user opens a `complete` document and sees extracted entities with position, confidence and type.

### Extraction Performance (30-second target)

The NFR requires ≤30 seconds for a typical 10-page document. The design achieves this by:

- **Pre-loading the model at startup**: The `pipeline()` object is created once during application startup (first load ~5 seconds on CPU) and reused for all extractions. Subsequent requests use the loaded model in memory.
- **Text-only processing**: Only TXT and PDF with text layer are accepted. No OCR, so no expensive image processing.
- **Bert-base efficiency**: The base model processes tokens in batches. A typical 10-page document (~50-100 KB of text, ~10-20K tokens) processes in approximately 2-8 seconds on a modern multi-core CPU.
- **Background processing**: The extraction runs in a background thread pool, not blocking the HTTP server. The upload response returns immediately with `uploaded` status; the user is notified when processing completes (polling or long-polling, see API section).
- **Assumption**: The host machine has at least 4 CPU cores and 4 GB RAM available. If the model cannot load or inference exceeds 30 seconds on the actual hardware, this becomes an Open Question (see below).

## Alternatives Considered

| Option | Why not chosen |
| --- | --- |
| **Node.js backend** | No native NER ecosystem; would require calling Python subprocess or ONNX runtime, adding complexity and latency for no benefit. |
| **Django/FastAPI/Flask** | FastAPI chosen for its async support, automatic OpenAPI docs, and minimal boilerplate. Django adds ORM overhead and opinionated structure not needed here. Flask lacks built-in async. |
| **spaCy for model runtime** | `dslim/bert-base-NER` is a Hugging Face model in Transformers format. spaCy would require model conversion and a separate pipeline setup, losing the "as-is" mandate. |
| **ONNX runtime** | Would require converting the model and accepting potential accuracy drift. The requirement mandates using the model "as-is." |
| **Separate task queue (Redis, Celery)** | Adds an external dependency (Redis server) and operational complexity. The single-process, no-container constraint makes this disproportionate. |
| **Synchronous extraction** | Upload endpoint would block for 2-30 seconds. Poor UX and limits concurrency. Background processing is needed. |
| **Row-level security (RLS)** | SQLite does not support RLS. Separate schemas also not supported. `tenant_id` filtering is the correct SQLite approach. |
| **Separate SQLite per tenant** | Increases operational overhead (file management, backups, migrations). Shared database with `tenant_id` filtering is simpler and mandated by requirement. |
| **API-only (no UI)** | Acceptable, but a single HTML page provides immediate usability with zero additional infrastructure cost. Both paths left open; UI chosen as default. |

## Data Model / API Changes

### SQLite Schema

```sql
CREATE TABLE tenants (
    id TEXT PRIMARY KEY,           -- tenant identifier (e.g., "tenantA")
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE tenant_entity_types (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id TEXT NOT NULL REFERENCES tenants(id),
    entity_type TEXT NOT NULL CHECK(entity_type IN ('PER', 'ORG', 'LOC', 'MISC')),
    display_label TEXT,             -- e.g., "Company" for ORG
    UNIQUE(tenant_id, entity_type)
);

CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL,
    tenant_id TEXT NOT NULL REFERENCES tenants(id),
    role TEXT NOT NULL CHECK(role IN ('admin', 'user')),
    UNIQUE(username, tenant_id)
);

CREATE TABLE documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tenant_id TEXT NOT NULL REFERENCES tenants(id),
    filename TEXT NOT NULL,
    format TEXT NOT NULL CHECK(format IN ('txt', 'pdf')),
    size_bytes INTEGER NOT NULL,
    upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    processing_status TEXT NOT NULL DEFAULT 'uploaded'
        CHECK(processing_status IN ('uploaded', 'extracting', 'complete', 'error')),
    storage_path TEXT NOT NULL,     -- local file path for the uploaded document
    error_message TEXT              -- populated on error
);

CREATE TABLE extracted_entities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(id),
    tenant_id TEXT NOT NULL,        -- denormalized for query efficiency + isolation enforcement
    matched_text TEXT NOT NULL,     -- the text the model matched
    entity_type TEXT NOT NULL CHECK(entity_type IN ('PER', 'ORG', 'LOC', 'MISC')),
    confidence REAL NOT NULL,       -- model confidence score [0.0, 1.0]
    start_position INTEGER NOT NULL,-- character offset in document text
    end_position INTEGER NOT NULL,  -- character offset in document text
    model_name TEXT NOT NULL DEFAULT 'dslim/bert-base-NER',
    extraction_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE entity_corrections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entity_id INTEGER NOT NULL REFERENCES extracted_entities(id),
    tenant_id TEXT NOT NULL,        -- denormalized for isolation enforcement
    original_value TEXT NOT NULL,   -- original matched_text
    corrected_value TEXT,           -- new value (NULL if marked "wrong" without correction)
    correction_type TEXT NOT NULL CHECK(correction_type IN ('correct', 'wrong', 'corrected')),
    user_id INTEGER NOT NULL REFERENCES users(id),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for tenant-isolation queries
CREATE INDEX idx_documents_tenant ON documents(tenant_id);
CREATE INDEX idx_entities_tenant ON extracted_entities(tenant_id);
CREATE INDEX idx_entities_document ON extracted_entities(document_id);
CREATE INDEX idx_corrections_tenant ON entity_corrections(tenant_id);
CREATE INDEX idx_corrections_entity ON entity_corrections(entity_id);
CREATE INDEX idx_tenant_types_tenant ON tenant_entity_types(tenant_id);
CREATE INDEX idx_users_tenant ON users(tenant_id);
```

### API Endpoints

All endpoints require the `X-Tenant-ID` header for stub authentication.

| Method | Path | Description | Pagination |
| --- | --- | --- | --- |
| GET | `/` | Serve the single-page UI | N/A |
| GET | `/health` | Health/readiness check | N/A |
| GET | `/api/tenants/{tenant_id}/config` | Get tenant entity type configuration | N/A |
| PUT | `/api/tenants/{tenant_id}/config` | Set tenant entity type config (admin only) | N/A |
| POST | `/api/documents/upload` | Upload a TXT or PDF file | N/A |
| GET | `/api/documents` | List tenant's documents | Paginated (limit/offset) |
| GET | `/api/documents/{id}` | Get document detail + entities | — |
| GET | `/api/entities` | List tenant's extracted entities | Paginated (limit/offset) |
| PATCH | `/api/entities/{id}/review` | Review entity (correct/wrong/corrected) | N/A |
| GET | `/api/entities/{id}/corrections` | Get correction history for an entity | Paginated (limit/offset) |

**Upload endpoint** (`POST /api/documents/upload`):
- Accepts `multipart/form-data` with a `file` field.
- Validates file type (TXT or PDF) and size (≤10 MB).
- On success: returns 201 with document ID, filename, and `uploaded` status. Dispatches background extraction task.
- On validation failure: returns 400 with error message.

**Entity review endpoint** (`PATCH /api/entities/{id}/review`):
- Request body: `{"action": "correct"|"wrong"|"corrected", "corrected_value": "..."}` (corrected_value required only for "corrected").
- Validates the entity belongs to the authenticated tenant's documents.
- Creates an `entity_corrections` record with original value, corrected value (if applicable), user ID, and timestamp.
- Returns 200 with the correction record.

**Pagination**: All list endpoints support `?limit=N&offset=M`. Default limit is 50, maximum is 100. Response includes `total` count. This satisfies the governance rule `collection-endpoints-must-paginate`.

### Request/Response Examples

**Upload (success):**
```
POST /api/documents/upload
X-Tenant-ID: tenantA
Content-Type: multipart/form-data

file: contract_2026.pdf (5 MB)

201 Created
{
  "id": 1,
  "filename": "contract_2026.pdf",
  "format": "pdf",
  "size_bytes": 5242880,
  "processing_status": "uploaded"
}
```

**Entity list:**
```
GET /api/entities?limit=10&offset=0&type=PER
X-Tenant-ID: tenantA

200 OK
{
  "items": [
    {
      "id": 42,
      "matched_text": "John Smith",
      "entity_type": "PER",
      "confidence": 0.97,
      "start_position": 152,
      "end_position": 162,
      "model_name": "dslim/bert-base-NER",
      "extraction_timestamp": "2026-11-27T10:30:00Z"
    }
  ],
  "total": 15,
  "limit": 10,
  "offset": 0
}
```

**Entity correction:**
```
PATCH /api/entities/42/review
X-Tenant-ID: tenantA
Content-Type: application/json

{
  "action": "corrected",
  "corrected_value": "Jane Smith"
}

200 OK
{
  "id": 1,
  "entity_id": 42,
  "original_value": "John Smith",
  "corrected_value": "Jane Smith",
  "correction_type": "corrected",
  "user_id": 1,
  "created_at": "2026-11-27T10:35:00Z"
}
```

## Non-Functional Requirements

Every row from the requirement document's NFR table, carried forward as measurable targets:

| Category | Target | Measured how | Source (stated / clarified / inferred) | NFR ID |
| --- | --- | --- | --- | --- |
| **Latency** | `p95 ≤ 30s` from upload completion to entities stored in database | Automated timing: record upload completion timestamp, poll for `complete` status, compute delta | stated | NFR-PERF-001 |
| **Validation** | File upload endpoint rejects files >10 MB with 400 status | Automated test: submit 10.1 MB file, assert 400 response | stated | NFR-PERF-002 |
| **Availability** | No measurable target — single-process, no redundancy | — | not stated | NFR-AVAIL-001 |
| **Scale (concurrent users)** | No measurable target — not stated in requirement | — | not stated | NFR-SCALE-001 |
| **Scale (tenants)** | No measurable target — not stated in requirement | — | not stated | NFR-SCALE-002 |
| **Scale (documents/tenant)** | No measurable target — not stated in requirement | — | not stated | NFR-SCALE-003 |
| **Durability** | No measurable target — SQLite on local filesystem | — | not stated | NFR-RELI-001 |
| **Observability** | Structured JSON logs for: upload, extraction start/end, extraction errors, corrections | Log review: verify key operations emit structured log entries | inferred from governance | NFR-OBS-001 |
| **Traceability** | Every entity record includes `document_id`, `model_name`, `extraction_timestamp` | Query: select all 3 fields from extracted_entities, verify non-NULL | stated | NFR-OBS-002 |

**Notes on NFRs with no target:** NFR-AVAIL-001, NFR-SCALE-001, NFR-SCALE-002, NFR-SCALE-003, NFR-RELI-001 and NFR-OBS-001 have no measurable target because the requirement document does not state one and gives no basis to derive one. These are listed in Open Questions below. QA will report these as `no target` — a measurement with no verdict, which is the correct behavior for an unmeasured NFR.

## Testing Strategy

### Unit Tests
- **Tenant isolation middleware**: Verify `tenant_id` is injected into every query context.
- **Upload validation**: Test file type checking (TXT, PDF), file size limit (10 MB), rejection of invalid types.
- **Entity filtering**: Verify only enabled entity types are stored for a tenant.
- **Correction persistence**: Verify original value, corrected value, user ID and timestamp are all stored.

### Integration Tests
- **Full upload-to-extraction flow**: Upload a document → wait for processing → verify entities exist in database with correct attributes.
- **Cross-tenant isolation (RS-002)**: Create tenant A with documents, login as tenant B, verify zero results returned.
- **Entity type selection (RS-001)**: Admin enables ORG and PER, upload document, verify only ORG and PER entities appear.
- **Correction audit trail (RS-003)**: Correct an entity, verify correction record has all required fields.

### Performance Tests
- **30-second extraction (NFR-PERF-001)**: Upload a representative 10-page document, measure end-to-end time.
- **File size rejection (NFR-PERF-002)**: Upload 10.1 MB file, verify 400 response and response time.

### Self-Cleaning Test Data
All automated tests use a dedicated test SQLite database (`file::memory:?cache=shared` or a temporary file). Test data is cleaned up in teardown hooks. Where the test suite touches the shared development database, every record carries a `test_marker` (e.g., `tenant_id = "test-suite-run-{run_id}"`) for programmatic cleanup. This satisfies governance rules `e2e-suite-self-contained-cleanup` and `test-created-data-is-tagged`.

## Rollout Plan

This is a greenfield system with no existing data to migrate. The rollout is a single deployment:

1. Install Python 3.11+ and dependencies (`pip install -r requirements.txt`).
2. Place sample/test documents in the configured upload directory.
3. Start the application (`python main.py` or via the deployment script).
4. The application initializes the SQLite database schema on first run.
5. Tenant admin configures entity types via the UI or API.
6. Tenant users begin uploading documents.

No feature flags, no migration steps, no phased rollout needed.

## Deployment (manual)

**Deployment mode: manual**

The team deploys the build their own way, outside IRIS. No Docker is available; the application runs directly on the host.

**How this is deployed today:**
Not documented in the repository. The project is greenfield with no prior deployment artifacts.

**What this change asks of whoever deploys it:**
1. **Python runtime**: Python 3.11 or later must be installed on the host.
2. **Dependencies**: Run `pip install -r requirements.txt` to install FastAPI, Uvicorn, transformers, torch, PyMuPDF and sqlite3 (standard library).
3. **SQLite database file**: The application creates `data/entities.db` on first run. The `data/` directory must exist and be writable.
4. **Upload storage directory**: The application stores uploaded files in `data/uploads/`. This directory must exist and be writable.
5. **Configuration**: No secrets required (stub auth, no encryption). The application reads a `config.json` (or environment variables) for:
   - `server_port` (default 8000)
   - `database_path` (default `data/entities.db`)
   - `upload_dir` (default `data/uploads`)
   - `max_upload_size_mb` (default 10)
   - `test_users` (array of `{tenant_id, username, role}` objects)
6. **Model download**: On first run, the application downloads `dslim/bert-base-NER` from Hugging Face (~440 MB). A pre-downloaded model can be placed in `models/` to skip the download.
7. **Start the application**: `python main.py` (foreground) or via the provided `start.sh` script. The application listens on `localhost:8000` by default.
8. **Optional systemd service**: A `entity-extraction.service` unit file is provided for production use, enabling auto-restart on failure.

## Risks & Mitigations

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Model accuracy insufficient for customer documents (low precision/recall on domain-specific entities) | Medium | High — core value proposition undermined | Validate with sample documents early; plan for future fine-tuning as out-of-scope successor |
| Stub authentication is used by unintended users (no real auth) | Medium | High — data exposure to unauthorised users | Limit deployment to controlled network; treat as dev/demo only until real auth scope |
| Tenant isolation bug: `tenant_id` missing from a query, leaking cross-tenant data | Low | Critical — data breach | Automated tests for every query path; code review focus on tenant filtering; data-access layer enforces tenant_id |
| 30-second extraction target missed on available hardware | Medium | Medium — SLA violation, poor UX | Benchmark early; consider model quantisation or smaller variant; see Open Questions |
| SQLite concurrent write contention under multi-user load | Low | Medium — data corruption or blocked writes | WAL mode; test with concurrent uploads; serialise writes through single async executor |
| Hugging Face model availability changes (model removed, API changes) | Low | High — core functionality broken | Download and cache model locally; version pin in requirements |
| No Docker means deployment automation is limited | High | Medium — manual deployment, inconsistent environments | Scripted deployment (`start.sh`); clear runbook |
| Document files contain confidential/PII data with no encryption at rest | Medium | High — regulatory exposure | Confirm data classification; consider encryption even in simple deployment; see Open Questions |
| No backup strategy for SQLite file | Medium | High — data loss on hardware failure | Simple file backup (cron, rsync); see Open Questions |

## Open Questions

### Blocking (require resolution before implementation)

1. **Data classification and sensitivity** (SEC-004, SEC-005): Customer documents (contracts, letters, reports) likely contain confidential or regulated data. No classification is stated. This blocks Security from determining required controls (encryption, access audit, retention, residency). The governance baseline requires that "a new field or record that carries personal or sensitive data is classified before implementation."

2. **Production deployment method** (DEC-005): With Docker unavailable, how the application is deployed to production is not stated. This design assumes manual deployment on a local host machine. If a specific deployment platform is required (cloud VM, customer premises, etc.), the deployment plan may need adjustment.

3. **Production hosting location** (DEC-006): Where the production host machine is located is not stated. This affects network access, security controls, and operational procedures.

4. **Host machine availability** (DEP-005): A host machine with sufficient CPU/RAM for model inference is needed but its availability is not confirmed. The 30-second extraction target (NFR-PERF-001) depends on this.

5. **Model runtime performance on target hardware** (ASM-003, RSK-004): The requirement sets a 30-second target for a 10-page document. The actual inference time depends on the host's CPU/GPU. If no GPU is available, CPU inference with bert-base may take 5-15 seconds. If documents are larger than assumed (~100K tokens), the target may be missed. This needs benchmarking on the actual target hardware.

### Non-blocking (can be deferred)

6. **Concurrent user count** (NFR-SCALE-001): Not stated. The design supports concurrent reads (SQLite WAL mode) but serialised writes. If >5 simultaneous uploads are expected, a write-queue mechanism may be needed.

7. **Tenant count** (NFR-SCALE-002): Not stated. SQLite scales well for hundreds of tenants with `tenant_id` filtering; millions of tenants would need a different database.

8. **Data retention policy**: Not stated. Currently all data is retained indefinitely. A retention policy would enable cleanup of old documents and entities.

9. **Backup and restore** (RSK-009): No backup strategy for the SQLite file is designed. A simple cron-based file backup (e.g., `rsync` to external storage) would address this.

10. **Encryption at rest** (SEC-008): No encryption is designed. If data classification confirms sensitive data, SQLCipher (encrypted SQLite) could be adopted — this is a non-breaking change to the SQLite layer.

11. **Service owner** (Operations): No service owner is named for operational responsibility. This blocks planning for monitoring, support and incident response.

12. **NFR targets for availability, scale, durability** (NFR-AVAIL-001, NFR-SCALE-001/002/003, NFR-RELI-001): These NFRs have no measurable target from the requirement document and no basis to derive one. They are carried forward with `no target` — QA will report measurements with no verdict. If the team wants measurable SLOs for these, they should be defined.



