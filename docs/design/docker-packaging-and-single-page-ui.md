# Docker Packaging and Single-Page UI — Technical Design

## Overview

This increment packages the already-built and QA'd multi-tenant entity extraction service as a single Docker Compose stack and closes the two gaps in the browser page that already exists. One documented command brings up the API, the pre-trained NER model, the SQLite store and the page; the data and model cache live in named volumes so a restart neither loses work nor re-downloads weights. The page is improved in place: the free-text tenant/username boxes become a picker backed by a new paginated user-list endpoint, and the entity review table gains the position the API already returns.

The stack remains a modular monolith on one process, bounded to local/demo machines with the existing stub header auth and no HTTPS. Nothing in the model, data model, business rules or existing API responses changes. Four previously open architecture selections are settled here: CPU-only slim base image, a paginated user-list endpoint, published environment-variable names with JSON-encoded `TEST_USERS` and `config.json` defaults, and a single readiness-aware `/health` probe. They were settled for this same BRD in the sibling run's Design-direction step and are recorded in the Accepted ADRs 004 (base image), 007 (user-list endpoint), 006 (env names/encoding) and 005 (health probe) respectively; this run adopts those Accepted ADRs as its baseline and does not reopen them. This run's own human answered DEC-001…DEC-005 on 2026-11-30, and those answers are reconciled explicitly below.

## Background / Context

The base service was built and QA'd in the earlier run (`simple-multi-tenant-entity-extraction-service-20261127`), with a build-only QA verdict and no deployment. Its approved requirement and design live at `docs/requirement/simple-multi-tenant-entity-extraction-service.md` and `docs/design/simple-multi-tenant-entity-extraction-service.md`; its decisions are ADR-001 (FastAPI backend), ADR-002 (Hugging Face Transformers runtime) and ADR-003 (single process, local host, explicitly no Docker). Openspec capability specs exist under `openspec/specs/`, with archived change packages under `openspec/changes/archive/`. There are no C4 diagram files and no standalone NFR document; the prior NFR table is in the earlier design document.

The approved authority for **this run** is `docs/requirement/containerise-the-entity-extraction-service-and-add-one-ui-screen.md` (v1.1, Analysis gate approved 2026-11-30). The sibling baseline at `docs/requirement/docker-packaging-and-single-page-ui.md` is retained for cross-reference and its FR/BR/RS/DEC/ASM/DEP/RSK identifiers were deliberately preserved in this run's requirement, so this design and `docs/decomposition/01-docker-packaging-and-single-page-ui.md` keep their references. No human answer was inherited from the sibling run. This run's requirement confirms, from its own human on 2026-11-30, DEC-001 (improve the existing page — add entity position and a proper test-user picker, keep working upload and review), DEC-002 (local/demo machines only; stub sign-in and no HTTPS accepted, no extra controls needed), DEC-003 (demo/synthetic data only for this increment, formal classification still owed), DEC-004 (internet available on first start; weights downloaded once into the persistent volume and reused, slower first start accepted), DEC-005 (normal IRIS gate approval, no fixed date or budget), and a ceiling of two capabilities. It lifts the no-Docker restriction and mandates a superseding ADR.

The InCode baseline (vendored at `/home/miria/Documents/Iris/ai_native_development_platform/incode-opencode/governance/baseline-policy.json`) makes `boundary-decision-requires-adr` non-overridable for deployment-topology and persistence changes. Its `threat-model-required-for-new-external-boundaries` and `identity-provider-public-registration-requires-review` rules are conditional here: this stack introduces no public API, webhook, external IdP or self-service signup, and the Compose host mapping is pinned to loopback (§A), so no STRIDE artifact is required while DEC-002 holds. `customers/active.json` names no customer, so no overlay modifies the baseline. A fresh architecture-analyst pass for this run returned **HITL Assessment: Required: no**: the contradiction between the approved requirement and ADR-003/AGENTS.md is resolved by the documented DEC-010 direction (supersede ADR-003 with ADR-004 and lift the stale text), not by an unresolved ambiguity. It also confirmed ADR-003 is explicitly Superseded by ADR-004 and ADR-004/005/006/007 are Accepted, so decision history is intact and no renumbering is needed.

`## Codebase Discovery Findings` records what the implemented code actually does. It was re-verified for this run by a read-only `codebase-discovery` pass over the live workspace; the design below is written against those findings, not against the stale documentation described in them.

## Codebase Discovery Findings

Findings below were independently re-traced against the live workspace for this run (`Codebase: existing`) and agree with the "Current State" evidence in this run's approved requirement. They are the authority for how the service behaves today; no design below assumes behaviour the code does not have.

**1. The page exists and is served today.** `static/index.html:1-241` is a self-contained page (inline CSS `:7-27`, markup `:29-82`, vanilla JS `:84-239`). `main.py:110-112` serves it at `/` via `FileResponse(Path("static") / "index.html")`; `main.py:120-123` mounts `/static` conditionally on `Path("static").exists()`. Both paths are CWD-relative. `app/middleware/auth.py:27-34` exempts `/health`, `/` and `/static/`. Tenant and username are **free-text inputs** defaulting to `tenantA` / `adminA` (`static/index.html:33-38`), not a picker. Three in-page views are toggled by navigation buttons (`static/index.html:40-44`, `:85`, `:94-103`); there is no URL routing.

