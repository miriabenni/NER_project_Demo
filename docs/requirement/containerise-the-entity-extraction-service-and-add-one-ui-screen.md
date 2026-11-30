# Containerise the Entity Extraction Service and Add One UI Screen — End-to-End Discovery and Requirements Baseline

## Document Control

| Field | Value |
| --- | --- |
| Title | Containerise the Entity Extraction Service and Add One UI Screen — End-to-End Discovery and Requirements Baseline |
| Version | 1.1 |
| Status | Draft — awaiting the Analysis gate for run `containerise-the-entity-extraction-service-and-20261130`. |
| Date | 2026-11-30 |
| Human answers incorporated | Five answers received 2026-11-30 from this run's human via the Orchestrator (existing-UI treatment, deployment context, data sensitivity, model availability, sign-off); DEC-001 through DEC-005 are resolved below. No answer was inherited from the sibling run. |
| Prepared from | `.iris/runs/containerise-the-entity-extraction-service-and-20261130/inputs/test-brd-ner-docker-ui.md` (BRD, Draft — the requirement for this increment, byte-for-byte copy of the human's attachment); `AGENTS.md` (project constraints and governance); `docs/requirement/simple-multi-tenant-entity-extraction-service.md` (approved baseline for the base service); `docs/ralph/report.md` (build evidence for the base service); `docs/design/deployment-plan.md`, `docs/design/docker-packaging-and-single-page-ui.md`, `docs/adrs/001`–`007`, `docs/decomposition/00` and `01` (context only — not authority for what the code does); read-only codebase discovery of the implemented service (file:line evidence in Current State). |
| Owner | Product / Business Analyst (this run) |
| Approver | The person who answers the Analysis gate in the IRIS Console — the normal IRIS gate approval route, confirmed by this run's human on 2026-11-30 (Q5 / DEC-005). |
| Relationship to other baselines | A sibling run (`containerise-entity-extraction-service-and-add-20261130`) produced a baseline for the same BRD at `docs/requirement/docker-packaging-and-single-page-ui.md`. This document is this run's own baseline; it did **not** inherit that run's answers. The five decisions were put to this run's human and answered on 2026-11-30. Identifiers (FR/BR/RS/DEC/ASM/DEP/RSK) are preserved from that baseline so its design and decomposition documents keep their references. |

## Run Configuration Answers

| Answer | Value | Status | Source |
| --- | --- | --- | --- |
| UI Design | `no` | confirmed | BRD §4.2.5: "No UI design or mock-up is provided. Plain, minimal styling is enough." §5: "The UI is a single static page or minimal front end. No UI framework migration, no design system…". This settles that **no design contract or mock-up is required**. It does not mean "no page": §4.2 requires a working browser page, which already exists in code (see Current State). This run's human answered Q1 on 2026-11-30: improve that existing page (DEC-001, Confirmed). |
| Target | `full` | confirmed | This run's `RUN-STATE.md` → `## Source`: `Target: full`, `Track: full` (recorded by intake; the BRD itself is silent on Target). |
| Deployment intake | Docker Compose; whole stack up/down with one command; named volume or mounted folder for data and uploads; env-based config with working defaults; readiness that includes model load; README build/start/stop/reset; explicitly no Kubernetes, cloud, CI/CD, registries, HTTPS or reverse proxies; local/demo machines only | confirmed | BRD §4.1.1–§4.1.7 and §6. No environment ladder is stated. This run's human answered Q2 on 2026-11-30: local/demo machines only, with no extra controls needed for this increment (DEC-002, Confirmed); stub sign-in and no HTTPS are accepted at that boundary. |

**Deep Review** — the BRD is silent and this run's `## Source` section states no value. No row is recorded; the Orchestrator should ask at its own step, as with the base-service run. No answer is inferred.

## Executive Summary

**Problem.** The built multi-tenant entity extraction service runs only as a host process: there is no container packaging, no one-command start, no persistent-volume contract, no env-based configuration, and health is unconditional rather than readiness-aware. The BRD also asks for a browser UI and says the first release had none — but the codebase already serves a working single page at `/` with upload, document list and entity review backed by the existing API. A documented-versus-implemented contradiction therefore frames this increment.

**Proposed outcome.** A single Docker Compose stack that starts the API, model, SQLite store and one page with one command, survives restarts via a persistent volume, takes configuration from environment variables with working defaults, and reports healthy only when it can actually serve requests (model loaded). The page requirement is met by the existing page, adapted to close its two observable gaps against §4.2: entity position is not displayed, and "pick a test user" is implemented as free-text fields rather than a picker. This run's human decided on 2026-11-30 to improve that existing page — adding entity position and a proper test-user picker while keeping working upload and review (Q1 / DEC-001, Confirmed).

**Scope.** Docker packaging (volumes, model delivery, env config, readiness, README, preserved behaviour) plus one page with upload / documents / entity review. Decomposition is capped at two capabilities. No change to the extraction model, data model or API contract except as needed to serve the page.

**Major constraints.** At most two capabilities; stub auth and tenant isolation unchanged; 10 MB limit and TXT/PDF-only uploads unchanged; ≤30 s for a typical 10-page document inside the container; no secrets committed. `AGENTS.md:17,115` and `openspec/config.yaml:6-7,27` still say "no Docker" while ADR-004 (Accepted) supersedes ADR-003 and permits the container topology — the stale governance text needs lifting (DEC-010).

**Readiness summary.** Ready for Architecture. All five items that only a human could settle are answered by this run's human on 2026-11-30: improve the existing page (DEC-001), local/demo machines only (DEC-002), demo/synthetic data only with formal classification still owed (DEC-003), internet available on first start so weights are downloaded once into the volume and reused (DEC-004), and normal IRIS gate approval with no fixed deadline or budget (DEC-005). Remaining gaps are implementation decisions or follow-ups with named owners.

## Business Context and Success Measures

- **Business problem** — Running the service today requires manual installation of Python, model and other dependencies; there is no single-command start. A tenant user who does not want to call the API cannot do the core job from a browser. BRD §1 Background, §2 Business Objective. Status: Confirmed.
- **Business objective 1** — Start the whole service with one command on any machine that has Docker, without manual installation of Python, Node or model dependencies. BRD §2.1. Status: Confirmed.
- **Business objective 2** — A tenant user can upload, see entities and correct them from a browser. BRD §2.2. Status: Confirmed. A browser page already exists in the codebase (see Current State), so this objective is partly delivered; this run's human decided on 2026-11-30 to improve it (Q1 / DEC-001, Confirmed), adding entity position and a proper test-user picker while keeping working upload and review.
- **Success measures** — Five checkable criteria in BRD §7: one command up and page loads; upload a text file and see entities with type, confidence and position; correction stored with who and when; documents and entities survive stop/start; a second tenant cannot see the first tenant's data. Status: Confirmed; carried verbatim as RS-001…RS-005.
- **Business value** — Reduced setup effort and a usable browser workflow instead of direct API calls. Inferred from BRD §2; not quantified in the source. Status: Inferred.
- **Deadline / budget shape** — Human answer 2026-11-30 (Q5 / DEC-005): normal IRIS gate approval route, no fixed deadline or budget constraining scope. Status: Confirmed.
- **Regulatory / data-residency / data-classification exposure** — Human answer 2026-11-30 (Q3 / DEC-003): demo/synthetic data only for this increment, with current controls; formal classification of real contract/letter/report data remains outstanding and is owned by Product Owner / Security before any non-demo data is used. Status: Confirmed (interim scope); classification follow-up Open – Non-blocking.
- **Preservation of existing behaviour** — BRD §4.1.8 and §5 require tenant isolation, stub authentication, the 10 MB limit and TXT/PDF-only uploads to work the same inside the container, and forbid changes to the model, data model and API contract except to serve the page. Status: Confirmed (brownfield preservation question answered by the source).

## Stakeholders, Users, Roles and Personas

| Role | Description | Source | Status |
| --- | --- | --- | --- |
| Tenant Admin | Existing role; configures entity types for the tenant. In the seeded config, `adminA` (tenantA) and `adminB` (tenantB). | BRD §3; `config.json:8-17` | Confirmed |
| Tenant User | Existing role; uploads documents, reviews and corrects entities. Seeded `userA` (tenantA) and `userB` (tenantB). | BRD §3; `config.json:8-17` | Confirmed |
| Machine operator / "anyone with Docker" | New implicit persona: the person who runs the one-command start on a clean machine. No name, support boundary or ownership given. | BRD §2.1, §4.1.1, §7.1 | Confirmed (persona); Open – Non-blocking (ownership) |
| Product owner / business sponsor | Not named individually in the BRD. Sign-off is through the normal IRIS gate approver, confirmed by this run's human on 2026-11-30; no fixed deadline or budget. | Q5 answer; DEC-005 | Confirmed (approval route) |
| Service / operations owner | Not named for the stack. | — | Open – Non-blocking (Operations); owner Product Owner at handover |
| External dependency owner | Hugging Face Hub supplies `dslim/bert-base-NER` on first start; this run's human confirmed internet is available then, so weights are downloaded once into the persistent volume and reused. | BRD §4.1.4; `main.py:50-61`; Q4 answer; DEC-004 | Confirmed (dependency and first-start connectivity) |

## Scope

### In Scope

- Docker packaging of API, model, data store and page as one stack, started and stopped with one command (BRD §4.1.1–§4.1.2).
- Persistent data store and uploaded files via named volume or mounted folder, surviving container restart (§4.1.3).
- Model weights downloaded once on first start into the persistent volume and reused thereafter, with no re-download on restart (§4.1.4). Baking weights into the image is not required: this run's human confirmed first-start internet is available (Q4 / DEC-004, Confirmed); the mechanism remains an Architect/DevOps detail.
- Environment-based configuration for port, data location and test users, with working defaults and no committed secrets (§4.1.5).
- Health reporting only when the service can accept requests, including model loading (§4.1.6).
- README section: build, start, stop, reset (§4.1.7).
- Preservation of existing behaviour inside the container: tenant isolation, stub authentication, 10 MB limit, TXT/PDF-only uploads (§4.1.8).
- One browser page served by the same stack, with no separate screens, routing or navigation (§4.2.1), delivered by **improving the existing `static/index.html`**, not replacing it — decided by this run's human on 2026-11-30 (Q1 / DEC-001, Confirmed).
- Test-user selection on the page via a **proper picker**, with tenant and role from the existing stub authentication; working upload and review behaviour is preserved (§4.2.2, Q1 / DEC-001 Confirmed). The picker mechanism remains DEC-006.
- Three page parts: upload (with API refusal messages), documents (with processing status), entities for a selected document (text, type, confidence, position; type filter; correct / wrong / corrected actions) (§4.2.3).
- Page shows only the current tenant's data, uses the existing API and adds no new business rules (§4.2.4); plain minimal styling (§4.2.5, §5).
- Decomposition into at most two capabilities (§5).
- ≤30 s extraction for a typical 10-page document inside the container (§5).

### Out of Scope

- Kubernetes, cloud deployment, CI/CD pipelines, image registries, HTTPS and reverse proxies (§6).
- Real authentication, additional screens, admin configuration screen, dashboards (§6).
- Training or fine-tuning the model, OCR, DOCX/CSV (§6).
- Changing the extraction model, the data model or the API contract except to serve the page (§5).
- Changing existing business rules (§4.2.4, §4.1.8).
- A UI design contract or mock-up; UI Design run answer is `no` (§4.2.5, §5, confirmed above). This does **not** remove the requirement for a working page.
- Real, confidential or regulated documents: this increment is scoped to demo/synthetic data only (Q3 / DEC-003, Confirmed 2026-11-30); formal classification is outstanding before any other data is used.

### Future Scope

- Not stated in the source. Status: Open – Non-blocking.

## Current State

Required for brownfield. Evidence is from the implemented service in this workspace; the base service was built and archived by run `simple-multi-tenant-entity-extraction-service-20261127` (`docs/ralph/report.md:1-14,54-68`). No container artefacts are implemented yet.

- **A single-page UI already exists and is served by the stack today** — `static/index.html:1-241` is a self-contained page with inline CSS (`:7-27`), markup (`:29-82`) and vanilla JS (`:84-239`): tenant/username free-text inputs defaulting to `tenantA`/`adminA` (`:33-38`), three in-page views toggled by nav buttons with no URL routing (`:40-44`, `:85`, `:94-103`), upload form (`:46-54`), document list (`:56-64`) and entity review table (`:66-82`). `main.py:110-112` serves it at `/`, `main.py:120-123` mounts `/static`; both are CWD-relative and exempt from stub auth (`app/middleware/auth.py:31-34`). A test asserts the shell and its three view IDs (`tests/test_review_api.py:187-198`). Status: Confirmed — contradicts BRD §1's "first release had no UI" as a statement about the current workspace.
- **The page already calls all the APIs it needs** — `POST /api/documents/upload` (`static/index.html:126-140`), `GET /api/documents?limit=50` (`:148`), `GET /api/documents/{id}` (`:162`), `GET /api/entities?type=&limit=50` (`:188-191`), `PATCH /api/entities/{id}/review` (`:227-231`), always with `X-Tenant-ID` and `X-Username` (`:87-92`, `:115-124`). Refusal messages come from the API `detail` (`:109-113`, `:119-122`); server refusals at `app/api/documents.py:39-48,55-60,71-75`. Status: Confirmed.
- **Two UI gaps against §4.2** — (a) the review table shows text, type and confidence but not the entity's position (`static/index.html:77-80,199-205`), although the API returns `start_position`/`end_position` (`app/services/entity.py:19-22,84-94`; schema `app/database/schema.py:60-61`; model `app/models/entity.py:18-19`); (b) "pick a test user" is two free-text inputs (`static/index.html:33-38`) with no picker and no route enumerating tenants or users. Full route set: `main.py:93,110,123`, `app/api/documents.py:24,116,138`, `app/api/entities.py:40,55,87`, `app/api/tenants.py:33,45`; `GET /api/tenants/config` returns only the caller's own entity types (`app/api/tenants.py:33-42`). `Settings.dict()` exists (`app/config.py:41-50`) but is not exposed by a route. Corrected values are entered via `window.prompt` (`static/index.html:219-225`). Status: Confirmed finding; this run's human decided on 2026-11-30 to close both gaps by improving the page — add entity position and a proper test-user picker, keep working upload/review (Q1 / DEC-001, Confirmed).
- **Health endpoint exists but is not readiness-aware** — `main.py:92-95` returns `{"status": "ok"}` with 200 unconditionally. The model is loaded eagerly in the lifespan (`main.py:49-62`); on failure the app still starts with `ner_pipeline = None` (`main.py:63-68`) and per-document extraction then raises `RuntimeError("NER pipeline unavailable")` (`app/services/extraction.py:256-257`). `docs/design/deployment-plan.md:106` documents `{"status": "healthy"}` and `:107` says the first request loads the model; both disagree with the code. Status: Confirmed finding.
- **Configuration is JSON-only despite documentation claiming env fallback** — `app/config.py:53-86` reads `config.json` and validates `REQUIRED_KEYS` (`:10-17`); a repo-wide grep found no `os.environ`/`getenv` read under `app/`, although module and function docstrings claim env fallback (`app/config.py:1,56`) and `docs/design/deployment-plan.md:83` names `SERVER_PORT`, `DATABASE_PATH`, `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, `MODEL_NAME`, `MODEL_CACHE_DIR`. `config.json:1-18` holds port 8000, `data/entities.db`, `data/uploads`, 10 MB, `dslim/bert-base-NER`, `models/`, and tenant-keyed `test_users` (tenantA: `adminA`/`userA`; tenantB: `adminB`/`userB`). Status: Confirmed finding.
- **Three stateful paths drive the volume contract** — SQLite at `data/entities.db` with WAL/SHM siblings (`app/database/connection.py:13-21,31-35`); uploads at `data/uploads/<tenant_id>/<filename>` written with the original filename and no sanitisation (`app/services/document.py:38-52`); model cache at `models/` (`config.json:7`, passed as `cache_dir` at `main.py:54-61`), with a cache tree already present (`models/CACHEDIR.TAG`, `models/models--dslim--bert-base-NER/refs/main`). `app/database/schema.py:112-115` hardcodes `Path("data/entities.db")` in `schema_exists()` even when settings override it (no application caller found). `static/` and `config.json` are CWD-relative (`main.py:110-123`, `app/config.py:53,94`). Status: Confirmed.
- **Model is loaded at startup, not pinned** — `main.py:50-61` calls `transformers.pipeline("ner", model=settings.model_name, model_kwargs={"cache_dir": settings.model_cache_dir}, aggregation_strategy="simple")`; no revision/SHA pinned. CPU work is offloaded with `asyncio.to_thread` (`app/services/extraction.py:253-261`). `docs/design/deployment-plan.md:132` sizes the cache at ~440 MB. Status: Confirmed.
- **Business rules are implemented** — 10 MB check (`app/api/documents.py:55-60`); extension and PDF text-layer checks (`app/api/documents.py:39-48,71-75`, `app/services/document.py`); tenant entity-type filter (`app/services/extraction.py`); automatic enqueue on upload with one in-process worker (`app/api/documents.py`, `app/services/extraction_queue.py:42-81`); server-derived `original_value`, `user_id` from `X-Username`, DB timestamp on corrections (`app/services/entity.py`). Status: Confirmed.
- **Tenant isolation is explicit in queries, not via the wrapper** — every service query binds `tenant_id` (e.g. `app/services/document.py:90-101`; `app/services/entity.py:73-88,99-102,114-125,142-174`), but `app/middleware/isolation.py:15-83` is imported only by tests (`tests/test_isolation.py`), although design and decomposition documents describe it as enforced defence-in-depth. Status: Confirmed contradiction; filtering is real, the wrapper is not wired in.
- **Auth stub** — `app/middleware/auth.py:11-85` pre-builds allowed tenants from `settings.test_users.keys()` (`:20-24`); non-exempt requests need `X-Tenant-ID`; an unknown or absent `X-Username` silently falls back to the tenant's first configured user (`:70-82`). Roles `admin`/`user`; only admin may `PUT /api/tenants/config`. Uvicorn binds `0.0.0.0` on the configured port (`main.py:150-159`). Status: Confirmed.
- **No container artefacts exist** — repository root has no `Dockerfile`, `docker-compose.yml`/`.yaml`, `.dockerignore`, `README*` or `.service` file; `start.sh:1-2` is `exec python main.py "$@"`. `docs/design/docker-packaging-and-single-page-ui.md:62-83` and `docs/decomposition/01-docker-packaging-and-single-page-ui.md:44-54,156-199` describe a planned Dockerfile/Compose/volumes/readiness/README; they are not implemented. `.gitignore:13-15` ignores `.env*`; `:17-18` ignores `data/`. Status: Confirmed.
- **Governance text conflicts with an accepted ADR** — `AGENTS.md:17,115` and `openspec/config.yaml:6-7,27` prohibit Docker; ADR-003 is marked superseded by ADR-004 (`docs/adrs/003...:1,3-4,58-59`); ADR-004 "Containerised Deployment Topology" is Accepted (`:1,3-4,14`) and explicitly notes the stale no-Docker text still needs lifting (`:21`). ADR-005 (volumes/model/readiness), ADR-006 (env config) and ADR-007 (paginated user enumeration) are also Accepted. BRD §4.1.2 lifts the restriction. Status: Confirmed contradiction; DEC-010 is documentation/governance work, not a new human choice.
- **Tests** — 68 test functions across 13 files cover health and auth (`tests/test_main.py:13-38,42-66`), page shell (`tests/test_review_api.py:187-198`), upload validation (`tests/test_upload.py:45-196`), documents pagination/isolation (`tests/test_documents.py:33-124`), extraction and the 30 s target (`tests/test_extraction.py:403-423,474`), review/corrections, tenant config, the isolation wrapper and schema/WAL. `tests/conftest.py:17-30` uses a temporary file DB, not the documented `file::memory:?cache=shared` (`AGENTS.md:87`). No coverage for Docker/Compose, volumes, env overrides, model-cache behaviour, health during load/failure or UI interaction. Status: Confirmed finding.
- **Observability** — structured JSON logs from `app/logging_config.py:11-62` for upload, extraction start/end/error, corrections and denials; `/health` is not logged (`main.py:92-95`). Status: Confirmed.

## User Journeys and Business Workflows

### Journey 1: Start the stack on a clean machine
1. A machine operator with Docker and the source checks out the project.
2. The operator runs the single documented start command (e.g. `docker compose up`).
3. The stack builds/pulls the image, creates the persistent volume and starts the API, model, data store and page.
4. While the model is loading, health reports not ready; once it can accept requests, health reports ready.
5. The operator opens the page in a browser and it loads.
6. To stop, the operator runs one documented stop command; data remains in the volume.
Source: BRD §2.1, §4.1.1, §4.1.3–§4.1.6, §7.1. Status: Confirmed.

### Journey 2: Upload through the page
1. A tenant user selects their test identity (tenant and role from the existing stub auth).
2. The user chooses a TXT or PDF file and uploads it from the page.
3. If the file is too large or the wrong format, the page shows the clear message the API already returns.
4. The accepted document appears in the documents list with its processing status.
Source: BRD §4.2.2–§4.2.3, §7.2. Status: Confirmed.

### Journey 3: Review and correct entities on the page
1. The tenant user selects a document from the documents list.
2. The page shows that document's entities with text, type, confidence and position.
3. The user filters by type if desired.
4. The user marks an entity correct, wrong, or corrected to a new value.
5. The correction is stored with who made it and when, as before.
Source: BRD §4.2.3, §7.3; base-service baseline Need 5. Status: Confirmed.

### Journey 4: Restart without losing work
1. The operator stops and starts the stack.
2. The earlier documents, entities and corrections are still present on the page.
Source: BRD §4.1.3–§4.1.4, §7.4. Status: Confirmed.

### Journey 5: Tenant isolation through the page
1. A user of tenant A uploads a document and sees its entities on the page.
2. A user of tenant B uses the same page and cannot see tenant A's documents or entities.
Source: BRD §4.1.8, §4.2.4, §7.5. Status: Confirmed.

### Journey 6: Configure and reset
1. The operator sets port, data location and test users through environment variables, with defaults when unset.
2. The README explains how to build, start, stop and reset the stack.
Source: BRD §4.1.5, §4.1.7. Status: Confirmed; the meaning of "reset" is not defined — DEC-007 / Open – Non-blocking.

## Functional Requirements

IDs are local to this increment and preserved from the sibling baseline v1.0. The base service's FR-001…FR-011 describe that service and are not reused for different requirements here.

| ID | Requirement | Source | Stakeholder | Journey | Acceptance Criterion | Status |
| --- | --- | --- | --- | --- | --- | --- |
| FR-001 | The whole service (API, model, data store and page) starts with one command such as `docker compose up` and stops cleanly with one command. | §4.1.1 | Operator | J1 | On a machine with Docker, one documented start command brings up all parts and one stop command removes them without orphaned processes. | Confirmed |
| FR-002 | Docker is available for this increment; the previous no-Docker restriction no longer applies. | §4.1.2 | Operator | J1 | Docker-based packaging is accepted for this increment despite the stale `AGENTS.md`/`openspec` text (DEC-010 is governance work, not a new choice). | Confirmed |
| FR-003 | The data store and uploaded files live in a named volume or mounted folder so documents and results survive a container restart. | §4.1.3 | Tenant User, Operator | J4 | After stop/start, documents, entities and corrections are still retrievable (RS-004). | Confirmed |
| FR-004 | Model weights are downloaded once on first start and cached in the persistent volume; restarts do not re-download them. | §4.1.4; Q4 answer 2026-11-30 | Operator | J1, J4 | First start downloads the model; second start performs no model download; health becomes ready without a fresh fetch. Slower first start accepted by the human (DEC-004). | Confirmed |
| FR-005 | Configuration (port, data location, test users) is set through environment variables with working defaults; no secrets are committed. | §4.1.5 | Operator, Security | J6 | Setting each documented env var changes the running value; unsetting all of them starts the service with working defaults; repository contains no secrets. | Confirmed |
| FR-006 | The service reports healthy only when it can accept requests; model loading counts as part of that readiness. | §4.1.6 | Operator, QA | J1 | Health is not-ready while the model is loading or has failed; ready only once the service can serve requests (NFR-AVAIL-001). | Confirmed |
| FR-007 | A short README section says how to build, start, stop and reset the stack. | §4.1.7 | Operator | J6 | README contains all four commands with their effects, including what reset does to data (DEC-007). | Confirmed |
| FR-008 | Existing behaviour is unchanged inside the container: tenant isolation, stub authentication, 10 MB limit and TXT/PDF-only uploads. | §4.1.8 | Tenant User, Security | J2, J5 | Existing isolation/upload/auth tests pass unchanged against the containerised service (RS-005). | Confirmed |
| FR-009 | A single browser page is served by the same stack; no separate screens, routing or navigation. | §4.2.1 | Tenant User | J1–J5 | One URL serves upload, documents and entity review; no additional routes or separate pages. | Confirmed |
| FR-010 | The page lets the user pick a test user from a proper picker; tenant and role come from the existing stub authentication, and working upload and review behaviour is preserved. | §4.2.2; Q1 answer 2026-11-30 | Tenant User | J2 | User selects a seeded test user (tenant A/B, admin/user) from a picker on the page and subsequent calls use that identity; existing upload and review behaviour still passes. | Confirmed |
| FR-011 | Upload part: choose a TXT or PDF file and upload it; refusals (too large, wrong format) show the clear message the API already returns. | §4.2.3 | Tenant User | J2 | Oversize/unsupported files show the API's detail message on the page; TXT/PDF upload succeeds. | Confirmed |
| FR-012 | Documents part: a list of the tenant's documents with their processing status. | §4.2.3 | Tenant User | J2, J4 | Page lists only the selected tenant's documents with status for each. | Confirmed |
| FR-013 | Entities part: selecting a document shows its entities (text, type, confidence, position), filterable by type, with buttons to mark each correct, wrong, or corrected to a new value. | §4.2.3 | Tenant User | J3 | All four attributes visible per entity; type filter changes the set; all three review actions are available and recorded (RS-003). | Confirmed |
| FR-014 | The page shows only the current tenant's data, uses the existing API and adds no new business rules. | §4.2.4 | Tenant User, Security | J5 | Tenant B on the page cannot see tenant A's data; no validation/correction rule changes (RS-005). | Confirmed |
| FR-015 | Plain, minimal styling is enough; no UI design or mock-up is provided or required. | §4.2.5, §5 | UX, Tenant User | J1–J5 | Usable single page with no design-contract dependency; UI Design run answer `no` (confirmed). | Confirmed |
| FR-016 | Decomposition is limited to at most two capabilities (Docker packaging; the single UI page). | §5 | Architect | — | Decomposition contains ≤2 capabilities. | Confirmed |
| FR-017 | The extraction model, data model and API contract are unchanged except as needed to serve the page. | §5 | Architect, Developer | — | No model/data-model change; any API addition is solely to serve the page (DEC-006). | Confirmed |
| FR-018 | A typical 10-page document finishes extraction within 30 seconds inside the container. | §5 | Tenant User, QA | J2 | Timed test of a representative 10-page document in the container meets ≤30 s (NFR-PERF-001). | Confirmed |

## Reference Scenarios

Every concrete worked example in the source is carried here; these IDs are cited by later stages.

| ID | Actors | Trigger / Input | Expected Observable Outcome | Source |
| --- | --- | --- | --- | --- |
| RS-001 | Machine operator with Docker | On a clean machine with Docker, run the single start command | Service comes up and the page loads in the browser | §7 Success Criteria 1 |
| RS-002 | Tenant User | Upload a text file on the page | Document is processed; its entities appear with type, confidence and position | §7 Success Criteria 2 |
| RS-003 | Tenant User | Correct an entity on the page | Correction is stored with who made it and when | §7 Success Criteria 3 |
| RS-004 | Operator, Tenant User | Stop and start the stack | Earlier documents and entities are still there | §7 Success Criteria 4 |
| RS-005 | Tenant A User, Tenant B User | Tenant B's user opens the page after tenant A has uploaded | Tenant B cannot see tenant A's documents or entities | §7 Success Criteria 5 |

## Business Rules

| ID | Rule | Source | Status |
| --- | --- | --- | --- |
| BR-001 | Docker is permitted for this increment; the earlier no-Docker restriction is lifted. | §4.1.2 | Confirmed |
| BR-002 | Tenant isolation, stub authentication, the 10 MB limit and TXT/PDF-only uploads behave the same inside the container as on the host. | §4.1.8 | Confirmed |
| BR-003 | Restarting the stack must not re-download model weights. | §4.1.4 | Confirmed |
| BR-004 | No secrets are committed; configuration comes from environment variables with working defaults. | §4.1.5 | Confirmed |
| BR-005 | Health is reported only when requests can be accepted, with the model loaded. | §4.1.6 | Confirmed |
| BR-006 | The page uses the existing API and adds no new business rules. | §4.2.4 | Confirmed |
| BR-007 | The extraction model, data model and API contract are not changed except to serve the page. | §5 | Confirmed |
| BR-008 | Decomposition is limited to at most two capabilities. | §5 | Confirmed |
| BR-009 | One page only: no separate screens, routing or navigation. | §4.2.1 | Confirmed |
| BR-010 | The page shows only the current tenant's data. | §4.2.4 | Confirmed |

## Data Requirements

- **SQLite store** — existing `data/entities.db` with WAL/SHM siblings; must be on the persistent volume. Six tables: tenants, tenant_entity_types, users, documents, extracted_entities, entity_corrections (`app/database/schema.py:11-92`). Status: Confirmed.
- **Uploaded files** — existing `data/uploads/<tenant_id>/<filename>`; must be on the persistent volume. Status: Confirmed.
- **Model cache** — existing `models/` (~440 MB, `docs/design/deployment-plan.md:132`); downloaded once on first start into the persistent volume and reused, with no re-download on restart (Q4 / DEC-004). Status: Confirmed.
- **Entity data model** — matched text, type, confidence, start/end position, model name, extraction timestamp; unchanged by this increment (`app/models/entity.py:18-19`, `app/services/entity.py:19-22`). Status: Confirmed (§5).
- **Correction audit model** — original value (server-derived), corrected value, type, user id, created_at; unchanged. Status: Confirmed (§5).
- **Configuration values** — port, data location (database path, upload dir, model cache dir), test users, max upload size; via env vars with defaults, no secrets. Current JSON shape is tenant-keyed (`config.json:8-17`). Status: Confirmed requirement; encoding/naming is DEC-008.
- **Existing host data** — no `data/entities.db` exists in this workspace (`docs/ralph/report.md:39-41`; only ignored upload fixtures under `data/`). No requirement states that such data must be migrated into the container volume or discarded. Status: Open – Non-blocking (DevOps / Product Owner); DEC-011.
- **Reset semantics** — §4.1.7 requires a "reset" command but does not define whether it deletes volume data. Status: Open – Non-blocking (DevOps); DEC-007.
- **Data classification / sensitivity** — this run's human answered Q3 on 2026-11-30: demo/synthetic data only for this increment, with current controls; formal classification of real contract/letter/report data remains outstanding and owned by Product Owner / Security before non-demo data is used (DEC-003, ASM-009). Status: Confirmed (interim scope); classification follow-up Open – Non-blocking.
- **Retention, backup, RPO/RTO** — not stated for the containerised service. Volume backups are recommended in `docs/design/deployment-plan.md:135-139` but not required by this BRD. Status: Open – Non-blocking.

## Integration Requirements

- **Hugging Face model source** — `dslim/bert-base-NER` from Hugging Face Hub, used as-is. This run's human confirmed on 2026-11-30 that internet is available on first start, so the weights are downloaded once into the persistent volume and reused on later starts (Q4 / DEC-004); no re-download. The mechanism is an Architect/DevOps detail bounded by FR-004. Owner: Hugging Face (external). Status: Confirmed dependency and connectivity.
- **Existing HTTP API consumed by the page** — upload, document list/detail, entity list/filter, review; field shapes already defined (`app/api/documents.py`, `app/api/entities.py`, `app/services/entity.py:19-26`). No contract change except to serve the page. Status: Confirmed.
- **Test-user enumeration** — no existing route lists tenants or users (full route set in Current State); BRD §4.2.2 requires identity selection on the page and §4.1.5 makes test users env-configurable. This run's human decided on 2026-11-30 to improve the page with a proper picker (Q1 / DEC-001). A page-only static list would break when env config changes; a collection route would have to paginate (`AGENTS.md:132`). Mechanism is bounded by FR-017 and ADR-007 (Accepted, paginated enumeration). Status: Requirement Confirmed; mechanism Open – Non-blocking (Architecture); DEC-006.
- **No new external systems** — no registry, CI/CD, cloud service, message queue or external database; all explicitly out of scope (§6). Status: Not Applicable.
- **Docker Engine / Compose** — new platform dependency on the target machine; no version or architecture is stated. Status: Open – Non-blocking (DevOps); DEP-001.
- **Interface contracts preserved** — response fields, pagination shape (`limit`/`offset`/`total`) and auth headers remain as implemented. Status: Confirmed (FR-008, FR-017).

## UI/UX and Accessibility Requirements

- **Channels** — single browser page served by the same stack; no mobile, desktop or kiosk channel stated. Status: Confirmed (§4.2.1).
- **Page structure** — upload, documents, entities in one page with no separate screens/routing. The existing page implements this as three in-page views (`static/index.html:40-44`). This run's human decided on 2026-11-30 to improve that page rather than replace it, keeping working upload and review (Q1 / DEC-001, Confirmed). Status: Confirmed.
- **Identity selection** — page must let the user select a test identity from a proper picker, with tenant and role from stub auth; current page uses free-text inputs (`static/index.html:33-38`), which are to be replaced by the picker (Q1 / DEC-001, Confirmed). Mechanism DEC-006. Status: Confirmed requirement; mechanism Open – Non-blocking (Architecture).
- **Upload part** — TXT/PDF file choice; API refusal messages shown on the page. Status: Confirmed (FR-011).
- **Documents part** — tenant's documents with processing status. Status: Confirmed (FR-012).
- **Entities part** — text, type, confidence **and position** for a selected document, filter by type, correct/wrong/corrected buttons. Current page omits position (`static/index.html:77-80,199-205`); the API already supplies it. This run's human confirmed on 2026-11-30 that position is to be added to the existing review table (Q1 / DEC-001). Status: Confirmed requirement; implementation gap assigned to Development.
- **Error / empty / status states** — the page must surface API refusal messages; existing page uses `role="status"` message areas (`static/index.html:53,63,81`). Status: Confirmed.
- **Styling** — plain and minimal; no design or mock-up. Status: Confirmed (§4.2.5); UI Design run answer `no`.
- **Accessibility target** — not stated. Existing page uses labels, `role="status"`, `aria-current` and visible focus outlines (`static/index.html:12-20,40-44`). Status: Open – Non-blocking (Product Owner); no WCAG level assumed.
- **Supported browsers / devices / screen sizes** — not stated. Status: Open – Non-blocking (Product Owner).
- **Localisation** — not raised in the source. Status: Open – Non-blocking (Product Owner); not assumed absent.
- **UX analytics** — not raised; no analytics dependency in scope. Status: Not Applicable.

## Security, Privacy and Compliance Requirements

| ID | Requirement | Driver (regulation / policy / risk) | Evidence Needed | Status |
| --- | --- | --- | --- | --- |
| SEC-001 | Stub authentication stays as-is inside the container: tenant and role from `X-Tenant-ID` / seeded test users; no real sign-in. | §4.1.8, §6 | Existing auth tests pass against the containerised service | Confirmed |
| SEC-002 | Tenant isolation unchanged: page and API show only the current tenant's data; every query keeps `tenant_id`. | §4.1.8, §4.2.4; `AGENTS.md:126-127` | RS-005 passes in the container; explicit tenant filters present | Confirmed |
| SEC-003 | No secrets committed; port, data location and test users come from env vars with defaults. | §4.1.5; `AGENTS.md:128` | Repo scan for secrets; env override test | Confirmed |
| SEC-004 | Demo/synthetic data only for this increment (interim); formal classification of real documents and extracted names remains outstanding before any non-demo data is used. | Q3 answer 2026-11-30; base baseline left SEC-004/005 open; contracts/letters/reports may contain confidential or PII data | Recorded interim scope; classification statement from Product Owner / Security before real data | Confirmed (interim); follow-up Open – Non-blocking (Security), owner Product Owner / Security |
| SEC-005 | Stack is bounded to local/demo machines; stub sign-in and no HTTPS are accepted for this increment, with no extra controls needed. | Q2 answer 2026-11-30; §4.1.2 "any machine with Docker"; §6 excludes HTTPS and real auth | Deployment context recorded in DEC-002; no external exposure | Confirmed |
| SEC-006 | Correction audit trail preserved (who, when, original value). | §7.3, §4.2.3; `AGENTS.md` audit expectation | RS-003 against the container | Confirmed |
| SEC-007 | Container runtime hardening (non-root user, read-only filesystem, volume permissions) is not specified. | Risk of volume permission errors and avoidable privilege | Decision from DevOps/Security at design | Open – Non-blocking |
| SEC-008 | Model weights are fetched from a third party with no pinned revision; supply-chain integrity is not addressed. | `main.py:50-61`; model loaded from Hub | Pinned revision or checksum decision, if required | Open – Non-blocking |
| SEC-009 | Health endpoint remains unauthenticated; acceptable for the confirmed local/demo deployment, to be revisited if exposure changes. | `main.py:92-95`, `app/middleware/auth.py:26-29`; Q2 answer / DEC-002 | Recorded local/demo boundary | Confirmed |
| SEC-010 | File uploads are written with the original filename unmodified (`app/services/document.py:38-44`); path-traversal/overwrite exposure carries into the container. | Brownfield finding; `AGENTS.md:128` auth-check and isolation rules | Review within existing-behaviour preservation scope (FR-008) | Open – Non-blocking |

## Non-Functional Requirements

Each significant NFR carries metric, target, measurement point, workload, validation method, environment and owner.

| ID | Metric | Target | Measurement Point | Workload / Condition | Validation Method | Environment | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NFR-PERF-001 | Extraction time | ≤30 s | Upload completion → entity results available | Typical 10-page document | Automated timing test (`tests/test_extraction.py:474`, re-run in container) | Container on a clean Docker host | Architect / QA | Confirmed (§5) |
| NFR-START-001 | Time from start command to ready page/health | Recommended: ≤2 min first start (model fetch), ≤30 s warm start; slower first start accepted by the human | `docker compose up -d` → `/health` ready and `/` returns 200 | Clean machine with Docker; first-start download confirmed available (Q4 / DEC-004) | Timed smoke test | Clean Docker host | Product Owner / DevOps | Recommended — source says only "one command … page loads" (§7.1); number to be confirmed |
| NFR-AVAIL-001 | Health readiness correctness | Not-ready while model loading or failed; ready only when requests can be accepted | `/health` response and status code | Startup, model-load failure, normal running | Probe during startup and with forced model-load failure | Container | Architect / QA | Confirmed (§4.1.6) |
| NFR-DUR-001 | Data durability across restart | Documents, entities and corrections retained after stop/start | Page and API after restart | One stop/start cycle | RS-004 | Container with named volume | DevOps | Confirmed (§4.1.3, §7.4) |
| NFR-RELI-001 | Clean stop | One stop command; no orphaned processes or lost WAL data | Process list and DB after stop | Normal shutdown | Stop command; reopen DB | Container | DevOps | Confirmed (§4.1.1, §4.1.3) |
| NFR-PORT-001 | Portability | Starts on any machine that has Docker | Start command on each host | Fresh host, no Python/Node/model installed manually | Smoke test on a second machine | Clean Docker host | DevOps | Confirmed (§2.1) |
| NFR-CONFIG-001 | Env configurability | All documented env overrides take effect; defaults work with none set | Running settings vs env values | Port, DB path, upload dir, model cache dir, test users | Env override tests | Container | Architect | Confirmed (§4.1.5) |
| NFR-OBS-001 | Structured operation logs | JSON logs for upload, extraction start/end/error, corrections | Container stdout | Normal operations and denial paths | Log review | Container | DevOps | Mandated (`AGENTS.md:131`) |
| NFR-SCALE-001 | Concurrent users / tenants | Not stated | — | — | — | — | Product Owner | Open – Non-blocking |
| NFR-I18N-001 | Internationalisation | Not stated | — | — | — | — | Product Owner | Open – Non-blocking (silence is a gap, not "none") |
| NFR-RESOURCE-001 | Image size / memory / CPU limits | Not stated; existing model cache is ~440 MB | Image size, container limits | Build and run | Measurement at build/run | Docker host | DevOps | Open – Non-blocking |
| NFR-BUDGET-001 | Cost / budget shape | No fixed budget or deadline constrains this increment | — | — | — | — | Product Owner | Confirmed (human answer 2026-11-30, Q5 / DEC-005) |

## Architecture-Driving Requirements and Constraints

- **One stack, one command** — the API, model, data store and page must start and stop together with one command each; this drives image composition and process supervision. §4.1.1. Status: Confirmed.
- **Existing stack is fixed for this increment** — Python/FastAPI/Uvicorn, SQLite WAL, `transformers` with `dslim/bert-base-NER`, PyMuPDF and the current Pydantic schemas are implemented and must not be swapped (§5; `AGENTS.md` tech table). Status: Mandated (existing implementation + §5).
- **Three stateful paths drive volumes** — `data/entities.db` (+ WAL/SHM), `data/uploads/` and the model cache `models/`. Data and uploads must persist; model weights must not re-download. §4.1.3–§4.1.4. Status: Confirmed.
- **Configuration is currently JSON-only** — the requirement for env-based config with defaults (§4.1.5) is a real code gap: `app/config.py:53-86` reads only `config.json`. Working defaults must be kept while allowing env overrides; backward compatibility with `config.json` is not stated — DEC-008. Status: Confirmed requirement / open implementation decision.
- **Readiness must include the model** — eager startup loading exists (`main.py:49-68`) but health is unconditional (`main.py:92-95`). Readiness semantics and probe mechanism are open (DEC-009). Status: Confirmed requirement.
- **No new business rules and a stable API contract** — the page must work through existing behaviour; any new endpoint exists only to serve the page and must paginate if it returns a collection (§4.2.4, §5, `AGENTS.md:132`). Status: Confirmed.
- **Two-capability ceiling** — shapes decomposition; Docker packaging and the single page are the two capabilities implied by §5. Status: Confirmed.
- **Governance requires documentation work, not a new product choice** — ADR-004 (Accepted) already supersedes ADR-003 and permits containers, but `AGENTS.md:17,115` and `openspec/config.yaml:6-7,27` still prohibit Docker; DEC-010 is the clean-up. Status: Mandated.
- **Model delivery is decided** — internet is available on first start (Q4 / DEC-004, Confirmed 2026-11-30), so weights are downloaded once into the persistent volume and reused; no re-download on restart. The slower first start is accepted. Mechanism (cache mount vs image layer for fallback) remains an Architect/DevOps detail. Status: Confirmed.
- **Deployment exposure is local/demo only** — this run's human answered Q2 on 2026-11-30: local/demo machines only, no extra controls needed for this increment; stub sign-in and no HTTPS accepted. Status: Confirmed (DEC-002).
- **Stub auth + tenant isolation must survive containerisation** — bounded to local/demo machines; no HTTPS or real auth required for this increment. Status: Confirmed requirement and confirmed exposure boundary (DEC-002).
- **Performance target survives packaging** — ≤30 s remains the acceptance bar inside the container, not on the host. Status: Confirmed.

## Technology Constraints, Preferences and Open Selections

`Tech Status` uses its own five-value vocabulary and is not the global Decision classification.

| Area | Item | Tech Status | Driver / Rationale | Decision Owner |
| --- | --- | --- | --- | --- |
| Backend | Python 3.11+, FastAPI, Uvicorn | Existing constraint | Implemented in `main.py` + `app/`; §5 forbids changing the API contract | Architect |
| Data stores | SQLite (WAL mode), file-backed | Existing constraint | `app/database/connection.py:24-35`; no external DB permitted by base constraints | Architect |
| Model | `dslim/bert-base-NER`, used as-is | Mandated | §5; base BRD §2; used without fine-tuning | Architect |
| Model runtime | Hugging Face `transformers` | Existing constraint | `main.py:50-61`; `requirements.txt` | Architect |
| Frontend | Single static HTML page with vanilla JS, no framework | Mandated | §5: "single static page or minimal front end. No UI framework migration" | Architect / UX |
| Integration | Existing REST API with `X-Tenant-ID` / `X-Username` stub auth | Existing constraint | `app/api/*`, `app/middleware/auth.py` | Architect |
| Infrastructure | Docker + Docker Compose, one-command up/down | Mandated | §4.1.1–§4.1.2 | DevOps |
| Infrastructure | Container base image / Python variant / CPU-vs-GPU | Open for architecture decision | No constraint in source; affects image size and inference time | Architect |
| Infrastructure | Model weight delivery: download once on first start into the persistent volume | Mandated | §4.1.4 requires no re-download on restart; this run's human confirmed first-start internet access on 2026-11-30 (Q4 / DEC-004) | Architect / DevOps (mechanism) |
| Infrastructure | Env variable names and encoding of `test_users` | Open for architecture decision | §4.1.5; current config uses a tenant-keyed object (`config.json:8-17`); ADR-006 accepted | Architect |
| Infrastructure | Health probe mechanism (container healthcheck vs compose probe) | Open for architecture decision | §4.1.6 sets readiness semantics only | DevOps |
| Security | Stub auth (header + seeded users), no real auth | Mandated | §4.1.8, §6 | Product Owner / Architect |

## Environment and Infrastructure Requirements

- **Target platform** — any machine that has Docker; no Python, Node or model dependencies installed by hand. §2.1. Status: Confirmed.
- **Development / test environment** — Docker is now available; the earlier no-Docker restriction is lifted for this increment. §4.1.2. Status: Confirmed; whether the QA runner has Docker is unconfirmed — Open – Non-blocking (QA / DevOps).
- **Environment ladder** — no dev/test/staging/production ladder, targets or promotion rules stated. The human bounded the increment to local/demo machines (Q2 / DEC-002), so no ladder is required here. Status: Confirmed scope (DEC-002); Open – Non-blocking (DevOps) if the stack is later exposed.
- **Persistence** — named volume or mounted folder for DB/uploads; model cache in image or volume. §4.1.3–§4.1.4. Status: Confirmed.
- **Network / exposure** — local/demo machines only; stub sign-in and no HTTPS are accepted; no shared or externally reachable host in scope. Human answer 2026-11-30 (Q2 / DEC-002). Status: Confirmed.
- **Host OS / architecture / resources** — not stated; affects torch wheels and the 30 s target. Status: Open – Non-blocking (DevOps).
- **Port binding** — configurable with a working default (currently 8000 in `config.json:2`). Status: Confirmed.
- **Health check** — container-level readiness must reflect model load. §4.1.6. Status: Confirmed.
- **Reset behaviour** — must be documented; destructive vs non-destructive undefined. Status: Open – Non-blocking (DevOps); DEC-007.
- **Infrastructure as code / secrets management** — not in scope; env vars with no committed secrets are the stated mechanism. §4.1.5. Status: Confirmed for this increment.

## Engineering and Quality Requirements

- **Decomposition ceiling** — at most two capabilities. §5. Status: Confirmed.
- **Tests required for behaviour change** — packaging and UI changes must ship tests (`AGENTS.md:130`). Status: Mandated.
- **Existing test estate** — pytest covers health/auth, upload validation, documents, extraction (including a ≤30 s timing test), tenant config, corrections and the page shell; it uses a temporary file DB rather than the documented in-memory DB (`tests/conftest.py:17-30`). Status: Confirmed finding.
- **Missing test coverage** — no Docker/Compose, volume, env-override, model-cache, health-readiness or UI-interaction tests exist. Status: Confirmed gap; testing strategy below assigns them.
- **Coding conventions** — PEP 8, type hints, parameterized SQL, structured JSON logs, explicit `tenant_id` filters (`AGENTS.md`). Status: Mandated.
- **ADR** — ADR-004/005/006/007 are Accepted; remaining work is to lift the stale no-Docker text in `AGENTS.md` and `openspec/config.yaml` (DEC-010). Status: Mandated.
- **Definition of Ready / Done, coverage thresholds, static analysis** — not stated. Status: Open – Non-blocking (Architect).
- **No UI framework migration or design system** — §5. Status: Confirmed.

## Testing and Acceptance Strategy

- **Acceptance criteria** — §7 gives five checkable scenarios, carried as RS-001…RS-005. Status: Confirmed.
- **Sign-off authority** — the normal IRIS gate approver, confirmed by this run's human on 2026-11-30 (Q5 / DEC-005); no fixed deadline or budget constrains acceptance. Status: Confirmed.
- **Functional tests** — RS-001 (one command + page loads), RS-002 (upload + entities incl. position), RS-003 (correction audit), RS-004 (restart persistence), RS-005 (tenant isolation). Status: Confirmed.
- **Container-specific tests** — recommended: env overrides with and without values; health not-ready during model load and on model failure; no model re-download on second start; volume survives stop/start; one-command stop leaves no processes. Owner: QA / DevOps. Status: Recommended.
- **UI tests** — recommended: interaction tests for the test-user picker, upload refusals, document status list, type filter, position display and all three review actions. Existing coverage asserts only the page shell (`tests/test_review_api.py:187-198`). Scope is fixed by Q1 / DEC-001 (improve the existing page). Status: Recommended.
- **Performance** — ≤30 s for a 10-page document inside the container (NFR-PERF-001). Status: Confirmed.
- **Security testing** — tenant isolation and no-secrets scan; stub auth unchanged; local/demo boundary and demo-only data scope confirmed (Q2/Q3), so no exposure-specific controls are required for this increment. Status: Confirmed / Mandated.
- **Test environment and data** — Docker-capable host and sample TXT/PDF files, including an oversize file and a second tenant, are not expressly provided. Status: Open – Non-blocking (QA).
- **Accessibility / browser compatibility testing** — no target stated. Status: Open – Non-blocking (Product Owner).

## Delivery, Release and Deployment Requirements

- **Build/start/stop/reset commands** — documented in README; start and stop are one command each (§4.1.1, §4.1.7). Status: Confirmed.
- **Deployment strategy** — manual, on any Docker-equipped machine; no CI/CD, registry, Kubernetes, cloud deployment, HTTPS or reverse proxy (§6). Status: Confirmed (exclusions); no release strategy beyond one-command start stated.
- **Release approval / change management** — normal IRIS gate approval; no fixed deadline or budget (human answer 2026-11-30, Q5 / DEC-005). Status: Confirmed.
- **Smoke / health checks** — `/health` readiness plus page load; readiness must include model load. Status: Confirmed.
- **Rollback** — not stated. Named volumes make "restore the DB file" materially different from a process rollback. Status: Open – Non-blocking (DevOps).
- **Environment promotion** — not applicable; a single local Docker stack is described. Status: Not Applicable.
- **Hypercare / maintenance windows** — not stated. Status: Open – Non-blocking.

## Migration and Rollout Requirements

- **Existing host data** — `data/entities.db` does not exist in this workspace and only ignored upload fixtures are present (`docs/ralph/report.md:39-41`). The BRD requires persistence across container restarts but does not say whether pre-existing host data must be carried into the volume or may be left behind. Status: Open – Non-blocking (DevOps / Product Owner); DEC-011.
- **Coexistence / parallel run** — not stated; no requirement to run host and container versions side by side. Status: Not Applicable.
- **Cutover / user migration** — no user-facing migration described; test users are seeded from config at startup (`main.py:45-47`). Status: Not Applicable.
- **Point of no return** — mounting or removing a named volume determines whether data is retained or lost; undefined reset semantics (DEC-007). Status: Open – Non-blocking (DevOps).
- **Rollback feasibility** — constrained by the volume-mounted data; a code rollback does not undo data changes. Status: Confirmed constraint.

## Operations and Support Requirements

- **Service / operational owner** — not named for the stack; assign at handover. Status: Open – Non-blocking (Operations), owner Product Owner.
- **Support model / hours / SLOs** — not stated. Status: Open – Non-blocking.
- **Monitoring** — structured JSON logs already exist; container health check required; no alerting, dashboards or traces specified. Status: Confirmed (logs/health); Open – Non-blocking (alerting).
- **Runbook** — README covers build/start/stop/reset. Status: Confirmed (§4.1.7), pending reset definition (DEC-007).
- **Backup / restore and verification** — volume backup not required by the BRD; earlier deployment plan recommends DB/uploads backups (`docs/design/deployment-plan.md:135-139`). Status: Open – Non-blocking (DevOps).
- **Log retention, secret renewal, patching ownership** — not stated. Status: Open – Non-blocking.
- **On-call / escalation** — not applicable to the confirmed local/demo stack; revisit only if deployment scope changes (DEC-002). Status: Not Applicable for this increment.

## Traceability Matrix

| Requirement ID | Source | Stakeholder / Owner | Acceptance Criterion | Validation Method | Status |
| --- | --- | --- | --- | --- | --- |
| FR-001 | §4.1.1 | Operator | One command starts/stops all parts | RS-001; container smoke | Confirmed |
| FR-002 | §4.1.2 | Operator | Docker packaging accepted despite stale prohibition | ADR-004 already Accepted; governance text clean-up (DEC-010) | Confirmed |
| FR-003 | §4.1.3 | Tenant User, Operator | Data survives restart | RS-004 | Confirmed |
| FR-004 | §4.1.4; Q4 answer 2026-11-30 | Operator | No model re-download on restart | Two consecutive starts; cache check | Confirmed |
| FR-005 | §4.1.5 | Operator, Security | Env overrides work; defaults work; no secrets | NFR-CONFIG-001; secret scan | Confirmed |
| FR-006 | §4.1.6 | Operator, QA | Health ready only when model loaded | NFR-AVAIL-001 probe | Confirmed |
| FR-007 | §4.1.7 | Operator | README has build/start/stop/reset | README review (DEC-007) | Confirmed |
| FR-008 | §4.1.8 | Tenant User, Security | Existing isolation/auth/upload tests pass in container | Existing pytest suite in container; RS-005 | Confirmed |
| FR-009 | §4.2.1 | Tenant User | One page, no extra screens/routing | Page review; RS-001 | Confirmed |
| FR-010 | §4.2.2; Q1 answer 2026-11-30 | Tenant User | User picked from a proper picker; tenant/role from stub auth; upload/review still work | UI interaction test | Confirmed |
| FR-011 | §4.2.3 | Tenant User | Refusal messages shown | UI test with oversize/wrong format | Confirmed |
| FR-012 | §4.2.3 | Tenant User | Tenant's documents with status listed | RS-002 | Confirmed |
| FR-013 | §4.2.3 | Tenant User | Text/type/confidence/position, filter, three actions | RS-002, RS-003 | Confirmed |
| FR-014 | §4.2.4 | Tenant User, Security | Only current tenant's data visible | RS-005 | Confirmed |
| FR-015 | §4.2.5, §5 | UX | Minimal page, no design contract | Run config UI Design = `no` | Confirmed |
| FR-016 | §5 | Architect | ≤2 capabilities | Decomposition review | Confirmed |
| FR-017 | §5 | Architect, Developer | Model/data model/API unchanged except for page | Diff against base service | Confirmed |
| FR-018 | §5 | Tenant User, QA | ≤30 s in container | NFR-PERF-001 | Confirmed |
| RS-001…RS-005 | §7 | Product Owner / IRIS gate approver | Each success criterion observable | QA suite | Confirmed criteria; sign-off route Confirmed (DEC-005) |

## Decision Register

DEC-001…DEC-005 were answered by **this run's human on 2026-11-30** via the Orchestrator's question batch 1. The answers are recorded verbatim in substance below and are Confirmed; later stages must not reopen them. No answer was inherited from the sibling run.

| ID | Decision Required | Context and Constraints | Options | Recommendation | Owner | Decision Deadline | Status | Downstream Impact |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEC-001 | How to treat the UI that already exists (`static/index.html:1-241`) | BRD §1 says the first release had no UI; the code serves a working page with upload/documents/review. §4.2 asks for that page. UI Design run answer is `no`. | (a) Adapt it, closing the position and identity-selection gaps; (b) replace it with a new page; (c) declare the UI ask already met and change only what §7 needs | **(a) chosen by this run's human 2026-11-30** — "Improve the existing page — add what's missing (entity position and a proper way to pick a test user) while keeping the working upload and review." | Product Owner / Architect | Answered 2026-11-30 | **Confirmed** | UX, Development, Decomposition and QA proceed on adapt-not-replace; FR-010, Scope, UI/UX section |
| DEC-002 | Deployment context and network exposure of the stack | §4.1.2 says any machine with Docker; §6 excludes HTTPS and real auth; stub auth is header-only; uvicorn binds `0.0.0.0` (`main.py:150-159`) | (a) Local/demo only; (b) shared internal host with access controls; (c) externally reachable (would reopen HTTPS and real auth) | **(a) chosen by this run's human 2026-11-30** — "Local/demo machines only — no extra controls needed for this increment." | Product Owner / DevOps | Answered 2026-11-30 | **Confirmed** | Security, DevOps and Operations scope bounded to local/demo; SEC-005, SEC-009, environment section |
| DEC-003 | Data classification and personal-data exposure | Contracts/letters/reports and extracted names; no classification in the BRD; base baseline left SEC-004/005 open | (a) Demo/synthetic data only; (b) confidential/PII with defined handling; (c) regulated data requiring formal assessment | **(a) chosen by this run's human 2026-11-30 as interim** — "Demo/synthetic only for now — proceed with current controls, with formal classification still owed before real data is used." | Product Owner / Security | Answered 2026-11-30; classification before any non-demo data | **Confirmed (interim)** | Security, Data, QA proceed on demo scope; classification tracked as ASM-009 / SEC-004 follow-up |
| DEC-004 | Model weight delivery and first-start connectivity | §4.1.4 requires no re-download on restart and offers bake-in or download-once-and-cache; `models/` is ~440 MB | (a) Internet available on first start → download once into the persistent volume; (b) must work fully offline → bake weights into the image; (c) support both | **(a) chosen by this run's human 2026-11-30** — "Yes, internet on first start — download once into the saved data volume and reuse it; slower first start, quick restarts." | Product Owner (connectivity fact) → Architect / DevOps (mechanism) | Answered 2026-11-30 | **Confirmed** | Architecture, DevOps, NFR-START-001, DEP-002; slower first start accepted |
| DEC-005 | Acceptance authority and any deadline/budget limiting scope | No approver, date or budget stated in the BRD | (a) IRIS gate approver, no fixed constraint; (b) named approver and/or fixed date/budget | **(a) chosen by this run's human 2026-11-30** — "Normal IRIS gate approver, no fixed date/budget — standard approval route, no scope limit from timing or cost." | Product Owner / IRIS gate approver | Answered 2026-11-30 | **Confirmed** | QA acceptance, planning, Document Control approver field |
| DEC-006 | Test-user identity selection mechanism | No user/tenant enumeration route exists; test users become env-configurable; §5 allows API change only to serve the page; collection routes must paginate; ADR-007 Accepted | (a) Add a paginated users/tenants route; (b) render the picker from server config at page load; (c) free-text inputs only | (a) or (b); do not hardcode seeded users when env config applies | Architect | Design | Open – Non-blocking (mechanism only; Q1 decided the picker is required) | Development, Security |
| DEC-007 | Meaning of "reset" in the README | §4.1.7 requires reset; the named volume may hold all documents | (a) Document two commands — container-only down (non-destructive) and explicit volume removal (destructive); (b) single destructive reset | **(a)** | DevOps | Before README is written (Build) | Open – Non-blocking | DevOps, Operations, Data |
| DEC-008 | Env variable names and `test_users` encoding; keep `config.json` support? | §4.1.5; deployment plan names env vars no code reads (`docs/design/deployment-plan.md:83`); config uses a tenant-keyed object; ADR-006 Accepted | (a) Adopt documented names + JSON-encoded test users, keep config.json as defaults; (b) new names; (c) env only | **(a)** — preserves existing behaviour while meeting §4.1.5 | Architect | Design | Open – Non-blocking | Architecture, Development, Operations |
| DEC-009 | Health readiness mechanism and threshold | `/health` is unconditional today; model load is eager; §4.1.6 sets semantics only; ADR-005 Accepted | (a) Make `/health` reflect pipeline readiness with 503 until ready; (b) separate ready/live probes | **(a)** — minimal change, one probe | Architect / DevOps | Design | Open – Non-blocking | Development, DevOps, QA |
| DEC-010 | Lift the stale no-Docker text in `AGENTS.md` and `openspec/config.yaml` | `AGENTS.md:17,115`, `openspec/config.yaml:6-7,27` prohibit Docker; ADR-004 (Accepted) already supersedes ADR-003 and permits containers | (a) Update the stale text to match ADR-004; (b) leave the contradiction in place | **(a)** | Architect | Design | Open – Non-blocking (mandated work, no new product choice) | Architecture, Governance |
| DEC-011 | Migrate existing host `data/entities.db` / `data/uploads/` into the container volume? | No DB exists in this workspace (only ignored fixtures); no requirement states migration or disposal | (a) Leave host data in place; (b) document an opt-in copy into the volume; (c) require migration | **(b)** — opt-in, non-destructive | DevOps / Product Owner | Before rollout | Open – Non-blocking | DevOps, Data, Operations |
| DEC-012 | Container base image and CPU/GPU runtime | No constraint; affects image size, portability and 30 s target | (a) Official CPU Python slim image; (b) GPU-capable image; (c) minimal Python image | **(a)** unless hardware requires GPU | Architect | Design | Open – Non-blocking | Architecture, DevOps |

## Assumption Register

These are temporary and must not be promoted to Confirmed by later stages.

| ID | Assumption | Reason | Validation Owner | Validation Deadline | Impact if Incorrect |
| --- | --- | --- | --- | --- | --- |
| ASM-001 | A machine with Docker has sufficient CPU/RAM to load the model and meet ≤30 s | Source sets the timing target but gives no hardware | DevOps | Before build | Extraction target missed; image/runtime choice changes |
| ASM-002 | Docker Engine and Compose are available on every target machine | §2.1 "any machine that has Docker" | DevOps | Before build | One-command objective fails on some machines |
| ASM-003 | The existing page's three in-page views satisfy "no separate screens, routing or navigation" | `static/index.html:40-44` switches views in-page, no URL routing | UX / Product Owner | Before UX work | Additional navigation change would widen UI scope |
| ASM-004 | Env-provided test users remain stub identities only, with no real credentials | §6 excludes real auth; §4.1.5 says no secrets committed | Security | Before build | Secret-handling controls would enter scope |
| ASM-005 | Existing host data, if any appears before rollout, is demo data and need not be migrated automatically | No deployment records exist; prior QA was build-only (`docs/ralph/report.md`) | DevOps / Product Owner | Before rollout (DEC-011) | Real user data stranded outside the volume |
| ASM-006 | A ~440 MB model cache in an image or volume is acceptable | `docs/design/deployment-plan.md:132` | Architect | Design | Image-size or startup-time target needs revisiting |
| ASM-007 | A typical 10-page document remains ~50–100 KB of text, as inherited from the base baseline | Prior baseline ASM-006 | Architect / QA | Before performance test | 30 s target may be unachievable |
| ASM-009 | No regulated or personal data is used in this increment — **confirmed by this run's human on 2026-11-30 (Q3 / DEC-003) as interim demo/synthetic-only scope** | BRD was silent; base baseline SEC-004/005 left open; human answered 2026-11-30 | Product Owner / Security | Before any non-demo data is used | Controls, retention and approvals must be revisited if non-demo data is later introduced |

## Dependency Register

| ID | Dependency | Type | Owner | Needed By | Status | Impact if Unavailable |
| --- | --- | --- | --- | --- | --- | --- |
| DEP-001 | Docker Engine + Compose on target machines | Platform | DevOps | Build and rollout | Confirmed need; version unknown | Cannot meet one-command objective |
| DEP-002 | `dslim/bert-base-NER` downloaded on first start, then cached in the volume and reused | External third-party | Hugging Face | First start | Confirmed dependency; first-start internet availability confirmed by this run's human 2026-11-30 (Q4 / DEC-004) | No extraction if Hub unavailable on first start (no baked-in fallback in scope) |
| DEP-003 | Python/torch/transformers wheels for the host architecture | External third-party | Architect / DevOps | Image build | Assumed | Image build fails or inference too slow |
| DEP-004 | Named volume or mounted folder on the host | Platform | DevOps | Rollout | Confirmed | Data lost on restart (FR-003) |
| DEP-005 | Existing API routes and response fields remain stable | Internal | Architect / Developer | UI adaptation | Confirmed | UI rework; FR-017 breached |
| DEP-006 | Sample TXT/PDF documents, including oversize and second-tenant data | Test data | QA | Testing | Open – Non-blocking | Acceptance scenarios not executable |
| DEP-007 | Superseding ADR for Docker topology | Governance | Architect | Design | ADR-004 Accepted; stale text clean-up remains | Governance documentation inconsistent |
| DEP-008 | A Docker-capable QA target | Environment | DevOps / QA | QA execution | Open – Non-blocking | Container scenarios cannot be executed |

## Risk Register

| ID | Risk | Likelihood | Impact | Mitigation | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- |
| RSK-001 | Governance gate confusion: stale no-Docker text contradicts Accepted ADR-004 | Medium | Medium | Lift stale text (DEC-010); cite ADR-004 | Architect | Open |
| RSK-002 | Health reports ready while the model failed to load, so uploads fail silently | Medium | High | Readiness probe that includes model state (NFR-AVAIL-001) | Architect / QA | Open |
| RSK-003 | "Reset" or volume removal deletes tenant documents and corrections | Medium | Critical | Document destructive command explicitly; back up volume (DEC-007) | DevOps | Open |
| RSK-004 | Model re-downloaded on every restart, breaking the warm-start target | Low | High | Q4 / DEC-004 answered: download once into the volume; verify with a two-start test | DevOps | Open (mitigation by test) |
| RSK-005 | Env configuration is assumed to work, but `app/config.py` reads only JSON | High | Medium | Implement and test every documented env override (NFR-CONFIG-001) | Developer / QA | Open |
| RSK-006 | UI scope misunderstood: a second page is built while one already exists | Low | Medium | Q1 / DEC-001 answered: improve the existing page; recorded in FR-010 and Scope | Product Owner / Architect | Mitigated by decision |
| RSK-007 | Slow first start on a clean machine while the model downloads | Medium | Medium | Slower first start accepted by the human (Q4 / DEC-004); measure NFR-START-001; choose base image (DEC-012) | DevOps | Open |
| RSK-008 | Stub-authenticated stack exposed where others can reach it | Low | High | Q2 / DEC-002 answered: local/demo only, no HTTPS in scope; revisit only if exposure changes | Security / DevOps | Mitigated by decision |
| RSK-009 | A new identity-enumeration endpoint breaks pagination or tenant-isolation rules | Low | High | Paginate and filter by tenant; keep DEC-006 within FR-017 | Architect / QA | Open |
| RSK-010 | Pre-existing host data stranded when the stack moves to a volume | Low | Medium | Decide DEC-011; opt-in copy | DevOps | Open |
| RSK-011 | Real personal data used before formal classification | Low | High | Q3 / DEC-003 answered: demo/synthetic only for this increment; classification owed before any non-demo data | Product Owner / Security | Mitigated by decision; follow-up tracked |

## Open Questions

### Blocking

**None.** All five items that were in "What must be elicited, not assumed" were answered by this run's human on 2026-11-30 via question batch 1 and are recorded as Confirmed in DEC-001…DEC-005:

1. **Q1 / DEC-001 — existing UI treatment** — answered: improve the existing page (add entity position and a proper test-user picker; keep working upload and review).
2. **Q2 / DEC-002 — deployment exposure** — answered: local/demo machines only, no extra controls needed for this increment.
3. **Q3 / DEC-003 — data classification** — answered: demo/synthetic only for now, with formal classification still owed before real data is used.
4. **Q4 / DEC-004 — first-start connectivity / model delivery** — answered: internet available on first start; download once into the saved data volume and reuse it (slower first start, quick restarts).
5. **Q5 / DEC-005 — approver and deadline/budget** — answered: normal IRIS gate approver, no fixed date/budget.

### Non-blocking

1. Meaning of "reset" — DEC-007; owner DevOps; target Build (README).
2. Test-user identity-selection mechanism — DEC-006; owner Architect; target Design.
3. Env variable names and `test_users` encoding; keep `config.json` — DEC-008; owner Architect; target Design.
4. Health probe mechanism/threshold — DEC-009; owner DevOps; target Design.
5. Lift stale no-Docker text in `AGENTS.md` / `openspec/config.yaml` — DEC-010; owner Architect; target Design.
6. Base image / CPU-vs-GPU — DEC-012; owner Architect; target Design.
7. Migrate existing host data into the volume — DEC-011; owner DevOps / Product Owner; target Rollout.
8. Accessibility target, browsers and devices — owner Product Owner; target UX/QA.
9. Docker-capable QA target and test documents — owner QA / DevOps; target Test preparation.
10. Backup/restore, SLOs, service owner, monitoring beyond logs — owner Operations / DevOps; target Operations handover.
11. NFR-START-001 startup-time target — the ≤2 min first-start / ≤30 s warm-start figures remain a recommendation; owner Product Owner; confirm at the Analysis or Design gate.
12. Internationalisation and resource limits — owner Product Owner / DevOps; target Design.

## Readiness Assessment

**Overall rating: Ready for Architecture.** The BRD plus codebase discovery give a clear set of architecture-driving constraints (preserved stack, three stateful paths, readiness gap, env-config gap, two-capability ceiling, 30 s target, accepted ADR-004), and all five items that only a human could settle were answered by this run's human on 2026-11-30 (DEC-001…DEC-005). No blocking open questions remain. The residual gaps below are implementation decisions, recommendations and follow-ups with named owners; none prevents the Architect from proceeding.

| Workstream | Ready / Conditional / Blocked | Evidence | Remaining gap | Owner |
| --- | --- | --- | --- | --- |
| Product / Business | Ready | BRD §1–§2, §5, §7; five RS criteria; Q5 answered (IRIS gate approval, no fixed constraint) | Confirm the startup-time recommendation (NFR-START-001) | Product Owner |
| UX | Ready | FR-009–FR-015, RS-002/003, UI Design `no`; Q1 answered (improve existing page, add position + picker) | Accessibility target, browsers/devices; picker mechanism DEC-006 | Product Owner / UX |
| Architecture | Ready | Architecture drivers, tech table, three stateful paths, ADR-004; Q2/Q4 answered | Owned DEC-006/008/009/012 | Architect |
| Data | Conditional | SQLite/uploads/model paths, unchanged data model; Q3 answered (demo/synthetic only) | DEC-007 reset semantics; DEC-011 host data; formal classification follow-up before real data | Security / DevOps / Product Owner |
| Security | Ready | SEC-001/002/003/006 confirmed; Q2 answered (local/demo), Q3 answered (demo data) | SEC-007…SEC-010 hardening; formal data classification follow-up | Security / Product Owner |
| Development | Ready | 18 FRs, 10 BRs, current-code evidence, unchanged API/data model; Q1 answered | Env-config gap in `app/config.py`; position/picker changes; DEC-006/008/009 | Architect / Developer |
| QA | Ready | RS-001…RS-005, NFR-PERF-001, NFR-AVAIL-001; Q5 sign-off route answered | Docker-capable target and test data (DEP-006/DEP-008) | QA / DevOps |
| Infrastructure / DevOps | Ready | Compose objective, volumes, env config, health, one-command stop; Q2/Q4 answered | DEC-007/009/012 | DevOps / Architect |
| Migration | Conditional | No parallel-run requirement; data rollback limited by volume | DEC-011 (host data into volume) | DevOps / Product Owner |
| Operations | Conditional | README requirement, structured logs, health requirement; Q2 answered (local/demo) | Service owner, support model, monitoring beyond logs | Product Owner / Operations |

## Delivery Workstreams and Todo List

High-level only; capability and task breakdown belongs to the Architect and Developer.

- **Business analysis** — Q1–Q5 answered 2026-11-30; confirm the startup-time recommendation (NFR-START-001); acceptance criteria RS-001…RS-005 stand as recorded.
- **UX** — Q1 answered: improve the existing page; specify the test-user picker and entity-position display within the current one-page constraint; set an accessibility baseline if required.
- **Architecture** — Q2/Q4 answered: local/demo boundary and download-once model delivery; resolve DEC-006, DEC-008, DEC-009, DEC-012; define readiness semantics and the volume contract; keep the two-capability ceiling; cite ADR-004 and lift stale no-Docker text (DEC-010).
- **Security** — Q2/Q3 answered (local/demo, demo/synthetic data only): review stub-auth exposure, no-secrets config, volume permissions and model-source integrity; schedule formal classification before real data.
- **Data** — confirm what the persistent volume contains; decide host-data migration (DEC-011); define backup if required; define reset semantics (DEC-007).
- **Development** — implement env-based config with defaults; readiness-aware health; container packaging; improve the existing page per Q1 (position + picker, keep upload/review) without new business rules; ship tests.
- **Testing** — execute RS-001…RS-005 in the container; add env/volume/health/UI-interaction and timing tests.
- **DevOps** — define Compose stack, volumes, base image and model delivery (download once into the volume); document build/start/stop/reset including destructive effects; prepare a Docker-capable QA target.
- **Migration** — decide and, if required, perform an opt-in copy of host data; verify rollback limitations.
- **Operations** — name the service owner and support expectations; monitoring/backup is not required for the confirmed local/demo scope but revisit if exposure changes.

## Handoff Contract

- **Product / BA** — 18 functional requirements, 10 business rules, 5 reference scenarios, 6 journeys, scope and acceptance criteria. DEC-001…DEC-005 are answered by this run's human (2026-11-30) and Confirmed; no blocking questions remain; confirm only the startup-time recommendation.
- **UX** — one-page constraint, personas (Tenant Admin, Tenant User, machine operator), journeys J1–J6, FR-009–FR-015, the existing page's two gaps, and Q1 / DEC-001 answered: improve the existing page (add entity position and a test-user picker, keep working upload/review).
- **Architect** — architecture drivers, preserved stack, three stateful paths, env-config and readiness gaps, two-capability ceiling, ADR-004 status, technology table with open selections, Q2/Q4 answered (local/demo, download-once model delivery) and open DEC-006/008/009/010/012.
- **Security** — SEC-001…SEC-010, Q2/Q3 answered (local/demo boundary, demo/synthetic data only), stub-auth and isolation preservation, no-secrets constraint, open hardening items and the classification follow-up (ASM-009) before any real data.
- **Developer** — confirmed behaviour from FR/BR and current code evidence, unchanged API/data model, env-override and readiness gaps, Q1-answered UI scope (improve the existing page), engineering rules from `AGENTS.md`, tests-required-for-behaviour-change.
- **QA** — RS-001…RS-005 with acceptance criteria, NFR-PERF-001, NFR-AVAIL-001, NFR-DUR-001, recommended container and UI tests, and Q5 answered: normal IRIS gate sign-off, no fixed deadline or budget.
- **DevOps** — Docker Compose objective, volume contract, model delivery decided by Q4 (download once into the volume), env config, health/readiness, README scope, DEC-002/007/011/012, rollback limitation from the named volume.
- **Operations** — README runbook scope, structured logs, health check, confirmed local/demo deployment, unresolved owner/support/SLO/backup items.
