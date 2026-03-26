"""Unit tests for API error response contract."""

from fastapi.testclient import TestClient

from opti.app import create_app
from opti.core.errors import AppError


def test_apperror_returns_flat_error_contract() -> None:
    """AppError should return a flat error body and preserve status code."""
    app = create_app()

    @app.get("/test-app-error")
    async def trigger_app_error() -> None:
        raise AppError(
            code="test_error",
            message="Test app error",
            status_code=418,
            details={"extra": "info"},
        )

    with TestClient(app) as client:
        response = client.get("/test-app-error")

    assert response.status_code == 418
    data = response.json()
    assert data["code"] == "test_error"
    assert data["message"] == "Test app error"
    assert "extra" in data["details"]
    assert data["details"]["extra"] == "info"
    # Verify correlation ID is present
    assert "correlation_id" in data["details"]


def test_generic_exception_returns_flat_500_contract() -> None:
    """Unexpected exceptions should return the flat internal server error body."""
    app = create_app()

    @app.get("/test-unexpected-error")
    async def trigger_unexpected_error() -> None:
        raise ValueError("boom")

    with TestClient(app, raise_server_exceptions=False) as client:
        response = client.get("/test-unexpected-error")

    assert response.status_code == 500
    data = response.json()
    assert data["code"] == "internal_server_error"
    assert data["message"] == "An unexpected error occurred"
    # Verify correlation ID is present
    assert "correlation_id" in data["details"]
