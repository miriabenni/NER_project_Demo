"""Shared pytest configuration and fixtures for the entity extraction service."""

import asyncio
import tempfile
from pathlib import Path

import pytest
import pytest_asyncio

from app.config import Settings
from app.database.connection import execute_write, get_connection, init_connection_pool
from app.database.schema import TABLES, INDEXES


@pytest_asyncio.fixture
async def inmem_db():
    """Create a temporary file-based SQLite database with full schema for each test.

    Each test gets its own fresh database in a temp file. The file is cleaned
    up after the test completes.
    """
    import app.database.connection as conn_module

    # Create a temp file for the database
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    db_path = tmp.name
    tmp.close()

    original_path = conn_module._db_path
    conn_module._db_path = db_path

    # Initialize schema on this connection
    conn = await get_connection()
    try:
        for sql in TABLES:
            await conn.execute(sql)
        for sql in INDEXES:
            await conn.execute(sql)
        await conn.commit()
    finally:
        await conn.close()

    yield db_path

    # Cleanup
    conn_module._db_path = original_path
    try:
        Path(db_path).unlink()
    except FileNotFoundError:
        pass
    # Also remove WAL and SHM files
    for suffix in ("-wal", "-shm"):
        try:
            Path(db_path + suffix).unlink()
        except FileNotFoundError:
            pass


@pytest.fixture
def settings():
    """Default test settings."""
    return Settings({
        "server_port": 8000,
        "database_path": ":memory:",
        "upload_dir": "data/uploads",
        "max_upload_size_mb": 10,
        "model_name": "dslim/bert-base-NER",
        "model_cache_dir": "models",
        "test_users": {
            "tenantA": [
                {"username": "adminA", "role": "admin"},
                {"username": "userA", "role": "user"},
            ],
            "tenantB": [
                {"username": "adminB", "role": "admin"},
                {"username": "userB", "role": "user"},
            ],
        },
    })


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for the test module."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()
