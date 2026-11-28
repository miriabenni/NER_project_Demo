# 001. Backend Framework — Python with FastAPI

## Status
Accepted

## Context
The requirement document mandates no Docker, embedded SQLite, and a pretrained Hugging Face NER model. The backend technology stack was listed as "Open for architecture decision" (DEC-001). The model `dslim/bert-base-NER` is a Hugging Face Transformers model — a Python ecosystem artifact. The backend must:
- Load and run the pretrained NER model efficiently.
- Serve HTTP endpoints for document upload, entity listing, and entity review.
- Interact with an embedded SQLite database.
- Process documents in the background without blocking HTTP responses.

The governance baseline requires an ADR for any new service boundary and persistence choice (`boundary-decision-requires-adr`).

## Decision
**Python 3.11+ with FastAPI** as the backend framework. The application is a single Python process that:
- Uses FastAPI + Uvicorn for the HTTP server (async, built-in OpenAPI documentation).
- Uses the Hugging Face `transformers` library to load and run `dslim/bert-base-NER` via the `pipeline()` API.
- Uses `sqlite3` (Python standard library) for database access, with `aiosqlite` for async compatibility.
- Uses `asyncio` for background task queuing and document processing.
- Serves a single HTML page for the frontend (static file, no build tooling).

## Alternatives Considered
| Option | Why not chosen |
| --- | --- |
| **Node.js (Express/Fastify)** | No native NER ecosystem. Would require calling Python as a subprocess or using ONNX runtime, adding latency and complexity for no benefit. The model is a Python artifact; wrapping it in Node.js creates an unnecessary boundary. |
| **Django** | Adds ORM overhead, admin interface, and opinionated project structure not needed for this scope. The requirement is for a minimal service; Django's conventions add weight without proportional value. |
| **Flask** | Lacks built-in async support. Background task handling is harder without async. FastAPI provides the same minimal footprint with better async story and automatic API docs. |
| **Java/Spring Boot** | Overly heavy for this scope. NER model is Python-native; JVM interop adds complexity and memory overhead. |
| **Go** | No native NER ecosystem. Would require ONNX conversion or subprocess call, losing the "model as-is" mandate. |

## Consequences
- **Easier**: Direct use of the Hugging Face model (no conversion, no subprocess). Native Python ecosystem for all components. Minimal operational overhead (one process, one language).
- **Harder**: Python's GIL limits true parallel CPU-bound work. Background extraction uses a separate thread pool to work around this. Memory usage for the loaded model (~440 MB) is significant for the single process.
- **Trade-off accepted**: The GIL limitation means concurrent extraction tasks are serialised through the thread pool. This is acceptable for the expected scale (not stated, but likely low for a first release). If concurrent extraction becomes a bottleneck, a separate extraction worker process can be added — but this changes the deployment topology and needs a future ADR.

## Related
- Requirement(s): DEC-001 (Backend technology), FR-003 (upload), FR-005 (automatic extraction), FR-010 (stub auth), FR-011 (capability limit ≤4)
- ADR-002: Model Runtime — Hugging Face Transformers (depends on this choice)
- ADR-003: Deployment Topology (depends on this choice)
- Governance: `boundary-decision-requires-adr` (new service boundary), `default-architecture-style` (modular monolith)
