# Docker Packaging and Single-Page UI — End-to-End Discovery and Requirements Baseline

## Document Control

| Field | Value |
| --- | --- |
| Title | Docker Packaging and Single-Page UI — End-to-End Discovery and Requirements Baseline |
| Version | 1.0 |
| Status | Final — ready for the Analysis gate. |
| Date | 2026-11-30 |
| Human answers incorporated | Five answers received 2026-11-30 from the human via the Orchestrator (UI scope, deployment context, data sensitivity, model availability, sign-off); DEC-001 through DEC-005 resolved below. |
| Prepared from | `.iris/runs/containerise-entity-extraction-service-and-add-20261130/inputs/test-brd-ner-docker-ui.md` (BRD, Draft — the requirement for this increment); `.iris/runs/simple-multi-tenant-entity-extraction-service-20261127/inputs/test-brd-simple-ner.md` (original BRD); `docs/requirement/simple-multi-tenant-entity-extraction-service.md` (approved baseline for the base service); `AGENTS.md`; `docs/design/deployment-plan.md`; `docs/adrs/003-deployment-topology-single-process-local-host.md`; read-only codebase discovery of the implemented service (file:line evidence in Current State). |
| Owner | Product / Business Analyst (this increment) |
| Approver | The project's Architect, in the IRIS Console — confirmed by the human as the normal IRIS gate approval route for this increment (Q5, 2026-11-30). |

## Run Configuration Answers