**2. The page already calls every API it needs.** A single `api()` helper adds `X-Tenant-ID` and `X-Username` from the two inputs (`static/index.html:87-92`, `:115-124`) and surfaces API `detail` messages on refusal (`:119-122`, `:109-113`). It calls `POST /api/documents/upload` (`:126-140`), `GET /api/documents?limit=50` (`:148`), `GET /api/documents/{id}` (`:162`), `GET /api/entities[?type=&limit=50]` (`:185-197`) and `PATCH /api/entities/{id}/review` (`:219-231`). Server-side refusals originate at `app/api/documents.py:39-48` (filename), `:55-60` (size), `:71-75` (PDF without text layer).

**3. Two real UI gaps.** The review table header is Text | Type | Confidence | Review and rows render only `matched_text`, `entity_type` and `confidence` (`static/index.html:77-80`, `:199-205`); position is **absent** although `app/services/entity.py:19-22`, `:89-94` already returns `start_position`/`end_position`. Corrected values are entered with `window.prompt` (`static/index.html:221-225`). No route enumerates tenants or users: the complete route list is `GET /health` (`main.py:93`), `GET /` (`main.py:110`), `/static` (`main.py:123`), `GET/PUT /api/tenants/config` (`app/api/tenants.py:33,45`), `POST /api/documents/upload` (`app/api/documents.py:24`), `GET /api/documents` and `GET /api/documents/{id}` (`:116,138`), `GET /api/entities`, `PATCH /api/entities/{id}/review`, `GET /api/entities/{id}/corrections` (`app/api/entities.py:40,55,87`), plus FastAPI's `/docs`, `/redoc`, `/openapi.json`. `GET /api/tenants/config` returns only the caller's entity types.

**4. Configuration is JSON-only.** `app/config.py` declares `REQUIRED_KEYS` (`:10-17`) and `DEFAULTS` (`:19-27`: port 8000, `data/entities.db`, `data/uploads`, 10 MB, `dslim/bert-base-NER`, `models`, `test_users={}`). `load_config()` (`:53-86`) requires the file to exist, rejects missing keys with `SystemExit`, and returns `Settings(data)`. `parse_args()` supplies only `--config`, default `config.json` (`:89-97`). `main()` calls `load_config(args.config)` at `main.py:130-131`, stores settings on `app.state` (`:138`) and wires them into auth (`:145`) and tenant seeding (`:141-142`). **No `os.environ` / `getenv` read exists under `app/`** — the docstrings at `app/config.py:1,56` claim env fallback that is not implemented. `config.json:1-18` holds `test_users` as a tenant-keyed object: `tenantA` → `adminA`(admin), `userA`(user); `tenantB` → `adminB`(admin), `userB`(user).

**5. Health is unconditional and model load failure is swallowed.** The lifespan (`main.py:30-82`) initializes the pool (`:37-39`), schema (`:41-43`), tenants (`:45-47`), then eagerly builds `transformers.pipeline("ner", model=settings.model_name, model_kwargs={"cache_dir": settings.model_cache_dir}, aggregation_strategy="simple")` (`:49-62`). On failure it logs, leaves `ner_pipeline = None`, and still starts (`:63-68`); the queue reads pipeline state via `lambda: getattr(app.state, "ner_pipeline", None)` (`main.py:115-118`), and extraction then raises `RuntimeError("NER pipeline unavailable")` (`app/services/extraction.py:256-257`). `GET /health` is a two-line handler returning exactly `{"status": "ok"}` with 200 (`main.py:92-95`) even when the model failed. It is unauthenticated and not logged.

**6. Isolation is real but not via the documented wrapper.** `tenant_id` comes from request state (`app/api/deps.py:7-12`) and is bound as a parameter in every service query (`app/services/document.py:39-52,90-101`; `app/services/entity.py:73-88,99-102,114-125,142-174`; `app/services/extraction.py:139-142,178-204,228-231`; `app/services/tenant.py:20-31,60-67,91-102`). `app/middleware/isolation.py:15-83` is **never imported by application code** (only `tests/test_isolation.py:6,159`). Auth builds allowed tenants from `settings.test_users.keys()` (`app/middleware/auth.py:20-24`), rejects missing/unknown tenant and empty user lists (`:36-65`), but an unknown or absent `X-Username` silently falls back to the tenant's first configured user (`:70-82`).

**7. Stateful paths and packaging facts.** The DB path is settings-driven (`main.py:38`); the pool creates its parent directory and every connection sets `PRAGMA journal_mode=WAL` and `foreign_keys=ON` (`app/database/connection.py:13-35`), so `-wal`/`-shm` siblings appear while in use. `schema_exists()` hardcodes `Path("data/entities.db")` regardless of settings (`app/database/schema.py:112-115`). Uploads go to `Path(settings.upload_dir) / tenant_id / filename` with the **original filename unmodified** and no sanitisation (`app/services/document.py:38-44`). The model cache is `settings.model_cache_dir` (`main.py:54-61`), and a cache tree already exists under `models/` (`models/CACHEDIR.TAG`, `models/models--dslim--bert-base-NER/`). `static/`, `config.json` and the relative `data/*`/`models` defaults are all resolved from the working directory. `start.sh:1-2` is `exec python main.py "$@"`; dependencies are pinned in `requirements.txt:1-10`. **No `Dockerfile`, `docker-compose.yml`, `.dockerignore` or README exists.** `data/` holds untracked host state (`data/entities.db`, `data/uploads/tenantA/` with nine files, `data/uploads/tenantB/docB.txt`) and is gitignored (`.gitignore:17-18`).

