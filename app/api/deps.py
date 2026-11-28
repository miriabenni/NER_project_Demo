"""Shared API dependencies for authenticated tenant context."""

from fastapi import HTTPException
from starlette.requests import Request


def get_tenant_id_from_request(request: Request) -> str:
    """Extract tenant_id from authenticated request state."""
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise HTTPException(status_code=401, detail="Authentication required")
    return tenant_id
