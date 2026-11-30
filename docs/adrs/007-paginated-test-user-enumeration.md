# 007. Paginated Test-User Enumeration Endpoint for the Page Picker

## Status
Proposed

## Context
FR-010 requires a proper test-user picker on the single page. Codebase discovery found two free-text inputs defaulting to `tenantA` / `adminA` (`static/index.html:33-38`) and **no route that lists tenants or users** — the complete route list is in `main.py:93,110,123`, `app/api/documents.py:24,116,138`, `app/api/entities.py:40,55,87` and `app/api/tenants.py:33,45`. Hardcoding the seeded users in the page would break DEC-008, because test users become environment-configurable. Rendering the list into the page at serve time was rejected by the human.

The human chose a **new paginated user-list API endpoint** at the Design-direction step (DEC-006) so the page stays a static file and reflects env config. The baseline policy requires every collection endpoint to paginate (`collection-endpoints-must-paginate`) and tenant isolation to be enforced independently of any generated query (`tenant-isolation-independent-of-ai-output`). The page must bootstrap the picker *before* any identity is chosen, which creates a chicken-and-egg problem with the stub `X-Tenant-ID` check in `app/middleware/auth.py:36-65`.

No new externally-reachable boundary is introduced: the endpoint is served on the same localhost port of a local/demo-only stack (DEC-002), and it returns only seeded stub identity labels. The threat-model rule is therefore not triggered while that boundary holds, but the auth exemption below is the specific fact to re-review if exposure changes.

## Decision
**Add `GET /api/users`, paginated like the existing document collection, sourced from effective settings, and exempt it from stub auth as a recorded bootstrap exception.**

- Query parameters: `limit` (int, 1–100, default 50), `offset` (int, ≥ 0, default 0), matching `app/api/documents.py:116-135`.
- Response: `200 {"users": [{"tenant_id": "tenantA", "username": "adminA", "role": "admin"}, ...], "total": N}`. `role` is `admin` | `user`; `total` is the unpaginated count. No passwords or secrets are returned.
- Errors: `422` for out-of-range `limit`/`offset` via FastAPI `Query` validation. No tenant-specific error, since the endpoint is not tenant-scoped.
- Data source: `settings.test_users` (from ADR-006), so env-configured identities appear without a page rebuild.
- `/api/users` is added to the exempt paths in `app/middleware/auth.py:27-34`. This is a **deliberate, recorded exception to FR-014**: the endpoint exposes only seeded demo identity labels needed to bootstrap the picker; documents, entities and corrections remain authenticated and tenant-scoped exactly as today. The exception is valid only under the local/demo boundary (DEC-002); exposing the stack externally re-triggers the threat-model rule and requires a fresh ADR.
- The page replaces its two free-text inputs with tenant and username `<select>` elements populated from this endpoint, and adds the entity `start_position`/`end_position` already returned by `app/services/entity.py:19-22,89-94` to the review table.

## Alternatives Considered
| Option | Why not chosen |
| --- | --- |
| Render the user list into the page at serve time | Rejected by the human; couples the static page to a server-side templating step. |
| Hardcode seeded users in the page | Breaks DEC-008 env configurability and produces a stale picker when `TEST_USERS` changes. |
| Keep free-text tenant/username inputs | Explicitly no longer an option after DEC-001; not a proper picker. |
| Require `X-Tenant-ID` on `/api/users` | The page cannot choose an identity before it has read the identity list; bootstrapping would fail. |
| Return an unbounded array | Violates `collection-endpoints-must-paginate`. |

## Consequences
- **Easier:** the picker always matches configured identities; the page remains a static HTML file with vanilla JS; one small, paginated, testable endpoint.
- **Harder:** a new API surface with pagination tests, and an auth exemption that must be justified and re-reviewed if the deployment boundary changes.
- **Accepted trade-offs:** unauthenticated local callers can enumerate demo usernames and roles, which is harmless only because they are stub identities on a local/demo stack with no tenant data; real data, real auth or external exposure would invalidate this decision.

## Related
- Requirement(s): FR-009, FR-010, FR-014, FR-015, FR-017, BR-006, BR-009, DEC-006
- Depends on: `004-containerised-deployment-topology.md`, `006-environment-based-configuration.md`
- Governance: `collection-endpoints-must-paginate`, `auth-check-required` (recorded bootstrap exception), `tenant-isolation-independent-of-ai-output` (tenant data scope unchanged)
