# Feature Decomposition: Containerise the Entity Extraction Service and Add One UI Screen

**Format version:** 1
**Requirement:** docs/requirement/containerise-the-entity-extraction-service-and-add-one-ui-screen.md

## Summary

This increment packages the already-built and QA'd multi-tenant entity extraction service as one Docker Compose stack and closes the two gaps in the browser page that already exists. It covers the 18 confirmed functional requirements of this run's v1.1 approved baseline in two capabilities: CAP-7 packages the API, model, SQLite store and page with persistent volumes, environment-based configuration, readiness-aware health and an operator runbook; CAP-8 improves the existing `static/index.html` in place with a seeded test-user picker backed by a new paginated identity endpoint, and adds entity position to the review table. The two-capability ceiling (FR-016) is met exactly. No model, data-model, business-rule or existing API-response change is introduced. This increment completes and verifies the sibling run's `docs/decomposition/01-docker-packaging-and-single-page-ui.md` against this run's own approved authorities (requirement v1.1, TDD and ADRs 004–007) rather than redrafting it; identifiers continue after CAP-6 and are not reused.

## Source Documents

- Requirement (authority for this run): `docs/requirement/containerise-the-entity-extraction-service-and-add-one-ui-screen.md` — v1.1, Analysis gate approved 2026-11-30; FR-001…FR-018, BR-001…BR-010, RS-001…RS-005, DEC-001…DEC-012, NFR table, Decision Register and traceability matrix.
- Technical Design (authority for this run): `docs/design/docker-packaging-and-single-page-ui.md` — approved; §A container topology, §B volumes/model delivery, §C environment configuration, §D readiness, §E page improvements, §F behaviour preservation, Testing Strategy, Rollout Plan and manual Deployment section.
- ADR-004: `docs/adrs/004-containerised-deployment-topology.md` — Accepted; one Docker Compose project, single CPU-only `python:3.11-slim` service, loopback-pinned local/demo host, supersedes ADR-003.
- ADR-005: `docs/adrs/005-persistent-volume-and-model-delivery.md` — Accepted; two named volumes, download-once model cache with offline warm start, readiness-aware `GET /health`, reset semantics.
- ADR-006: `docs/adrs/006-environment-based-configuration.md` — Accepted; `DEFAULTS` < `config.json` < environment variables, published variable names, JSON-encoded `TEST_USERS`.
- ADR-007: `docs/adrs/007-paginated-test-user-enumeration.md` — Accepted; `GET /api/users`, paginated, auth-exempt bootstrap exception, page picker and Position column.
- Earlier increment (read, not modified): `docs/decomposition/00-simple-multi-tenant-entity-extraction.md` — CAP-1…CAP-4, with archived change packages under `openspec/specs/` and `openspec/changes/archive/`.
- Sibling increment (read and completed here, not modified): `docs/decomposition/01-docker-packaging-and-single-page-ui.md` — CAP-5 (Docker packaging) and CAP-6 (single-page UI improvements) for the same BRD, recorded by run `containerise-entity-extraction-service-and-add-20261130`. Its capability structure and scenarios are carried forward; its `**Requirement:**` line points at the sibling baseline, so this increment re-anchors them to this run's v1.1 requirement.

No `docs/design/ui-inventory.md` and no `docs/design/contracts/*.md` exist for this run: UI Design is recorded as `no [human]`, so no `SCR-`/`CMP-` or cross-repository contract citations apply.

## Brainstorm Notes

**What we understand so far**

- **Core goal**: one-command container startup that preserves the built service's behaviour and data, plus a usable browser workflow for upload, documents and entity review with a proper test-user picker and visible entity position.
- **Key constraints**: at most two capabilities (FR-016); the existing Python/FastAPI/Uvicorn + SQLite WAL + `dslim/bert-base-NER` stack is fixed; CPU-only slim image; stub header auth and explicit tenant filters unchanged; demo/synthetic data and local/demo exposure only; ≤30 s extraction inside the container; no committed secrets; no UI framework or design contract (`UI Design: no`).
- **Confirmed out of scope**: Kubernetes/cloud/CI/CD/registry/HTTPS/reverse proxy, real authentication, extra screens, OCR/new file types, model or schema changes, automatic host-data migration, container hardening beyond the current boundary.
- **Decisions resolved by this run's approved documents**: DEC-001 improve the existing page, DEC-002 local/demo only, DEC-003 demo data with classification outstanding, DEC-004 download-once into a volume with first-start internet, DEC-005 normal IRIS gate approval — all answered by **this run's human on 2026-11-30** and recorded in the v1.1 requirement's Decision Register. DEC-006 paginated `/api/users`, DEC-008 published env names with JSON `TEST_USERS`, DEC-009 single readiness probe and DEC-012 CPU slim image are settled in the Accepted ADRs 007/006/005/004; this run adopts them and does not reopen them. DEC-010 (supersede ADR-003 and lift the stale no-Docker text) is recorded in ADR-004; the remaining `AGENTS.md`/`openspec/config.yaml` text edit is an owned follow-up (TDD OQ-13), not a new capability.

