# 003. Deployment Topology — Single Process, Local Host, No Containers

## Status
Accepted

## Context
The requirement explicitly states: "Docker is not available on the development machine" (§6 Delivery Constraints). The deployment method is listed as "Open – Blocking (DevOps)" in the Open Questions. The decision register (DEC-005, DEC-006) identifies both the deployment method and production hosting as unresolved.

The governance baseline makes an ADR mandatory for any deployment-topology change (`boundary-decision-requires-adr`). This design must specify:
1. **How the application runs** — the process model, what the deployer needs to do.
2. **Where it runs** — the target host and network topology.
3. **How data persists** — SQLite file location, backup expectations.
4. **How to restart/rollback** — operational procedures.

No Docker means no containers, no Docker Compose, no Kubernetes. The application must run as a native process on the host machine.

## Decision
**Single Python process running directly on the host, with SQLite as an embedded local-file database. Manual deployment via a start script. No containers, no orchestration, no external services.**

The deployment topology consists of:
- **One process**: The Python application (`main.py`) running on a single host machine.
- **One database file**: `data/entities.db` (SQLite, WAL mode) on the local filesystem.
- **One upload directory**: `data/uploads/` for storing uploaded document files.
- **One model cache**: `models/` directory for the downloaded Hugging Face model.
- **One configuration file**: `config.json` (or environment variables) for server settings and test user definitions.

The application is deployed by:
1. Copying the source code to the target host.
2. Installing Python dependencies (`pip install -r requirements.txt`).
3. Ensuring the `data/` and `models/` directories exist and are writable.
4. Configuring `config.json` with server port, database path, and test users.
5. Starting the application via `start.sh` (or `python main.py`).
6. Optionally, installing a systemd service unit for auto-restart on failure.

The application listens on `localhost:8000` by default, accessible only from the host machine. For remote access, the host must be configured with appropriate firewall rules or a reverse proxy (outside the scope of this deployment design).

## Alternatives Considered
| Option | Why not chosen |
| --- | --- |
| **Docker container** | Explicitly prohibited by requirement: "Docker is not available on the development machine." |
| **Docker Compose (app + Redis)** | Same prohibition. Additionally adds an external service (Redis) not needed for the single-process design. |
| **Kubernetes (EKS/AKS/ECS)** | Over-provisioned for this scope. Requires cluster infrastructure, container images, and orchestration — all excluded by the no-Docker constraint. |
| **PaaS (Heroku, Railway, Render)** | These platforms run containers or have their own deployment model. The requirement mandates running directly on the host. |
| **Virtual machine with automation (Terraform, Ansible)** | The requirement does not state a cloud provider or VM. This design stays host-agnostic; the deployer chooses the hosting infrastructure. |
| **systemd from the start** | systemd is a Linux-specific init system. The design provides both a simple start script (portable) and a systemd unit file (Linux production) as options, not assumptions. |

## Consequences
- **Easier**: No container runtime, no registry, no orchestration. Deploy by copying files and running a script. The entire system is one process and one file (SQLite). Rollback is simple: revert to the previous copy of the code and restart.
- **Harder**: No automatic scaling, no self-healing (without systemd), no zero-downtime deploys. Manual backup of the SQLite file. Each deployment requires a manual process (copy, install, start).
- **Trade-off accepted**: The no-Docker constraint is non-negotiable. The single-process topology is the simplest that satisfies all requirements. Operational features (auto-restart, backup, monitoring) are provided as optional additions (systemd unit, cron script) rather than built into the application.

## Deployment Assumptions
- The target host runs Linux (for systemd support) or has Python 3.11+ available.
- The target host has sufficient CPU/RAM for the model (~440 MB model + ~200 MB process overhead).
- The target host has internet access (for first-time model download) or a pre-downloaded model cache is available.
- The deployer has shell access and `pip` permissions on the target host.

## Related
- Requirement(s): DEC-005 (deployment method), DEC-006 (production hosting), DEP-005 (host machine availability), FR-011 (capability limit)
- ADR-001: Backend Framework — Python with FastAPI (the process is the Python application defined there)
- ADR-002: Model Runtime — Hugging Face Transformers (model download and cache path)
- Governance: `boundary-decision-requires-adr` (deployment topology), `observability-minimum-for-new-services` (health endpoint required)
