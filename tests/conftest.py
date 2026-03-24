"""Test configuration and fixtures."""

import os
import tempfile
from typing import AsyncGenerator, Generator
from contextlib import asynccontextmanager

import pytest
import pytest_asyncio
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

from opti.core.config import Settings
from opti.core.db import Database


@pytest.fixture(autouse=True)
def reset_db_singleton():
    """Reset the global database singleton before each test."""
    import opti.core.db
    opti.core.db._db = None
    yield
    opti.core.db._db = None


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


@pytest_asyncio.fixture
async def async_client(test_settings: Settings, initialized_db: Database) -> AsyncGenerator[AsyncClient, None]:
    """Create async test client with initialized database."""
    # Override the global DB instance with our test DB
    import opti.core.db
    opti.core.db._db = initialized_db
    
    # Create a test-specific lifespan that doesn't run migrations again
    @asynccontextmanager
    async def test_lifespan(app: FastAPI):
        # DB is already initialized by the fixture
        yield
        # Cleanup handled by fixture
    
    # Import and create app with test lifespan
    from opti.app import create_app
    app = create_app()
    app.router.lifespan_context = test_lifespan
    
    from httpx import ASGITransport
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as test_client:
        yield test_client


@pytest.fixture
def client(test_settings: Settings, initialized_db: Database) -> Generator[TestClient, None, None]:
    """Create test client with initialized database."""
    # Override the global DB instance with our test DB
    import opti.core.db
    opti.core.db._db = initialized_db
    
    # Create a test-specific lifespan that doesn't run migrations again
    @asynccontextmanager
    async def test_lifespan(app: FastAPI):
        # DB is already initialized by the fixture
        yield
        # Cleanup handled by fixture
    
    # Import and create app with test lifespan
    from opti.app import create_app
    app = create_app()
    app.router.lifespan_context = test_lifespan
    
    with TestClient(app) as test_client:
        yield test_client
