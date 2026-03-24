"""FastAPI application entry point."""
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from opti.api.routers import tasks
from opti.api.routers import calendar
from opti.api.routers import ui
from opti.api.routers import pages
from opti.api.routers import suggestions
from opti.db.connection import get_database
from opti.shared.config import get_config
from opti.shared.errors import OptiException
from opti.shared.logging import setup_logging, get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Application lifespan manager."""
    # Startup
    config = get_config()
    setup_logging()
    logger.info(f"Starting Opti application on port {config.server.port}")
    
    # Initialize database connection
    db = get_database()
    await db.migrate()
    await db.connect()
    logger.info(f"Database connected and migrated at {db.db_path}")
    
    yield
    
    # Shutdown
    await db.close()
    logger.info("Application shutdown complete")


app = FastAPI(
    title="Opti API",
    description="Personal life optimization system",
    version="0.1.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="opti/api/static"), name="static")

# Include routers
app.include_router(tasks.router)
app.include_router(calendar.router)
app.include_router(suggestions.router, prefix="/api/v1")
app.include_router(ui.router)
app.include_router(pages.router)


@app.exception_handler(OptiException)
async def opti_exception_handler(request: Request, exc: OptiException) -> JSONResponse:
    """Handle Opti-specific exceptions."""
    logger.error(
        f"Application error: {type(exc).__name__} - {str(exc)} at {request.url.path}"
    )
    return JSONResponse(
        status_code=400,
        content={
            "error": type(exc).__name__,
            "message": str(exc)
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Handle unexpected exceptions."""
    logger.error(
        f"Unexpected error: {type(exc).__name__} - {str(exc)} at {request.url.path}"
    )
    return JSONResponse(
        status_code=500,
        content={
            "error": "InternalServerError",
            "message": "An unexpected error occurred"
        }
    )


@app.get("/health")
async def health_check() -> dict[str, str]:
    """Health check endpoint."""
    db = get_database()
    db_healthy = await db.health_check()
    
    if not db_healthy:
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "unavailable"
            }
        )
    
    return {
        "status": "healthy",
        "database": "connected"
    }


@app.get("/")
async def root() -> dict[str, str]:
    """Root endpoint."""
    return {
        "name": "Opti API",
        "version": "0.1.0",
        "docs": "/docs"
    }
