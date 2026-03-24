"""Database connection management."""

import aiosqlite
from typing import AsyncIterator

# Note: DO NOT use @asynccontextmanager here for FastAPI dependencies.
# FastAPI Depends() expects a raw async generator yielding the value.

from opti.core.config import settings


class Database:
    """Database connection manager."""
    
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._connection: aiosqlite.Connection | None = None
    
    async def connect(self) -> None:
        """Open database connection."""
        if self._connection is None:
            # Extract path from sqlite URL
            path = self.db_path.replace("sqlite+aiosqlite:///", "")
            self._connection = await aiosqlite.connect(path)
            self._connection.row_factory = aiosqlite.Row
            # Enable foreign keys
            await self._connection.execute("PRAGMA foreign_keys = ON")
            await self._connection.commit()
    
    async def disconnect(self) -> None:
        """Close database connection."""
        if self._connection is not None:
            await self._connection.close()
            self._connection = None
    
    def get_connection(self) -> aiosqlite.Connection:
        """Get current connection."""
        if self._connection is None:
            raise RuntimeError("Database not connected")
        return self._connection


# Global database instance
_db: Database | None = None


def get_db() -> Database:
    """Get database instance."""
    global _db
    if _db is None:
        _db = Database(settings.database_url)
    return _db


async def get_db_connection() -> AsyncIterator[aiosqlite.Connection]:
    """Get database connection for dependency injection."""
    db = get_db()
    if db._connection is None:
        await db.connect()
    try:
        yield db.get_connection()
    finally:
        # Keep shared connection open for app lifetime / test reuse.
        pass