**Reconciliation with sibling-run answers**: the sibling baseline (`docs/requirement/docker-packaging-and-single-page-ui.md` v1.0) and this run's v1.1 baseline deliberately preserve the same FR/BR/RS/DEC identifiers. Comparing their Decision Registers, DEC-001 (improve the existing page — add entity position and a proper test-user picker, keep working upload/review), DEC-002 (local/demo only, stub sign-in and no HTTPS accepted), DEC-003 (demo/synthetic only, formal classification still owed), DEC-004 (internet on first start; download once into the saved volume and reuse; slower first start accepted) and DEC-005 (normal IRIS gate approval, no fixed date or budget) are **identical** in substance. No sibling-run answer conflicts with this run's human decisions, so no capability scenario needs to change; only the requirement provenance and capability identifiers are re-anchored to this run.

**Codebase grounding (read-only discovery recorded in this run's requirement and TDD)**

- The service is already implemented. `main.py:110-123` serves `static/index.html` at `/` and mounts `/static`; CWD-relative paths require `WORKDIR /app` and an image carrying `static/` and `config.json`.
- `static/index.html:33-38` uses free-text tenant/username inputs (not a picker); `:77-80,199-205` omits entity position although `app/services/entity.py:19-22,89-94` already returns `start_position`/`end_position`. The `api()` helper (`:87-92`) already sends `X-Tenant-ID`/`X-Username` and surfaces API `detail` messages.
- `app/config.py:53-86` reads `config.json` only; no `getenv`/`environ` read exists. `app/database/schema.py:112-115` hardcodes `Path("data/entities.db")` in `schema_exists()`.
- `main.py:92-95` returns `{"status":"ok"}` unconditionally; a model-load failure leaves `ner_pipeline = None` while startup still succeeds (`main.py:63-68`). Model loads eagerly at startup (`main.py:49-62`) into `settings.model_cache_dir`.
- No `Dockerfile`, `docker-compose.yml`, `.dockerignore` or README exists. `data/` (DB, WAL/SHM, uploads) and `models/` (~440 MB cache) are the three stateful paths.
- Tenant isolation is enforced by explicit `tenant_id` parameters in every service query; `app/middleware/isolation.py` is imported only by tests and is not relied upon here.

**Cross-check against earlier increments / archived specs** (per skill step 1.2): CAP-1 recorded a 200-only `GET /health` (`project-setup/spec.md:25-26`, `tenant-isolation/spec.md:41-42`), a `config.json`-required startup that errors when the file is absent (`project-setup/spec.md:17-18`), and a blanket missing-header 401 (`tenant-isolation/spec.md:17-18`). This run's approved requirement and Accepted ADRs mandate the corresponding changes (FR-006/ADR-005, FR-005/ADR-006, FR-010/ADR-007). These are carried here as **additive ADDED requirements**, not silent overrides: each preserves the archived happy path (200 when ready, a present valid `config.json` still initialises, every protected route still returns 401 without a header) and adds the new state or recorded exception beside it. The sibling run's human already resolved these three CAP-1 overlaps as additive (recorded in that run's decomposition history), and this run's Analysis- and Design-approved baseline mandates the same behaviour, so no further human decision is owed. The earlier increment, archived specs and sibling increment are left untouched; CAP-7 and CAP-8 continue the append-only sequence after CAP-6, which the pipeline guard requires because identifier reuse across increments is a blocking defect.

**Edge cases carried forward as scenarios**: missing `config.json` with complete env/defaults, malformed `TEST_USERS`, overridden `DATABASE_PATH` honoured by `schema_exists()`, health during load and after load failure, no second model download, WAL siblings on one filesystem, destructive vs non-destructive reset, `/api/users` limit/offset bounds and 422, protected-route 401 preserved alongside the `/api/users` exemption, upload refusal messages, tenant B isolation through the page, and correction who/when audit.

---

## CAP-7 — Docker Packaging

**Depends on:** none (foundation capability for this increment; builds on the already-delivered CAP-1…CAP-4 service)
**Owning service:** —
**Satisfies:** FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, FR-007, FR-008, FR-016, FR-017, FR-018; RS-001, RS-003, RS-004, RS-005; NFR-PERF-001, NFR-START-001, NFR-AVAIL-001, NFR-DUR-001, NFR-RELI-001, NFR-PORT-001, NFR-CONFIG-001, NFR-OBS-001
**Governed by:** ADR-004 | ADR-005 | ADR-006
**Domain:** `docker-packaging`

### Summary

Packages the existing one-process service as a single Docker Compose project: a root `Dockerfile` on the CPU-only `python:3.11-slim` image, a Compose file with two named volumes, an entrypoint that avoids re-downloading model weights, environment-based settings with working defaults, a readiness-aware `/health`, and a README covering build/start/stop/reset. Application behaviour, schema and existing API responses are preserved inside the container.

### Requirements (ADDED)

- **Requirement: One-command container lifecycle**
  - The whole service SHALL be started and stopped with one documented command each on any machine with Docker, without manual Python, Node or model installation.
  - Scenario: Start on a clean machine
    - **WHEN** an operator with Docker and the source runs the documented start command
    - **THEN** the image builds, both named volumes are created, the single application service starts, and the page and health endpoint become reachable on the configured port
  - Scenario: Clean stop
    - **WHEN** the operator runs the documented stop command
    - **THEN** the application processes are removed with no orphans and both named volumes remain intact
  - Scenario: Portability
    - **WHEN** the start command is run on a second clean Docker host with no manually installed Python, Node or model cache
    - **THEN** the stack starts and serves the page and health endpoint there too

- **Requirement: Persistent data volume**
  - The SQLite database (with its WAL/SHM siblings) and uploaded files SHALL live on a named volume mounted at `/app/data` and survive a stop/start cycle.
  - Scenario: State on the persistent volume
    - **WHEN** the stack starts and the data volume is empty
    - **THEN** `entities.db` and `uploads/` are created under `/app/data` and all WAL/SHM siblings are created on the same filesystem as the database
  - Scenario: Work survives restart
    - **WHEN** documents, entities and corrections are created and the operator stops and starts the stack once
    - **THEN** those documents, entities and corrections are still retrievable through the page and API (RS-004)
  - Scenario: No automatic host-data cutover
    - **WHEN** pre-existing host `data/entities.db` and `data/uploads/` are present
    - **THEN** the stack starts with its own volume and the README documents an explicit, opt-in copy rather than migrating or deleting host data

- **Requirement: Model delivery without re-download**
  - Model weights SHALL be downloaded once into the model-cache volume on first start and reused on later starts, and SHALL NOT be baked into the image layer.
  - Scenario: Cold first start
    - **WHEN** the model-cache volume is empty and the machine has internet access (DEC-004)
    - **THEN** `dslim/bert-base-NER` is downloaded once into `/app/models` and the pipeline becomes available
  - Scenario: Warm start
    - **WHEN** a complete cached snapshot exists and the stack is started again
    - **THEN** the entrypoint sets offline mode for the fetch so no model download occurs, and health becomes ready from the cached weights
  - Scenario: Model cache isolated from data
    - **WHEN** an operator performs the documented destructive data reset
    - **THEN** the data volume is removed while the model-cache volume is retained, so the next start needs no re-download

- **Requirement: Environment-based configuration with working defaults**
  - Effective settings SHALL be merged in the order built-in `DEFAULTS` < `config.json` < environment variables, using the published names `SERVER_PORT`, `DATABASE_PATH`, `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, `MODEL_NAME`, `MODEL_CACHE_DIR` and JSON-encoded `TEST_USERS`, with required-key validation applied to the merged values.
  - Scenario: Existing config.json set-up preserved
    - **WHEN** `config.json` exists with valid `server_port`, `database_path`, `upload_dir`, `max_upload_size_mb`, `model_name`, `model_cache_dir` and `test_users` and no overrides are set
    - **THEN** the application initializes with those values and no error is raised
  - Scenario: Start without config.json
    - **WHEN** `config.json` is absent but built-in defaults and environment variables supply the required values
    - **THEN** the application starts successfully with the merged settings and proceeds normally
  - Scenario: Each documented override takes effect
    - **WHEN** any one of the seven documented environment variables is set
    - **THEN** the corresponding effective `Settings` value changes to that value; setting none of them yields the documented defaults
  - Scenario: Overridden database path honoured end to end
    - **WHEN** `DATABASE_PATH` points to a path under `/app/data` other than the default
    - **THEN** the schema check uses the configured path, initializes it when absent, and extraction and review queries use the same database
  - Scenario: JSON test users reach auth and seeding
    - **WHEN** `TEST_USERS` is set to a JSON object in the tenant-keyed shape of `config.json` (tenant → `[{"username": ..., "role": ...}]`)
    - **THEN** it is parsed into effective settings and consumed unchanged by stub auth and tenant seeding; malformed JSON produces a clear startup error
  - Scenario: CLI flag preserved and no secrets committed
    - **WHEN** the service is started with `--config <path>` and the repository is scanned for credentials
    - **THEN** the flag still selects the config file and no password, token or secret value is present in source or Compose defaults

- **Requirement: Readiness-aware health endpoint**
  - `GET /health` SHALL report readiness from the NER pipeline and schema state while staying unauthenticated: `200 {"status": "ready"}` when ready, `503 {"status": "not_ready"}` while loading or after a load failure.
  - Scenario: Ready service preserves the existing 200 health response
    - **WHEN** a request is sent to `GET /health` after the pipeline is loaded and schema initialisation has completed
    - **THEN** a 200 response is returned without an `X-Tenant-ID` header
  - Scenario: Model still loading
    - **WHEN** a request is sent to `GET /health` while the model is loading
    - **THEN** a 503 response with `{"status": "not_ready"}` is returned and no exception escapes the handler
  - Scenario: Model load failed
    - **WHEN** model loading fails and startup continues with the pipeline unset
    - **THEN** `GET /health` returns 503 `not_ready` while the structured logs record the failure
  - Scenario: Readiness observable to the container
    - **WHEN** Compose polls the single healthcheck with a Python standard-library `urllib` one-liner using a `start_period` covering the first-start fetch
    - **THEN** the container reports `healthy` only after the 200 ready response and `unhealthy` while the endpoint returns 503
  - Scenario: Transition logged
    - **WHEN** readiness changes between not-ready and ready
    - **THEN** one structured JSON log line records the transition on container stdout

- **Requirement: Operator runbook and reset contract**
  - The README SHALL document build, start, stop and reset commands with their data effects.
  - Scenario: Four documented commands
    - **WHEN** an operator reads the README
    - **THEN** it states the build, one-command start, one-command stop and reset commands, with entry point, health URL and environment-variable names (never values)
  - Scenario: Reset effect is unambiguous
    - **WHEN** the operator chooses a reset command
    - **THEN** `docker compose down` is described as non-destructive (volumes retained) and `docker compose down -v` as destructive (deletes tenant data and the model cache, with an explicit unrecoverable-data warning)

- **Requirement: Preserved behaviour and performance inside the container**
  - Tenant isolation, stub authentication, the 10 MB limit and TXT/PDF-with-text-layer validation SHALL behave inside the container as they do on the host, and extraction SHALL meet the 30 s target there.
  - Scenario: Existing suite passes unchanged
    - **WHEN** the existing pytest suite (auth denials, upload validation, document pagination/isolation, extraction timing, tenant config, corrections, cross-tenant denials) runs against the containerised service
    - **THEN** it passes without modification to those tests or their business rules
  - Scenario: Tenant B isolation in the container
    - **WHEN** a tenant B user requests tenant A's documents or entities through the container's API
    - **THEN** no tenant A data is returned (RS-005)
  - Scenario: 30-second target in the container
    - **WHEN** a typical 10-page document (~50–100 KB text) is processed on the CPU-only image
    - **THEN** entities are available within 30 seconds of upload completion
  - Scenario: Structured operations logs
    - **WHEN** upload, extraction start/end/error or a correction occurs
    - **THEN** a structured JSON log entry is emitted on container stdout with the fields already established by the service

### Requirement Coverage

- FR-001, FR-002, BR-001 — requirement §4.1.1–§4.1.2; TDD §A; ADR-004. One-command lifecycle on a Docker-equipped machine.
- FR-003, NFR-DUR-001/NFR-RELI-001 — requirement §4.1.3; TDD §B; ADR-005. Named volumes for DB/uploads and clean stop.
- FR-004, BR-003 — requirement §4.1.4; TDD §B; ADR-005. Cache volume, one-time download, offline warm start (DEC-004).
- FR-005, SEC-003, NFR-CONFIG-001 — requirement §4.1.5; TDD §C; ADR-006. Seven overrides, precedence, defaults, no secrets.
- FR-006, BR-005, NFR-AVAIL-001 — requirement §4.1.6; TDD §D; ADR-005. Readiness-aware `/health`, 503/200 contract, Compose probe.
- FR-007, FR-008, BR-002, SEC-001/002/005/006, NFR-PERF-001/NFR-OBS-001 — requirement §4.1.7–§4.1.8, §5; TDD §F, Testing Strategy; ADR-004/005.
- FR-016, FR-017 — requirement §5: the two-capability ceiling and unchanged model/data model/API contract (no API addition in this capability).
- FR-018, NFR-PERF-001 — requirement §5; TDD NFR table: 30 s for a typical 10-page document inside the container.

### Evidence

- One-command up brings all parts to a 200 page and ready health on a clean Docker host; one-command down leaves no processes and both volumes present.
- A `down`/`up` cycle preserves documents, entities and corrections; a second start shows no model download.
- Each of the seven env overrides changes the effective value; a start with no `config.json` succeeds from defaults/env; secret scan is clean.
- `/health` returns 503 while the pipeline is unset or loading and 200 with `{"status":"ready"}` once loaded; readiness transitions appear in structured logs.
- README contains all four commands with the non-destructive/destructive distinction; existing pytest suite and the ≤30 s timing test pass in the container.

### Demonstrates Reference Scenarios

- RS-001 — one-command start and page load: the Compose lifecycle and ready health make this directly demonstrable.
- RS-004 — restart persistence: the entity-data volume and separate model cache make it demonstrable.
- RS-005 — tenant isolation: unchanged explicit `tenant_id` filters inside the container make it demonstrable.
- RS-003 — correction audit: preserved correction flow and logs in the container make it demonstrable.
- Seed/fixture data is part of this capability's own deliverable so these scenarios are concretely observable: demo/synthetic identities for two tenants (`tenantA`: `adminA`/`userA`; `tenantB`: `adminB`/`userB`) via the default `test_users`, plus representative TXT/PDF sample documents including an oversize file and a second-tenant document for the container smoke and timing checks. No real or regulated data is used (DEC-003). No UI inventory exists for this run, so no `SCR-`/`CMP-` identifiers apply.

### NFRs

- NFR-PERF-001: ≤30 s for a typical 10-page document inside the CPU-only container.
- NFR-START-001: recommended ≤2 min cold / ≤30 s warm start from command to ready health and page; no confirmed human target (TDD OQ-1) — label measurements accordingly.
- NFR-AVAIL-001: 503 while model loading/failed, 200 only when pipeline and schema are ready.
- NFR-DUR-001, NFR-RELI-001: restart durability and clean stop with no WAL corruption.
- NFR-PORT-001: start succeeds on at least two clean Docker hosts with no manual installs.
- NFR-CONFIG-001: all seven env overrides take effect; defaults work with none set.
- NFR-OBS-001: structured JSON logs for upload, extraction, corrections and readiness transitions.

### Constraints

- One Compose project, one application service; no separate worker, database server, queue or proxy (ADR-004).
- Official CPU-only `python:3.11-slim`; `WORKDIR /app`; image carries `main.py`, `app/`, `static/`, `config.json`, `requirements.txt` so CWD-relative paths resolve.
- Compose publishes `127.0.0.1:${SERVER_PORT:-8000}:${SERVER_PORT:-8000}` — host side pinned to loopback; a bare mapping is a new externally-reachable boundary requiring a fresh ADR and threat model (DEC-002, SEC-005).
- Model weights downloaded once into the volume, never baked into the image; model used as-is, unpinned revision (SEC-008/OQ-7).
- Named volumes, not bind mounts; two volumes so data reset does not delete the model cache.
- Local/demo machines only: stub header auth, no HTTPS; demo/synthetic data only (DEC-002/003).
- No change to model, schema, business rules or existing API responses; this capability adds no endpoint.
- No committed secrets; `.env` remains untracked.

### Assumptions

- Docker Engine with Compose is available on each target host (ASM-002, DEP-001); version and host architecture are not stated (DEP-001/003).
- A Docker host has enough CPU/RAM to load the model and meet ≤30 s (ASM-001), and a 10-page document remains ~50–100 KB (ASM-007).
- Internet is available for the first-start model fetch (DEC-004); warm starts may be offline.
- A ~440 MB model cache on a volume is acceptable (ASM-006); no image-size/CPU/memory ceiling is stated (OQ-4).
- The QA target will have Docker and sample TXT/PDF data including an oversize file and second tenant (DEP-006/008).

### Contracts / Interfaces

**API Surface (indicative):**
- `GET /health` — unauthenticated; changed response contract for this increment: `200 {"status":"ready"}` when ready, `503 {"status":"not_ready"}` while loading/failed. No other existing API response field changes.
- `--config <path>` CLI flag continues to select the config file.

**Data owned:**
- Named volume `<project>_entity-data` at `/app/data`: `entities.db`, `-wal`, `-shm`, `uploads/<tenant_id>/<filename>`.
- Named volume `<project>_model-cache` at `/app/models`: Hugging Face cache for `dslim/bert-base-NER`.
- No schema or table change; schema remains initialised on first start as today.

**Events published:**
- Structured JSON logs for readiness transitions on container stdout.

**Events consumed:**
- None. Compose has no `depends_on` and no external services.

**Files delivered:** `Dockerfile`, `docker-compose.yml`, `.dockerignore`, model-cache entrypoint, `README.md` section, plus test coverage for env overrides, readiness, volumes and lifecycle.

### Implementation Notes

- The container command stays `python main.py`: settings and middleware are wired in `main()` (`main.py:128-159`), and Uvicorn already binds `0.0.0.0` (`main.py:156`). Compose maps `${SERVER_PORT:-8000}` to the container port.
- `schema_exists()` currently hardcodes `Path("data/entities.db")` (`app/database/schema.py:112-115`); it must use the configured path or `DATABASE_PATH` overrides silently misbehave (ADR-006).
- The slim image has no `curl`; probe with a Python standard-library `urllib` one-liner and size `start_period` to cover the cold-start download.
- The entrypoint distinguishes a complete cached snapshot from a partial one before setting `HF_HUB_OFFLINE=1`; a partial cache must not make warm starts fail silently.
- Model-load failure is not turned into a startup failure (FR-008): readiness 503 plus structured logs is the contract. Compose does not auto-restart unhealthy containers.
- Upload filenames remain unmodified (`app/services/document.py:38-44`); SEC-010 is tracked as an open non-blocking review, not a behaviour change here.
- The stale no-Docker text in `AGENTS.md`/`openspec/config.yaml` is a governance follow-up (DEC-010/OQ-13), not a build task in this capability.

### Out of scope for this capability

- Kubernetes, cloud, CI/CD, registry, HTTPS, reverse proxies, external exposure.
- Real authentication, container hardening (non-root/read-only FS), model revision pinning, formal data classification, backup/SLO/owner definitions.
- Automatic migration of host `data/` into the volume; opt-in copy is documentation only.
- Page markup and the `/api/users` endpoint — CAP-8.
- Model, schema, business-rule or other API changes.

---

## CAP-8 — Single-Page UI Improvements

**Depends on:** CAP-7
**Owning service:** —
**Satisfies:** FR-009, FR-010, FR-011, FR-012, FR-013, FR-014, FR-015, FR-017; RS-001, RS-002, RS-003, RS-005; SEC-002, SEC-006, BR-006, BR-009, BR-010
**Governed by:** ADR-007 | ADR-006
**Domain:** `single-page-ui`

### Summary

Improves `static/index.html` in place — as this run's human decided (DEC-001) — by replacing free-text tenant/username boxes with a picker populated from a new paginated `GET /api/users` endpoint and by adding entity position to the existing review table. Upload, documents, type filter and all three review actions keep working, tenant isolation is unchanged, and no second page, route or framework is introduced.

### Requirements (ADDED)

- **Requirement: Paginated demo-identity enumeration endpoint**
  - `GET /api/users` SHALL return the seeded stub identities from effective settings in the existing paginated collection shape, and SHALL be exempt from stub auth solely to bootstrap the picker.
  - Scenario: Paginated identity list
    - **WHEN** a caller requests `GET /api/users?limit=2&offset=0`
    - **THEN** a 200 response returns `{"users":[{"tenant_id":...,"username":...,"role":...}], "total":N}` with `total` the unpaginated count and `role` one of `admin`|`user`
  - Scenario: Pagination bounds
    - **WHEN** `limit` or `offset` is outside `1–100` / `≥ 0` (or omitted)
    - **THEN** out-of-range values produce 422 via FastAPI `Query` validation and omitted values use `limit=50`, `offset=0`
  - Scenario: Bootstrap exemption
    - **WHEN** `GET /api/users` is called without an `X-Tenant-ID` header before any identity is selected
    - **THEN** a 200 response lists only seeded demo identity labels and contains no documents, entities, corrections, passwords or tokens
  - Scenario: Protected routes still require the header
    - **WHEN** a request without `X-Tenant-ID` is sent to any document, entity, correction or tenant-config endpoint
    - **THEN** it receives 401 and no handler is invoked, preserving the archived auth behaviour outside the one recorded exception
  - Scenario: Env-driven contents
    - **WHEN** `TEST_USERS` is changed through environment configuration
    - **THEN** the endpoint reflects the new identities without a page rebuild
  - Scenario: Exception boundary
    - **WHEN** the stack is considered for any exposure beyond a local/demo machine
    - **THEN** the auth exemption is re-reviewed and requires a fresh ADR before that exposure is allowed

- **Requirement: Test-user picker on the single page**
  - The page SHALL let the user choose a seeded test user from tenant and username `<select>` pickers, with tenant and role sourced from stub authentication.
  - Scenario: Picker populated on load
    - **WHEN** the single page loads
    - **THEN** it calls `GET /api/users` and populates a tenant `<select>` and a username `<select>` with the configured identities, defaulting to the first seeded user (`tenantA` / `adminA`)
  - Scenario: Identity drives subsequent calls
    - **WHEN** the user changes either selection and then uploads or reviews
    - **THEN** subsequent API calls carry the selected `X-Tenant-ID` and `X-Username`
  - Scenario: Working behaviour preserved
    - **WHEN** the user uses the picker and then completes an upload and a review
    - **THEN** the existing upload and review behaviour still passes unchanged

- **Requirement: Upload part with refusal messages**
  - The upload view SHALL accept TXT/PDF files and display the clear refusal message the API already returns.
  - Scenario: Valid upload
    - **WHEN** the user uploads a TXT or PDF with a text layer from the page
    - **THEN** the document is accepted and appears in the documents list with its processing status
  - Scenario: Refusal surfaced
    - **WHEN** the user uploads an oversize or unsupported file
    - **THEN** the page displays the API's `detail` message for size or format refusal

- **Requirement: Documents part with processing status**
  - The documents view SHALL list only the selected tenant's documents with each document's processing status.
  - Scenario: Tenant-scoped document list
    - **WHEN** the user opens the documents view
    - **THEN** only documents belonging to the selected tenant are listed with their status
  - Scenario: Status after upload
    - **WHEN** an upload has been accepted and extraction is underway or complete
    - **THEN** the list shows the document's updated processing status

- **Requirement: Entities part with position, filter and review actions**
  - Selecting a document SHALL show its entities with text, type, confidence and position, filterable by type, with correct / wrong / corrected actions preserved.
  - Scenario: All four attributes visible
    - **WHEN** a user selects a document whose extraction is complete
    - **THEN** each entity row shows matched text, type, confidence and its `start_position`–`end_position`, using data the API already returns
  - Scenario: Type filter
    - **WHEN** the user chooses a type filter
    - **THEN** the displayed entity set is narrowed to that type without changing any API or business rule
  - Scenario: Review actions recorded
    - **WHEN** the user marks an entity correct, wrong, or corrected to a new value from the page
    - **THEN** the correction is stored with server-derived original value, user identity and timestamp, as before (RS-003)
  - Scenario: Page-level isolation
    - **WHEN** a tenant B user opens the page after tenant A has uploaded a document
    - **THEN** tenant B cannot see tenant A's documents or entities through any page view (RS-005)

- **Requirement: One page, minimal styling, no new rules**
  - The page SHALL remain a single static HTML page with three in-page views, plain styling and no added business rules.
  - Scenario: One URL
    - **WHEN** a browser requests `/` and the user moves between upload, documents and entities
    - **THEN** one page serves all three views with no routing, separate screens or navigation to other pages
  - Scenario: No rule change
    - **WHEN** any page action is performed
    - **THEN** no validation, extraction or correction rule differs from the existing API behaviour
  - Scenario: No design contract dependency
    - **WHEN** the page is built and reviewed
    - **THEN** plain minimal markup and styling suffice with no `ui-inventory.md`, framework or design mock-up (`UI Design: no`)

### Requirement Coverage

- FR-009, FR-015, BR-009, ASM-003 — requirement §4.2.1, §4.2.5; TDD §E: one page, three in-page views, minimal styling, no design contract.
- FR-010, FR-014, BR-006, SEC-002, ADR-006/007 — requirement §4.2.2, §4.2.4, this run's human answer DEC-001; TDD §E: picker from `GET /api/users`, recorded bootstrap exception, tenant data still scoped.
- FR-011, FR-012, FR-013, SEC-006 — requirement §4.2.3; TDD §E: refusals, document status, entity attributes including position, type filter and three review actions.
- FR-017 — requirement §5; TDD Data Model / API Changes: `GET /api/users` is the only API addition and exists solely to serve the page; no schema change.

### Evidence

- After page load, two `<select>` elements are populated from `GET /api/users`; changing them changes the headers on subsequent calls; `TEST_USERS` changes appear without a rebuild.
- `GET /api/users` returns paginated identity labels with `total`, 422 out of range, 200 without a header; protected endpoints still return 401 without a header.
- The review table header and rows include Position from `start_position`–`end_position`; type filter and all three review actions record the same audit rows as before.
- Oversize/unsupported uploads show the API detail message; documents list shows only the selected tenant's documents with status; tenant B sees no tenant A data through the page.
- Existing page-shell tests pass and are extended with assertions for the two selects and the Position column; interaction-level checks cover picker, refusals, filter and review.

### Demonstrates Reference Scenarios

- RS-001 — page loads from the one-command stack: the improved page is the loaded page.
- RS-002 — upload a text file and see entities with type, confidence and position: the Position column makes this directly observable on the page.
- RS-003 — correct an entity and see it stored with who and when: the preserved review actions on the page make it demonstrable.
- RS-005 — tenant isolation through the page: tenant B's view of tenant A data makes it demonstrable.
- Seed/fixture data is part of this capability's own deliverable so these scenarios are concretely observable on the page: the two seeded demo tenants and their stub users drive the picker, and demo/synthetic sample documents (including an oversize file and a second-tenant document) drive upload, position display, review and isolation checks. No UI inventory exists for this run (`UI Design: no`), so no `SCR-`/`CMP-` identifiers apply.

### NFRs

- NFR-CONFIG-001 (consumer): the picker reflects env-configured identities from CAP-7's configuration layer without a page rebuild.
- NFR-OBS-001: review actions continue to emit the existing structured correction logs; no new logging contract.
- NFR-START-001 (consumer): page load is part of the ready-state smoke test.
- No new performance, scale, internationalisation or accessibility target is stated; see Cross-Cutting Concerns.

### Constraints

- Modify `static/index.html` in place; do not replace or redesign it (DEC-001). No routing, second page, framework or build tooling.
- Add no business rules; the page works through the existing API, with `GET /api/users` the sole exception and only to serve the picker.
- `GET /api/users` is auth-exempt only under the local/demo boundary (DEC-002); it returns stub identity labels only, never tenant data or secrets.
- Every collection route paginates (`collection-endpoints-must-paginate`); bounds match `GET /api/documents`.
- Tenant isolation stays explicit in service queries; the page selects an identity but cannot widen data scope.
- UI Design `no`: plain styling; no accessibility level, browser matrix or localisation target is assumed.

### Assumptions

- The page's existing three in-page views satisfy "no separate screens, routing or navigation" (ASM-003).
- Seeded users remain stub identities with no credentials (ASM-004); no real sign-in is introduced.
- Environment-provided identities keep the tenant-keyed shape consumed by auth and seeding (ADR-006).
- Sample documents including an oversize file and a second tenant's data will be supplied for UI acceptance tests (DEP-006/008).
- Existing API fields (`start_position`/`end_position`, `detail`, pagination shape) remain stable (DEP-005, FR-017).

### Contracts / Interfaces

**API Surface (indicative):**

- `GET /api/users?limit=50&offset=0` — **provides**; auth-exempt bootstrap exception (ADR-007).
  - Success: `200 {"users":[{"tenant_id":"tenantA","username":"adminA","role":"admin"}, ...],"total":4}`.
  - Errors: `422` for out-of-range `limit`/`offset`; no tenant-specific error because the route is not tenant-scoped.
- Consumes unchanged: `POST /api/documents/upload`, `GET /api/documents`, `GET /api/documents/{id}`, `GET /api/entities`, `PATCH /api/entities/{id}/review`, `GET /health`.
- Page/DOM contract: tenant `<select>` and username `<select>` in place of the free-text inputs; `Position` column added to the review table. No schema or field contract changes.

**Data owned:**
- None. No new table or column; identities come from effective settings and entity positions come from existing API fields.

**Events published:**
- Existing correction logs and structured readiness logs (CAP-7) continue; no new event contract.

**Events consumed:**
- Effective `test_users` settings from CAP-7's configuration layer.

### Implementation Notes

- Replace the free-text inputs at `static/index.html:33-38`; wire both selects into the existing `tenantHeaders()` helper (`:87-92`) so every call uses the selected identity.
- Add Position to the review table header (`:77-80`) and rows (`:199-205`) from the `start_position`/`end_position` already returned by `app/services/entity.py:19-22,89-94`.
- Preserve the three in-page views, upload form, `role="status"` messages, document list with status, type filter, and the `window.prompt` corrected-value flow (`:219-225`).
- Add `/api/users` to the exempt paths in `app/middleware/auth.py:27-34` and document the exception beside the existing `/health` and `/` exemptions; all document, entity and correction routes stay authenticated and tenant-scoped.
- Build from effective settings so CAP-7's `TEST_USERS` override is reflected without a rebuild; never return secrets.
- `static/` is baked into the image by CAP-7 and served CWD-relative at `/` (`main.py:110-112`); keep the page a static file (no server-side templating, rejected by the human).

### Out of scope for this capability

- Replacing or redesigning the page, adding screens, client-side routing or a JS framework.
- Real authentication, identity-provider sign-up, admin configuration UI or dashboards.
- Changing entity positions, correction semantics, validation rules, extraction behaviour, the data model or any existing API response.
- Container packaging, volumes, environment-config implementation, readiness probe and README — CAP-7.
- Formal accessibility, browser-compatibility or localisation targets (no target stated).

---

## Cross-Cutting Concerns

- **Additive-only boundary**: earlier increments, archived specs and the sibling increment are not edited. The health 200-only scenario, the config-file-required startup and the blanket missing-header 401 remain recorded; the changes above are new ADDED requirements that preserve their happy paths and add the new states/exception alongside them. This reconciliation is explicit (Brainstorm Notes), not a silent override.
- **Two-capability ceiling (FR-016)**: this run's increment contains exactly CAP-7 and CAP-8; identifiers continue after CAP-6 and are never reused, because a cross-increment identifier collision is a blocking parser defect.
- **Requirement provenance**: every item built from this increment records `docs/requirement/containerise-the-entity-extraction-service-and-add-one-ui-screen.md` (this run's approved v1.1 baseline), not the sibling baseline path.
- **Tenant isolation**: explicit `tenant_id` filters in every service query remain the enforcement point in the container and through the page (SEC-002, RS-005). The unused `app/middleware/isolation.py` wrapper is not relied upon and is not claimed as enforced.
- **Stub auth**: header-based identity is unchanged except for the recorded, local/demo-only `/api/users` bootstrap exemption; all protected routes still reject missing headers with 401 (SEC-001, SEC-005).
- **Parameterized SQL, no secrets, tests for behaviour changes**: inherited governance rules from `AGENTS.md` apply to both capabilities.
- **Pagination**: every collection endpoint, including the new `/api/users`, uses `limit`/`offset` with a `total` count (default 50, maximum 100).
- **Observability**: structured JSON logs for upload, extraction start/end/error and corrections continue; readiness transitions are added by CAP-7.
- **Performance and targets**: ≤30 s extraction in the container is confirmed; startup-time figures remain recommended with no confirmed target (OQ-1); concurrency/scale, i18n, resource ceilings, accessibility and budget have no numeric target stated (OQ-2–OQ-5).
- **Data boundary**: demo/synthetic data only for this increment; formal classification is outstanding and must be resolved before non-demo data is used (DEC-003, ASM-009). Exposure beyond local/demo re-triggers the threat-model rule.
- **Acceptance**: RS-001…RS-005 are the shared acceptance scenarios; sign-off is through the normal IRIS gate (DEC-005).

## Dependency Order (Suggested Implementation Sequence)

Wave 1 (no prerequisites in this increment): CAP-7
Wave 2 (depends on CAP-7): CAP-8

## Summary Table

| ID | Capability | Depends on | Service | FRs |
|---|---|---|---|---|
| CAP-7 | Docker Packaging | — | — | FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, FR-007, FR-008, FR-016, FR-017, FR-018 |
| CAP-8 | Single-Page UI Improvements | CAP-7 | — | FR-009, FR-010, FR-011, FR-012, FR-013, FR-014, FR-015, FR-017 |
