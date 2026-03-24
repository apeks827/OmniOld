"""Test configuration and fixtures."""

import os
import tempfile
from typing import AsyncGenerator, Generator

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from opti.app import create_app
from opti.core.config import Settings
from opti.core.db import Database


@pytest.fixture
def test_settings() -> Generator[Settings, None, None]:
    """Create test settings with temporary database."""
    # Create a temporary database file
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)  # Close the file descriptor
    
    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{db_path}",
        debug=True,
    )
    
    # Override global settings
    import opti.core.config
    original_settings = opti.core.config.settings
    opti.core.config.settings = settings
    
    yield settings
    
    # Restore original settings
    opti.core.config.settings = original_settings
    
    # Cleanup: remove temporary database file
    if os.path.exists(db_path):
        os.unlink(db_path)


@pytest.fixture
def test_db(test_settings: Settings) -> Generator[Database, None, None]:
    """Create test database instance."""
    db = Database(test_settings.database_url)
    yield db
    # Cleanup handled by test_settings fixture


@pytest_asyncio.fixture
async def initialized_db(test_db: Database) -> AsyncGenerator[Database, None]:
    """Initialize database with connection and migrations."""
    await test_db.connect()
    
    # Run migrations (will use overridden settings)
    from opti.db.migrate import run_migrations
    await run_migrations()
    
    yield test_db
    
    await test_db.disconnect()


@pytest.fixture
def client(test_settings: Settings) -> Generator[TestClient, None, None]:
    """Create test client."""
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client