"""Database schema initialization — all 6 tables and 7 indexes."""

import logging
from pathlib import Path

from app.database.connection import execute_write, get_connection

logger = logging.getLogger(__name__)

# SQL for creating all tables
TABLES: list[str] = [
    """
    CREATE TABLE IF NOT EXISTS tenants (
        id TEXT PRIMARY KEY,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS tenant_entity_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT NOT NULL,
        entity_type TEXT NOT NULL CHECK(entity_type IN ('PER', 'ORG', 'LOC', 'MISC')),
        display_label TEXT NOT NULL DEFAULT '',
        FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT NOT NULL,
        tenant_id TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('admin', 'user')),
        FOREIGN KEY (tenant_id) REFERENCES tenants(id),
        UNIQUE(username, tenant_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id TEXT NOT NULL,
        filename TEXT NOT NULL,
        format TEXT NOT NULL CHECK(format IN ('txt', 'pdf')),
        size_bytes INTEGER NOT NULL,
        upload_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        processing_status TEXT NOT NULL DEFAULT 'uploaded'
            CHECK(processing_status IN ('uploaded', 'extracting', 'complete', 'error')),
        storage_path TEXT,
        error_message TEXT,
        FOREIGN KEY (tenant_id) REFERENCES tenants(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS extracted_entities (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        document_id INTEGER NOT NULL,
        tenant_id TEXT NOT NULL,
        matched_text TEXT NOT NULL,
        entity_type TEXT NOT NULL CHECK(entity_type IN ('PER', 'ORG', 'LOC', 'MISC')),
        confidence REAL NOT NULL,
        start_position INTEGER NOT NULL,
        end_position INTEGER NOT NULL,
        model_name TEXT NOT NULL,
        extraction_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (document_id) REFERENCES documents(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS entity_corrections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        entity_id INTEGER NOT NULL,
        tenant_id TEXT NOT NULL,
        original_value TEXT NOT NULL,
        corrected_value TEXT,
        correction_type TEXT NOT NULL CHECK(correction_type IN ('correct', 'wrong', 'corrected')),
        user_id INTEGER NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (entity_id) REFERENCES extracted_entities(id),
        FOREIGN KEY (user_id) REFERENCES users(id)
    )
    """,
]

# Indexes for query performance
INDEXES: list[str] = [
    "CREATE INDEX IF NOT EXISTS idx_documents_tenant_id ON documents(tenant_id)",
    "CREATE INDEX IF NOT EXISTS idx_documents_status ON documents(processing_status)",
    "CREATE INDEX IF NOT EXISTS idx_entities_document_id ON extracted_entities(document_id)",
    "CREATE INDEX IF NOT EXISTS idx_entities_tenant_id ON extracted_entities(tenant_id)",
    "CREATE INDEX IF NOT EXISTS idx_entities_type ON extracted_entities(entity_type)",
    "CREATE INDEX IF NOT EXISTS idx_corrections_entity_id ON entity_corrections(entity_id)",
    "CREATE INDEX IF NOT EXISTS idx_tenant_entity_types_tenant ON tenant_entity_types(tenant_id)",
]


async def init_db() -> None:
    """Create all tables and indexes on first run.

    If the database already exists with valid tables, no modification is attempted.
    """
    conn = await get_connection()
    try:
        for sql in TABLES:
            await conn.execute(sql)
        for sql in INDEXES:
            await conn.execute(sql)
        await conn.commit()
        logger.info("Database schema initialized: 6 tables, 7 indexes")
    finally:
        await conn.close()


async def schema_exists() -> bool:
    """Check if the schema has already been initialized."""
    db_file = Path("data/entities.db")
    if not db_file.exists():
        return False
    conn = await get_connection()
    try:
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='tenants'"
        )
        row = await cursor.fetchone()
        return row is not None
    finally:
        await conn.close()
