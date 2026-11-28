"""Async SQLite connection management with WAL mode."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

import aiosqlite

_db_path: str = "data/entities.db"
_pool: dict | None = None


async def init_connection_pool(database_path: str) -> None:
    """Initialize the database connection pool.

    Creates the database file's parent directories and ensures WAL mode is enabled.
    """
    global _db_path, _pool
    _db_path = database_path
    db_file = Path(database_path)
    db_file.parent.mkdir(parents=True, exist_ok=True)


async def get_connection() -> aiosqlite.Connection:
    """Get a new async SQLite connection with WAL mode.

    Each caller gets its own connection. This avoids the single-connection
    contention that would occur with a shared connection in async code.
    WAL mode allows concurrent reads while one writer is active.
    """
    conn = await aiosqlite.connect(_db_path)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA journal_mode=WAL")
    await conn.execute("PRAGMA foreign_keys=ON")
    return conn


@asynccontextmanager
async def get_db():
    """FastAPI dependency: get a database connection and commit/rollback on exit."""
    conn = await get_connection()
    try:
        yield conn
        await conn.commit()
    except Exception:
        await conn.rollback()
        raise
    finally:
        await conn.close()


async def execute_query(query: str, params: tuple | list = ()) -> list:
    """Execute a SELECT query and return all rows.

    Uses a short-lived connection. Callers should use parameterized queries.
    """
    conn = await get_connection()
    try:
        cursor = await conn.execute(query, params)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    finally:
        await conn.close()


async def execute_write(query: str, params: tuple | list = ()) -> int:
    """Execute an INSERT/UPDATE/DELETE and return the number of affected rows.

    Uses a short-lived connection with auto-commit.
    """
    conn = await get_connection()
    try:
        cursor = await conn.execute(query, params)
        await conn.commit()
        return cursor.rowcount
    finally:
        await conn.close()


async def execute_insert(query: str, params: tuple | list = ()) -> int:
    """Execute an INSERT and return the last inserted row id.

    Uses a short-lived connection with auto-commit.
    """
    conn = await get_connection()
    try:
        cursor = await conn.execute(query, params)
        await conn.commit()
        return cursor.lastrowid
    finally:
        await conn.close()
