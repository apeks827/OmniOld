"""Database migration runner."""

from pathlib import Path
from typing import Sequence

import aiosqlite

from opti.core.errors import MigrationError
from opti.core.logging import get_logger

logger = get_logger(__name__)


def _get_migrations_path() -> Path:
    """Get path to migrations directory."""
    return Path(__file__).parent / "migrations"


def _get_db_path() -> str:
    """Extract database file path from settings."""
    # Import here to get current settings value
    from opti.core.config import settings
    
    url = settings.database_url
    if url.startswith("sqlite+aiosqlite:///"):
        # Handle both relative and absolute paths
        path_part = url[len("sqlite+aiosqlite:///"):]
        if path_part.startswith("/"):
            # Absolute path: sqlite+aiosqlite:///absolute/path.db
            return path_part
        else:
            # Relative path: sqlite+aiosqlite:///./relative.db or sqlite+aiosqlite:///relative.db
            return path_part
    elif url.startswith("sqlite:///"):
        return url[len("sqlite:///"):]
    else:
        # For other formats, just strip the protocol
        parts = url.split(":///")
        return parts[-1] if len(parts) > 1 else url


async def _ensure_migrations_table(conn: aiosqlite.Connection) -> None:
    """Ensure schema_migrations table exists."""
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
    """)
    await conn.commit()


async def _get_applied_migrations(conn: aiosqlite.Connection) -> set[str]:
    """Get set of applied migration versions."""
    cursor = await conn.execute("SELECT version FROM schema_migrations ORDER BY version")
    rows = await cursor.fetchall()
    return {row[0] for row in rows}


def _get_migration_files() -> Sequence[Path]:
    """Get ordered list of migration files."""
    migrations_path = _get_migrations_path()
    if not migrations_path.exists():
        raise MigrationError("Migrations directory not found", {"path": str(migrations_path)})
    
    files = sorted(migrations_path.glob("*.sql"))
    if not files:
        raise MigrationError("No migration files found", {"path": str(migrations_path)})
    
    return files


async def _apply_migration(conn: aiosqlite.Connection, file_path: Path) -> None:
    """Apply a single migration file."""
    version = file_path.stem
    logger.info("Applying migration: %s", version)
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            sql = f.read()
        
        # Execute migration SQL
        await conn.executescript(sql)
        
        # Record migration
        await conn.execute(
            "INSERT INTO schema_migrations (version) VALUES (?)",
            (version,)
        )
        await conn.commit()
        logger.info("Migration applied successfully: %s", version)
    except Exception as e:
        await conn.rollback()
        raise MigrationError(
            f"Failed to apply migration {version}: {e}",
            {"version": version, "file": str(file_path), "error": str(e)}
        )


async def run_migrations() -> None:
    """Run pending database migrations."""
    db_path = _get_db_path()
    migration_files = _get_migration_files()
    
    logger.info("Running migrations on database: %s", db_path)
    
    conn = await aiosqlite.connect(db_path)
    try:
        await _ensure_migrations_table(conn)
        applied = await _get_applied_migrations(conn)
        
        for file_path in migration_files:
            version = file_path.stem
            if version not in applied:
                await _apply_migration(conn, file_path)
            else:
                logger.debug("Skipping already applied migration: %s", version)
        
        logger.info("All migrations completed")
    finally:
        await conn.close()