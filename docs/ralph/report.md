# Ralph Build Report — Simple Multi-Tenant Entity Extraction Service

**Run:** simple-multi-tenant-entity-extraction-service-20261127
**Integration branch:** `dev`
**Status:** completed — all four selected capabilities archived and integrated.

## Items completed

| Capability | Change | Branch | Commit | Test run | Tests | Spec |
| --- | --- | --- | --- | --- | --- | --- |
| CAP-1 — Project Setup | `cap-1-project-setup` | `change/cap-1-project-setup` | `f2f570c` | `tr_20261128T073238Z_a1e10dc5` | 19/19 | 21/21 tasks, archived |
| CAP-2 — Tenant Configuration & Document Upload | `cap-2-tenant-configuration-document-upload` | `change/cap-2-tenant-configuration-document-upload` | `21e7992` | `tr_20261128T080208Z_6ec57287` | 39/39 | 21/21 tasks, archived |
| CAP-3 — Entity Extraction | `cap-3-entity-extraction` | `change/cap-3-entity-extraction` | `2d0bf94` | `tr_20261128T084703Z_1a6813dd` | 61/61 | 13/13 tasks, archived |
| CAP-4 — Entity Review | `cap-4-entity-review` | `change/cap-4-entity-review` | `3559bdd` | `tr_20261128T090132Z_d78f9e28` | 80/80 | 11/11 tasks, archived |

CAP-3's first attempt failed one test (`test_upload_to_extraction_filters_and_isolates_tenants`); the second attempt fixed it and passed 61/61. CAP-4 passed on its first attempt with no harness change (`harnessChanged: []`) and observer verdict `COMPLETE`.

## CAP-4 delivered scope

- Tenant-scoped entity listing with `type` filter and `limit`/`offset` pagination (`GET /api/entities`), rejecting invalid types with 400.
- Additive review (`PATCH /api/entities/{id}/review`) for `correct`, `wrong` and `corrected`, with the original value derived server-side from the entity row and never overwritten.
- Paginated correction history (`GET /api/entities/{id}/corrections`) and document detail with entities (`GET /api/documents/{id}`).
- Object-level tenant checks on every resource lookup; foreign and unknown ids return 404. Stub auth continues to require `X-Tenant-ID` on all API routes; the static page shell at `GET /` is exempt.
- Structured JSON audit logging for corrections and authorization denials, without entity text.
- Single-page vanilla-JS frontend at `static/index.html` with upload, document list and entity review views.

## Items blocked

None.

## Items skipped

None.

## Spec rewrites

No specification rewrites occurred in this run. Each capability's delta spec was written once from the decomposition and passed `openspec validate --strict` without revision.

## Demo/seed data reconciliation

`data/entities.db` does not exist in this workspace, and no application instance is running, so there is no datastore-backed human-facing view to query or prune. The only files under `data/` are ten ignored upload fixtures (`doc0.txt`–`doc4.txt`, `docA.txt`, `docA2.txt`, `docB.txt`, `test.txt`, `test.pdf`) left by earlier capabilities' tests; they have no backing database records, cannot appear in any listing, and predate CAP-4. They were deliberately left untouched. CAP-4's own tests create all records in a per-test temporary-file database (`inmem_db`) and do not write to `data/`.

## UI notes

No UI design contract was recorded for this run (`UI Design: no`, no `docs/design/ui-inventory.md`, and no capability cites `SCR-`/`CMP-` identifiers), so no UI-fidelity or screenshot sections apply. CAP-4's minimal single page follows the technical design: three client-side views, real form controls and buttons, visible focus indicators, and tenant/username headers on every API call.

## Noted and deliberately left alone

- `openspec/changes/cap-4-entity-review/design.md` Decision 1 describes collection responses using an `items` key; the implementation (and CAP-2's existing `list_documents`) uses resource-named keys (`entities`, `documents`). This is a documentation wording inaccuracy only — no spec scenario depends on it — and was not edited after the observer's COMPLETE verdict so that the verdict stays bound to the recorded change contents.
- CAP-2's existing tests write upload fixture files into `data/uploads/` without removing them. This predates CAP-4 and is outside its scope; CAP-4's tests do not write there.
- The suite emits a pre-existing `pytest-asyncio` deprecation warning (`asyncio_default_fixture_loop_scope` unset) and a PyMuPDF `fitz` API deprecation warning. Neither is a failure and neither was changed in this capability.
- Stub authentication remains a header-only substitute for real identity, as required by the product constraints; `X-Username` is client-supplied. Tenant isolation is enforced server-side regardless.

VERDICT: COMPLETED
KNOWN_FAILURES: none
RUN: simple-multi-tenant-entity-extraction-service-20261127
INTEGRATION BRANCH: dev
COMPLETED: 4/4
  - CAP-1 cap-1-project-setup f2f570c
  - CAP-2 cap-2-tenant-configuration-document-upload 21e7992
  - CAP-3 cap-3-entity-extraction 2d0bf94
  - CAP-4 cap-4-entity-review 3559bdd
SPECS ARCHIVED: 4/4
BLOCKED: 0
SKIPPED: 0
SPEC REWRITES: 0
REPORT: docs/ralph/report.md
STATE: .ralph/state.json