**8. Tests and their boundaries.** `tests/test_main.py:13-173` asserts `/health` 200/`ok`, 401 denials, config values and JSON log shape; `tests/test_review_api.py:187-198` asserts only the page shell (three view IDs, API paths, header name); `tests/test_extraction.py:403-489` exercises the lifespan with a fake pipeline and times a 75,000-character document at ≤30 s; `tests/test_isolation.py:16-166` tests the unused wrapper while API-level cross-tenant denials are in `tests/test_documents.py:95-124` and `tests/test_review_api.py:103-124,167-184`; upload refusals are in `tests/test_upload.py:45-196`. `tests/conftest.py:25-30` uses a temporary file DB, not the documented in-memory DB. **No test references Docker/Compose, volumes, env overrides, model-cache behaviour, health readiness during load/failure, or UI interaction.**

**9. Code contradicts existing docs.** `docs/design/deployment-plan.md:106` expects `{"status":"healthy"}` (code returns `ok`), `:107` says the first request loads the model (code loads at startup), `:83` promises env vars (none are read), and `:73-77` shows a flat `test_users` array (code uses a tenant-keyed object). The earlier design and decomposition describe the isolation wrapper as enforced. `AGENTS.md:17,115` and ADR-003 (`:15,40-42`) prohibit Docker. The page gaps at `:33-38` and `:77-80,199-205` contradict FR-010 and FR-013 of this increment.

## Goals

- Start and stop the entire service with one documented command each, on any machine with Docker, with no manual Python/Node/model installation (FR-001, NFR-PORT-001).
- Keep documents, entities, corrections and uploads across a restart, and avoid re-downloading model weights on warm starts (FR-003, FR-004, NFR-DUR-001).
- Configure port, data locations and test users through environment variables with working defaults, with no committed secrets (FR-005, NFR-CONFIG-001).
- Report healthy only when the model is loaded and requests can be served (FR-006, NFR-AVAIL-001).
- Give the existing page a proper test-user picker and show entity position, while preserving working upload/documents/review behaviour and tenant isolation (FR-009–FR-014, DEC-001).
- Keep the model, data model, business rules and API responses unchanged except for the one endpoint needed to serve the picker (FR-017).
- Supersede ADR-003 and remove the no-Docker constraint from project governance without rewriting history (DEC-010).

## Non-Goals

- Kubernetes, cloud deployment, CI/CD, image registries, HTTPS, reverse proxies, or any externally reachable host (DEC-002; requirement §6).
- Real authentication, identity-provider sign-up, additional screens, admin configuration UI or dashboards.
- Changing the extraction model, data model, extraction timing target or existing API response fields; no fine-tuning, OCR or new file types.
- Replacing or redesigning the existing page; no UI framework or design contract (`UI Design: no`).
- Formal data classification, host-data migration by default, or container runtime hardening beyond the current stub-auth/local boundary (all tracked as open items).
- More than two decomposition capabilities (FR-016).

## Proposed Design

### A. Container topology

One Docker Compose project with **one application service** (`entity-extraction`), built from a root `Dockerfile`:

- Base image: official **CPU-only `python:3.11-slim`** (DEC-012(a)). Dependencies installed from the pinned `requirements.txt:1-10`. No GPU variant, no extra services. Rationale: the confirmed portability objective (FR-001, NFR-PORT-001) requires the stack to start on any Docker machine; no GPU hardware is stated (ASM-001); the 30 s target is proven on CPU (NFR-PERF-001).
- `WORKDIR /app`; copy `main.py`, `app/`, `static/`, `config.json` and `requirements.txt` into the image. This makes the CWD-relative paths at `main.py:112,121-123` and `app/config.py:67,94` resolve correctly.
- Container command remains **`python main.py`**, because middleware is added and settings are wired inside `main()` (`main.py:128-159`) rather than in `create_app()`. Uvicorn already binds `0.0.0.0` inside the container (`main.py:156`). Compose publishes `127.0.0.1:${SERVER_PORT:-8000}:${SERVER_PORT:-8000}` — the host side is **explicitly pinned to loopback**. This is what actually enforces the local/demo boundary (DEC-002, SEC-005): a bare `${SERVER_PORT}:${SERVER_PORT}` mapping would expose the stub-auth, unauthenticated-health stack on every host interface and would create a new externally-reachable boundary requiring a STRIDE threat model and a fresh ADR under `threat-model-required-for-new-external-boundaries`. Remote access is out of scope for this increment.
- Compose `depends_on` is not needed: there is only one service. No Redis, queue service or external database is introduced.
- The stack is local/demo only (DEC-002): port bound to loopback by default, stub sign-in, no TLS, no public hostname.

### B. Volumes, persistence and model delivery

Two named volumes, declared in Compose and mounted into the single service:

| Volume | Mount point | Contents | Rationale |
| --- | --- | --- | --- |
| `<project>_entity-data` | `/app/data` | `entities.db` plus `-wal`/`-shm` siblings, and `uploads/<tenant_id>/<filename>` | FR-003, NFR-DUR-001; WAL siblings must live on the same filesystem as the DB |
| `<project>_model-cache` | `/app/models` | Hugging Face cache for `dslim/bert-base-NER` | FR-004; isolate the ~440 MB cache from tenant data so data reset need not delete it |

