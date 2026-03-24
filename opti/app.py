"""Main application factory."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from opti.api.router import api_router, app_error_handler, generic_error_handler
from opti.core.config import settings
from opti.core.errors import AppError
from opti.core.lifecycle import lifespan
from opti.core.logging import get_logger

logger = get_logger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        docs_url="/docs" if settings.debug else None,
        redoc_url="/redoc" if settings.debug else None,
        lifespan=lifespan,
    )

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if settings.debug else ["http://localhost:5173", "http://localhost:5174", "http://192.168.1.58:5174"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register exception handlers
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(Exception, generic_error_handler)

    # Include API routes
    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health")
    async def health_check() -> dict[str, str]:
        """Health check endpoint."""
        return {"status": "healthy", "version": settings.app_version}

    return app


# Create the main application instance
app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "opti.app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
