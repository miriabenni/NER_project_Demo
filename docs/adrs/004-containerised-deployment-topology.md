# 004. Containerised Deployment Topology — Single Docker Compose Stack, Local/Demo Host

## Status
Accepted

## Context
ADR-003 chose a single Python process on a local host with **no containers**, on the basis that "Docker is not available on the development machine" (`ADR-003:7,15,40-42`). `AGENTS.md:17,115` and `openspec/config.yaml:6-7,27` encode the same prohibition. The approved requirement reverses that constraint: FR-001/FR-002 and BR-001 mandate Docker packaging, and DEC-010 requires a **new ADR superseding ADR-003** rather than an in-place amendment, so decision history is preserved. The authority for run `containerise-the-entity-extraction-service-and-20261130` is `docs/requirement/containerise-the-entity-extraction-service-and-add-one-ui-screen.md` (v1.1, Analysis gate approved 2026-11-30); the sibling baseline `docs/requirement/docker-packaging-and-single-page-ui.md` is retained for cross-reference and its requirement identifiers were deliberately preserved. This ADR was re-verified for that run and is not renumbered.

The baseline policy makes `boundary-decision-requires-adr` non-overridable for a deployment-topology change (`baseline-policy.json:129-132`). The human confirmed the surrounding boundaries: the stack is for **local/demo machines only**, with stub sign-in and no HTTPS accepted (DEC-002); data is **demo/synthetic only for this increment**, with formal classification still outstanding (DEC-003); and the model is downloaded once into a persistent volume on first start, with internet available then (DEC-004). At the sibling run's Design-direction step the human chose the **official CPU-only Python 3.11 slim image** (DEC-012(a)) so the stack starts on any Docker machine and the 30 s extraction target is proven on CPU; this run adopts that settled choice.

No new externally-reachable boundary is created: the page and API remain on the same localhost port, there is no public API, webhook, external service integration or identity provider. The security policy's `threat-model-required-for-new-external-boundaries` and `identity-provider-public-registration-requires-review` rules therefore do not mandate a STRIDE artifact here; they re-trigger deliberately if the local/demo boundary is lifted. ADR-001 (FastAPI single process) and ADR-002 (Hugging Face Transformers runtime, CPU assumption) remain in force.

## Decision
**One Docker Compose project with a single application service built on the official CPU-only `python:3.11-slim` image, started and stopped with one command each on a local/demo machine. This supersedes ADR-003.**

- The image installs pinned dependencies from `requirements.txt`, sets `WORKDIR /app`, and copies `main.py`, `app/`, `static/`, `config.json` and `requirements.txt` so the CWD-relative paths at `main.py:112,121-123` and `app/config.py:67` resolve.
- The container command is `python main.py`: middleware wiring and settings injection happen in `main()` (`main.py:128-159`), not in `create_app()`. Uvicorn already binds `0.0.0.0` inside the container (`main.py:156`); Compose publishes `127.0.0.1:${SERVER_PORT:-8000}:${SERVER_PORT:-8000}`, pinning the host side to loopback. This is the concrete control that keeps the stub-auth stack and unauthenticated `/health` off other host interfaces (DEC-002, SEC-005). A bare host-port mapping would be a new externally-reachable boundary, re-triggering `threat-model-required-for-new-external-boundaries` and requiring a fresh ADR before shipping.
- There is exactly one service — no separate worker, database server, queue, registry or reverse proxy. The background extraction worker stays in-process (`app/services/extraction_queue.py`).
- Two named volumes carry persistence (ADR-005). The model is **not** baked into the image; it is fetched once on first start (DEC-004).
- The stack is for local/demo use only: loopback binding by default, stub `X-Tenant-ID` / `X-Username` auth, no TLS, no public hostname, no CI/CD or cloud target.
- ADR-003 remains on disk, marked superseded by this ADR. The stale no-Docker rule in `AGENTS.md:17,115` and `openspec/config.yaml:6-7,27` must also be lifted for this and future runs; that edit was permission-denied in the drafting session and is handed off as a required follow-up before the Design gate is considered fully remediated (see Open Items in the TDD).

## Alternatives Considered
| Option | Why not chosen |
| --- | --- |
| Host process as in ADR-003 | The approved requirement lifts the no-Docker constraint and mandates one-command packaging; superseding is required by DEC-010. |
| Official full Python 3.11 image | Larger image and slower first pull with no inference benefit on the CPU target. |
| GPU/CUDA-capable image | No GPU hardware is stated (ASM-001); it would break the "any machine with Docker" objective (FR-001, NFR-PORT-001). |
| Kubernetes / ECS / AKS | Explicitly out of scope (requirement §6); over-provisioned for one local stack. |
| Separate container for the extraction worker | Would change the process topology; ADR-001:35 already requires a new ADR for a separate worker. No requirement calls for it. |
| Bake model weights into the image | DEC-004 chooses download-once-into-volume; baking enlarges the image and forces a rebuild for model changes. |
| Bind mounts instead of named volumes | Reintroduces host path assumptions and reduces portability. |

## Consequences
- **Easier:** one documented command starts and stops the whole service on any Docker-equipped machine; no manual Python/Node/model installation; no new external services to operate.
- **Harder:** a larger image than the host-process deployment (pinned torch/transformers wheels plus a ~440 MB model cache on a volume); a slower first start while the model downloads; CPU inference must still prove ≤30 s (NFR-PERF-001).
- **Accepted trade-offs:** stub authentication, no HTTPS and demo/synthetic-only data are accepted only within the local/demo boundary (DEC-002/DEC-003). Exposing the stack on a shared or public host, using real data, or adding real/self-service identity would each require a fresh ADR and a threat model before shipping.
- **Follow-ups owned outside this decision:** startup-time target confirmation (OQ-1), container hardening (OQ-6), model revision pinning (OQ-7), backup/SLO ownership (OQ-10).

## Related
- Requirement(s): FR-001, FR-002, FR-008, FR-015, BR-001, BR-002, DEC-001…DEC-005 (this run's human answers, 2026-11-30), DEC-010, DEC-012
- Requirement documents: `docs/requirement/containerise-the-entity-extraction-service-and-add-one-ui-screen.md` (this run, authority); `docs/requirement/docker-packaging-and-single-page-ui.md` (sibling, cross-reference)
- Supersedes: `003-deployment-topology-single-process-local-host.md`
- Depends on: `001-backend-framework-python-fastapi.md`, `002-model-runtime-huggingface-transformers.md`
- Complemented by: `005-persistent-volume-and-model-delivery.md`, `006-environment-based-configuration.md`, `007-paginated-test-user-enumeration.md`
- Governance: `boundary-decision-requires-adr`, `default-architecture-style` (modular monolith retained), `threat-model-required-for-new-external-boundaries` (not triggered while local/demo holds)