`MODEL_CACHE_DIR=/app/models` is passed to `transformers.pipeline(..., model_kwargs={"cache_dir": ...})` at `main.py:54-61`. A small entrypoint checks whether a complete model snapshot exists in the cache; on a warm start it sets `HF_HUB_OFFLINE=1` so no network call is made, while a cold start with the confirmed internet access downloads once into the volume (DEC-004). Model weights are **not** baked into the image layer. The model revision stays unpinned as today; supply-chain integrity is tracked separately (SEC-008).

`config.json` and `static/` stay in the image (not the volumes): they are defaults and page source, changed by rebuilding the image, not by operator data.

Reset semantics (DEC-007): the README documents `docker compose down` as the normal, **non-destructive** stop (containers removed, volumes retained) and `docker compose down -v` as the **destructive** reset (deletes DB, uploads and model cache; the next start re-downloads weights) with an explicit warning that tenant data cannot be recovered from it.

### C. Environment configuration

`app/config.py:53-86` is extended so the effective settings are merged in precedence order **built-in `DEFAULTS` < `config.json` < environment variables**. The published names from the existing `docs/design/deployment-plan.md:83` are retained (DEC-008):

| Environment variable | Settings key | Type / default | Notes |
| --- | --- | --- | --- |
| `SERVER_PORT` | `server_port` | int, `8000` | Also the host/container port mapping |
| `DATABASE_PATH` | `database_path` | path, `data/entities.db` | Must stay under `/app/data` to be persistent |
| `UPLOAD_DIR` | `upload_dir` | path, `data/uploads` | Must stay under `/app/data` |
| `MAX_UPLOAD_SIZE_MB` | `max_upload_size_mb` | int, `10` | Business rule unchanged (FR-008) |
| `MODEL_NAME` | `model_name` | string, `dslim/bert-base-NER` | Used as-is |
| `MODEL_CACHE_DIR` | `model_cache_dir` | path, `models` | Set to `/app/models` by Compose |
| `TEST_USERS` | `test_users` | JSON object, tenant-keyed → `[{"username","role"}]` | Same shape as `config.json:8-17` |

`TEST_USERS` uses the existing tenant-keyed shape, so auth (`app/middleware/auth.py:24`) and tenant seeding (`app/services/tenant.py:13-57`) continue to work unchanged. Required-key validation moves from the raw file to the **merged** values, so a start with no `config.json` but complete env/default values succeeds, while the `--config` CLI flag keeps working. The hardcoded path in `app/database/schema.py:112-115` is corrected so `DATABASE_PATH` overrides are honoured; otherwise an overridden DB path would be treated as uninitialised. Compose declares `environment:` entries as `${VAR:-default}`; no secret values are committed and any local `.env` remains untracked.

### D. Readiness-aware health

`GET /health` (`main.py:92-95`) becomes the single readiness probe (DEC-009):

- `200 {"status": "ready"}` only when `app.state.ner_pipeline is not None` and DB/schema initialisation has completed.
- `503 {"status": "not_ready"}` while the model is loading or after a load failure; no exception escapes the handler.
- The endpoint stays unauthenticated and gains one structured log line on each readiness transition, consistent with `app/logging_config.py`.

The Compose `healthcheck` probes `http://127.0.0.1:${SERVER_PORT:-8000}/health` using a Python standard-library `urllib` one-liner (the slim image has no `curl`), with interval/timeout/retries and a `start_period` sized to cover the first-start model fetch (the recommended cold-start bound in NFR-START-001 plus margin). Compose does not restart an unhealthy container by default; an operator seeing `unhealthy` checks the structured logs. This design keeps the minimal-change, one-probe option chosen by the human; the liveness/readiness conflation is acceptable only under the local/demo boundary (DEC-002) and must be revisited if exposure changes. The endpoint stays unauthenticated only because the Compose host mapping is loopback-pinned (§A) and `/health` returns no tenant data; binding any other host interface invalidates that justification and re-triggers the threat-model rule in `baseline-policy.json:57-64`.

### E. Page improvements and the user-list endpoint

**New endpoint.** `GET /api/users?limit=50&offset=0`, paginated to match `GET /api/documents` (`app/api/documents.py:116-135`: `limit` 1–100, default 50; `offset` ≥ 0). Response shape mirrors the existing collection convention: `{"users": [{"tenant_id": ..., "username": ..., "role": ...}], "total": N}`, built from `settings.test_users` so env-configured identities appear without a page rebuild. No passwords, tokens or secrets are returned.

**Auth exemption and recorded isolation exception.** `/api/users` is added to the exempt paths in `app/middleware/auth.py:27-34` so the page can populate the picker *before* any identity is chosen. This is a deliberate, recorded exception to FR-014: the endpoint exposes only seeded stub identity labels for the demo picker on a local/demo stack, never tenant documents or entities. All document, entity and correction endpoints remain authenticated and tenant-scoped exactly as today. The exception is valid only while DEC-002 holds; exposing the stack externally re-triggers the threat-model rule in the baseline policy.

**Page changes to `static/index.html`.** Replace the two free-text inputs (`:33-38`) with a tenant `<select>` and a username `<select>` populated from `GET /api/users` on load; changing either selection updates `tenantHeaders()` (`:87-92`) for all subsequent calls. Default to the first seeded user (`tenantA` / `adminA`). Add a **Position** column to the review table (`:77-80`, `:199-205`) rendering `start_position`–`end_position` from the entity objects already returned by `app/services/entity.py:19-22,89-94`. Preserve the three in-page views, upload form, refusal messages, document list with status, type filter and all three review actions including the `window.prompt` corrected-value flow. Plain minimal styling; no framework, routing or new screens.

