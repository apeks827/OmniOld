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
        """Execute a SQL script, handling both batch and individual statements."""
        async with self.get_connection() as conn:
            # Try executescript first (works for most migrations)
            try:
                await conn.executescript(sql)
                await conn.commit()
                return
            except sqlite3.OperationalError as e:
                # If executescript fails (e.g., with ALTER TABLE), 
                # fall back to executing statements one by one
                try:
                    await conn.rollback()
                except:
                    pass  # No transaction to rollback
            
            # Split SQL into individual statements
            statements = [s.strip() for s in sql.split(';') if s.strip()]
            
            # Execute statements one by one with proper transaction handling
            for statement in statements:
                if not statement:
                    continue
                    
                try:
                    await conn.execute(statement)
                    await conn.commit()
                except sqlite3.OperationalError as stmt_error:
                    error_msg = str(stmt_error).lower()
                    # Skip idempotency errors
                    if any(phrase in error_msg for phrase in [
                        'duplicate column name',
                        'already exists',
                        'table already exists'
                    ]):
                        # Rollback failed statement and continue
                        try:
                            await conn.rollback()
                        except:
                            pass
                        continue
                    raise
    
    async def migrate(self) -> None:
        """Run initial migrations."""
        from pathlib import Path
        
        # Ensure migration tracking table exists
        async with self.get_connection() as conn:
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    migration_name TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
            """)
            await conn.commit()
        
        # Get the migrations directory
        migrations_dir = Path(__file__).parent / "migrations"
        
        if not migrations_dir.exists():
            return
        
        # Discover all .sql migration files and sort by filename
        migration_files = sorted(migrations_dir.glob("*.sql"))
        
        # Execute each migration in order if not already applied
        for migration_path in migration_files:
            migration_name = migration_path.name
            
            # Check if migration already applied
            async with self.get_connection() as conn:
                cursor = await conn.execute(
                    "SELECT 1 FROM schema_migrations WHERE migration_name = ?",
                    (migration_name,)
                )
                already_applied = await cursor.fetchone() is not None
            
            if already_applied:
                continue
            
            # Read and execute migration
            with open(migration_path) as f:
                migration_sql = f.read()
            
            await self.execute_script(migration_sql)
            
            # Record migration as applied
            async with self.get_connection() as conn:
                from datetime import datetime, timezone
                await conn.execute(
                    "INSERT INTO schema_migrations (migration_name, applied_at) VALUES (?, ?)",
                    (migration_name, datetime.now(timezone.utc).isoformat())
                )
                await conn.commit()
    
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
