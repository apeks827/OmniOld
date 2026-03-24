"""Async SQLite connection management."""
import asyncio
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator, Optional

import aiosqlite


class Database:
    """Async SQLite database connection manager."""
    
    def __init__(self, db_path: str):
        self.db_path = Path(db_path).expanduser().absolute()
        self._connection: Optional[aiosqlite.Connection] = None
        
    async def connect(self) -> aiosqlite.Connection:
        """Connect to the database."""
        if self._connection is None:
            # Ensure parent directory exists
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            
            self._connection = await aiosqlite.connect(
                self.db_path,
                check_same_thread=False
            )
            
            # Enable WAL mode for better concurrency
            await self._connection.execute("PRAGMA journal_mode=WAL")
            
            # Enable foreign key constraints
            await self._connection.execute("PRAGMA foreign_keys=ON")
            
            # Configure cache size (4MB)
            await self._connection.execute("PRAGMA cache_size=-4000")
            
            # Configure temp store
            await self._connection.execute("PRAGMA temp_store=memory")
        
        return self._connection
    
    async def close(self) -> None:
        """Close the database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None
    
    @asynccontextmanager
    async def get_connection(self) -> AsyncIterator[aiosqlite.Connection]:
        """Get a database connection as an async context manager."""
        conn = await self.connect()
        try:
            yield conn
        except Exception:
            # Don't close connection on exception - keep it alive
            raise
    
    @asynccontextmanager
    async def transaction(self) -> AsyncIterator[aiosqlite.Connection]:
        """Get a connection with automatic transaction management."""
        conn = await self.connect()
        try:
            await conn.execute("BEGIN IMMEDIATE")
            yield conn
            await conn.commit()
        except Exception:
            await conn.rollback()
            raise
    
    async def execute_script(self, sql: str) -> None:
        """Execute a SQL script."""
        async with self.get_connection() as conn:
            await conn.executescript(sql)
            await conn.commit()
    
    async def migrate(self) -> None:
        """Run initial migrations."""
        from pathlib import Path
        
        # Get the path to the migration file
        migration_path = Path(__file__).parent / "migrations" / "0001_init_core.sql"
        
        if migration_path.exists():
            with open(migration_path) as f:
                migration_sql = f.read()
            
            # Execute migration script
            await self.execute_script(migration_sql)
    
    async def health_check(self) -> bool:
        """Check if database is accessible."""
        try:
            async with self.get_connection() as conn:
                await conn.execute("SELECT 1")
                return True
        except Exception:
            return False


# Global database instance
_database: Optional[Database] = None


def get_database(db_path: Optional[str] = None) -> Database:
    """Get global database instance."""
    global _database
    if _database is None:
        if db_path is None:
            from ..shared.config import get_config
            db_path = get_config().database.get_path()
        _database = Database(str(db_path))
    return _database
