# entity-extraction Specification

## Purpose
Automatically extracts named entities from uploaded tenant documents in the background, keeps only the entity types each tenant enabled, and persists every entity with its source, position, confidence and timestamp for later review.

## Requirements

### Requirement: Automatic extraction on upload

Upon upload, entities SHALL be extracted automatically without further user action.

#### Scenario: Extraction triggered after upload

- **WHEN** a document upload completes with status "uploaded"
- **THEN** a background extraction task is dispatched and the document status transitions to "extracting"

#### Scenario: No user trigger needed

- **WHEN** a tenant user uploads a document
- **THEN** extracted entities appear in the database without the user invoking any extraction endpoint

### Requirement: Entity type filtering by tenant config

Only entity types the tenant has enabled SHALL be kept during extraction.

#### Scenario: Filtered extraction

- **WHEN** a tenant has enabled entity types ["ORG", "PER"] and a document contains PER, ORG, LOC, and MISC entities
- **THEN** only PER and ORG entities are stored; LOC and MISC entities are discarded

#### Scenario: Unconfigured tenant defaults to all supported types

- **WHEN** a tenant has no entity type configuration and a document contains entities of all four supported types
- **THEN** entities of all four supported types are eligible for storage

### Requirement: Entity persistence with full attributes

Each extracted entity SHALL record: the text it matched, its type, model confidence, position in document, and which model found it.

#### Scenario: Entity stored with all six attributes

- **WHEN** the model identifies an entity "John Smith" as PER with confidence 0.97 at position 152-162
- **THEN** an `extracted_entities` record is created with matched_text="John Smith", entity_type="PER", confidence=0.97, start_position=152, end_position=162, and model_name="dslim/bert-base-NER"

#### Scenario: Overlapping matches deduplicated

- **WHEN** the model reports two overlapping entity spans for the same text with different confidence scores
- **THEN** only the highest-confidence span is stored

### Requirement: Extraction traceability

Every extraction SHALL record which document, model and time it came from, so results can be traced.

#### Scenario: Traceability from entity to source

- **WHEN** querying an extracted entity record
- **THEN** the record contains document_id, model_name, and extraction_timestamp, all non-NULL

### Requirement: Document status transition

After extraction completes successfully, the document's processing_status SHALL be updated to "complete".

#### Scenario: Successful extraction

- **WHEN** all entities from a document are extracted and stored
- **THEN** the document's processing_status is updated from "extracting" to "complete"

#### Scenario: Extraction error

- **WHEN** an error occurs during extraction (model failure, file read error)
- **THEN** the document's processing_status is updated to "error" and error_message is populated

#### Scenario: Failed extraction never writes partial entities

- **WHEN** extraction fails after the model has returned candidate entities
- **THEN** no entities from that failed attempt remain stored for the document and the error is logged as a structured entry with tenant_id and document_id

### Requirement: Extraction performance target

Extraction of a typical 10-page document SHALL complete within 30 seconds.

#### Scenario: 30-second target met

- **WHEN** a 10-page document (~50-100 KB text) is processed
- **THEN** extraction completes in ≤30 seconds on a host with ≥4 CPU cores and ≥4 GB RAM

### Requirement: Tenant isolation during background extraction

The background extraction task SHALL enforce the owning tenant on every data-access operation, independently of model output or client-supplied identifiers.

#### Scenario: Entities stored with the owning tenant

- **WHEN** a tenant A document is processed by the background task
- **THEN** every stored entity carries tenant_id of tenant A, not a value derived from document contents

#### Scenario: Cross-tenant entity data never mixed

- **WHEN** tenant A and tenant B each have documents processed
- **THEN** each document's entities are associated only with that document's tenant and are not visible through another tenant's queries
