"""Test fixtures for Opti tests."""
import asyncio
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncIterator, Iterator
from uuid import uuid4

import pytest
import pytest_asyncio

from opti.db.connection import Database
from opti.shared.config import Config, DatabaseConfig, LLMConfig


@pytest.fixture(scope="session")
def event_loop() -> Iterator[asyncio.AbstractEventLoop]:
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture
async def test_db() -> AsyncIterator[Database]:
    """Create temporary test database."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = Path(f.name)
    
    db = Database(str(db_path))
    
    # Connect and run migrations
    await db.connect()
    
    # Load and execute migration
    migration_path = Path(__file__).parent.parent / "opti" / "db" / "migrations" / "0001_init_core.sql"
    if migration_path.exists():
        with open(migration_path) as f:
            migration_sql = f.read()
        await db.execute_script(migration_sql)
    
    yield db
    
    await db.close()
    db_path.unlink(missing_ok=True)


@pytest.fixture
def test_config() -> Config:
    """Test configuration."""
    return Config(
        database=DatabaseConfig(path=":memory:"),
        llm=LLMConfig(api_key="test-key")
    )


@pytest_asyncio.fixture
async def test_user(test_db: Database) -> dict[str, str]:
    """Create test user."""
    user_id = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    
    async with test_db.transaction() as conn:
        await conn.execute(
            """
            INSERT INTO users (id, username, display_name, timezone, language_preference, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, "test_user", "Test User", "Europe/Moscow", "ru", now, now)
        )
    
    return {
        "id": user_id,
        "username": "test_user",
        "display_name": "Test User",
        "timezone": "Europe/Moscow",
        "language_preference": "ru"
    }


# Override get_database for tests
@pytest.fixture(autouse=True)
def override_get_database(test_db):
    """Override get_database to use test database."""
    import opti.db.connection
    original_get_database = opti.db.connection.get_database
    opti.db.connection._database = test_db
    yield
    opti.db.connection._database = None
    opti.db.connection.get_database = original_get_database
