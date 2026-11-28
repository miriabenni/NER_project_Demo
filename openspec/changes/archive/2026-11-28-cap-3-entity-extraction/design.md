# Design

## Context

See `proposal.md` for motivation and `specs/entity-extraction/spec.md` for the behavior contract. CAP-1 created the schema (including `extracted_entities` and the `uploaded|extracting|complete|error` status field), stub auth and the pre-loaded NER pipeline in application startup. CAP-2 stores uploads and returns 201 from `POST /api/documents/upload`, but only logs a placeholder where a background task should be dispatched. The model is `dslim/bert-base-NER` used as-is via the `transformers` `pipeline()` API (ADR-002); inference is CPU-bound and must not block the event loop (ADR-001).

## Goals / Non-Goals

**Goals:**

- Bridge CAP-2's upload to a background worker that extracts, filters and persists entities without a user-facing trigger.
- Keep inference off the event loop while preserving correct character offsets for every entity.
- Enforce tenant ownership in the worker's own queries, independently of the HTTP request that enqueued the task.
- Make the pipeline replaceable in tests so the suite never downloads or loads a 440 MB model.
- Meet the ≤30 s target for a representative 10-page document.

**Non-Goals:**

- Changing the model, its weights, tokeniser or inference framework.
- Adding endpoints, UI, review/correction behavior or migration of existing data.
- OCR, image PDFs and file-format validation (owned by CAP-2).

## Decisions

### 1. One in-process asyncio queue with a single worker

`POST /api/documents/upload` creates the document record, flips its status to `extracting` and enqueues a small task payload (`document_id`, `tenant_id`, `model_name`) on an `asyncio.Queue` stored in `app.state`. A worker task started in the FastAPI lifespan consumes the queue, calls the extraction service and marks the document complete or error. Shutdown cancels the worker cleanly.

Alternatives considered:

- `asyncio.create_task` per upload — simplest, but unbounded concurrent inference against a single shared model and no backpressure; rejected.
- External queue (Celery/Redis) — prohibited by the single-process, no-external-service constraint (ADR-003).
- Multiple workers — would allow cross-tenant parallelism but risks running the same non-thread-safe pipeline concurrently; a single worker trivially serialises work per tenant. Tenant-level parallelism is optional in the decomposition and is deliberately deferred.

### 2. Inference adapter with an injectable pipeline

The worker receives the pipeline object from `app.state.ner_pipeline` (loaded once at startup by CAP-1) and passes it into a pure inference function. Tests inject a fake callable returning the same shape as the Hugging Face pipeline, so no model download or torch import is needed in the test process. The adapter:

- normalises `B-PER`/`I-PER`-style labels to `PER`/`ORG`/`LOC`/`MISC` and ignores non-entity labels;
- resolves `##` word-piece continuations into whole words while retaining start/end character offsets;
- splits long text into overlapping character windows (alignment to whitespace where possible) so token limits do not silently drop entities beyond the first 512 tokens, shifting offsets back into whole-document coordinates;
- deduplicates overlapping spans, keeping the highest confidence.

Alternatives considered: raw `AutoModelForTokenClassification` (rejected by ADR-002, which mandates `pipeline()`), and running the real model in tests (rejected — slow, network-dependent and non-deterministic).

### 3. CPU work via `asyncio.to_thread`, transactional persistence on the event loop

Text extraction (reusing CAP-2's `extract_text`) and model inference run inside `asyncio.to_thread`, so the HTTP server stays responsive. Persistence uses a single short-lived SQLite connection with parameterized statements inside one transaction: delete any prior entities for the document (safe re-run), insert the filtered entities, then update the document status. On any failure the transaction rolls back, a separate update writes `error` plus a sanitized error message, and a structured error log is emitted. No entity text is written to logs — only tenant id, document id, counts and exception metadata.

Alternatives considered: one connection per entity insert (slower, no atomicity), and storing status changes only in memory (would lose them on restart).

### 4. Tenant filter from the task payload, never from document contents

The authenticated tenant id captured at upload is the sole source of `tenant_id` for worker queries and inserted entities. Every read and write includes `tenant_id` as a bound parameter even though `document_id` alone identifies the row; enabled entity types are read with a parameterized query scoped to that tenant and default to all four supported types when unconfigured. Model output cannot widen the data scope, satisfying `tenant-isolation-independent-of-ai-output`.

### 5. Missing model is a per-document error, not a startup failure

CAP-1 already keeps startup alive when the model cannot be loaded (e.g. offline host). When a task arrives with no pipeline available, the worker marks that document `error` with a clear message and logs the failure; other documents still process normally once the pipeline is available.

## Risks / Trade-offs

- **Model accuracy on domain documents** → model is fixed by requirement; review/correction in CAP-4 is the intended mitigation.
- **Long documents exceed the model's token window** → overlapping character windows preserve coverage and offsets; windowing is exercised by a unit test with a fake pipeline.
- **Serial worker limits throughput** → acceptable at current scale (no concurrency target); a per-tenant worker pool can be added without changing the spec.
- **SQLite write contention with uploads** → single worker and short WAL transactions minimise overlap; existing `journal_mode=WAL` applies.
- **Test fixtures must not pollute demo data** → tests use the existing per-test temporary-file database fixture and injected fake pipeline, and never touch `data/entities.db`.

## Migration Plan

No data migration: existing documents in `uploaded` status remain as-is; only newly uploaded documents are enqueued. Deployment is the existing manual host start (`python main.py`) with no new dependencies or configuration keys. Rollback is a code revert; document rows and any already-extracted entities remain valid.

## Open Questions

None that affect this change. Host hardware assumptions and the 30-second target are carried from the technical design; the test suite verifies the target with a deterministic fake pipeline, while real-model benchmarking remains a QA/deployment activity.
