"""Application lifecycle management."""

from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI

from opti.core.config import settings
from opti.core.db import get_db
from opti.core.logging import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan context manager."""
    # Startup
    logger.info("Starting up %s v%s", settings.app_name, settings.app_version)
    
    # Initialize database connection
    db = get_db()
    try:
        await db.connect()
        logger.info("Database connection established")
    except Exception as e:
        logger.error("Failed to connect to database: %s", e)
        raise
    
    # Run migrations
    try:
        from opti.db.migrate import run_migrations
        await run_migrations()
        logger.info("Database migrations completed")
        
        # Initialize default settings
        from opti.domains.settings.repository import SettingsRepository
        from opti.domains.settings.service import SettingsService
        repo = SettingsRepository(db.get_connection())
        service = SettingsService(repo)
        await service.set_default_settings()
        logger.info("Default settings initialized")
    except Exception as e:
        logger.error("Failed to run migrations: %s", e)
        raise

    logger.info("Startup completed")
    
    yield
    
    # Shutdown
    logger.info("Shutting down %s", settings.app_name)
    
    # Close database connection
    try:
        await db.disconnect()
        logger.info("Database connection closed")
    except Exception as e:
        logger.error("Error closing database connection: %s", e)
    
    logger.info("Shutdown completed")