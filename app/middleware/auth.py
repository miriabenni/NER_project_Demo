"""Stub authentication middleware — validates X-Tenant-ID header."""

import logging
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

logger = logging.getLogger(__name__)


class StubAuthMiddleware(BaseHTTPMiddleware):
    """Reads X-Tenant-ID header, validates tenant exists with configured users.

    Injects tenant_id and username into request.state. Returns 401 for
    missing or invalid header. The /health endpoint is exempt.

    The middleware reads configured tenants from the app's settings object.
    """

    def __init__(self, app, settings) -> None:
        super().__init__(app)
        self._settings = settings
        # Pre-build set of configured tenant ids
        self._configured_tenants: set[str] = set(settings.test_users.keys())

    async def dispatch(self, request: Request, call_next) -> JSONResponse:
        # Exempt /health from auth
        if request.url.path == "/health":
            return await call_next(request)

        # Exempt static files and the single-page application shell.
        # The page holds no tenant data; its API calls are still authenticated.
        if request.url.path == "/" or request.url.path.startswith("/static/"):
            return await call_next(request)

        tenant_id = request.headers.get("X-Tenant-ID")

        if not tenant_id:
            logger.warning("Request missing X-Tenant-ID header", extra={"path": request.url.path})
            return JSONResponse(
                status_code=401,
                content={"detail": "Missing X-Tenant-ID header"},
            )

        if tenant_id not in self._configured_tenants:
            logger.warning(
                "Unknown tenant in X-Tenant-ID header",
                extra={"tenant_id": tenant_id, "path": request.url.path},
            )
            return JSONResponse(
                status_code=401,
                content={"detail": f"Unknown tenant: {tenant_id}"},
            )

        # Check tenant has configured users
        users = self._settings.test_users.get(tenant_id, [])
        if not users:
            logger.warning(
                "Tenant has no configured users",
                extra={"tenant_id": tenant_id},
            )
            return JSONResponse(
                status_code=401,
                content={"detail": f"Tenant {tenant_id} has no configured users"},
            )

        # Inject tenant context into request state
        request.state.tenant_id = tenant_id

        # Look up username from X-Username header if present, otherwise default to first user
        username = request.headers.get("X-Username", "")
        matched_user = None
        if username:
            for u in users:
                if u["username"] == username:
                    matched_user = u
                    break
        if matched_user is None:
            matched_user = users[0] if users else {"username": "unknown", "role": "user"}

        request.state.username = matched_user["username"]
        request.state.role = matched_user["role"]

        response = await call_next(request)
        return response
