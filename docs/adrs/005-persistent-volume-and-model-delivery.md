# 005. Persistent Volumes, Model Delivery and Readiness Contract

## Status
Accepted

## Context
Three stateful paths exist in the implemented service: the SQLite database at `data/entities.db` with WAL/SHM siblings (`app/database/connection.py:13-35`), uploads at `data/uploads/<tenant_id>/<filename>` (`app/services/document.py:38-44`), and the Hugging Face cache at `models/` (`main.py:54-61`). Inside a container these paths would be lost on restart unless mounted. FR-003 requires documents and results to survive a restart; FR-004 requires that model weights are not re-downloaded; FR-006 requires health to report ready only when requests can be served. The baseline policy makes persistence choices ADR-mandatory (`boundary-decision-requires-adr`).

The human confirmed that internet is available on first start and chose **download-once-into-the-persistent-volume** (DEC-004), accepting a slower first start. For run `containerise-the-entity-extraction-service-and-20261130` this was answered by **this run's own human on 2026-11-30** — "internet on first start; download once into the saved data volume and reuse it; slower first start, quick restarts" — not inherited from the sibling run; this ADR was re-verified and is not renumbered. The human also chose a **single readiness-aware `/health` probe** (DEC-009) over a separate `/ready` endpoint. Codebase discovery found that `GET /health` is currently unconditional (`main.py:92-95`) and that a model-load failure leaves `ner_pipeline = None` while startup still succeeds (`main.py:63-68`), so the current endpoint cannot satisfy NFR-AVAIL-001.

## Decision
**Two named volumes and one readiness-aware health endpoint.**

- `<project>_entity-data` is mounted at `/app/data` and holds `entities.db` together with its `-wal`/`-shm` siblings and `uploads/`. WAL siblings must share a filesystem with the database.
- `<project>_model-cache` is mounted at `/app/models` and is passed as `model_kwargs={"cache_dir": settings.model_cache_dir}` to `transformers.pipeline` (`main.py:54-61`). Keeping it separate from the data volume lets a destructive data reset occur without discarding the model cache.
- Model weights are downloaded into the model volume on first start and reused thereafter. A small entrypoint detects a complete cached snapshot and sets `HF_HUB_OFFLINE=1` for warm starts, so no network call is made on restart. Weights are not baked into the image.
- `GET /health` returns `200 {"status": "ready"}` only when `app.state.ner_pipeline is not None` and database/schema initialisation has completed; otherwise `503 {"status": "not_ready"}`. The handler stays unauthenticated (needed by the container probe and acceptable only because ADR-004 pins the Compose host mapping to `127.0.0.1` and the response carries no tenant data) and logs readiness transitions as structured JSON. Binding another host interface invalidates this exception and requires a fresh ADR plus a threat model.
- The Compose `healthcheck` probes `/health` with a Python standard-library `urllib` one-liner (the slim image has no `curl`), with `start_period` sized to cover first-start model download plus margin. Compose does not auto-restart unhealthy containers; an operator seeing `unhealthy` checks the logs.
- Reset semantics: `docker compose down` is non-destructive (volumes retained); `docker compose down -v` is destructive (deletes both volumes, including tenant data and the model cache) and is documented with an explicit warning.

## Alternatives Considered
| Option | Why not chosen |
| --- | --- |
| Bake model weights into the image layer | Rejected by DEC-004; would enlarge the image and couple model changes to image rebuilds. |
| One volume for all state | A destructive reset of data would also delete the model cache and force re-download; separate volumes make the blast radius explicit. |
| Host bind mounts | Reduce portability (NFR-PORT-001) and reintroduce host path assumptions. |
| Keep unconditional `/health` and add a compose-only probe | Cannot detect a failed model load (`main.py:92-95` returns `ok` regardless), so NFR-AVAIL-001 would be unachievable. |
| Separate `/ready` endpoint alongside a liveness `/health` | Rejected by the human at the Design-direction step; one probe is the minimal change that satisfies FR-006. |
| Fail startup when the model cannot load | Changes existing startup behaviour (FR-008) and is unnecessary on a local/demo stack; readiness 503 plus logs is sufficient. |

## Consequences
- **Easier:** documents, entities and corrections survive stop/start; warm starts are offline and fast to become ready; operators get one unambiguous readiness signal.
- **Harder:** two volumes must be created, backed up and reset deliberately; the entrypoint must distinguish a complete cache from a partial one; the recommended startup-time figures (OQ-1) remain unconfirmed.
- **Accepted trade-offs:** readiness 503 conflates "still loading" with "load failed" (acceptable because local/demo Compose has no orchestrator restart); the destructive reset can delete tenant data (mitigated by documentation and an optional backup); the model revision is still unpinned (OQ-7).

## Related
- Requirement(s): FR-003, FR-004, FR-006, BR-003, BR-005, DEC-004, DEC-009, NFR-DUR-001, NFR-AVAIL-001, NFR-START-001
- Depends on: `002-model-runtime-huggingface-transformers.md` (cache path), `004-containerised-deployment-topology.md` (container topology)
- Governance: `boundary-decision-requires-adr` (persistence choice), `observability-minimum-for-new-services` (health check)
