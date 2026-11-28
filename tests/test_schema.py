"""Tests for database schema creation and constraints."""

import pytest

from app.database.connection import get_connection, execute_insert, execute_write
from app.database.schema import TABLES, INDEXES, init_db


@pytest.mark.asyncio
async def test_tables_created(inmem_db):
    """All 6 tables exist after schema initialization."""
    conn = await get_connection()
    try:
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        tables = [row["name"] for row in await cursor.fetchall()]

        expected = [
            "documents",
            "entity_corrections",
            "extracted_entities",
            "tenant_entity_types",
            "tenants",
            "users",
        ]
        assert tables == expected, f"Expected {expected}, got {tables}"
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_indexes_created(inmem_db):
    """All 7 indexes exist after schema initialization."""
    conn = await get_connection()
    try:
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND sql LIKE 'CREATE INDEX%' ORDER BY name"
        )
        indexes = [row["name"] for row in await cursor.fetchall()]

        expected = [
            "idx_corrections_entity_id",
            "idx_documents_status",
            "idx_documents_tenant_id",
            "idx_entities_document_id",
            "idx_entities_tenant_id",
            "idx_entities_type",
            "idx_tenant_entity_types_tenant",
        ]
        for exp in expected:
            assert exp in indexes, f"Missing index: {exp}"
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_wal_mode_enabled(inmem_db):
    """WAL journal mode is set on connection."""
    conn = await get_connection()
    try:
        cursor = await conn.execute("PRAGMA journal_mode")
        row = await cursor.fetchone()
        assert row["journal_mode"] == "wal", f"Expected wal, got {row['journal_mode']}"
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_user_role_constraint(inmem_db):
    """Users table CHECK constraint enforces admin|user roles."""
    # Seed tenant first (required by FK)
    await execute_insert(
        "INSERT INTO tenants (id) VALUES (?)",
        ("tenantA",),
    )

    # Valid role
    rowid = await execute_insert(
        "INSERT INTO users (username, tenant_id, role) VALUES (?, ?, ?)",
        ("valid_user", "tenantA", "admin"),
    )
    assert rowid is not None

    # Invalid role should fail
    with pytest.raises(Exception):
        await execute_write(
            "INSERT INTO users (username, tenant_id, role) VALUES (?, ?, ?)",
            ("invalid_user", "tenantA", "superadmin"),
        )


@pytest.mark.asyncio
async def test_document_status_constraint(inmem_db):
    """Documents table CHECK constraint enforces valid processing_status."""
    # Seed tenant first (required by FK)
    await execute_insert(
        "INSERT INTO tenants (id) VALUES (?)",
        ("tenantA",),
    )

    # Valid status
    rowid = await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
        "VALUES (?, ?, ?, ?, ?)",
        ("tenantA", "test.txt", "txt", 100, "uploaded"),
    )
    assert rowid is not None

    # Invalid status should fail
    with pytest.raises(Exception):
        await execute_write(
            "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
            "VALUES (?, ?, ?, ?, ?)",
            ("tenantA", "bad.txt", "txt", 100, "invalid_status"),
        )


@pytest.mark.asyncio
async def test_entity_type_constraint(inmem_db):
    """Extracted entities CHECK constraint enforces PER|ORG|LOC|MISC."""
    # Seed tenant first (required by FK)
    await execute_insert(
        "INSERT INTO tenants (id) VALUES (?)",
        ("tenantA",),
    )

    # Insert a document first (needed for FK)
    doc_id = await execute_insert(
        "INSERT INTO documents (tenant_id, filename, format, size_bytes, processing_status) "
        "VALUES (?, ?, ?, ?, ?)",
        ("tenantA", "test.txt", "txt", 100, "uploaded"),
    )

    # Valid entity type
    rowid = await execute_insert(
        "INSERT INTO extracted_entities (document_id, tenant_id, matched_text, entity_type, "
        "confidence, start_position, end_position, model_name) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (doc_id, "tenantA", "Alice", "PER", 0.95, 0, 5, "dslim/bert-base-NER"),
    )
    assert rowid is not None

    # Invalid entity type should fail
    with pytest.raises(Exception):
        await execute_write(
            "INSERT INTO extracted_entities (document_id, tenant_id, matched_text, entity_type, "
            "confidence, start_position, end_position, model_name) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (doc_id, "tenantA", "X", "INVALID", 0.5, 0, 1, "dslim/bert-base-NER"),
        )


@pytest.mark.asyncio
async def test_tenant_insert(inmem_db):
    """Tenant record can be created with TEXT PK."""
    rowid = await execute_insert(
        "INSERT INTO tenants (id) VALUES (?)",
        ("test_tenant",),
    )
    assert rowid is not None


@pytest.mark.asyncio
async def test_format_constraint(inmem_db):
    """Documents format CHECK constraint enforces txt|pdf."""
    # Seed tenant first (required by FK)
    await execute_insert(
        "INSERT INTO tenants (id) VALUES (?)",
        ("tenantA",),
    )

    with pytest.raises(Exception):
        await execute_write(
            "INSERT INTO documents (tenant_id, filename, format, size_bytes) "
            "VALUES (?, ?, ?, ?)",
            ("tenantA", "test.docx", "docx", 100),
        )
