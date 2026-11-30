# 006. Environment-Based Configuration with Working Defaults

## Status
Proposed

## Context
FR-005 and NFR-CONFIG-001 require port, data location and test users to be configurable through environment variables with working defaults and no committed secrets. Codebase discovery found that `app/config.py:53-86` reads only `config.json`, although its docstrings (`:1,56`) and the earlier `docs/design/deployment-plan.md:83` claim env fallback that does not exist. `config.json:8-17` stores `test_users` as a tenant-keyed object mapping each tenant to a list of `{username, role}`; `StubAuthMiddleware` builds its allowed tenants from those keys (`app/middleware/auth.py:20-24`) and tenant seeding consumes the same structure (`app/services/tenant.py:13-57`). `app/database/schema.py:112-115` hardcodes `Path("data/entities.db")` in `schema_exists()` even when settings override the path.

At the Design-direction step the human chose to **reuse the environment-variable names already published in the repository**, encode `TEST_USERS` as JSON, and keep `config.json` as the defaults layer (DEC-008). This is a significant, hard-to-reverse decision because those names become the operator-facing interface.

## Decision
**Merge effective settings in the order built-in `DEFAULTS` < `config.json` < environment variables, using the published names and a JSON-encoded `TEST_USERS`.**

| Environment variable | Settings key | Type / default |
| --- | --- | --- |
| `SERVER_PORT` | `server_port` | int, 8000 |
| `DATABASE_PATH` | `database_path` | path, `data/entities.db` |
| `UPLOAD_DIR` | `upload_dir` | path, `data/uploads` |
| `MAX_UPLOAD_SIZE_MB` | `max_upload_size_mb` | int, 10 |
| `MODEL_NAME` | `model_name` | string, `dslim/bert-base-NER` |
| `MODEL_CACHE_DIR` | `model_cache_dir` | path, `models` |
| `TEST_USERS` | `test_users` | JSON object, tenant-keyed → `[{"username","role"}]` |

- `TEST_USERS` keeps the shape of `config.json:8-17`, so auth and tenant seeding need no change. Entries are stub identities only — no passwords, tokens or secrets.
- Required-key validation moves from the raw JSON file to the **merged** values, so a start with no `config.json` but complete env/default values succeeds; the `--config` CLI flag (`app/config.py:89-97`) keeps working.
- `app/database/schema.py:112-115` is corrected to use the configured database path so an overridden `DATABASE_PATH` is honoured.
- Compose passes values as `${VAR:-default}`; any local `.env` file remains untracked. No secret values are committed.

## Alternatives Considered
| Option | Why not chosen |
| --- | --- |
| New namespaced variables (e.g. `NER_SERVER_PORT`) | Diverges from names already published in `docs/design/deployment-plan.md:83`; more README and test churn. |
| Env-only configuration, drop `config.json` | Breaks existing setups and widens the change beyond FR-005 / DEC-008. |
| Keep JSON-only configuration | Fails FR-005 and NFR-CONFIG-001; the documented env names remain inert. |
| Encode test users as flat env vars per user | Does not match the tenant-keyed shape auth and seeding consume; more parsing code and a larger operator surface. |

## Consequences
- **Easier:** existing operator documentation and `config.json` setups stay valid; each documented override can be tested independently; the page picker later reflects env-configured users without a rebuild.
- **Harder:** `TEST_USERS` requires JSON parsing with a clear error on malformed input; precedence must be implemented and tested; the `schema_exists()` hardcoding must be fixed or overrides silently misbehave.
- **Accepted trade-offs:** `config.json` remains a second source of defaults (documented precedence resolves ambiguity); stub identities are deliberately non-secret, so no secret manager is introduced for this increment.

## Related
- Requirement(s): FR-005, FR-008, SEC-003, NFR-CONFIG-001, DEC-008
- Depends on: `004-containerised-deployment-topology.md`
- Complemented by: `007-paginated-test-user-enumeration.md` (consumes the same identities)
- Governance: `no-hardcoded-secrets`, `tests-required-for-behavior-change`
