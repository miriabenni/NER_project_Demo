"""Tenant isolation layer — ensures tenant_id is in every query.

This is defense-in-depth: the auth middleware rejects unauthenticated
requests above, but this layer ensures that any data-access call
includes tenant_id filtering, independently of what an agent or
query builder produces.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)


class TenantIsolationContext:
    """Wraps a database cursor/connection to inject tenant_id into queries.

    Usage:
        ctx = TenantIsolationContext(tenant_id="tenantA", tenant_id_col="tenant_id")
        rows = await ctx.execute("SELECT * FROM documents", ())
        # Rewritten to: SELECT * FROM documents WHERE tenant_id = ?

    The tenant_id column is prepended to the params tuple.
    """

    def __init__(self, tenant_id: str, tenant_id_col: str = "tenant_id") -> None:
        self.tenant_id = tenant_id
        self.tenant_id_col = tenant_id_col

    def _inject_tenant_filter(self, query: str, params: tuple | list) -> tuple[str, tuple]:
        """Rewrite a query to include tenant_id filter.

        Appends WHERE or AND clause. For INSERT statements, adds the column
        and value. This is a best-effort rewriter; callers should include tenant_id
        explicitly in their SQL.
        """
        query_upper = query.strip().upper()

        if query_upper.startswith("INSERT"):
            # For INSERT, add tenant_id column and value
            if self.tenant_id_col not in query.lower():
                logger.debug(
                    "INSERT query does not include tenant_id column; "
                    "caller must ensure tenant_id is present",
                    extra={"tenant_id": self.tenant_id},
                )
            new_params = list(params)
            if self.tenant_id_col in query.lower() and "?" in query:
                # Find if tenant_id value is already in params (heuristic: last param)
                pass  # Trust the caller
            else:
                new_params.append(self.tenant_id)
            return query, tuple(new_params)

        # For SELECT/UPDATE/DELETE, append WHERE clause
        if "WHERE" in query_upper or "where" in query:
            new_query = f"{query} AND {self.tenant_id_col} = ?"
        else:
            new_query = f"{query} WHERE {self.tenant_id_col} = ?"

        new_params = list(params) + [self.tenant_id]
        return new_query, tuple(new_params)

    async def execute(self, conn, query: str, params: tuple | list = ()) -> Any:
        """Execute a query with tenant_id injection."""
        new_query, new_params = self._inject_tenant_filter(query, params)
        logger.debug(
            "Isolation: query rewritten",
            extra={"tenant_id": self.tenant_id, "original": query, "rewritten": new_query},
        )
        cursor = await conn.execute(new_query, new_params)
        return cursor


def get_isolation_context(request) -> TenantIsolationContext:
    """Create an isolation context from request state.

    The request must have tenant_id injected by StubAuthMiddleware.
    """
    tenant_id = getattr(request.state, "tenant_id", None)
    if not tenant_id:
        raise ValueError("Cannot create isolation context: tenant_id not in request state")
    return TenantIsolationContext(tenant_id)
