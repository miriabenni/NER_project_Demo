# Design

## Context

See `proposal.md` for motivation and `specs/entity-review/spec.md` for the behavior contract. CAP-1 created all six tables — including `entity_corrections` — the `X-Tenant-ID` stub auth middleware and the structured JSON logger. CAP-2 added tenant configuration, upload and paginated document listing. CAP-3 added background extraction that fills `extracted_entities` with positions, confidence and traceability. Nothing currently reads those entities back, records a review decision or serves a usable page: `static/index.html` is a placeholder and no `GET /` route exists. The service remains a single FastAPI process on embedded SQLite (ADR-001/ADR-003) with no new external dependency.

## Goals / Non-Goals

**Goals:**

- Expose tenant-owned extracted entities as a filtered, paginated collection and as part of document detail.
- Record review decisions as append-only audit records that never overwrite the original extraction.
- Prove object-level ownership on every read and write, independently of client-supplied identifiers.
- Attribute each correction to the acting user and emit a structured log event without leaking entity text.
- Serve a minimal single-page application that lets a user upload, list documents and review entities with no build step.

**Non-Goals:**

- Changing extraction, upload, tenant configuration or the schema (all owned by earlier capabilities).
- Batch review, export, annotation tools, dashboards or a UI design contract.
- Adding a real identity provider — stub auth via `X-Tenant-ID` / `X-Username` stays as-is.
- Modifying an entity's `matched_text` or deleting correction records.

## Decisions

### 1. A new entity router plus one document-detail route

`app/api/entities.py` owns `GET /api/entities`, `PATCH /api/entities/{id}/review` and `GET /api/entities/{id}/corrections`. Document detail is added as `GET /api/documents/{id}` in the existing documents router because CAP-2 already owns that prefix. All four handlers reuse the established `request.state.tenant_id` helper and the `Query(50, ge=1, le=100)` / `Query(0, ge=0)` pagination pattern, so collection responses match `list_documents` exactly (`items`, `total`, `limit`, `offset`).

Alternatives considered: one generic `/api/resources` router (rejected — obscures the resource boundaries and breaks the existing API layout), and returning corrections embedded in the entity list (rejected — unbounded nesting and a separate history endpoint is required).

### 2. Tenant predicate in every statement, ownership by query not by post-filter

A new `app/services/entity.py` issues parameterized statements only. Reads and writes select by `id = ? AND tenant_id = ?` (entities) or `entity_id = ? AND tenant_id = ?` (corrections), so a foreign or missing id yields no row and the API returns 404. The optional `type` filter is checked against the `PER|ORG|LOC|MISC` allowlist before being bound as a parameter — no client text is interpolated into SQL, and dynamic identifiers are never used. Counts and pages run the same predicate, keeping `total` truthful under filtering. This keeps tenant isolation in the data-access layer, independent of any model output.

Alternatives considered: fetching a row by id then comparing `tenant_id` in Python (rejected — easy to forget on a new query and leaks existence through timing), and trusting the header alone after middleware (rejected — object-level checks are a separate governance control).

### 3. Additive corrections with a server-derived original value

The review handler loads the entity with the tenant-scoped query, then writes a new `entity_corrections` row using that entity's `matched_text` as `original_value` — the client never supplies it. `correct` and `wrong` store `corrected_value = NULL`; `corrected` requires a non-empty `corrected_value`. A mismatched or missing value returns 400 before any write. The `extracted_entities` row is never updated, so repeated reviews append history and the original extraction stays retrievable. A single short-lived connection inserts the correction in one transaction.

Alternatives considered: overwriting `matched_text` and keeping a previous-value column (rejected — loses the immutable original and needs a schema migration), and accepting `original_value` from the client (rejected — a client could falsify the audit trail).

### 4. User attribution from the existing stub-auth context

The middleware already resolves `X-Username` against the tenant's configured users and injects `request.state.username`. The review handler looks up that username with `SELECT id FROM users WHERE username = ? AND tenant_id = ?` and stores the resulting id on the correction; an unresolved user returns 401. No new header, role escalation or admin requirement is introduced — both `admin` and `user` may review, as the decomposition requires.

Alternatives considered: trusting a client-supplied `user_id` (rejected — trivially spoofable and violates audit integrity), and deriving identity from the tenant alone (rejected — every user in the tenant would collapse to one actor).

### 5. Correction logging without sensitive values

Each successful review emits a JSON log entry via the existing `JSONFormatter`, with `operation`, `tenant_id`, `entity_id`, `user_id` and `correction_type`. Entity text and corrected text are deliberately omitted: names extracted from documents are personal data and the baseline requires minimization and redaction before persistence. Failed authorization attempts emit a warning with tenant and path only.

Alternatives considered: logging the full correction payload (rejected — writes personal data into logs), and no logging (rejected — NFR-OBS-002 traceability and the correction-logging evidence item).

### 6. Static page shell served without the auth header

`GET /` returns `static/index.html` through a plain `FileResponse`. The stub-auth middleware is extended with a `/` exemption alongside its existing `/static/` and `/health` exemptions, because a browser cannot set `X-Tenant-ID` on a top-level navigation and the page itself contains no tenant data. Every API call the page makes still carries the header and goes through the full middleware and object-level checks.

Alternatives considered: requiring the header on `GET /` (rejected — the reference scenario says a browser request returns the page and authentication is deferred to JS), and mounting `StaticFiles` at `/` (rejected — would shadow API routes and still be intercepted by middleware).

### 7. Frontend shape

One HTML file with vanilla JavaScript and no framework or build tooling. Three views — upload form, document list, entity review — switch client-side. Tenant id and username are entered once and sent as `X-Tenant-ID` / `X-Username` on every `fetch`. Review controls submit the three allowed actions; the corrected action reveals a value input. Controls are real `<button>` / `<form>` elements with labels and visible focus, so the page remains keyboard operable without a design contract.

Alternatives considered: a separate HTML file per view (rejected — the requirement is explicitly a single page), and a client-side framework (rejected — no build tooling constraint).

## Risks / Trade-offs

- **Audit growth** → corrections are append-only and paginated; the bounded `entity_corrections` index on `entity_id` keeps history reads cheap. No deletion endpoint is offered.
- **Stub identity is not real authentication** → `X-Username` can be set by a caller; this is the documented product stub, not a regression introduced here. Object-level tenant checks still hold.
- **Foreign-key edge cases** → the schema enables `PRAGMA foreign_keys=ON`; tests seed users through `seed_all_tenants` so a correction's `user_id` always resolves.
- **Test data polluting the demo database** → tests use the per-test temporary-file `inmem_db` fixture and never write to `data/entities.db`; the frontend performs no writes at import time.
- **Unbounded frontend history** → the page requests the first page only with the same default limit as the API, and does not render raw HTML from entity values.

## Migration Plan

No schema or data migration: `entity_corrections` already exists from CAP-1. Deploy by replacing the application files and restarting `python main.py`; new routes and the page become available immediately. Rollback is a code revert — rows written to `entity_corrections` remain valid audit records and do not affect extraction. No configuration keys or dependencies change.

## Open Questions

None that affect this change. The minimal frontend follows the technical design rather than a mockup, since the run recorded no UI design contract.
