# database-schema Specification

## Purpose
Initializes the SQLite database with all required tables and indexes on first run, enabling persistent storage for tenants, users, documents, entities, and corrections with tenant-scoped data isolation.

## Requirements

### Requirement: Schema creation on fresh start

The application SHALL create the database file and all tables and indexes on first start when the database does not exist.

#### Scenario: Fresh start creates schema
- **WHEN** the application starts and `data/entities.db` does not exist
- **THEN** the database file is created and all 6 tables (tenants, tenant_entity_types, users, documents, extracted_entities, entity_corrections) plus 7 indexes are initialized

#### Scenario: Existing schema is left intact
- **WHEN** the application starts and `data/entities.db` already exists with valid tables
- **THEN** no schema modification is attempted and the application proceeds

### Requirement: WAL journal mode

The SQLite database SHALL use WAL (Write-Ahead Logging) journal mode for concurrency and durability.

#### Scenario: WAL mode enabled
- **WHEN** the application opens a new or existing database connection
- **THEN** the `PRAGMA journal_mode=WAL` is executed and the mode is confirmed

### Requirement: Parameterized queries only

All SQL queries SHALL use parameterized queries; string concatenation into SQL is prohibited.

#### Scenario: Tenant query uses parameterized query
- **WHEN** querying documents for a specific tenant
- **THEN** the query uses a parameterized query with tenant_id as a bound parameter, not string interpolation

### Requirement: Tenants table structure

The tenants table SHALL contain id (TEXT PK) and created_at (TIMESTAMP).

#### Scenario: Tenant record created
- **WHEN** a new tenant is registered
- **THEN** a record is inserted into tenants with a TEXT primary key and timestamp

### Requirement: Users table structure

The users table SHALL contain id (INTEGER PK), username (TEXT), tenant_id (TEXT FK→tenants), and role (TEXT CHECK admin|user).

#### Scenario: User record created with role constraint
- **WHEN** inserting a user with role "admin"
- **THEN** the record is stored with the role value validated against the CHECK constraint (admin|user)

### Requirement: Documents table structure

The documents table SHALL contain id (INTEGER PK), tenant_id (TEXT FK), filename (TEXT), format (TEXT CHECK txt|pdf), size_bytes (INTEGER), upload_timestamp (TIMESTAMP), processing_status (TEXT CHECK uploaded|extracting|complete|error), storage_path (TEXT), and error_message (TEXT).

#### Scenario: Document record with status constraint
- **WHEN** a document is uploaded with initial status "uploaded"
- **THEN** the record is stored with processing_status validated against the CHECK constraint

### Requirement: Extracted entities table structure

The extracted_entities table SHALL contain id (INTEGER PK), document_id (INTEGER FK), tenant_id (TEXT), matched_text (TEXT), entity_type (TEXT CHECK PER|ORG|LOC|MISC), confidence (REAL), start_position (INTEGER), end_position (INTEGER), model_name (TEXT), and extraction_timestamp (TIMESTAMP).

#### Scenario: Entity record with type constraint
- **WHEN** an entity is extracted as type "PER"
- **THEN** the record is stored with entity_type validated against the CHECK constraint (PER|ORG|LOC|MISC)

### Requirement: Entity corrections table structure

The entity_corrections table SHALL contain id (INTEGER PK), entity_id (INTEGER FK), tenant_id (TEXT), original_value (TEXT), corrected_value (TEXT), correction_type (TEXT CHECK correct|wrong|corrected), user_id (INTEGER FK), and created_at (TIMESTAMP).

#### Scenario: Correction record with type constraint
- **WHEN** a correction is made with type "correct"
- **THEN** the record is stored with correction_type validated against the CHECK constraint

### Requirement: Indexes for query performance

The database SHALL include indexes on frequently queried foreign keys and filter columns.

#### Scenario: Document lookup by tenant
- **WHEN** querying documents filtered by tenant_id
- **THEN** the query uses an index on documents.tenant_id for efficient lookup