### F. Behaviour preservation

Tenant isolation continues to be enforced by explicit `tenant_id` parameters in every service query (the evidence in §6 of Codebase Discovery Findings) — the unused `app/middleware/isolation.py` wrapper is not relied upon and the design does not claim it is. Stub auth semantics, the 10 MB limit, TXT/PDF-only validation, PDF text-layer check and the correction audit trail are untouched. Structured JSON logs continue to cover upload, extraction start/end/error and corrections, with readiness transitions added in §D.

## Alternatives Considered

| Option | Why not chosen |
| --- | --- |
| Host-process deployment as before (ADR-003) | Rejected by the approved requirement (FR-002/BR-001) and the human; ADR-003 is superseded, not retained. |
| Bake model weights into the image layer | DEC-004 chooses download-once-into-volume; baking would enlarge the image and force a rebuild for model changes. Retained only as a future fallback if first-start connectivity is unavailable. |
| One volume for data and model cache | A destructive data reset would also delete the model cache and force a re-download; two volumes keep concerns separate. |
| Host bind mounts instead of named volumes | Reintroduces host path assumptions and reduces portability (NFR-PORT-001). |
| Full Python image / GPU image | Larger image with no benefit on the confirmed CPU-only, any-machine target (DEC-012(a)). |
| Separate `/ready` endpoint alongside `/health` | Rejected by the human; one readiness-aware probe satisfies FR-006 with less code. |
| Compose-only healthcheck with no application change | Cannot work: `main.py:92-95` returns `ok` even when the model failed, so it cannot satisfy NFR-AVAIL-001. |
| Render the user list into the page at serve time | Rejected by the human; keeps the page a static file and avoids templating the `/` handler. |
| Hardcode seeded users in the page, or keep free-text inputs | Hardcoding breaks DEC-008 env configurability; free-text is no longer an option after DEC-001. |
| New namespaced env vars, or env-only configuration | Diverges from already-published names or breaks existing `config.json` setups (DEC-008). |

## Data Model / API Changes

**Data model:** none. The six tables in `app/database/schema.py:11-92`, the entity fields (including `start_position`/`end_position`) and the correction audit model are unchanged.

**Persistence layout:** two named volumes replace the host-relative `data/` and `models/` directories inside the container. No schema migration is required; the schema is initialised on first start as today (`main.py:41-43`).

**API:** one addition, solely to serve the page (FR-017).

`GET /api/users`

- Query: `limit` (int, 1–100, default 50), `offset` (int, ≥ 0, default 0).
- Auth: **exempt** from stub auth (bootstrap exception recorded in §E).
- Success `200`: `{"users": [{"tenant_id": "tenantA", "username": "adminA", "role": "admin"}, ...], "total": 4}`. Fields are strings; `role` is one of `admin` | `user`; `total` is the unpaginated count.
- Errors: `422` for `limit`/`offset` outside the declared bounds (FastAPI `Query` validation, as elsewhere). No tenant-specific error, because the endpoint is not tenant-scoped.
- Example request: `GET /api/users?limit=2&offset=0`
- Example response: `{"users":[{"tenant_id":"tenantA","username":"adminA","role":"admin"},{"tenant_id":"tenantA","username":"userA","role":"user"}],"total":4}`

**`GET /health` changed response contract:** `200 {"status": "ready"}` when ready; `503 {"status": "not_ready"}` otherwise. All existing API response fields, pagination shapes and auth headers remain unchanged.

## Non-Functional Requirements

This table is the authority QA resolves SLOs against. Every row from the approved requirement's NFR table is carried forward; where the source supplies no number, the row names the measurement it blocks and points to an Open Question rather than inventing a target.

| Category | Target | Measured how | Source (stated / clarified / inferred) |
| --- | --- | --- | --- |
| Extraction latency (NFR-PERF-001) | ≤ 30 s from upload completion to entity results available for a typical 10-page document (~50–100 KB text) **inside the container** on the CPU-only image | Re-run `tests/test_extraction.py:474-489` timing test in the container | stated |
| Startup time (NFR-START-001) | **Recommended, not human-confirmed:** ≤ 2 min from `docker compose up -d` to `/health` 200 and `/` 200 on first start with an uncached model; ≤ 30 s warm start | Timed smoke test on a clean Docker host, cold and warm | stated as recommended in the approved requirement; confirmation outstanding — see OQ-1 |
| Readiness correctness (NFR-AVAIL-001) | `/health` returns 503 while the model is loading or has failed; 200 only when the pipeline is loaded and DB/schema are initialised | Probe during startup and with a forced model-load failure | stated |
| Durability (NFR-DUR-001) | Documents, entities and corrections retrievable via page and API after one `down` / `up` cycle with zero loss | RS-004 against the named volume | stated |
| Clean stop (NFR-RELI-001) | One `docker compose down` leaves no application processes; the DB reopens with all committed rows and no WAL corruption | Process list and DB reopen after stop | stated |
| Portability (NFR-PORT-001) | The single start command succeeds on each of at least two clean Docker hosts with no manual Python, Node or model installation | Smoke test on a second machine | stated |
| Configurability (NFR-CONFIG-001) | Each of the seven documented env vars changes the running setting; with none set, defaults produce a working service | Env override tests and a no-env start | stated |
| Observability (NFR-OBS-001) | Structured JSON logs on container stdout for upload, extraction start/end/error, corrections and readiness transitions | Log review plus assertions in tests | mandated (`AGENTS.md:131`) |
| Concurrency / scale (NFR-SCALE-001) | **No target stated.** QA must not invent one; the single in-process extraction worker is unchanged | — | gap — see OQ-2 |
| Internationalisation (NFR-I18N-001) | **No target stated**; silence is a gap, not "none" | — | gap — see OQ-3 |
| Resource ceilings (NFR-RESOURCE-001) | **No image-size, memory or CPU limit stated.** The ~440 MB model cache is an observed fact, not a target | — | gap — see OQ-4 |
| Budget (NFR-BUDGET-001) | No fixed budget or deadline constrains scope; no numeric SLO derived | Human answer DEC-005 | stated |
| Accessibility | **No target stated.** `UI Design: no`, so the baseline's UI-facing accessibility rules do not apply to this run | — | gap — see OQ-5 |

