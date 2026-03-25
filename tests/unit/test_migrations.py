"""Unit tests for database migrations."""

import os
import tempfile

import pytest
import aiosqlite

from opti.core.errors import MigrationError
from opti.db.migrate import (
    _ensure_migrations_table,
    _get_applied_migrations,
    run_migrations,
)


@pytest.mark.asyncio
async def test_ensure_migrations_table() -> None:
    """Test that migrations table is created correctly."""
    # Create temporary database
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    try:
        conn = await aiosqlite.connect(db_path)
        
        # Ensure table is created
        await _ensure_migrations_table(conn)
        
        # Verify table exists
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
        )
        result = await cursor.fetchone()
        assert result is not None
        assert result[0] == "schema_migrations"
        
        await conn.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


@pytest.mark.asyncio
async def test_get_applied_migrations_empty() -> None:
    """Test getting applied migrations from empty table."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    try:
        conn = await aiosqlite.connect(db_path)
        await _ensure_migrations_table(conn)
        
        applied = await _get_applied_migrations(conn)
        assert applied == set()
        
        await conn.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


@pytest.mark.asyncio
async def test_get_applied_migrations_with_data() -> None:
    """Test getting applied migrations with existing data."""
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    
    try:
        conn = await aiosqlite.connect(db_path)
        await _ensure_migrations_table(conn)
        
        # Insert test migrations
        await conn.execute(
            "INSERT INTO schema_migrations (version) VALUES (?)",
            ("0001_core",)
        )
        await conn.execute(
            "INSERT INTO schema_migrations (version) VALUES (?)",
            ("0002_tasks",)
        )
        await conn.commit()
        
        applied = await _get_applied_migrations(conn)
        assert applied == {"0001_core", "0002_tasks"}
        
        await conn.close()
    finally:
        if os.path.exists(db_path):
            os.unlink(db_path)


@pytest.mark.asyncio
async def test_run_migrations_creates_core_tables(test_settings) -> None:
    """Test that running migrations creates core tables."""
    # Run migrations (uses test_settings via fixture override)
    await run_migrations()
    
    # Extract db path from test settings
    db_path = test_settings.database_url.replace("sqlite+aiosqlite:///", "")
    
    # Connect and verify
    conn = await aiosqlite.connect(db_path)
    try:
        # Check schema_migrations table exists
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_migrations'"
        )
        result = await cursor.fetchone()
        assert result is not None
        
        # Check app_metadata table exists
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='app_metadata'"
        )
        result = await cursor.fetchone()
        assert result is not None
        
        # Check that 0001_core migration was applied
        cursor = await conn.execute(
            "SELECT version FROM schema_migrations WHERE version = '0001_core'"
        )
        result = await cursor.fetchone()
        assert result is not None

        # Check Stage 4 adaptation materialization columns exist
        cursor = await conn.execute("PRAGMA table_info(adaptation_candidates)")
        columns = await cursor.fetchall()
        column_names = {column[1] for column in columns}
        assert "action_spec_json" in column_names
        assert "applied_entity_type" in column_names
        assert "applied_entity_id" in column_names
        assert "applied_result_json" in column_names
        assert "applied_at" in column_names

        # Check applied_at index exists
        cursor = await conn.execute(
            "SELECT name FROM sqlite_master WHERE type='index' AND name='idx_adaptation_candidates_applied_at'"
        )
        result = await cursor.fetchone()
        assert result is not None

        # Check 0012_task_duration migration columns exist
        cursor = await conn.execute("PRAGMA table_info(tasks)")
        columns = await cursor.fetchall()
        column_names = {column[1] for column in columns}
        assert "estimated_duration_minutes" in column_names

        cursor = await conn.execute("PRAGMA table_info(task_candidates)")
        columns = await cursor.fetchall()
        column_names = {column[1] for column in columns}
        assert "estimated_duration_minutes" in column_names
    finally:
        await conn.close()


@pytest.mark.asyncio
async def test_run_migrations_is_idempotent(test_settings) -> None:
    """Test that running migrations multiple times is safe."""
    # Run migrations twice
    await run_migrations()
    await run_migrations()
    
    # Extract db path from test settings
    db_path = test_settings.database_url.replace("sqlite+aiosqlite:///", "")
    
    # Should not raise an error and should not duplicate entries
    conn = await aiosqlite.connect(db_path)
    try:
        cursor = await conn.execute("SELECT COUNT(*) FROM schema_migrations WHERE version = '0001_core'")
        result = await cursor.fetchone()
        assert result[0] == 1  # Should only have one entry
    finally:
        await conn.close()