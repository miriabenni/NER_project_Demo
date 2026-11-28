# Deployment Plan — Simple Multi-Tenant Entity Extraction Service

## Deployment Mode

**Mode: manual**

The team deploys the build their own way, outside IRIS. No Docker is available; the application runs directly on the host machine. This deployment plan describes what the deployer needs to do and what the application expects from the host.

## Environment

**Single environment: local development host**

| Environment | Priority | Target | Production? |
| --- | --- | --- | --- |
| local | only | Host machine, direct process | No |

No staging, no production environments are designed. The single environment is a local host machine where the Python process runs directly.

## Prerequisites

Before deploying, the following must be true:

- **Python 3.11+** is installed and accessible on the PATH.
- **pip** is available and the deployer has permission to install packages.
- The host has **internet access** (for first-time model download from Hugging Face) — or a pre-downloaded model cache is placed in `models/` before first start.
- The host has **sufficient RAM**: at least 2 GB available (model ~440 MB, process overhead ~200 MB, application + buffer).
- The host has **sufficient CPU**: at least 2 cores recommended for background extraction while serving HTTP.
- The host filesystem has **≥1 GB free space** for code, dependencies, model, data and uploaded files.
- A **config.json** (or environment variables) is prepared with server settings and test user definitions.
- **No firewall rules** are needed for localhost access; for remote access, the deployer configures the host's firewall.

## Deployment Procedure

### 1. Prepare the host

```bash
# Create application directories
mkdir -p /opt/entity-extraction/{data/uploads,models,logs}
cd /opt/entity-extraction
```

### 2. Copy source code

```bash
# Copy the application source to the host
# (git clone, scp, or archive extract — deployer's choice)
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

Key dependencies:
- `fastapi` — HTTP framework
- `uvicorn` — ASGI server
- `transformers` — Hugging Face model runtime
- `torch` — PyTorch (required by transformers)
- `pymupdf` (PyMuPDF) — PDF text extraction
- `aiosqlite` — async SQLite

### 4. Configure

Create `config.json` in the application root:

```json
{
  "server_port": 8000,
  "database_path": "data/entities.db",
  "upload_dir": "data/uploads",
  "max_upload_size_mb": 10,
  "test_users": [
    {"tenant_id": "tenantA", "username": "admin", "role": "admin"},
    {"tenant_id": "tenantA", "username": "user1", "role": "user"},
    {"tenant_id": "tenantB", "username": "admin", "role": "admin"}
  ],
  "model_name": "dslim/bert-base-NER",
  "model_cache_dir": "models"
}
```

Or use environment variables: `SERVER_PORT`, `DATABASE_PATH`, `UPLOAD_DIR`, `MAX_UPLOAD_SIZE_MB`, `MODEL_NAME`, `MODEL_CACHE_DIR`.

### 5. Start the application

**Development (foreground):**
```bash
python main.py
```

**Production (systemd service):**

Install the provided systemd unit file:
```bash
sudo cp entity-extraction.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable entity-extraction
sudo systemctl start entity-extraction
```

The service auto-restarts on failure and logs to `/var/log/entity-extraction/`.

### 6. Verify

- **Health check**: `curl http://localhost:8000/health` should return `{"status": "healthy"}`.
- **Model loaded**: The first request after startup triggers model loading (first load ~5 seconds). Subsequent requests are faster.
- **UI accessible**: Open `http://localhost:8000/` in a browser.

## What Changes for Each Deployment

When deploying a new version:
1. Stop the current process (`systemctl stop entity-extraction` or `Ctrl+C`).
2. Back up the SQLite file: `cp data/entities.db data/entities.db.bak`.
3. Replace the source code with the new version.
4. Run `pip install -r requirements.txt` (in case dependencies changed).
5. Start the new version.
6. The SQLite schema is backward compatible within the same major version; no migration needed for first-release patches.

## Rollback

To rollback to a previous version:
1. Stop the current process.
2. Restore the previous source code.
3. Restore the SQLite file from backup: `cp data/entities.db.bak data/entities.db`.
4. Start the restored version.

## Data

- **SQLite database**: `data/entities.db` — contains all tenant, user, document, entity and correction data.
- **Uploaded files**: `data/uploads/` — stores the original uploaded document files.
- **Model cache**: `models/` — stores the downloaded Hugging Face model (~440 MB). Survives restarts.
- **Logs**: Application logs to stdout (or syslog via systemd).

## Backup Recommendations

- **SQLite file**: Simple file backup (`rsync`, `cp`, or cron-based copy to external storage).
- **Uploaded files**: Backup `data/uploads/` alongside the database.
- **Model cache**: Does not need backup — can be re-downloaded.

## Access Handoff

- **Entry point**: `http://<host>:8000/` (or `http://localhost:8000/` for local access).
- **Authentication**: Stub auth via `X-Tenant-ID` header. Test users defined in `config.json`.
- **Health endpoint**: `GET /health`
- **API docs**: `GET /docs` (automatic OpenAPI/Swagger docs from FastAPI)

## Open Deployment Questions

These are noted in the TDD's Open Questions and do not block this deployment plan:

1. **Production hosting location** — Where the host machine lives is not stated. This plan is host-agnostic; the deployer chooses the hosting infrastructure.
2. **Remote access** — If users access the service from other machines, the deployer must configure firewall rules or a reverse proxy.
3. **Backup strategy** — No automated backup is designed; the deployer sets up file backup as needed.
4. **Monitoring** — No monitoring stack is designed; the deployer adds monitoring as needed.
