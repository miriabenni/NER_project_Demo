# tenant-config-upload Specification

## Purpose
Enables tenant administrators to configure entity extraction preferences (selecting which entity types to extract and assigning display labels) and enables all authenticated users to upload documents for entity extraction and view their document processing history.

## Requirements

### Requirement: Tenant entity type configuration
A tenant admin SHALL be able to select which entity types (PER, ORG, LOC, MISC) are extracted for their tenant and assign custom display labels for each type.

#### Scenario: Admin enables specific entity types
- **WHEN** a tenant admin submits a configuration with entity types ["ORG", "PER"]
- **THEN** those entity types are recorded in `tenant_entity_types` for that tenant, and the response confirms the active types

#### Scenario: Admin sets display label
- **WHEN** a tenant admin sets display_label "Company" for entity_type "ORG"
- **THEN** the `tenant_entity_types` record reflects the display label for that tenant

#### Scenario: Invalid entity type rejected
- **WHEN** a tenant admin submits a configuration containing an entity type not in {"PER", "ORG", "LOC", "MISC"}
- **THEN** a 400 response is returned with a validation error

### Requirement: Role-based authorization for tenant config
Only users with admin role SHALL be permitted to modify tenant entity type configuration.

#### Scenario: User role rejected
- **WHEN** a tenant user with role "user" attempts to PUT tenant config
- **THEN** a 403 response is returned

#### Scenario: Admin role accepted
- **WHEN** a tenant user with role "admin" attempts to PUT tenant config
- **THEN** the request proceeds and the configuration is updated

### Requirement: Get tenant entity type configuration
An authenticated user SHALL be able to retrieve their tenant's entity type configuration.

#### Scenario: Retrieve config
- **WHEN** a tenant user queries GET `/api/tenants/{tenant_id}/config`
- **THEN** the response returns the active entity types with their display labels

### Requirement: Document upload with validation
A tenant user SHALL be able to upload a TXT file or a PDF with a text layer. Files over 10 MB or in other formats are refused with a clear message.

#### Scenario: Valid TXT upload
- **WHEN** a tenant user uploads a 5 MB TXT file via POST `/api/documents/upload`
- **THEN** a 201 response is returned with the document ID, filename, and "uploaded" status

#### Scenario: Valid PDF upload
- **WHEN** a tenant user uploads a 5 MB PDF with text layer via POST `/api/documents/upload`
- **THEN** a 201 response is returned with the document ID, filename, and "uploaded" status

#### Scenario: Oversized file rejected
- **WHEN** a tenant user uploads a 12 MB TXT file
- **THEN** a 400 response is returned with an error message about file size limit

#### Scenario: Unsupported format rejected
- **WHEN** a tenant user uploads a DOCX file
- **THEN** a 400 response is returned with an error message about unsupported format

#### Scenario: Scanned PDF rejected
- **WHEN** a tenant user uploads a PDF without a text layer
- **THEN** a 400 response is returned indicating the PDF lacks a text layer

### Requirement: Document listing
A tenant user SHALL be able to see all their tenant's documents and the processing status of each.

#### Scenario: List documents
- **WHEN** a tenant user queries GET `/api/documents` with limit and offset
- **THEN** a paginated list of documents is returned with filename, processing_status, and a total count

#### Scenario: Only tenant's documents returned
- **WHEN** a tenant B user queries GET `/api/documents`
- **THEN** only documents with `tenant_id` matching tenant B are returned

### Requirement: Paginated document listing
The document listing endpoint SHALL support pagination with limit and offset parameters.

#### Scenario: Default pagination
- **WHEN** a tenant user queries GET `/api/documents` without limit/offset parameters
- **THEN** the response returns up to 50 items with total count

#### Scenario: Custom pagination
- **WHEN** a tenant user queries GET `/api/documents?limit=10&offset=20`
- **THEN** the response returns items 21-30 with total count

#### Scenario: Maximum page size
- **WHEN** a tenant user queries GET `/api/documents?limit=200`
- **THEN** the response is limited to 100 items with total count
