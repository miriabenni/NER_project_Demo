# Simple Multi-Tenant Entity Extraction Service

A modular monolith web service that allows multiple tenants to upload documents (TXT and PDF with text layer) and automatically extract named entities (person, organisation, location, miscellaneous) using the pretrained `dslim/bert-base-NER` model from Hugging Face. Each tenant operates in data isolation — only their own users, documents and entities are visible.

## Tech Stack

| Area | Technology |
| --- | --- |
| Backend | Python 3.11+ with FastAPI + Uvicorn (async) |
| Database | SQLite with WAL mode (embedded, `data/entities.db`) |
| Model Runtime | Hugging Face `transformers` library |
| Model | `dslim/bert-base-NER` (pretrained, used as-is) |
| PDF Extraction | PyMuPDF (`fitz`) |
| Frontend | Single HTML page with vanilla JavaScript |
| Async Tasks | `asyncio` background task queue |
| Auth | Stub: `X-Tenant-ID` header, no tokens/passwords |
| Deployment | Single Python process, no Docker, manual host deployment |

## Key Dependencies

- `fastapi` — HTTP framework
- `uvicorn` — ASGI server
- `transformers` — Hugging Face model runtime
- `torch` — tensor computation backend for transformers
- `pymupdf` (fitz) — PDF text extraction
- `aiosqlite` — async SQLite access
- `python-multipart` — multipart form data (file uploads)

## Directory Structure

```
├── main.py                 # Application entry point, FastAPI app
├── config.json             # Server config, test users, paths
├── requirements.txt        # Python dependencies
├── start.sh                # Deployment start script
├── data/
│   ├── entities.db         # SQLite database (created on first run)
│   └── uploads/            # Uploaded document files
├── models/                 # Cached Hugging Face model
├── static/
│   └── index.html          # Single-page frontend
├── app/
│   ├── api/                # FastAPI route handlers
│   │   ├── documents.py    # Document upload and listing endpoints
│   │   ├── entities.py     # Entity listing and review endpoints
│   │   └── tenants.py      # Tenant configuration endpoints
│   ├── services/           # Business logic
│   │   ├── extraction.py   # NER extraction pipeline
│   │   ├── document.py     # Document processing (TXT/PDF text extraction)
│   │   └── tenant.py       # Tenant config management
│   ├── models/             # Data models (Pydantic schemas)
│   │   ├── tenant.py       # Tenant and entity type schemas
│   │   ├── document.py     # Document schemas
│   │   └── entity.py       # Entity and correction schemas
│   ├── middleware/         # Request middleware
│   │   ├── auth.py         # Stub auth (X-Tenant-ID header)
│   │   └── isolation.py    # Tenant isolation layer
│   └── database/           # Database access
│       ├── connection.py   # SQLite connection management
│       └── schema.py       # Schema initialization SQL
├── tests/                  # Automated tests
│   ├── test_isolation.py   # Cross-tenant isolation tests
│   ├── test_upload.py      # Upload validation tests
│   ├── test_extraction.py  # Extraction pipeline tests
│   └── test_review.py      # Entity review and correction tests
└── docs/                   # Documentation (requirements, design, ADRs, decomposition)
```

## Coding Conventions

Source: Inferred from project design documents (no active customer overlay).

- **Python**: Follow PEP 8. Use type hints on all public function signatures.
- **Naming**: snake_case for variables/functions, PascalCase for classes, UPPER_CASE for constants.
- **Async**: Use `async def` for I/O-bound functions (database, HTTP). Use regular `def` for CPU-bound functions (model inference) run via `asyncio.to_thread`.
- **Error handling**: Let FastAPI handle HTTP error responses via `HTTPException`. Use structured logging for all errors.
- **SQL**: Always use parameterized queries. Never concatenate strings into SQL.
- **Tenant isolation**: Every database query must include `tenant_id`. The isolation middleware enforces this — but code should also filter explicitly for defense-in-depth.
- **Tests**: Every behavioral change ships with tests. Use `pytest` with `pytest-asyncio`.
- **Logging**: Structured JSON logs for key operations (upload, extraction start/end, extraction errors, corrections).

## Testing Approach

- **Unit tests**: Test middleware, validation, filtering logic independently.
- **Integration tests**: Full upload-to-extraction flow, cross-tenant isolation, entity type selection, correction audit trail.
- **Performance tests**: Validate 30-second extraction target for representative documents.
- **Test data**: Dedicated in-memory SQLite (`file::memory:?cache=shared`) for automated tests. Self-cleaning via test markers.

## Build and Run Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application (development)
python main.py

# Run tests
pytest tests/ -v

# Run with config file
python main.py --config config.json
```

## Agent Configuration

This project uses the IRIS development pipeline:
- **Intake → Design → Decomposition → Build → QA** stages
- Decomposition produces capabilities (CAP-001 through CAP-004) under `docs/decomposition/`
- Build agent consumes the decomposition queue and implements capabilities in dependency order
- Each capability carries its requirements, ADRs, scenarios, and tasks

## Key Constraints

- **No Docker**: No containers, no Docker Compose, no container registries.
- **No real authentication**: Stub auth only (X-Tenant-ID header).
- **No external services**: No Redis, no message queues, no external databases.
- **At most 4 capabilities**: Decomposition limited to CAP-001 through CAP-004.
- **SQLite only**: No PostgreSQL, MySQL, or other external databases.
- **Model as-is**: `dslim/bert-base-NER` used without modification, conversion or fine-tuning.
- **Minimal UI**: Single HTML page, no build tooling, no frameworks.

## Governance Rules (InCode baseline)

- `boundary-decision-requires-adr`: Any new service boundary or persistence change requires an ADR.
- `tenant-isolation-independent-of-ai-output`: Tenant isolation enforced at the data-access layer, independently of any AI-generated query.
- `parameterized-queries-only`: All SQL uses parameterized queries.
- `no-hardcoded-secrets`: No credentials or secrets in source code.
- `auth-check-required`: Every protected operation checks authorization.
- `tests-required-for-behavior-change`: Every behavioral change ships with tests.
- `observability-minimum-for-new-services`: Structured logs for key operations and health endpoint.
- `collection-endpoints-must-paginate`: API endpoints returning collections must paginate.
