# Proposal

## Why

Extraction now persists entities with positions, confidence and traceability, but tenants have no way to see them, correct the model's mistakes, or prove who changed what. Without an entity listing, review workflow and immutable correction audit trail, the extracted data cannot be trusted or improved, and the single-page frontend promised by the product remains absent.

## What Changes

- **Entity listing with type filter**: `GET /api/entities` returns the authenticated tenant's extracted entities, optionally filtered by entity type, paginated (default 50, max 100) with a total count.
- **Entity review**: `PATCH /api/entities/{id}/review` records a `correct`, `wrong` or `corrected` decision. Corrections are additive — the original entity row is never modified, and `original_value` is always preserved.
- **Correction audit trail**: `GET /api/entities/{id}/corrections` returns the paginated correction history with original and corrected values, correction type, user id and timestamp. Every correction is logged as a structured JSON event.
- **Document detail**: `GET /api/documents/{id}` returns document metadata together with its extracted entities for the authenticated tenant.
- **Single-page frontend**: `GET /` serves one HTML page (vanilla JS, no build tooling) with upload, document list and entity review views.
- **Authorization and isolation**: every endpoint enforces the `X-Tenant-ID` stub auth and verifies that the entity or document belongs to the authenticated tenant before returning or reviewing it; cross-tenant review is rejected. No admin role required for review.

## Capabilities

### New Capabilities

- `entity-review`: Tenant-scoped entity listing with type filter and pagination, correct/wrong/corrected review with immutable original values, correction history with user and timestamp, document detail with entities, the single-page frontend, and tenant authorization on every operation.

### Modified Capabilities

<!-- No existing capability's requirements change. CAP-1's `database-schema` already defines the entity_corrections table and CAP-1's `tenant-isolation` already defines the header/auth contract; this change adds review behavior on top of those definitions. -->

## Impact

- **Code**: New `app/api/entities.py` (listing, review, correction history) and additions to `app/api/documents.py` (document detail); new correction/entity-read schemas in `app/models/entity.py`; new tenant-scoped data-access and audit logging in `app/services/`; new `static/index.html` and `GET /` route in `main.py`.
- **Pipeline**: Does not touch model loading, inference or the background extraction queue — review consumes already-persisted entities.
- **Database**: Reads `extracted_entities`, `documents` and `entity_corrections`; writes only to `entity_corrections`. All statements are parameterized and include `tenant_id` independently of any model output. No schema migration — CAP-1 created every table and index.
- **API**: Adds five endpoints listed above; existing upload, document-list, tenant-config and health contracts are unchanged.
- **Auth/isolation**: Stub auth remains the only gate; object-level ownership checks reject cross-tenant entity/document access with 403 or 404.
- **Dependencies**: Uses existing FastAPI, `aiosqlite` and `python-multipart` dependencies; no new packages.

## Non-goals

- Batch correction of multiple entities at once, export of entities or corrections.
- Annotation tools, model management, reports or dashboards.
- Changes to extraction, upload or tenant configuration behavior — owned by CAP-2 and CAP-3.
- Modifying an extracted entity's original value; corrections are always separate audit records.
- A UI design contract / ui-inventory.md — the frontend is the minimal single page described by the technical design.