## Testing Strategy

- **Environment and config (CAP-001):** a test per env override asserting the effective `Settings` value; a no-env start asserting defaults; a test that `TEST_USERS` JSON is parsed into the tenant-keyed shape and reaches auth/tenant seeding; a test that `schema_exists()` honours an overridden `DATABASE_PATH`; no-secrets scan of the repository.
- **Readiness (CAP-001):** `/health` is 503 while the pipeline is `None` and after a forced load failure, and 200 with a loaded fake pipeline; the Compose healthcheck command is exercised against both states.
- **Volumes and lifecycle (CAP-001):** two consecutive starts prove no second model download; a `down`/`up` cycle proves DB/uploads persist; the documented non-destructive and destructive reset commands are reviewed against the Compose file. Container smoke covers one-command up, page 200 and one-command stop with no orphaned processes.
- **Page and endpoint (CAP-002):** API tests for `/api/users` pagination bounds, `total`, and env-driven contents; page-shell assertions extended to check the two `<select>` elements and the Position column header; interaction-level checks that selecting a user changes subsequent headers, that refusals surface API `detail`, and that correct/wrong/corrected actions still record the audit row with server-derived who/when.
- **Preserved behaviour (both):** the existing pytest suite (upload validation, documents pagination/isolation, extraction timing, tenant config, corrections, cross-tenant denials) runs unchanged inside the container; RS-001…RS-005 are the acceptance scenarios.
- **Test environment:** a Docker-capable host and sample TXT/PDF files including an oversize file and second-tenant data are needed (DEP-006/DEP-008); existing tests must keep cleaning up their own data.

## Rollout Plan

Manual, operator-run on local/demo machines; no environment ladder, promotion or feature flag.

1. **Supersede governance first (Design):** write ADR-004/005/006/007, mark ADR-003 superseded, update `AGENTS.md` and `openspec/config.yaml` to lift the no-Docker rule. No build starts until the Design gate approves the package.
2. **CAP-001 — Docker packaging:** Dockerfile, Compose file, `.dockerignore`, env config, readiness, volumes, model entrypoint, README, tests.
3. **CAP-002 — Single-page UI:** `/api/users`, picker, position column, tests. Depends only on CAP-001 for the containerised test environment.
4. **Handover:** operator builds and starts with the documented commands; QA executes RS-001…RS-005 on a Docker-capable target. Host-data migration is opt-in (DEC-011); no automatic cutover.

## Deployment (manual)

**Mode: manual.** This run's approved requirement settles the deployment mode explicitly ("Deployment strategy — manual, on any Docker-equipped machine"; §6 excludes Kubernetes, cloud, CI/CD, registries, HTTPS and reverse proxies; DEC-002 bounds the stack to local/demo machines). The operator deploys the build themselves with the documented Compose commands; IRIS neither deploys nor health-checks it. No `plan`-mode deployment plan with an environment ladder is authored for this run — a ladder would contradict the confirmed scope. The only deployment document is this section, which is the runbook. Normal IRIS gate approval applies to the package (DEC-005); no fixed date or budget constrains it.

**How this is deployed today.** `start.sh:1-2` runs `exec python main.py "$@"` on the host after `pip install -r requirements.txt`; the procedure is documented in `docs/design/deployment-plan.md:19-108` (host directories, systemd unit, `curl` health check). There is no Dockerfile, Compose file or README in the repository. That plan is now **superseded** by ADR-004 and ADR-005 plus this section: it describes the host-process topology, promises env vars no code reads (`:83`), and documents health responses that do not match `main.py:92-95`. It must not be used as the runbook for this increment.

**What this change asks of whoever deploys it.**

- Install Docker Engine with the Compose plugin on the local/demo machine; no Python, Node or model installation by hand.
- Build and start with `docker compose build` then `docker compose up -d`; stop with `docker compose down`. Reset is `docker compose down -v` and is destructive (see §B).
- Two named volumes hold `/app/data` and `/app/models`; back up the data volume if the demo data matters. The model cache is recreated on the next start if deleted.
- Environment variable **names** (never values): `SERVER_PORT`, `DATABASE_PATH`, `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, `MODEL_NAME`, `MODEL_CACHE_DIR`, `TEST_USERS`. `TEST_USERS` is a JSON object in the tenant-keyed shape of `config.json:8-17`. Unset variables fall back to `config.json` and then built-in defaults.
- First start needs internet access to fetch `dslim/bert-base-NER` into the model volume; warm starts are offline.
- Entry point: `http://localhost:<SERVER_PORT>/`, reachable only from the local machine because Compose publishes on `127.0.0.1`; health: `GET /health` (503 until ready); API docs: `/docs`. Stub auth uses `X-Tenant-ID` and `X-Username`, selected from the improved page's test-user picker (DEC-001); the review table now also shows entity position.
- **Boundary:** local/demo machines only; stub sign-in and no HTTPS are accepted for this increment (DEC-002). Demo/synthetic data only; formal classification is outstanding before any real data is used (DEC-003).
- Migrating the existing host `data/entities.db` and `data/uploads/` is opt-in and non-destructive (DEC-011); the README documents an explicit copy into the data volume. No automatic migration.

