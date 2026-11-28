# Tasks

## 1. Entity models and inference adapter

- [x] 1.1 Add `ExtractedEntity` and `ExtractionTask` schemas in `app/models/entity.py` covering all entity attributes, traceability fields and the task payload, verified by a schema validation test asserting required fields and types
- [x] 1.2 Implement label normalisation (`B-PER`/`I-PER` → `PER`, unsupported labels ignored) and overlapping-span deduplication keeping the highest confidence in `app/services/extraction.py`, verified by unit tests with overlapping fake model output
- [x] 1.3 Implement overlapping character-window splitting with offset remapping for long documents, verified by a unit test where a match beyond the first window retains its whole-document offsets

## 2. Extraction service and persistence

- [x] 2.1 Implement tenant-scoped enabled-type lookup from `tenant_entity_types` using a parameterized query with all four types as the default when unconfigured, verified by unit tests for configured and unconfigured tenants
- [x] 2.2 Implement synchronous document text reading (TXT via file read, PDF via PyMuPDF) and invoke it with `asyncio.to_thread`, verified by a unit test reading a temporary TXT and PDF file
- [x] 2.3 Implement `process_document(document_id, tenant_id, pipeline)` — read text, run the injected pipeline off the event loop, filter by tenant-enabled types, persist all six attributes plus document/tenant/timestamp in one transaction, and set status `complete` — verified by integration tests against the in-memory database fixture with an injected fake pipeline
- [x] 2.4 Implement failure handling that rolls back entity writes, sets `error` with a populated error_message, and emits structured JSON logs (start/end/error with tenant_id and document_id, no entity text), verified by tests with a failing fake pipeline and a captured log record

## 3. Background queue and upload wiring

- [x] 3.1 Implement an in-process asyncio extraction queue with a single worker reading the pipeline from application state, graceful cancellation, and tenant-scoped task payloads, verified by an async unit test that drains the queue with a fake pipeline
- [x] 3.2 Update `POST /api/documents/upload` to return the real document id, transition status to `extracting` and enqueue the task with the authenticated tenant id, verified by an integration test asserting id, status and enqueued payload
- [x] 3.3 Start and stop the queue worker in the application lifespan and pass `aggregation_strategy="simple"` to the pre-loaded pipeline, verified by a test asserting worker lifecycle state around startup/shutdown and no change to the existing upload response contract

## 4. Integration and performance verification

- [x] 4.1 Add an upload-to-extraction integration test proving automatic extraction, per-tenant type filtering, full entity attributes, cross-tenant isolation and error status on failure, verified by `pytest tests/test_extraction.py -v`
- [x] 4.2 Add a deterministic timing test that processes a ~75 KB document with a fake pipeline and asserts the ≤30 second NFR-PERF-001 target, verified by the test asserting elapsed time
- [x] 4.3 Run the full test suite `pytest tests/ -v` and confirm all CAP-1 and CAP-2 tests still pass alongside the new extraction tests
