# Proposal

## Why

Uploaded documents currently remain in `uploaded` status forever: CAP-2 stores the file and creates the document record but only logs a placeholder message where a background extraction task should be dispatched. Tenants cannot get any value from their uploads until their configured named entities are extracted, filtered, persisted and traceable.

## What Changes

- **New background extraction pipeline**: consume an in-process asyncio task dispatched on upload, transition the document from `uploaded` → `extracting` → `complete` (or `error` with an error message), and run CPU-bound inference off the event loop via `asyncio.to_thread`.
- **NER inference integration**: use the pre-loaded `dslim/bert-base-NER` `transformers` pipeline from application state as-is, with an injectable pipeline for tests so no model download is required in CI.
- **Per-tenant entity type filtering**: read the tenant's enabled types from `tenant_entity_types` (defaulting to all four when unconfigured) and discard every entity type the tenant has not enabled.
- **Entity persistence with full attributes**: store matched text, entity type, confidence, character offsets, model name, document id, tenant id and extraction timestamp in `extracted_entities`, deduplicating overlapping spans by keeping the highest-confidence match.
- **Structured extraction logging and error handling**: emit JSON log entries for extraction start, completion and failure with tenant id and document id; never leak entity text into logs.
- **No new public endpoints**: extraction is triggered automatically by CAP-2's `POST /api/documents/upload`; stub auth (`X-Tenant-ID`) and the tenant isolation layer continue to scope all data access, and the background task enforces tenant ownership in every query it issues.

## Capabilities

### New Capabilities

- `entity-extraction`: Automatic background NER extraction on upload — task dispatch and status transitions, per-tenant entity type filtering, persistence of all entity attributes and traceability fields, duplicate-span handling, error paths and the 30-second performance target.

### Modified Capabilities

<!-- No existing capability's requirements change: CAP-1's schema and CAP-2's upload contract already define the tables and endpoints this capability consumes. -->

## Impact

- **Code**: New `app/services/extraction.py` (pipeline orchestration, NER invocation, filtering, deduplication, persistence), new extraction queue/dispatch module, updates to `app/api/documents.py` (dispatch on upload), `main.py` (worker lifecycle around the pre-loaded model) and `app/models/entity.py` (entity schemas).
- **Pipeline**: Touches the extraction pipeline directly — model loading stays in startup (CAP-1), and this change consumes the loaded pipeline plus the background task queue. No model modification, conversion or fine-tuning.
- **Database**: Reads `documents`, `tenant_entity_types`; writes `extracted_entities` and updates `documents.processing_status`/`error_message`. All statements are parameterized and include `tenant_id` independently of any model output.
- **API**: No new endpoints. Upload responses keep their 201 contract; document status becomes observable through CAP-2's existing `GET /api/documents` list.
- **Auth/isolation**: Stub auth remains the only gate for upload; because the worker has no HTTP request context, it receives the authenticated tenant id explicitly from the upload handler and filters by it on every query (defense-in-depth).
- **Dependencies**: Uses existing `transformers`, `torch` and `pymupdf` dependencies; no new packages.

## Non-goals

- Entity review, corrections and audit trail — CAP-4.
- Frontend UI — CAP-4.
- Model training, fine-tuning, quantisation or selection — the model is used as-is.
- OCR for scanned PDFs — uploads are validated for a text layer by CAP-2.
- Changes to the upload or tenant configuration contracts — CAP-2 owns them.