| Answer | Value | Status | Source |
| --- | --- | --- | --- |
| UI Design | no | confirmed | `[baseline]` — §4.2.5: "No UI design or mock-up is provided. Plain, minimal styling is enough." §5: "The UI is a single static page or minimal front end." Consistent with the earlier run, where "UI Design: no" meant no design contract, not no page (`docs/ralph/report.md:45`; UI Design gate not-applicable in that run's RUN-STATE.md). The increment still requires a working page — see §4.2 and FR-009–FR-015; the human confirmed on 2026-11-30 that the existing page is to be improved, not redesigned (DEC-001). |
| Target | full | confirmed | This run's `RUN-STATE.md` → `## Source`: `Target: full`, `Track: full`. |
| Deployment intake | Docker Compose; whole stack starts and stops with one command on any machine with Docker; persistent named volume/mount; environment-based config with defaults; no cloud, Kubernetes, CI/CD, registry, HTTPS or reverse proxy | confirmed | §4.1.1–§4.1.2, §4.1.5, §6. Human answer 2026-11-30 (Q2) bounds this to local/demo machines only; stub sign-in and no HTTPS are accepted. No multi-environment ladder is required for this increment. |

Deep Review is not stated in the requirement source or this run's Source section; no row is recorded. The Orchestrator should ask it at its own step, as with the earlier run where it was answered `[human]`.

## Executive Summary

**Problem.** The built and QA'd multi-tenant entity extraction service runs only as a host process: there is no container packaging, no one-command startup, no persistent-volume contract and no environment-based configuration. The BRD also asks for a browser UI and states that the first release had none — but the codebase already serves a working single page at `/` with upload, document list and entity review, backed by the existing API.

**Proposed outcome.** One Docker Compose stack that starts the API, model, SQLite store and the page with one command, survives restarts through a persistent volume, takes its configuration from environment variables with working defaults, and reports healthy only once it can actually serve requests. The page requirement is met by adapting the existing page where it falls short of the BRD (notably: no entity position shown, and free-text tenant/username fields rather than a test-user picker).

**Scope.** Docker packaging (volume, model weights, env config, readiness, README, preserved behaviour) and one page with upload / documents / entity review. Decomposition is capped at two capabilities. No change to the extraction model, data model or API contract except to serve the page.

**Major constraints.** At most two capabilities; stub auth and tenant isolation unchanged; 10 MB and TXT/PDF-only rules unchanged; ≤30 s for a typical 10-page document inside the container; no secrets committed; AGENTS.md and ADR-003 still prohibit Docker and need a superseding ADR.

**Readiness summary.** Ready for Architecture. The five human-only items are resolved: the existing page is improved rather than replaced (DEC-001), the stack is for local/demo machines (DEC-002), data is demo/synthetic for this increment with formal classification outstanding and owned (DEC-003), the model is downloaded once into the persistent volume (DEC-004), and approval runs through the normal IRIS gate with no fixed deadline or budget (DEC-005). Remaining gaps are implementation decisions with named owners.

## Business Context and Success Measures

- **Business problem** — Anyone who wants to run the service must install Python, model and other dependencies by hand; there is no single-command start. A tenant user who does not want to call the API cannot do the core job from a browser. §1 Background, §2 Business Objective. Status: Confirmed.
- **Business objective 1** — Start the whole service with one command on any machine that has Docker, without manual installation of Python, Node or model dependencies. §2.1. Status: Confirmed.
- **Business objective 2** — A tenant user can upload, see entities and correct them from a browser. §2.2. Status: Confirmed. Note: a browser page already exists in the codebase (see Current State), so this objective is partly delivered already; the human decided to improve it rather than replace it (DEC-001, 2026-11-30).
- **Success measures** — Five concrete criteria in §7: one command up and page loads; upload text file and see entities with type, confidence and position; correction stored with who and when; documents and entities survive stop/start; second tenant cannot see first tenant's data. Status: Confirmed.
- **Business value** — Reduced setup effort and a usable browser workflow instead of direct API calls. Inferred from §2; not quantified in source. Status: Inferred.
- **Deadline / budget** — Human answer 2026-11-30: normal IRIS gate approval, no fixed deadline or budget constraining scope. Status: Confirmed.
- **Regulatory / data-residency exposure** — Human answer 2026-11-30: demo/synthetic data only for this increment (interim); current controls are enough. Formal classification of any real documents remains outstanding and is owned by Product Owner / Security before non-demo data is used. Status: Confirmed (interim scope); classification follow-up Open – Non-blocking.

## Stakeholders, Users, Roles and Personas

| Role | Description | Source | Status |
| --- | --- | --- | --- |
| Tenant Admin | Existing role; decides entity types and display labels. In the UI, the seeded test user `adminA` / `adminB` is selected by default today. | §3 Users; `config.json:8-17`; `static/index.html:33-38` | Confirmed |
| Tenant User | Existing role; uploads documents, reviews and corrects entities. Seeded `userA` / `userB`. | §3 Users; `config.json:8-17` | Confirmed |
| Machine operator / "anyone with Docker" | New implicit persona: the person who runs `docker compose up` on a clean machine. No name, role or support boundary given. | §2.1, §4.1.1, §7.1 | Confirmed (persona), Open – Non-blocking (ownership) |
| Product owner / business sponsor | Not named individually, but sign-off is through the normal IRIS gate, confirmed by the human 2026-11-30. | Q5 answer; earlier run's Analysis/Design/QA gates answered in the IRIS Console | Confirmed (approval route) |
| Service / operations owner | Not named for the local/demo stack. | — | Open – Non-blocking (Operations); owner Product Owner at handover |

## Scope

### In Scope

- Docker packaging of API, model, data store and page as one stack, started and stopped with one command (§4.1.1–§4.1.2).
- Persistent data store and uploaded files via named volume or mounted folder, surviving container restart (§4.1.3).
- Model weights baked into the image or downloaded once and cached in a volume, with no re-download on restart (§4.1.4).
- Environment-based configuration for port, data location and test users, with working defaults and no committed secrets (§4.1.5).
- Health reporting only when the service can accept requests, including model loading (§4.1.6).
- README section: build, start, stop, reset (§4.1.7).
- Preservation of existing behaviour inside the container: tenant isolation, stub authentication, 10 MB limit, TXT/PDF-only uploads (§4.1.8).
- One browser page served by the same stack, with no separate screens, routing or navigation (§4.2.1) — delivered by **improving the existing `static/index.html`**, not by replacing it (human answer 2026-11-30, DEC-001).
- Test-user selection on the page via a **proper picker**, with tenant and role from the existing stub auth; the working upload and review behaviour is preserved (§4.2.2, human answer 2026-11-30).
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
- Replacing the existing page or redesigning its layout; no UI design contract is required (human answer 2026-11-30; UI Design `no`).
- Real, confidential or regulated documents: this increment is scoped to demo/synthetic data (human answer 2026-11-30, DEC-003); formal data classification is outstanding before any other data is used.

### Future Scope

- Not stated in the source. Status: Open – Non-blocking.

## Current State

Required for brownfield. All findings below are from the implemented service in this workspace; the earlier run is recorded complete with a build-only QA verdict and no deployment (`...-20261127/RUN-STATE.md:65-69`; no `docs/deploy/` records exist).

- **A single-page UI already exists and is served by the stack today** — `static/index.html:1-241` is a self-contained page with inline CSS and vanilla JS: tenant/username inputs defaulting to `tenantA`/`adminA` (`index.html:33-38`), three in-page views with navigation buttons (`index.html:40-44`), an upload form (`index.html:46-54`), a document list (`index.html:56-64`) and an entity review table (`index.html:66-82`). `main.py:109-112` serves it at `/` and `main.py:120-123` mounts `/static`; auth exempts both (`app/middleware/auth.py:31-34`). A test asserts the shell and its three view IDs (`tests/test_review_api.py:187-198`). Status: Confirmed — contradicts BRD §1's "first release had no UI".
- **The page already calls all the APIs it needs** — `POST /api/documents/upload`, `GET /api/documents?limit=50`, `GET /api/documents/{id}`, `GET /api/entities[?type=&limit=50]`, `PATCH /api/entities/{id}/review`, always with `X-Tenant-ID` and `X-Username` (`static/index.html:87-92, 115-124, 133, 148, 162, 189-191, 219-231`). Status: Confirmed.
- **Two UI gaps against §4.2** — (a) the review table shows text, type and confidence but not the entity's position (`static/index.html:77-80, 199-205`), although the API returns `start_position`/`end_position` (`app/services/entity.py:19-22, 89-94`); (b) "pick a test user" is implemented as two free-text inputs (`static/index.html:33-38`) with no picker and no route enumerating tenants or users (full route list in `main.py:93-112`, `app/api/documents.py:24,116,138`, `app/api/entities.py:40,55,87`, `app/api/tenants.py:33,45`). Corrected values are entered via `window.prompt` (`static/index.html:219-225`). Status: Confirmed finding.
- **Health endpoint exists but is not readiness-aware** — `main.py:92-95` returns `{"status": "ok"}` unconditionally. The model is loaded eagerly in the lifespan (`main.py:49-62`); on failure the app still starts with `ner_pipeline = None` (`main.py:63-68`) and per-document extraction then fails (`app/services/extraction.py:256-257`). `docs/design/deployment-plan.md:106` documents `{"status": "healthy"}` and `:107` says the first request loads the model; both disagree with the code. Status: Confirmed finding.
- **Configuration is JSON-only despite documentation claiming env fallback** — `app/config.py:53-86` reads `config.json` and validates required keys; no `os.environ`/`getenv` read exists anywhere under `app/`, although the module docstring and `load_config` docstring claim env fallback (`app/config.py:1, 56`) and `docs/design/deployment-plan.md:83` names `SERVER_PORT`, `DATABASE_PATH`, `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, `MODEL_NAME`, `MODEL_CACHE_DIR`. `config.json:1-18` holds port 8000, `data/entities.db`, `data/uploads`, 10 MB, `dslim/bert-base-NER`, `models/`, and tenant-keyed `test_users`. Status: Confirmed finding.
- **Stateful paths** — SQLite at `data/entities.db` with WAL/SHM siblings (`app/database/connection.py:13-35`); uploads at `data/uploads/<tenant_id>/<original filename>` with no filename sanitisation (`app/services/document.py:39-44`); model cache at `models/` (`config.json:7`, passed to `transformers.pipeline(..., cache_dir=...)` at `main.py:54-61`); `static/` and `config.json` resolved relative to the working directory (`main.py:110-123`, `app/config.py:67, 94`). `app/database/schema.py:112-115` hardcodes `Path("data/entities.db")` in `schema_exists()` even when settings override it. Status: Confirmed.
- **Model is loaded at startup, not pinned** — `main.py:49-62` calls `transformers.pipeline("ner", model=settings.model_name, model_kwargs={"cache_dir": settings.model_cache_dir}, aggregation_strategy="simple")`; no revision/SHA is pinned. CPU work is offloaded with `asyncio.to_thread` (`app/services/extraction.py:253-261`). A `models/models--dslim--bert-base-NER/` cache already exists; `docs/design/deployment-plan.md:132` sizes it at ~440 MB. Status: Confirmed.
- **Business rules are implemented** — 10 MB check against `settings.max_upload_size_mb` (`app/api/documents.py:55-60`); extension check plus PDF text-layer check (`documents.py:43-77`, `app/services/document.py:148-169`); tenant entity-type filter (`app/services/extraction.py:97-148`); automatic enqueue on upload (`app/api/documents.py:84-104`, single worker in `app/services/extraction_queue.py:42-72`); server-derived `original_value`, `user_id` from `X-Username`, DB timestamp on corrections (`app/services/entity.py:183-230`). Status: Confirmed.
- **Tenant isolation is explicit in queries, not via the documented wrapper** — every service query binds `tenant_id` (e.g. `app/services/entity.py:73-88, 99-102, 142-145`), but `app/middleware/isolation.py:15-83` is never imported by application code, although design and decomposition documents describe it as enforced defense-in-depth. Status: Confirmed contradiction; `tenant_id` filtering is real, the wrapper is not.
- **Auth stub** — `app/middleware/auth.py:11-85` pre-builds allowed tenants from `settings.test_users`; every non-exempt request needs `X-Tenant-ID`, optionally `X-Username` (unknown/absent username silently falls back to the tenant's first configured user). Roles `admin`/`user`; only admin may `PUT /api/tenants/config` (`app/api/tenants.py:59-65`). Status: Confirmed.
- **Tests** — pytest covers health, auth denials, upload validation, documents pagination/isolation, extraction timing (≤30 s), tenant config, corrections and the page shell. `tests/conftest.py:25-30` uses a temporary file SQLite DB, not the documented `file::memory:?cache=shared` (`AGENTS.md:87`). There are no tests for Docker/Compose, volumes, environment overrides, model-cache behaviour or UI interaction. Status: Confirmed finding.
- **Observability** — structured JSON logs from `app/logging_config.py:11-62` for upload, extraction start/end/error, corrections and denials; `/health` itself is not logged. Status: Confirmed.
- **Governance conflict** — `AGENTS.md:115` and `docs/adrs/003-deployment-topology-single-process-local-host.md:9,15,40-42` prohibit Docker/Compose; BRD §4.1.2 explicitly lifts that restriction for this increment. `AGENTS.md:125` (`boundary-decision-requires-adr`) requires a new or superseding ADR for this topology and persistence change. Status: Confirmed contradiction; needs Architect resolution, not a silent override.

## User Journeys and Business Workflows

### Journey 1: Start the stack on a clean machine
1. A machine operator with Docker and the source checks out the project.
2. The operator runs the single documented start command (e.g. `docker compose up`).
3. The stack builds/pulls the image, creates the persistent volume and starts the API, model, data store and page.
4. While the model is loading, health reports not ready; once it can accept requests, health reports ready.
5. The operator opens the page in a browser and it loads.
6. To stop, the operator runs one documented stop command; data remains in the volume.
Source: §2.1, §4.1.1, §4.1.3–§4.1.6, §7.1. Status: Confirmed.

### Journey 2: Upload through the page
1. A tenant user picks a test user; tenant and role come from the existing stub auth.
2. The user chooses a TXT or PDF file and uploads it from the page.
3. If the file is too large or the wrong format, the page shows the clear message the API already returns.
4. The accepted document appears in the documents list with its processing status.
Source: §4.2.2–§4.2.3, §7.2. Status: Confirmed.

### Journey 3: Review and correct entities on the page
1. The tenant user selects a document from the documents list.
2. The page shows that document's entities with text, type, confidence and position.
3. The user filters by type if desired.
4. The user marks an entity correct, wrong, or corrected to a new value.
5. The correction is stored with who made it and when, as before.
Source: §4.2.3, §7.3; original BRD §4 Need 5. Status: Confirmed.

### Journey 4: Restart without losing work
1. The operator stops and starts the stack.
2. The earlier documents, entities and corrections are still present on the page.
Source: §4.1.3–§4.1.4, §7.4. Status: Confirmed.

### Journey 5: Tenant isolation through the page
1. A user of tenant A uploads a document and sees its entities on the page.
2. A user of tenant B uses the same page and cannot see tenant A's documents or entities.
Source: §4.1.8, §4.2.4, §7.5. Status: Confirmed.

### Journey 6: Configure and reset
1. The operator sets port, data location and test users through environment variables, with defaults when unset.
2. The README explains how to build, start, stop and reset the stack.
Source: §4.1.5, §4.1.7. Status: Confirmed; the meaning of "reset" is not defined — see DEC-007 and Open Questions (non-blocking).

## Functional Requirements

IDs are local to this increment baseline; the earlier baseline's FR-001…FR-011 describe the base service and are not reused for different requirements here.

| ID | Requirement | Source | Stakeholder | Journey | Acceptance Criterion | Status |
| --- | --- | --- | --- | --- | --- | --- |
| FR-001 | The whole service (API, model, data store and page) starts with one command such as `docker compose up` and stops cleanly with one command. | §4.1.1 | Operator | J1 | On a machine with Docker, one documented start command brings up all parts and one stop command removes them without orphaned processes. | Confirmed |
| FR-002 | Docker is available for this increment; the previous no-Docker restriction no longer applies. | §4.1.2 | Operator | J1 | Docker-based packaging is accepted for this increment despite AGENTS.md/ADR-003 (subject to a new ADR — DEC-010). | Confirmed |
| FR-003 | The data store and uploaded files live in a named volume or mounted folder so documents and results survive a container restart. | §4.1.3 | Tenant User, Operator | J4 | After stop/start, documents, entities and corrections are still retrievable (RS-004). | Confirmed |
| FR-004 | Model weights are baked into the image or downloaded once on first start and cached in a volume; restarts do not re-download them. | §4.1.4 | Operator | J1, J4 | Second start performs no model download; health becomes ready without a fresh fetch. | Confirmed |
| FR-005 | Configuration (port, data location, test users) is set through environment variables with working defaults; no secrets are committed. | §4.1.5 | Operator, Security | J6 | Setting each documented env var changes the running value; unsetting all of them starts the service with working defaults; repository contains no secrets. | Confirmed |
| FR-006 | The service reports healthy only when it can accept requests; model loading counts as part of that readiness. | §4.1.6 | Operator, QA | J1 | Health is not-ready while the model is loading or has failed; ready only once the service can serve requests (NFR-AVAIL-001). | Confirmed |
| FR-007 | A short README section says how to build, start, stop and reset the stack. | §4.1.7 | Operator | J6 | README contains all four commands with their effects, including what reset does to data (DEC-007). | Confirmed |
| FR-008 | Existing behaviour is unchanged inside the container: tenant isolation, stub authentication, 10 MB limit and TXT/PDF-only uploads. | §4.1.8 | Tenant User, Security | J2, J5 | Existing isolation/upload/auth tests pass unchanged against the containerised service (RS-005). | Confirmed |
| FR-009 | A single browser page is served by the same stack; no separate screens, routing or navigation. | §4.2.1 | Tenant User | J1–J5 | One URL serves upload, documents and entity review; no additional routes or separate pages. | Confirmed |
| FR-010 | The page lets the user pick a test user from a proper picker; tenant and role come from the existing stub authentication, and working upload/review behaviour is preserved. | §4.2.2; human answer 2026-11-30 (DEC-001) | Tenant User | J2 | User can select a seeded test user (tenant A/B, admin/user) from a picker on the page and subsequent calls use that identity; existing upload and review behaviour still passes. | Confirmed |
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

- **SQLite store** — existing `data/entities.db` with WAL/SHM siblings; must be on the persistent volume. Six tables already defined: tenants, tenant_entity_types, users, documents, extracted_entities, entity_corrections (`app/database/schema.py:11-92`). Status: Confirmed.
- **Uploaded files** — existing `data/uploads/<tenant_id>/<filename>`; must be on the persistent volume. Status: Confirmed.
- **Model cache** — existing `models/` (~440 MB); must be baked into the image or on a persistent volume, no re-download on restart. Status: Confirmed.
- **Entity data model** — matched text, type, confidence, start/end position, model name, extraction timestamp; unchanged by this increment. Status: Confirmed (§5).
- **Correction audit model** — original value (server-derived), corrected value, type, user id, created_at; unchanged. Status: Confirmed (§5).
- **Configuration values** — port, data location (database path, upload dir, model cache dir), test users, max upload size; via env vars with defaults, no secrets. Status: Confirmed.
- **Existing host data** — `data/entities.db` and `data/uploads/` already exist in this workspace. No requirement states that this data must be migrated into the container volume, or that it may be discarded. Status: Open – Non-blocking (DevOps / Product Owner); DEC-011.
- **Reset semantics** — §4.1.7 requires a "reset" command but does not define whether it deletes volume data. Status: Open – Non-blocking (DevOps); DEC-007.
- **Data classification / sensitivity** — human answer 2026-11-30: demo/synthetic data only for this increment (interim); current controls are enough. Formal classification of real contract/letter/report data remains outstanding. Status: Confirmed (interim scope); classification follow-up Open – Non-blocking, owner Product Owner / Security, due before any non-demo data is used (DEC-003, ASM-009).
- **Retention, backup, RPO/RTO** — not stated for the containerised service. Volume backups are recommended in the earlier deployment plan (`docs/design/deployment-plan.md:135-139`) but not required by this BRD. Status: Open – Non-blocking.

## Integration Requirements

- **Hugging Face model source** — `dslim/bert-base-NER` from Hugging Face Hub, used as-is; human answer 2026-11-30 confirms internet is available on first start, so the model is downloaded once into the persistent volume and reused thereafter. Owner: Hugging Face (external). Status: Confirmed (§4.1.4, §5, DEC-004).
- **Existing HTTP API consumed by the page** — upload, document list/detail, entity list/filter, review; field shapes already defined (`app/api/documents.py`, `app/api/entities.py`, `app/services/entity.py:19-26`). No contract change except to serve the page. Status: Confirmed.
- **Test-user enumeration** — no existing route lists tenants or users, but §4.2.2 and the human answer 2026-11-30 require a proper picker, and §4.1.5 makes test users env-configurable. A page-only static list would break when env config changes; a collection route would have to paginate (`AGENTS.md:132`). Mechanism is an Architect decision bounded by FR-017. Status: Requirement Confirmed; mechanism Open – Non-blocking (Architecture); DEC-006.
- **No new external systems** — no registry, CI/CD, cloud service, message queue or external database; all explicitly out of scope (§6). Status: Not Applicable.
- **Docker Engine / Compose** — new platform dependency on the target machine; no version or architecture is stated. Status: Open – Non-blocking (DevOps); DEP-001.
- **Interface contracts preserved** — response fields, pagination shape (`limit`/`offset`/`total`) and auth headers remain as implemented. Status: Confirmed (FR-008, FR-017).

## UI/UX and Accessibility Requirements

- **Channels** — single browser page served by the same stack; no mobile, desktop or kiosk channel stated. Status: Confirmed (§4.2.1).
- **Page structure** — upload, documents, entities in one page with no separate screens/routing. The existing page implements this as three in-page views with navigation buttons (`static/index.html:40-44`); the human decided to improve that page (DEC-001). Status: Confirmed requirement; current implementation noted.
- **Test-user selection** — page must let the user pick a test user from a proper picker with tenant and role from stub auth; current page uses free-text tenant/username inputs (`static/index.html:33-38`). Human answer 2026-11-30: improve the existing page to add the picker, preserving working behaviour (DEC-001). Status: Confirmed requirement; implementation gap assigned to Development.
- **Upload part** — TXT/PDF file choice; API refusal messages shown on the page. Status: Confirmed (FR-011).
- **Documents part** — tenant's documents with processing status. Status: Confirmed (FR-012).
- **Entities part** — text, type, confidence **and position** for a selected document, filter by type, correct/wrong/corrected buttons. Current page omits position (`static/index.html:77-80, 199-205`); human answer 2026-11-30 confirms it is to be added to the existing review table (DEC-001). Status: Confirmed requirement; implementation gap assigned to Development.
- **Error / empty / status states** — the page must surface API refusal messages and document/entity counts; existing page uses `role="status"` message areas (`static/index.html:53, 63, 81`). Status: Confirmed.
- **Styling** — plain and minimal; no design or mock-up. Status: Confirmed (§4.2.5).
- **Accessibility target** — not stated. Existing page uses labels, `role="status"`, `aria-current` and visible focus outlines (`static/index.html:12-20, 40-44`). Status: Open – Non-blocking (Product Owner); no WCAG level assumed.
- **Supported browsers / devices / screen sizes** — not stated. Status: Open – Non-blocking (Product Owner).
- **Localisation** — not raised in the source. Status: Open – Non-blocking (Product Owner); not assumed absent.
- **UX analytics** — not raised; no analytics dependency in scope. Status: Not Applicable.

## Security, Privacy and Compliance Requirements

| ID | Requirement | Driver (regulation / policy / risk) | Evidence Needed | Status |
| --- | --- | --- | --- | --- |
| SEC-001 | Stub authentication stays as-is inside the container: tenant and role from `X-Tenant-ID` / seeded test users; no real sign-in. | §4.1.8, §6 | Existing auth tests pass against the containerised service | Confirmed |
| SEC-002 | Tenant isolation unchanged: page and API show only the current tenant's data; every query keeps `tenant_id`. | §4.1.8, §4.2.4; `AGENTS.md:126-127` | RS-005 passes in the container; explicit tenant filters present | Confirmed |
| SEC-003 | No secrets committed; port, data location and test users come from env vars with defaults. | §4.1.5; `AGENTS.md:128` | Repo scan for secrets; env override test | Confirmed |
| SEC-004 | Demo/synthetic data only for this increment (interim); formal classification of real documents and extracted names remains outstanding before any non-demo data is used. | Human answer 2026-11-30; earlier baseline SEC-004/SEC-005 left open; contracts/letters/reports may contain confidential or PII data | Recorded interim scope; classification statement from Product Owner / Security before real data | Confirmed (interim); follow-up Open – Non-blocking (Security), owner Product Owner / Security, due before non-demo data |
| SEC-005 | Stack is bounded to local/demo machines; stub sign-in and no HTTPS are accepted for this increment. | Human answer 2026-11-30; §6 excludes HTTPS and real auth | Deployment context recorded in DEC-002; no external exposure | Confirmed |
| SEC-006 | Correction audit trail preserved (who, when, original value). | §7.3, §4.2.3; `AGENTS.md` audit expectation | RS-003 against the container | Confirmed |
| SEC-007 | Container runtime hardening (non-root user, read-only filesystem, volume permissions) is not specified. | Risk of volume permission errors and avoidable privilege | Decision from DevOps/Security at design | Open – Non-blocking |
| SEC-008 | Model weights are fetched from a third party with no pinned revision; supply-chain integrity is not addressed. | `main.py:49-62`; model loaded from Hub | Pinned revision or checksum decision, if required | Open – Non-blocking |
| SEC-009 | Health endpoint remains unauthenticated; acceptable for the confirmed local/demo deployment, to be revisited if exposure changes. | `main.py:92-95`, `app/middleware/auth.py:27-29`; DEC-002 | Recorded local/demo boundary | Confirmed for this increment |
| SEC-010 | File uploads are written with the original filename unmodified (`app/services/document.py:39-44`); path-traversal/overwrite exposure carries into the container. | Brownfield finding; `AGENTS.md:128` auth-check and isolation rules | Review within existing behaviour-preservation scope (FR-008) | Open – Non-blocking |

## Non-Functional Requirements

Each significant NFR carries metric, target, measurement point, workload, validation method, environment and owner.

| ID | Metric | Target | Measurement Point | Workload / Condition | Validation Method | Environment | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| NFR-PERF-001 | Extraction time | ≤30 s | Upload completion → entity results available | Typical 10-page document | Automated timing test (existing `tests/test_extraction.py:474-489`, re-run in container) | Container on a clean Docker host | Architect / QA | Confirmed (§5) |
| NFR-START-001 | Time from start command to ready page/health | Recommended: ≤2 min first start (model fetch), ≤30 s warm start | `docker compose up -d` → `/health` ready and `/` returns 200 | Clean machine with Docker; uncached model on first start (DEC-004 confirms first-start download) | Timed smoke test | Clean Docker host | Product Owner / DevOps | Recommended — source says only "one command ... page loads" (§7.1); number to be confirmed at the Analysis/Design gate |
| NFR-AVAIL-001 | Health readiness correctness | Not-ready while model loading or failed; ready only when requests can be accepted | `/health` response and status code | Startup, model-load failure, normal running | Probe during startup and with forced model-load failure | Container | Architect / QA | Confirmed (§4.1.6) |
| NFR-DUR-001 | Data durability across restart | Documents, entities and corrections retained after stop/start | Page and API after restart | One stop/start cycle | RS-004 | Container with named volume | DevOps | Confirmed (§4.1.3, §7.4) |
| NFR-RELI-001 | Clean stop | One stop command; no orphaned processes or lost WAL data | Process list and DB after stop | Normal shutdown | Stop command; reopen DB | Container | DevOps | Confirmed (§4.1.1, §4.1.3) |
| NFR-PORT-001 | Portability | Starts on any machine that has Docker | Start command on each host | Fresh host, no Python/Node/model installed manually | Smoke test on a second machine | Clean Docker host | DevOps | Confirmed (§2.1) |
| NFR-CONFIG-001 | Env configurability | All documented env overrides take effect; defaults work with none set | Running settings vs env values | Port, DB path, upload dir, model cache dir, test users | Env override tests | Container | Architect | Confirmed (§4.1.5) |
| NFR-OBS-001 | Structured operation logs | JSON logs for upload, extraction start/end/error, corrections | Container stdout | Normal operations and denial paths | Log review | Container | DevOps | Mandated (`AGENTS.md:131`) |
| NFR-SCALE-001 | Concurrent users / tenants | Not stated | — | — | — | — | Product Owner | Open – Non-blocking |
| NFR-I18N-001 | Internationalisation | Not stated | — | — | — | — | Product Owner | Open – Non-blocking (silence is a gap, not "none") |
| NFR-RESOURCE-001 | Image size / memory / CPU limits | Not stated; existing model cache is ~440 MB | Image size, container limits | Build and run | Measurement at build/run | Docker host | DevOps | Open – Non-blocking |
| NFR-BUDGET-001 | Cost / budget shape | No fixed budget or deadline constrains this increment | — | — | — | — | Product Owner | Confirmed (human answer 2026-11-30, Q5) |

## Architecture-Driving Requirements and Constraints

- **One stack, one command** — the API, model, data store and page must start and stop together with one command each; this drives image composition and process supervision. §4.1.1. Status: Confirmed.
- **Existing stack is fixed for this increment** — Python/FastAPI/Uvicorn, SQLite WAL, `transformers` with `dslim/bert-base-NER`, PyMuPDF, and the current Pydantic schemas are implemented and must not be swapped (§5; `AGENTS.md` tech table). Status: Mandated (existing implementation + §5).
- **Three stateful paths drive volumes** — `data/entities.db` (+ WAL/SHM), `data/uploads/`, and the model cache `models/`. Data and uploads must persist; model weights must not re-download. §4.1.3–§4.1.4. Status: Confirmed.
- **Configuration is currently JSON-only** — the requirement for env-based config with defaults (§4.1.5) is a real code gap: `app/config.py:53-86` reads only `config.json`. The implementation must keep working defaults while allowing env overrides; backward compatibility with `config.json` is not stated — DEC-008. Status: Confirmed requirement / open implementation decision.
- **Readiness must include the model** — eager startup loading exists (`main.py:49-68`) but health is unconditional (`main.py:92-95`). Readiness semantics and probe mechanism are open (DEC-009). Status: Confirmed requirement.
- **No new business rules and a stable API contract** — the page must work through existing behaviour; any new endpoint exists only to serve the page and must paginate if it returns a collection (§4.2.4, §5, `AGENTS.md:132`). Status: Confirmed.
- **Two-capability ceiling** — shapes decomposition; Docker packaging and the single page are the two capabilities implied by §5. Status: Confirmed.
- **Governance requires a new ADR** — Docker reverses `docs/adrs/003-...` and `AGENTS.md:115`; `boundary-decision-requires-adr` applies to this topology and persistence change. Status: Mandated; DEC-010.
- **Model delivery is decided** — internet is available on first start, so weights are downloaded once into the persistent volume and reused; no re-download on restart. Mechanism (cache mount vs image layer for fallback) remains an Architect/DevOps implementation detail. Status: Confirmed (DEC-004, human answer 2026-11-30).
- **Stub auth + tenant isolation must survive containerisation** — bounded to local/demo machines; no HTTPS or real auth required for this increment. Status: Confirmed requirement and confirmed exposure boundary (DEC-002).
- **Performance target survives packaging** — ≤30 s remains the acceptance bar inside the container, not on the host. Status: Confirmed.

## Technology Constraints, Preferences and Open Selections

`Tech Status` uses its own five-value vocabulary and is not the global Decision classification.

| Area | Item | Tech Status | Driver / Rationale | Decision Owner |
| --- | --- | --- | --- | --- |
| Backend | Python 3.11+, FastAPI, Uvicorn | Existing constraint | Implemented in `main.py` + `app/`; §5 forbids changing the API contract | Architect |
| Data stores | SQLite (WAL mode), file-backed | Existing constraint | `app/database/connection.py:24-35`; no external DB permitted by base constraints | Architect |
| Model | `dslim/bert-base-NER`, used as-is | Mandated | §5; original BRD §2; used without fine-tuning | Architect |
| Model runtime | Hugging Face `transformers` | Existing constraint | `main.py:49-62`; `requirements.txt:3` | Architect |
| Frontend | Single static HTML page with vanilla JS, no framework | Mandated | §5: "single static page or minimal front end. No UI framework migration" | Architect / UX |
| Integration | Existing REST API with `X-Tenant-ID` / `X-Username` stub auth | Existing constraint | `app/api/*`, `app/middleware/auth.py` | Architect |
| Infrastructure | Docker + Docker Compose, one-command up/down | Mandated | §4.1.1–§4.1.2 | DevOps |
| Infrastructure | Container base image / Python variant / CPU-vs-GPU | Open for architecture decision | No constraint in source; affects image size and inference time | Architect |
| Infrastructure | Model weight delivery: download once into the persistent volume | Mandated | §4.1.4 requires no re-download on restart; human answer 2026-11-30 confirms first-start internet access (DEC-004) | Architect / DevOps (mechanism) |
| Infrastructure | Env variable names and encoding of `test_users` | Open for architecture decision | §4.1.5; current config uses a tenant-keyed object (`config.json:8-17`) | Architect |
| Infrastructure | Health probe mechanism (container healthcheck vs compose probe) | Open for architecture decision | §4.1.6 sets readiness semantics only | DevOps |
| Security | Stub auth (header + seeded users), no real auth | Mandated | §4.1.8, §6 | Product Owner / Architect |

## Environment and Infrastructure Requirements

- **Target platform** — any machine that has Docker; no Python, Node or model dependencies installed by hand. §2.1. Status: Confirmed.
- **Development / test environment** — Docker is now available; the earlier no-Docker restriction is lifted for this increment. §4.1.2. Status: Confirmed; whether the QA runner has Docker is unconfirmed — Open – Non-blocking (QA / DevOps).
- **Environment ladder** — no dev/test/staging/production ladder, targets or promotion rules stated; the human bounded the increment to local/demo machines, so no ladder is required here. Status: Confirmed scope (DEC-002); Open – Non-blocking (DevOps) if the stack is later exposed.
- **Persistence** — named volume or mounted folder for DB/uploads; model cache in image or volume. §4.1.3–§4.1.4. Status: Confirmed.
- **Network / exposure** — local/demo machines only; stub sign-in and no HTTPS accepted; no shared or externally reachable host in scope. Human answer 2026-11-30. Status: Confirmed (DEC-002).
- **Host OS / architecture / resources** — not stated; affects torch wheels and the 30 s target. Status: Open – Non-blocking (DevOps).
- **Port binding** — configurable with a working default (currently 8000 in `config.json:2`). Status: Confirmed.
- **Health check** — container-level readiness must reflect model load. §4.1.6. Status: Confirmed.
- **Reset behaviour** — must be documented; destructive vs non-destructive undefined. Status: Open – Non-blocking (DevOps); DEC-007.
- **Infrastructure as code / secrets management** — not in scope; env vars with no committed secrets are the stated mechanism. §4.1.5. Status: Confirmed for this increment.

## Engineering and Quality Requirements

- **Decomposition ceiling** — at most two capabilities. §5. Status: Confirmed.
- **Tests required for behaviour change** — packaging and UI changes must ship tests (`AGENTS.md:130`). Status: Mandated.
- **Existing test estate** — pytest suite covers health/auth, upload validation, documents, extraction (including a ≤30 s timing test), tenant config, corrections and the page shell; it uses a temporary file DB rather than the documented in-memory DB (`tests/conftest.py:25-30`). Status: Confirmed finding.
- **Missing test coverage** — no Docker/Compose, volume, env-override, model-cache, health-readiness or UI-interaction tests exist. Status: Confirmed gap; testing strategy below assigns them.
- **Coding conventions** — PEP 8, type hints, parameterized SQL, structured JSON logs, explicit `tenant_id` filters (`AGENTS.md`). Status: Mandated.
- **ADR** — new/superseding ADR for the Docker deployment topology and persistence change (`AGENTS.md:125`). Status: Mandated.
- **Definition of Ready / Done, coverage thresholds, static analysis** — not stated. Status: Open – Non-blocking (Architect).
- **No UI framework migration or design system** — §5. Status: Confirmed.

## Testing and Acceptance Strategy

- **Acceptance criteria** — §7 gives five checkable scenarios, carried as RS-001…RS-005. Status: Confirmed.
- **Sign-off authority** — the normal IRIS gate approver, confirmed by the human 2026-11-30. Status: Confirmed (DEC-005); no fixed deadline or budget constrains acceptance.
- **Functional tests** — RS-001 (one command + page loads), RS-002 (upload + entities incl. position), RS-003 (correction audit), RS-004 (restart persistence), RS-005 (tenant isolation). Status: Confirmed.
- **Container-specific tests** — recommended: env overrides with and without values; health not-ready during model load and on model failure; no model re-download on second start; volume survives stop/start; one-command stop leaves no processes. Owner: QA / DevOps. Status: Recommended.
- **UI tests** — recommended: interaction tests for the user picker, upload refusals, document status list, type filter, position display and all three review actions. Existing coverage asserts only the page shell (`tests/test_review_api.py:187-198`). Status: Recommended.
- **Performance** — ≤30 s for a 10-page document inside the container (NFR-PERF-001). Status: Confirmed.
- **Security testing** — tenant isolation and no-secrets scan; stub auth unchanged. Status: Confirmed / Mandated.
- **Test environment and data** — Docker-capable host and sample TXT/PDF files, including an oversize file and a second tenant, are not expressly provided. Status: Open – Non-blocking (QA).
- **Accessibility / browser compatibility testing** — no target stated. Status: Open – Non-blocking (Product Owner).

## Delivery, Release and Deployment Requirements

- **Build/start/stop/reset commands** — documented in README; start and stop are one command each (§4.1.1, §4.1.7). Status: Confirmed.
- **Deployment strategy** — manual, on any Docker-equipped machine; no CI/CD, registry, Kubernetes, cloud deployment, HTTPS or reverse proxy (§6). Status: Confirmed (exclusions); no release strategy beyond one-command start stated.
- **Release approval / change management** — normal IRIS gate approval; no fixed deadline or budget (human answer 2026-11-30). Status: Confirmed (DEC-005).
- **Smoke / health checks** — `/health` readiness plus page load; readiness must include model load. Status: Confirmed.
- **Rollback** — not stated. Named volumes make "restore the DB file" and data rollback materially different from a process rollback. Status: Open – Non-blocking (DevOps).
- **Environment promotion** — not applicable; a single local Docker stack is described. Status: Not Applicable.
- **Hypercare / maintenance windows** — not stated. Status: Open – Non-blocking.

## Migration and Rollout Requirements

- **Existing host data** — `data/entities.db` and `data/uploads/` exist in the workspace. The BRD requires persistence across container restarts but does not say whether pre-existing host data must be carried into the volume or may be left behind. Status: Open – Non-blocking (DevOps / Product Owner); DEC-011.
- **Coexistence / parallel run** — not stated; no requirement to run host and container versions side by side. Status: Not Applicable.
- **Cutover / user migration** — no user-facing migration described; test users are seeded from config at startup (`main.py:45-47`). Status: Not Applicable.
- **Point of no return** — mounting or removing a named volume determines whether data is retained or lost; undefined reset semantics (DEC-007). Status: Open – Non-blocking (DevOps).
- **Rollback feasibility** — constrained by the volume-mounted data; a code rollback does not undo data changes. Status: Confirmed constraint.

## Operations and Support Requirements

- **Service / operational owner** — not named for the local/demo stack; assign at handover. Status: Open – Non-blocking (Operations), owner Product Owner.
- **Support model / hours / SLOs** — not stated. Status: Open – Non-blocking.
- **Monitoring** — structured JSON logs already exist; container health check required; no alerting, dashboards or traces specified. Status: Confirmed (logs/health); Open – Non-blocking (alerting).
- **Runbook** — README covers build/start/stop/reset. Status: Confirmed (§4.1.7), pending reset definition (DEC-007).
- **Backup / restore and verification** — volume backup not required by the BRD; earlier deployment plan recommends DB/uploads backups (`docs/design/deployment-plan.md:135-139`). Status: Open – Non-blocking (DevOps).
- **Log retention, secret renewal, patching ownership** — not stated. Status: Open – Non-blocking.
- **On-call / escalation** — not applicable to the confirmed local/demo stack; revisit only if deployment scope changes. Status: Not Applicable for this increment (DEC-002).

## Traceability Matrix

| Requirement ID | Source | Stakeholder / Owner | Acceptance Criterion | Validation Method | Status |
| --- | --- | --- | --- | --- | --- |
| FR-001 | §4.1.1 | Operator | One command starts/stops all parts | RS-001; container smoke | Confirmed |
| FR-002 | §4.1.2 | Operator | Docker packaging accepted despite prior prohibition | ADR decision (DEC-010) | Confirmed |
| FR-003 | §4.1.3 | Tenant User, Operator | Data survives restart | RS-004 | Confirmed |
| FR-004 | §4.1.4 | Operator | No model re-download on restart | Two consecutive starts; cache check | Confirmed |
| FR-005 | §4.1.5 | Operator, Security | Env overrides work; defaults work; no secrets | NFR-CONFIG-001; secret scan | Confirmed |
| FR-006 | §4.1.6 | Operator, QA | Health ready only when model loaded | NFR-AVAIL-001 probe | Confirmed |
| FR-007 | §4.1.7 | Operator | README has build/start/stop/reset | README review (DEC-007) | Confirmed |
| FR-008 | §4.1.8 | Tenant User, Security | Existing isolation/auth/upload tests pass in container | Existing pytest suite in container; RS-005 | Confirmed |
| FR-009 | §4.2.1 | Tenant User | One page, no extra screens/routing | Page review; RS-001 | Confirmed |
| FR-010 | §4.2.2; human answer 2026-11-30 | Tenant User | Picker selects test user; tenant/role change identity; upload/review still work | UI interaction test | Confirmed |
| FR-011 | §4.2.3 | Tenant User | Refusal messages shown | UI test with oversize/wrong format | Confirmed |
| FR-012 | §4.2.3 | Tenant User | Tenant's documents with status listed | RS-002 | Confirmed |
| FR-013 | §4.2.3 | Tenant User | Text/type/confidence/position, filter, three actions | RS-002, RS-003 | Confirmed |
| FR-014 | §4.2.4 | Tenant User, Security | Only current tenant's data visible | RS-005 | Confirmed |
| FR-015 | §4.2.5, §5 | UX | Minimal page, no design contract | Run config UI Design = no | Confirmed |
| FR-016 | §5 | Architect | ≤2 capabilities | Decomposition review | Confirmed |
| FR-017 | §5 | Architect, Developer | Model/data model/API unchanged except for page | Diff against base service | Confirmed |
| FR-018 | §5 | Tenant User, QA | ≤30 s in container | NFR-PERF-001 | Confirmed |
| RS-001…RS-005 | §7 | Product Owner / IRIS gate approver | Each success criterion observable | QA suite | Confirmed criteria; sign-off route Confirmed (DEC-005) |

## Decision Register

| ID | Decision Required | Context and Constraints | Options | Recommendation | Owner | Decision Deadline | Status | Downstream Impact |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| DEC-001 | How to treat the UI that already exists (`static/index.html:1-241`) | BRD §1 says the first release had no UI; code serves a working page with upload/documents/review. §4.2 asks for that page. | (a) Adapt it, closing the position and test-user-picker gaps; (b) replace it with a new page; (c) declare the UI ask already met and change only what §7 needs | **(a) chosen by the human 2026-11-30** — improve the existing page: add entity position and a proper test-user picker, keep working upload/review behaviour | Product Owner / Architect | Answered 2026-11-30 | **Confirmed** | UX, Development, Decomposition proceed on adapt-not-replace |
| DEC-002 | Deployment context and network exposure of the stack | §4.1.2 says any machine with Docker; §6 excludes HTTPS and real auth; stub auth is header-only | (a) Local/demo only; (b) shared internal host with access controls; (c) externally reachable (would change out-of-scope items) | **(a) chosen by the human 2026-11-30** — local/demo machines only; stub sign-in and no HTTPS accepted | Product Owner / DevOps | Answered 2026-11-30 | **Confirmed** | Security, DevOps, Operations scope bounded to local/demo |
| DEC-003 | Data classification and personal-data exposure | Contracts/letters/reports and extracted names; no classification in BRD; earlier baseline left SEC-004/005 open | (a) Demo/synthetic data only; (b) confidential/PII with defined handling; (c) regulated data requiring formal assessment | **(a) chosen by the human 2026-11-30 as interim** — demo/synthetic only for this increment; formal classification explicitly still outstanding and owned | Product Owner / Security | Answered 2026-11-30; classification before any non-demo data | **Confirmed (interim)** | Security, QA, Data proceed on demo scope; classification tracked as ASM-009 |
| DEC-004 | Model weight delivery: bake into image vs download once and cache in volume | §4.1.4 requires no re-download on restart; `models/` is ~440 MB; first-start connectivity confirmed available by human | (a) Download first start into volume; (b) bake into image; (c) support both | **(a) chosen by the human 2026-11-30** — download once into the persistent volume, reuse on restart | Architect / DevOps | Answered 2026-11-30 | **Confirmed** | Architecture, DevOps, NFR-START-001 (slower first start accepted) |
| DEC-005 | Acceptance authority and any deadline/budget limiting scope | No approver, date or budget stated in source | (a) IRIS gate approver, no fixed constraint; (b) named approver and/or fixed date/budget | **(a) chosen by the human 2026-11-30** — normal IRIS gate approval, no fixed deadline or budget | Product Owner / IRIS gate approver | Answered 2026-11-30 | **Confirmed** | QA acceptance and planning proceed |
| DEC-006 | Test-user picker mechanism | No user/tenant enumeration route exists; test users become env-configurable; §5 allows API change only to serve the page; collection routes must paginate. Human confirmed a proper picker is required (DEC-001). | (a) Add a paginated users/tenants route; (b) render the picker from server config at page load; (c) free-text inputs — no longer an option | (a) or (b); do not hardcode seeded users when env config applies | Architect | Design | Open – Non-blocking | Development, Security |
| DEC-007 | Meaning of "reset" in the README | §4.1.7 requires reset; named volume may hold all documents | (a) Document two commands — container-only down (non-destructive) and explicit volume removal (destructive); (b) single destructive reset | (a) | DevOps | Before README is written (Build) | Open – Non-blocking | DevOps, Operations, Data |
| DEC-008 | Env variable names and `test_users` encoding; keep `config.json` support? | §4.1.5; deployed plan names env vars no code reads (`docs/design/deployment-plan.md:83`); config uses tenant-keyed object | (a) Adopt the documented names + JSON-encoded test users, keep config.json as defaults; (b) new names; (c) env only | (a) — preserves existing behaviour while meeting §4.1.5 | Architect | Design | Open – Non-blocking | Architecture, Development, Operations |
| DEC-009 | Health readiness mechanism and threshold | `/health` is unconditional today; model load is eager; §4.1.6 sets semantics only | (a) Make `/health` reflect pipeline readiness with 503 until ready; (b) separate ready/live probes | (a) — minimal change, one probe | Architect / DevOps | Design | Open – Non-blocking | Development, DevOps, QA |
| DEC-010 | Supersede ADR-003 and update AGENTS.md no-Docker constraint | `AGENTS.md:115`, ADR-003 prohibit Docker; BRD §4.1.2 lifts it; governance requires an ADR for topology/persistence change | (a) New ADR superseding ADR-003; (b) amend ADR-003 in place | (a) — preserves decision history | Architect | Design | Mandated (Open until written) | Architecture, Governance |
| DEC-011 | Migrate existing host `data/entities.db` / `data/uploads/` into the container volume? | Data exists locally; no requirement states migration or disposal | (a) Leave host data in place; (b) document an opt-in copy into the volume; (c) require migration | (b) — opt-in, non-destructive | DevOps / Product Owner | Before rollout | Open – Non-blocking | DevOps, Data, Operations |
| DEC-012 | Container base image and CPU/GPU runtime | No constraint; affects image size, portability and 30 s target | (a) Official CPU Python slim image; (b) GPU-capable image; (c) minimal Python image | (a) unless hardware requires GPU | Architect | Design | Open – Non-blocking | Architecture, DevOps |

## Assumption Register

These are temporary and must not be promoted to Confirmed by later stages.

| ID | Assumption | Reason | Validation Owner | Validation Deadline | Impact if Incorrect |
| --- | --- | --- | --- | --- | --- |
| ASM-001 | A machine with Docker has sufficient CPU/RAM to load the model and meet ≤30 s | Source sets the timing target but gives no hardware | DevOps | Before build | Extraction target missed; image/runtime choice changes |
| ASM-002 | Docker Engine and Compose are available on every target machine | §2.1 "any machine that has Docker" | DevOps | Before build | One-command objective fails on some machines |
| ASM-003 | The existing page's three in-page views satisfy "no separate screens, routing or navigation" | `static/index.html:40-44` switches views in-page, no URL routing; human chose to improve rather than replace the page (DEC-001) | UX / Product Owner | Before UX work | Additional navigation change would widen UI scope |
| ASM-004 | Env-provided test users remain stub identities only, with no real credentials | §6 excludes real auth; §4.1.5 says no secrets committed | Security | Before build | Secret-handling controls would enter scope |
| ASM-005 | The existing host data is demo data and need not be migrated automatically | No deployment records exist; prior QA was build-only | DevOps / Product Owner | Before rollout (DEC-011) | Real user data stranded outside the volume |
| ASM-006 | A ~440 MB model cache in an image or volume is acceptable | `docs/design/deployment-plan.md:132` | Architect | Design | Image-size or startup-time target needs revisiting |
| ASM-007 | A typical 10-page document remains ~50–100 KB of text, as inherited from the base baseline | Prior baseline ASM-006 | Architect / QA | Before performance test | 30 s target may be unachievable |
| ASM-009 | No regulated or personal data is used in this increment; demo/synthetic data only is an interim scope decision, not a completed classification | Human answer 2026-11-30 (DEC-003) explicitly leaves classification outstanding | Product Owner / Security | Before any non-demo data is used | Controls, retention and approvals would need revisiting; security workstream reopens |

## Dependency Register

| ID | Dependency | Type | Owner | Needed By | Status | Impact if Unavailable |
| --- | --- | --- | --- | --- | --- | --- |
| DEP-001 | Docker Engine + Compose on target machines | Platform | DevOps | Build and rollout | Confirmed need; version unknown | Cannot meet one-command objective |
| DEP-002 | `dslim/bert-base-NER` from Hugging Face Hub on first start, then cached in the persistent volume | External third-party | Hugging Face | First start | Confirmed; internet availability confirmed by human 2026-11-30 (DEC-004) | No extraction if Hub unavailable; offline fallback would change DEC-004 |
| DEP-003 | Python/torch/transformers wheels for the host architecture | External third-party | Architect / DevOps | Image build | Assumed | Image build fails or inference too slow |
| DEP-004 | Named volume or mounted folder on the host | Platform | DevOps | Rollout | Confirmed | Data lost on restart (FR-003) |
| DEP-005 | Existing API routes and response fields remain stable | Internal | Architect / Developer | UI adaptation | Confirmed | UI rework; FR-017 breached |
| DEP-006 | Sample TXT/PDF documents, including oversize and second-tenant data | Test data | QA | Testing | Open – Non-blocking | Acceptance scenarios not executable |
| DEP-007 | Superseding ADR for Docker topology | Governance | Architect | Design | Mandated | Governance gate fails |
| DEP-008 | A Docker-capable QA target | Environment | DevOps / QA | QA execution | Open – Non-blocking | Container scenarios cannot be executed |

## Risk Register

| ID | Risk | Likelihood | Impact | Mitigation | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- |
| RSK-001 | Docker packaging contradicts AGENTS.md/ADR-003; governance gate rejects the work | High | High | New ADR and AGENTS.md update before design (DEC-010) | Architect | Open |
| RSK-002 | Health reports ready while the model failed to load, so uploads fail silently | Medium | High | Readiness probe that includes model state (NFR-AVAIL-001) | Architect / QA | Open |
| RSK-003 | "Reset" or volume removal deletes tenant documents and corrections | Medium | Critical | Document destructive command explicitly; back up volume (DEC-007) | DevOps | Open |
| RSK-004 | Model re-downloaded on every restart, breaking offline starts and startup target | Low | High | Download once into the persistent volume per human decision DEC-004; verify with a two-start test | DevOps | Mitigated (decision made; verification pending) |
| RSK-005 | Env configuration is assumed to work, but `app/config.py` reads only JSON | High | Medium | Implement and test every documented env override (NFR-CONFIG-001) | Developer / QA | Open |
| RSK-006 | UI scope misunderstood: a second page is built while one already exists | Low | Medium | Human decision DEC-001: improve the existing page; recorded in FR-010 and Scope | Product Owner / Architect | Mitigated (decision made) |
| RSK-007 | Large image and slow first start on a clean machine | Medium | Medium | Human accepted first-start download (DEC-004); measure NFR-START-001; choose base image (DEC-012) | DevOps | Open |
| RSK-008 | Stub-authenticated stack exposed where others can reach it | Low | High | Human bounded the stack to local/demo machines (DEC-002); no HTTPS by design | Security / DevOps | Mitigated (scope bounded) |
| RSK-009 | A new user-enumeration endpoint breaks pagination or tenant-isolation rules | Low | High | Paginate and filter by tenant; keep DEC-006 within FR-017 | Architect / QA | Open |
| RSK-010 | Pre-existing host data stranded when the stack moves to a volume | Low | Medium | Decide DEC-011; opt-in copy | DevOps | Open |

## Open Questions

All five questions previously put to the human were answered on 2026-11-30 and are recorded as DEC-001 through DEC-005 (Confirmed). No further human-only question is blocking.

### Blocking

**None.** The five human-only items are resolved; all remaining gaps are implementation decisions or follow-ups with named owners and target stages.

### Non-blocking

1. **Meaning of "reset"** — DEC-007; owner DevOps; target Build (README).
2. **Test-user picker mechanism** — DEC-006; owner Architect; target Design.
3. **Env variable names and `test_users` encoding; keep `config.json`** — DEC-008; owner Architect; target Design.
4. **Health probe mechanism/threshold** — DEC-009; owner DevOps; target Design.
5. **Superseding ADR and AGENTS.md update** — DEC-010; owner Architect; target Design (mandated work; no new human choice).
6. **Base image / CPU-vs-GPU** — DEC-012; owner Architect; target Design.
7. **Migrate existing host data into the volume** — DEC-011; owner DevOps / Product Owner; target Rollout.
8. **Formal data classification** — DEC-003 follow-up / ASM-009 / SEC-004; owner Product Owner / Security; due before any non-demo data is used.
9. **Docker-capable QA target and test documents** — owner QA / DevOps; target Test preparation.
10. **Accessibility target, browsers and devices** — owner Product Owner; target UX/QA.
11. **Backup/restore, SLOs, service owner, monitoring beyond logs** — owner Operations / DevOps; target Operations handover.
12. **NFR-START-001 startup-time target** — the ≤2 min first-start / ≤30 s warm-start figures remain a recommendation, not a source value; owner Product Owner; confirm at the Analysis or Design gate.
13. **Internationalisation and resource limits** — owner Product Owner / DevOps; target Design. Budget shape is confirmed as unconstrained (DEC-005).

## Readiness Assessment

**Overall rating: Ready for Architecture.** Every item that only a human could settle is now confirmed and recorded, the architecture-driving constraints (preserved stack, stateful paths, first-start model download, readiness semantics, local/demo boundary, two-capability ceiling) are clear, and each remaining gap is a non-blocking decision or follow-up with a named owner. The rating assumes the Architect treats DEC-001 as fixed — the existing page is improved, not rebuilt.

| Workstream | Ready / Conditional / Blocked | Evidence | Remaining gap | Owner |
| --- | --- | --- | --- | --- |
| Product / Business | Ready | §1–§2, §5, §7; DEC-001/005 answers; five success criteria | None blocking; startup-time recommendation to confirm | Product Owner |
| UX | Conditional | FR-009–FR-015, RS-002/RS-003, DEC-001 (improve existing page) | Picker mechanism (DEC-006); accessibility target | Product Owner / UX / Architect |
| Architecture | Ready | Architecture drivers, tech table, three stateful paths, DEC-004, ADR requirement | Implementation decisions DEC-006/008/009/012 are owned and non-blocking | Architect |
| Data | Conditional | SQLite/uploads/model paths, unchanged data model, demo/synthetic scope | Formal classification follow-up (ASM-009); host-data migration (DEC-011); reset semantics (DEC-007) | Security / DevOps |
| Security | Conditional | SEC-001/002/003/005/006 confirmed; local/demo boundary; demo data scope | Formal classification before real data; hardening items SEC-007…SEC-010 | Security / Product Owner |
| Development | Conditional | 18 FRs, 10 BRs, existing API/UI evidence, DEC-001 | Env-config gap in `app/config.py`; picker/position changes; all owned | Architect / Developer |
| QA | Conditional | RS-001…RS-005, NFR-PERF-001, NFR-AVAIL-001; sign-off route confirmed | Docker-capable target and test data; startup-time target to confirm | QA / Product Owner / DevOps |
| Infrastructure / DevOps | Conditional | Compose objective, volumes, env config, health, one-command stop, DEC-002/004 | Base image, probes, reset, model cache mechanism (DEC-007/009/012) | DevOps / Architect |
| Migration | Conditional | No parallel-run requirement; data rollback limited by volume | Whether host data must be carried into the volume (DEC-011) | DevOps / Product Owner |
| Operations | Conditional | README requirement, structured logs, health requirement, local/demo scope | Service owner, support model and monitoring beyond logs | Product Owner / Operations |

## Delivery Workstreams and Todo List

High-level only; capability and task breakdown belongs to the Architect and Developer.

- **Business analysis** — human answers DEC-001…DEC-005 incorporated; confirm the startup-time recommendation; confirm acceptance criteria RS-001…RS-005.
- **UX** — improve the existing page (DEC-001): specify the test-user picker and the entity position display within the current three views; set the accessibility baseline if any.
- **Architecture** — write the superseding ADR; resolve DEC-006, DEC-008, DEC-009, DEC-012; define readiness semantics and the volume contract; treat model download-on-first-start as fixed (DEC-004); keep the two-capability ceiling.
- **Security** — work to the confirmed local/demo and demo-data boundaries (DEC-002/003); review stub-auth exposure, no-secrets config, volume permissions and model-source integrity; schedule formal classification before real data.
- **Data** — confirm what the persistent volume contains; decide host-data migration; define backup if required.
- **Development** — implement env-based config with defaults; readiness-aware health; container packaging; adapt the page (position, user picker) without new business rules; ship tests.
- **Testing** — execute RS-001…RS-005 in the container; add env/volume/health/UI-interaction and timing tests.
- **DevOps** — define Compose stack, volumes, base image and model delivery; document build/start/stop/reset including destructive effects; prepare a Docker-capable QA target.
- **Migration** — decide and, if required, perform opt-in copy of existing host data; verify rollback limitations.
- **Operations** — name the service owner and support expectations; define monitoring/backup if the deployment context requires it.

## Handoff Contract

- **Product / BA** — 18 functional requirements, 10 business rules, 5 reference scenarios, 6 journeys, scope and acceptance criteria; DEC-001…DEC-005 are human-confirmed and must not be reopened by later stages.
- **UX** — one-page constraint, personas (Tenant Admin, Tenant User, machine operator), journeys J1–J5, FR-009–FR-015, the existing page's two gaps, and DEC-001 (improve, do not replace).
- **Architect** — architecture drivers, preserved stack, three stateful paths, env-config and readiness gaps, two-capability ceiling, ADR requirement, technology table with open selections, confirmed DEC-004 and open DEC-006/008/009/010/012.
- **Security** — SEC-001…SEC-010, confirmed local/demo boundary and interim demo-data scope, stub-auth and isolation preservation, no-secrets constraint, open hardening items and the classification follow-up (ASM-009).
- **Developer** — confirmed behaviour from FR/BR and the current code evidence, unchanged API/data model, env-override and readiness gaps, DEC-001 scope, engineering rules from AGENTS.md, tests-required-for-behaviour-change.
- **QA** — RS-001…RS-005 with acceptance criteria, NFR-PERF-001, NFR-AVAIL-001, NFR-DUR-001, recommended container and UI tests, and the confirmed IRIS gate sign-off route (DEC-005).
- **DevOps** — Docker Compose objective, volume and confirmed first-start-download model delivery, env config, health/readiness, README scope, DEC-002 and DEC-007/011/012, rollback limitation from the named volume.
- **Operations** — README runbook scope, structured logs, health check, unresolved owner/support/SLO/backup items.