## Risks & Mitigations

| Risk | Mitigation |
| --- | --- |
| Governance rejects Docker packaging (RSK-001) | New ADR-004/005/006/007; ADR-003 marked superseded; `AGENTS.md` and `openspec/config.yaml` updated; human approves at the Design gate. |
| Health reports ready while the model failed, so uploads fail silently (RSK-002) | `/health` returns 503 unless `app.state.ner_pipeline` is loaded; Compose healthcheck polls it; forced-failure test. |
| Reset or volume removal deletes tenant data (RSK-003) | README distinguishes non-destructive `down` from destructive `down -v`; warning and backup note; two volumes so data reset is explicit. |
| Model re-downloaded on every restart (RSK-004) | Cache on named volume; entrypoint sets offline mode when a complete snapshot exists; two-start test. |
| Env config assumed to work but code reads JSON only (RSK-005) | Implement and test all seven overrides and defaults; fix `schema_exists()` hardcoding. |
| UI scope widened into a second page (RSK-006) | DEC-001 fixed; improve `static/index.html` in place; no routing or framework. |
| Large image and slow first start (RSK-007) | CPU slim base (DEC-012(a)); accepted first-start download (DEC-004); measure NFR-START-001. |
| Stub-auth stack exposed beyond local/demo (RSK-008) | DEC-002 boundary recorded in ADR-004 and README; no HTTPS by design; threat-model rule re-triggers if exposure changes. |
| New user-list endpoint breaks pagination or isolation (RSK-009) | Paginate like `/api/documents`; recorded bootstrap exemption limited to seeded identity labels; no tenant data returned. |
| Host data stranded when the stack moves to a volume (RSK-010) | Opt-in copy documented (DEC-011); no automatic cutover. |

## Open Questions

Non-blocking items that do not stop the Design gate. Each has a named owner from the approved requirement.

1. **OQ-1 — Startup-time target (NFR-START-001):** the ≤2 min cold / ≤30 s warm figures are a recommendation in the requirement, not a human-confirmed value. Owner Product Owner; confirm at or after the Design gate. QA must label the measurement "no confirmed target" until then.
2. **OQ-2 — Concurrency/scale (NFR-SCALE-001):** no user or request rate stated. Owner Product Owner; needed before any load test.
3. **OQ-3 — Internationalisation (NFR-I18N-001):** not stated. Owner Product Owner.
4. **OQ-4 — Resource ceilings (NFR-RESOURCE-001):** no image-size/memory/CPU limits stated. Owner DevOps.
5. **OQ-5 — Accessibility target and supported browsers:** not stated; UI Design is `no`, so baseline UI accessibility rules do not apply. Owner Product Owner.
6. **OQ-6 — Container runtime hardening (SEC-007):** non-root user, read-only filesystem and volume permissions not specified. Owner Security/DevOps.
7. **OQ-7 — Model supply-chain integrity (SEC-008):** model revision is unpinned. Owner Architect/Security.
8. **OQ-8 — Upload filename handling (SEC-010):** original filenames are written unmodified (`app/services/document.py:41-44`). Owner Security; review within behaviour-preservation scope.
9. **OQ-9 — Formal data classification (DEC-003 / ASM-009):** demo/synthetic only is an interim scope; classification is due from Product Owner / Security **before any non-demo data is used**.
10. **OQ-10 — Backup, SLOs, service owner, rollback detail:** not stated for the local/demo stack. Owner Operations/DevOps.
11. **OQ-11 — QA target and sample data (DEP-006/DEP-008):** a Docker-capable QA host and test documents are not yet provided. Owner QA/DevOps.
12. **OQ-12 — Deep Review for this run:** not answered in the requirement; the Orchestrator asks it at its own step.
13. **OQ-13 — Stale no-Docker governance text (DEC-010):** `AGENTS.md:17,115` and `openspec/config.yaml:6-7,27` still prohibit Docker while ADR-004 is Accepted. Architecture decided the direction (lift the text); the file edit itself remains an owned follow-up. Owner Architect.

## Decision Resolution

The three technology-table rows marked `Open for architecture decision` (base image, env-variable names / `test_users` encoding, health-probe mechanism) plus the test-user picker mechanism were resolved for this same BRD in the sibling run's Design-direction step and are already recorded in Accepted ADRs. This run adopts those Accepted ADRs as its baseline — the stack and architecture style are mandated by the requirement and by ADR-004, so there is no new direction choice to put to this run's human. They are resolved as follows and are not reopened:

