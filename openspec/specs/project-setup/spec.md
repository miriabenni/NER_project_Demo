# project-setup Specification

## Purpose
Establishes the Python project scaffold with configuration loading, structured logging, a health readiness endpoint, and Hugging Face NER model pre-loading at startup for the multi-tenant entity extraction service.

## Requirements

### Requirement: Configuration loading

The application SHALL read server configuration from `config.json` at startup, including server_port, database_path, upload_dir, max_upload_size_mb, and test_users.

#### Scenario: Config loaded successfully
- **WHEN** `config.json` exists with valid server_port, database_path, upload_dir, max_upload_size_mb, and test_users
- **THEN** the application initializes with these values and no error is raised

#### Scenario: Missing config file
- **WHEN** `config.json` does not exist at startup
- **THEN** the application raises a startup error and does not proceed

### Requirement: Health endpoint

The application SHALL expose `GET /health` returning a 200 status indicating readiness, without requiring authentication.

#### Scenario: Health check when running
- **WHEN** a request is sent to `GET /health`
- **THEN** a 200 response is returned without authentication

### Requirement: Structured logging

The application SHALL emit structured JSON logs for key operations: upload, extraction start/end, extraction errors, and corrections.

#### Scenario: Upload logged
- **WHEN** a document upload completes successfully
- **THEN** a structured JSON log entry is emitted with operation type, tenant_id, and document_id

#### Scenario: Extraction error logged
- **WHEN** an error occurs during entity extraction
- **THEN** a structured JSON log entry is emitted with operation type, tenant_id, document_id, and error details

### Requirement: Model pre-loading at startup

The NER pipeline SHALL be created once during application startup using `pipeline("ner", model="dslim/bert-base-NER")` and reused for all extractions.

#### Scenario: Model loaded at startup
- **WHEN** the application starts
- **THEN** the NER pipeline is created and stored for reuse, and subsequent extractions reuse the same pipeline object

#### Scenario: Model cached on subsequent starts
- **WHEN** the application restarts and the model cache exists in `models/`
- **THEN** the pipeline loads from the local cache without re-downloading
