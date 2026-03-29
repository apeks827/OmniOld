"""Test configuration and fixtures."""

import os
import tempfile
from pathlib import Path
from typing import AsyncGenerator, Generator
from contextlib import asynccontextmanager

import pytest
import pytest_asyncio
import aiosqlite
from fastapi import FastAPI
from httpx import AsyncClient, ASGITransport

from opti.core.config import Settings
from opti.core.db import Database


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add an opt-in switch for manual tests."""
    parser.addoption(
        "--manual",
        action="store_true",
        default=False,
        help="include tests from tests/manual",
    )


def pytest_ignore_collect(collection_path: Path, config: pytest.Config) -> bool:
    """Exclude tests/manual from default collection unless explicitly requested."""
    if config.getoption("--manual"):
        return False

    manual_root = (Path(__file__).parent / "manual").resolve()
    candidate = collection_path.resolve()
    return candidate == manual_root or manual_root in candidate.parents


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
        local_dev_bypass_enabled=True,  # Enable local bypass for tests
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


@pytest_asyncio.fixture
async def test_db(test_settings: Settings) -> AsyncGenerator[aiosqlite.Connection, None]:
    """Create test database connection for repositories."""
    db = Database(test_settings.database_url)
    await db.connect()
    
    # Run migrations (will use overridden settings)
    from opti.db.migrate import run_migrations
    await run_migrations()
    
    yield db.get_connection()
    
    await db.disconnect()


@pytest_asyncio.fixture
async def initialized_db(test_settings: Settings) -> AsyncGenerator[Database, None]:
    """Initialize database with Database wrapper for app-level tests."""
    db = Database(test_settings.database_url)
    await db.connect()
    
    # Run migrations (will use overridden settings)
    from opti.db.migrate import run_migrations
    await run_migrations()
    
    yield db
    
    await db.disconnect()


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
    
    # Use a client that connects from localhost to trigger local bypass
    transport = ASGITransport(app=app, client=("127.0.0.1", 12345))
    async with AsyncClient(transport=transport, base_url="http://testserver") as test_client:
        yield test_client


@pytest_asyncio.fixture
async def client(async_client: AsyncClient) -> AsyncGenerator[AsyncClient, None]:
    """Backward-compatible async client fixture alias."""
    yield async_client
