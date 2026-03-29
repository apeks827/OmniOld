"""Main application factory."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from opti.api.auth import SESSION_COOKIE_NAME, SESSION_MAX_AGE_SECONDS
from opti.api.router import api_router, app_error_handler, generic_error_handler
from opti.core.config import settings
from opti.core.errors import AppError
from opti.core.lifecycle import lifespan
from opti.core.logging import clear_correlation_id, get_logger, set_correlation_id

logger = get_logger(__name__)


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    """Attach a correlation ID to each request and response."""

    async def dispatch(self, request: Request, call_next):
        correlation_id = set_correlation_id(request.headers.get("X-Correlation-ID"))
        request.state.correlation_id = correlation_id

        try:
            response = await call_next(request)
        finally:
            response_correlation_id = correlation_id
            clear_correlation_id()

        response.headers["X-Correlation-ID"] = response_correlation_id

        session_token = getattr(request.state, "session_token", None)
        if session_token:
            response.set_cookie(
                key=SESSION_COOKIE_NAME,
                value=session_token,
                httponly=True,
                secure=True,
                samesite="lax",
                max_age=SESSION_MAX_AGE_SECONDS,
            )

        return response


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

    app.add_middleware(CorrelationIdMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"]
        if settings.debug
        else [
            "http://localhost:5173",
            "http://localhost:5174",
            "http://192.168.1.58:5174",
            "https://t.me",
            "https://web.telegram.org",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Correlation-ID", "Set-Cookie"],
    )

    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(Exception, generic_error_handler)

    app.include_router(api_router, prefix="/api/v1")

    @app.get("/health")
    async def health_check() -> dict[str, str]:
        """Health check endpoint."""
        return {"status": "healthy", "version": settings.app_version}

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "opti.app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
    )
