"""Dependency injection for FastAPI routes."""
from typing import AsyncIterator

from opti.db.connection import Database, get_database


async def get_db() -> AsyncIterator[Database]:
    """Dependency to get database connection."""
    db = get_database()
    try:
        yield db
    finally:
        # Connection is managed globally, don't close here
        pass