| Decision | Resolution | Where implemented |
| --- | --- | --- |
| DEC-012 — Base image / CPU vs GPU | Official CPU-only Python 3.11 slim image; prove ≤30 s on CPU | §A; ADR-004 |
| DEC-006 — Test-user picker mechanism | New paginated `GET /api/users` endpoint; keep the page static; record the isolation exception | §E; ADR-007 |
| DEC-008 — Env names and `TEST_USERS` encoding | Published names, JSON-encoded `TEST_USERS`, `config.json` as defaults | §C; ADR-006 |
| DEC-009 — Health readiness mechanism | Make `/health` readiness-aware with one probe | §D; ADR-005 |

DEC-001…DEC-005 were answered by **this run's human on 2026-11-30** (not inherited) and remain confirmed and untouched by this design: improve the existing page (DEC-001), local/demo only (DEC-002), demo/synthetic data only with classification still owed (DEC-003), download the model once into the volume with first-start internet (DEC-004), and normal IRIS gate approval with no fixed date/budget (DEC-005). Each is reflected in §A/§B/§E, the Deployment (manual) section and the ADRs. DEC-010's ADR work is recorded in ADR-004; the remaining governance text edit in `AGENTS.md` and `openspec/config.yaml` is an owned follow-up (Open Question OQ-13). DEC-007 (reset semantics) follows the recorded recommendation in §B; DEC-011 (host-data migration) is opt-in in the Deployment section.

## Requirement Traceability

| Requirement ID | Covered By |
| --- | --- |
| FR-001 | TDD §A, §B, Deployment (manual); ADR-004 |
| FR-002 | ADR-004 (supersedes ADR-003, Accepted); stale-text clean-up in `AGENTS.md` / `openspec/config.yaml` tracked as OQ-13 (open, owned — not yet applied) |
| FR-003 | TDD §B (entity-data volume); ADR-005 |
| FR-004 | TDD §B (model-cache volume, offline warm start); ADR-005; ADR-002 unchanged |
| FR-005 | TDD §C; ADR-006 |
| FR-006 | TDD §D; ADR-005 |
| FR-007 | TDD Deployment (manual) README scope; TDD §B reset semantics |
| FR-008 | TDD §F, Testing Strategy; ADR-004, ADR-005 |
| FR-009 | TDD §E (in-place page, no routing); ADR-004 (one stack) |
| FR-010 | TDD §E (picker from `/api/users`); ADR-007 |
| FR-011 | TDD §E (upload refusal messages preserved), Testing Strategy |
| FR-012 | TDD §E (documents list preserved) |
| FR-013 | TDD §E (Position column, filter, three actions); TDD Data Model (entity fields unchanged) |
| FR-014 | TDD §E (isolation preserved) and ADR-007 (recorded bootstrap exception) |
| FR-015 | TDD §E (minimal styling, `UI Design: no`) |
| FR-016 | TDD Rollout Plan (CAP-001 packaging, CAP-002 page) |
| FR-017 | TDD Data Model / API Changes (only `/api/users` added) |
| FR-018 | TDD NFR table row NFR-PERF-001 |
| BR-001 | TDD §A; ADR-004 (Docker permitted, ADR-003 superseded) |
| BR-002 | TDD §F, Testing Strategy; ADR-004, ADR-005 |
| BR-003 | TDD §B (model-cache volume, offline warm start); ADR-005 |
| BR-004 | TDD §C; ADR-006 |
| BR-005 | TDD §D; ADR-005 |
| BR-006 | TDD §E (page uses existing API, no new rules); ADR-007 |
| BR-007 | TDD Data Model / API Changes (only `/api/users` added) |
| BR-008 | TDD Rollout Plan (CAP-001 packaging, CAP-002 page) |
| BR-009 | TDD §E (one page, in-page views, no routing) |
| BR-010 | TDD §E, §F (explicit `tenant_id` filters); ADR-007 |
| RS-001 | TDD Testing Strategy (container smoke, page 200) |
| RS-002 | TDD Testing Strategy (upload + entities incl. position) |
| RS-003 | TDD Testing Strategy (correction audit) |
| RS-004 | TDD Testing Strategy (restart persistence) |
| RS-005 | TDD Testing Strategy (cross-tenant denial) |
| NFR-PERF-001 | TDD NFR table (≤30 s in container) |
| NFR-START-001 | TDD NFR table (recommended figures, OQ-1) |
| NFR-AVAIL-001 | TDD NFR table and §D |
| NFR-DUR-001 | TDD NFR table and §B |
| NFR-RELI-001 | TDD NFR table and Deployment (manual) |
| NFR-PORT-001 | TDD NFR table and §A |
| NFR-CONFIG-001 | TDD NFR table and §C |
| NFR-OBS-001 | TDD NFR table, §D, §F |
| NFR-SCALE-001 | TDD NFR table (open — OQ-2) |
| NFR-I18N-001 | TDD NFR table (open — OQ-3) |
| NFR-RESOURCE-001 | TDD NFR table (open — OQ-4) |
| NFR-BUDGET-001 | TDD NFR table (DEC-005) |
| SEC-001 | TDD §F; ADR-004 |
| SEC-002 | TDD §E, §F; ADR-007 |
| SEC-003 | TDD §C; ADR-006 |
| SEC-004 | TDD OQ-9; ADR-004 (boundary constraints) |
| SEC-005 | TDD §A, Deployment (manual); ADR-004 |
| SEC-006 | TDD §E, §F |
| SEC-007 | TDD OQ-6 |
| SEC-008 | TDD OQ-7 |
| SEC-009 | TDD §D; ADR-004 |
| SEC-010 | TDD OQ-8 |
