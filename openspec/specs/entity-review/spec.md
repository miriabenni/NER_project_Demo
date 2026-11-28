# entity-review Specification

## Purpose
Lets tenant users review extracted entities for their own documents, record correct/wrong/corrected decisions in an immutable audit trail, and browse documents and entities through a single-page application.

## Requirements

### Requirement: Entity listing with filters

A tenant user SHALL be able to see extracted entities for their documents, filterable by entity type.

#### Scenario: List entities with type filter

- **WHEN** a tenant user queries GET /api/entities?type=PER
- **THEN** only entities with entity_type="PER" belonging to that tenant are returned

#### Scenario: List entities without filter

- **WHEN** a tenant user queries GET /api/entities without a type parameter
- **THEN** all extracted entities belonging to that tenant are returned

#### Scenario: Only tenant's entities returned

- **WHEN** a tenant B user queries GET /api/entities
- **THEN** only entities with tenant_id matching tenant B are returned

#### Scenario: Invalid type filter rejected

- **WHEN** a tenant user queries GET /api/entities with a type outside PER, ORG, LOC or MISC
- **THEN** a 400 response is returned with a validation error

### Requirement: Paginated entity listing

The entity listing endpoint SHALL support pagination with limit and offset parameters.

#### Scenario: Default pagination

- **WHEN** a tenant user queries GET /api/entities without limit/offset parameters
- **THEN** the response returns up to 50 items with total count

#### Scenario: Custom pagination

- **WHEN** a tenant user queries GET /api/entities?limit=10&offset=20
- **THEN** the response returns the requested page with total count and no more than 100 items

### Requirement: Entity review — mark correct/wrong/corrected

A tenant user SHALL be able to mark each entity as correct, wrong, or corrected to a different value.

#### Scenario: Mark as correct

- **WHEN** a tenant user sends PATCH /api/entities/{id}/review with action "correct"
- **THEN** an entity_corrections record is created with correction_type="correct" and the original value preserved

#### Scenario: Mark as wrong

- **WHEN** a tenant user sends PATCH /api/entities/{id}/review with action "wrong"
- **THEN** an entity_corrections record is created with correction_type="wrong" and corrected_value=NULL

#### Scenario: Correct to different value

- **WHEN** a tenant user sends PATCH /api/entities/{id}/review with action "corrected" and corrected_value="Jane Smith"
- **THEN** an entity_corrections record is created with correction_type="corrected", original_value="John Smith", and corrected_value="Jane Smith"

#### Scenario: Review input validated

- **WHEN** a tenant user sends action "corrected" without a corrected_value, or sends a corrected_value with action "correct" or "wrong"
- **THEN** a 400 response is returned and no correction record is created

### Requirement: Original value preserved on correction

The original entity value SHALL never be lost when a correction is made.

#### Scenario: Original value retrievable after correction

- **WHEN** a correction is made on an entity with matched_text "John Smith"
- **THEN** the entity_corrections record contains original_value="John Smith", which remains retrievable

#### Scenario: Extracted entity unchanged by review

- **WHEN** multiple corrections are made on the same entity
- **THEN** the extracted_entities row keeps its original matched_text and every correction is a separate appended record

### Requirement: Audit trail — user and timestamp

Each correction SHALL record the identity of the person who made it and the timestamp.

#### Scenario: Correction has user and timestamp

- **WHEN** a correction is made by a user of the authenticated tenant
- **THEN** the entity_corrections record contains the user's id and a non-NULL created_at timestamp, and a structured JSON log entry is emitted with operation, tenant_id, entity_id, user_id and correction_type without entity text

### Requirement: Correction history endpoint

A tenant user SHALL be able to retrieve the full correction history for an entity.

#### Scenario: Correction history returned

- **WHEN** a tenant user queries GET /api/entities/{id}/corrections
- **THEN** a paginated list of all corrections for that entity is returned with original_value, corrected_value, correction_type, user_id, and created_at

#### Scenario: Correction history tenant-isolated

- **WHEN** a tenant B user queries the correction history of a tenant A entity
- **THEN** a 403 or 404 response is returned and no correction records are disclosed

### Requirement: Entity authorization check

A tenant user SHALL only be able to review entities belonging to their tenant's documents.

#### Scenario: Cross-tenant review rejected

- **WHEN** a tenant B user attempts to PATCH an entity belonging to tenant A
- **THEN** a 403 or 404 response is returned

#### Scenario: Unknown entity rejected

- **WHEN** a tenant user attempts to review an entity id that does not exist
- **THEN** a 404 response is returned and no correction record is created

### Requirement: Document detail with entities

A tenant user SHALL be able to open a document and see its extracted entities.

#### Scenario: Document detail includes entities

- **WHEN** a tenant user queries GET /api/documents/{id} for a document with status "complete"
- **THEN** the response includes the document metadata and its extracted entities

#### Scenario: Cross-tenant document detail rejected

- **WHEN** a tenant B user queries GET /api/documents/{id} for a tenant A document
- **THEN** a 403 or 404 response is returned and no document metadata or entities are disclosed

### Requirement: Single-page frontend

The application SHALL serve a single HTML page at GET / that provides upload, document list, and entity review views.

#### Scenario: Frontend served

- **WHEN** a browser requests GET /
- **THEN** the single-page HTML application is returned without requiring an X-Tenant-ID header, authentication is deferred to its API calls

#### Scenario: Frontend views available

- **WHEN** the single-page application is loaded
- **THEN** it exposes an upload form, a document list and an entity review view, each calling the tenant-scoped API with the selected tenant and user
