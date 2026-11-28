"""Tests for cross-tenant data isolation."""

import pytest

from app.database.connection import execute_insert, execute_query, get_connection
from app.middleware.isolation import TenantIsolationContext


async def _seed_tenants():
    """Insert both tenant records required by FK constraints."""
    await execute_insert("INSERT INTO tenants (id) VALUES (?)", ("tenantA",))
    await execute_insert("INSERT INTO tenants (id) VALUES (?)", ("tenantB",))


@pytest.mark.asyncio
async def test_isolation_tenant_a_sees_only_own_documents(inmem_db):
    """Tenant A queries return only tenant A records."""
    await _seed_tenants()

    # Seed documents for both tenants
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantA", "doc_a1.txt", "txt", 100),
    )
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantA", "doc_a2.txt", "txt", 200),
    )
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantB", "doc_b1.txt", "txt", 300),
    )

    # Query with isolation context for tenant A
    conn = await get_connection()
    try:
        ctx = TenantIsolationContext("tenantA")
        cursor = await ctx.execute(
            conn,
            "SELECT id, tenant_id, filename FROM documents",
            (),
        )
        rows = await cursor.fetchall()
        docs = [dict(row) for row in rows]

        assert len(docs) == 2
        for doc in docs:
            assert doc["tenant_id"] == "tenantA"
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_isolation_cross_tenant_returns_zero(inmem_db):
    """Tenant B sees zero of tenant A's records."""
    await _seed_tenants()

    # Seed documents for tenant A only
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantA", "doc_a1.txt", "txt", 100),
    )
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantA", "doc_a2.txt", "txt", 200),
    )

    # Query with isolation context for tenant B
    conn = await get_connection()
    try:
        ctx = TenantIsolationContext("tenantB")
        cursor = await ctx.execute(
            conn,
            "SELECT id, tenant_id, filename FROM documents",
            (),
        )
        rows = await cursor.fetchall()
        docs = [dict(row) for row in rows]

        assert len(docs) == 0
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_isolation_tenant_b_sees_own_documents(inmem_db):
    """Tenant B queries return only tenant B records."""
    await _seed_tenants()

    # Seed documents for both tenants
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantA", "doc_a1.txt", "txt", 100),
    )
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantB", "doc_b1.txt", "txt", 300),
    )
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes) VALUES (?, ?, ?, ?)",
        ("tenantB", "doc_b2.txt", "txt", 400),
    )

    # Query with isolation context for tenant B
    conn = await get_connection()
    try:
        ctx = TenantIsolationContext("tenantB")
        cursor = await ctx.execute(
            conn,
            "SELECT id, tenant_id, filename FROM documents",
            (),
        )
        rows = await cursor.fetchall()
        docs = [dict(row) for row in rows]

        assert len(docs) == 2
        for doc in docs:
            assert doc["tenant_id"] == "tenantB"
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_isolation_injects_tenant_into_select_with_where(inmem_db):
    """Isolation appends AND tenant_id=? to queries that already have WHERE."""
    await _seed_tenants()

    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
        "VALUES (?, ?, ?, ?, ?)",
        ("tenantA", "doc.txt", "txt", 100, "uploaded"),
    )
    await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
        "VALUES (?, ?, ?, ?, ?)",
        ("tenantA", "doc2.txt", "txt", 200, "complete"),
    )

    conn = await get_connection()
    try:
        ctx = TenantIsolationContext("tenantA")
        cursor = await ctx.execute(
            conn,
            "SELECT id, filename FROM documents WHERE processing_status = ?",
            ("uploaded",),
        )
        rows = await cursor.fetchall()
        docs = [dict(row) for row in rows]

        assert len(docs) == 1
        assert docs[0]["filename"] == "doc.txt"
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_isolation_context_requires_tenant_id():
    """Isolation context raises when tenant_id is not in request state."""
    from app.middleware.isolation import get_isolation_context
    from unittest.mock import MagicMock

    request = MagicMock()
    request.state.tenant_id = None

    with pytest.raises(ValueError, match="tenant_id not in request state"):
        get_isolation_context(request)
