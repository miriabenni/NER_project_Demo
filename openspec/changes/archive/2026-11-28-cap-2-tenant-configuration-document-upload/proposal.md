# Proposal

## Why

The service needs tenant configuration management (selecting entity types) and document upload capability — the two user-facing surfaces that feed the extraction pipeline. Without these, tenants cannot set up their entity extraction preferences or upload documents for processing.

## What Changes

- **New tenant entity type configuration endpoints**: GET/PUT `/api/tenants/{tenant_id}/config` — tenant admins select which entity types (PER, ORG, LOC, MISC) to extract and assign display labels.
- **New document upload endpoint**: POST `/api/documents/upload` — multipart form upload of TXT and PDF files with size validation (≤10 MB) and format validation.
- **New document listing endpoint**: GET `/api/documents` — paginated list of tenant's documents with processing status.
- **New tenant config service**: Business logic for tenant entity type configuration with role-based authorization.
- **New document service**: Document upload handling, file storage, and text extraction (TXT/PDF via PyMuPDF).
- **New PyMuPDF dependency**: Added `pymupdf` to requirements for PDF text layer extraction.
- **New asyncio extraction queue**: Background task queue for dispatching extraction tasks after upload.

## Capabilities

### New Capabilities
- `tenant-config-upload`: Tenant entity type configuration and document upload with validation. Enables tenant admins to select entity types (PER, ORG, LOC, MISC) and assign display labels via PUT endpoint, view config via GET endpoint. Enables tenant users to upload TXT/PDF documents (≤10 MB) and list documents with paginated results and processing status. Admin-only for config changes; all authenticated users for upload and listing.

### Modified Capabilities
<!-- No existing capability requirements are changing — this introduces new behavior. -->

## Impact

- **API**: Three new endpoints under `/api/tenants/` and `/api/documents/`.
- **Code**: New API routes (`app/api/documents.py`, updated `app/api/tenants.py`), new services (`app/services/document.py`, `app/services/extraction.py`), new Pydantic models (`app/models/document.py`), new router registration in `main.py`.
- **Dependencies**: `pymupdf` (PyMuPDF) for PDF text extraction, `python-multipart` for multipart form parsing.
- **Database**: `tenant_entity_types` and `documents` tables already exist from CAP-1 schema; this capability populates and queries them.
- **Middleware**: Existing stub auth and tenant isolation middleware apply to all new endpoints.

## Non-goals

- Entity extraction (background processing) — covered by CAP-3.
- Entity review and correction — covered by CAP-4.
- Frontend UI — the single HTML page is built in CAP-4; this capability provides API only.
- OCR for scanned PDFs — only PDFs with text layers are accepted.
