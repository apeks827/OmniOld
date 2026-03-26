"""Integration tests for unified error storage."""

from __future__ import annotations

from fastapi import status

from opti.core.errors import AppError


async def test_frontend_error_report_is_stored(client) -> None:
    payload = {
        "error_type": "TypeError",
        "message": "Cannot read properties of undefined",
        "level": "ERROR",
        "correlation_id": "corr-frontend-1",
        "context": {
            "user_agent": "pytest-browser",
            "route": "/tasks",
            "component": "TaskList",
            "recent_actions": ["click:create-task"],
        },
        "stack_trace": "TypeError: boom\n at TaskList.vue:1",
        "session_id": "session-1",
        "user_id": "user-1",
    }

    response = await client.post("/api/v1/errors/frontend", json=payload)

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert data["source"] == "frontend"
    assert data["error_type"] == "TypeError"
    assert data["correlation_id"] == "corr-frontend-1"
    assert data["context"]["route"] == "/tasks"

    list_response = await client.get("/api/v1/errors", params={"correlation_id": "corr-frontend-1"})
    assert list_response.status_code == status.HTTP_200_OK
    body = list_response.json()
    assert body["total"] >= 1
    assert any(event["correlation_id"] == "corr-frontend-1" for event in body["events"])


async def test_app_error_is_persisted_with_correlation_id(client) -> None:
    from opti.app import create_app

    app = create_app()

    @app.get("/api/v1/test-error-storage-app-error")
    async def trigger_error() -> None:
        raise AppError(
            code="storage_test_error",
            message="Stored app error",
            status_code=418,
            details={"feature": "error-storage"},
        )

    from httpx import ASGITransport, AsyncClient

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as temp_client:
        response = await temp_client.get("/api/v1/test-error-storage-app-error", headers={"X-Correlation-ID": "corr-backend-1"})

    assert response.status_code == 418
    data = response.json()
    assert data["details"]["correlation_id"] == "corr-backend-1"

    list_response = await client.get("/api/v1/errors", params={"correlation_id": "corr-backend-1"})
    assert list_response.status_code == status.HTTP_200_OK
    body = list_response.json()
    assert any(event["source"] == "backend" for event in body["events"])
    assert any(event["error_type"] == "storage_test_error" for event in body["events"])


async def test_unexpected_exception_is_persisted(client) -> None:
    from opti.app import create_app

    app = create_app()

    @app.get("/api/v1/test-error-storage-unexpected")
    async def trigger_unexpected() -> None:
        raise ValueError("unexpected-storage-boom")

    from httpx import ASGITransport, AsyncClient

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as temp_client:
        response = await temp_client.get("/api/v1/test-error-storage-unexpected", headers={"X-Correlation-ID": "corr-backend-2"})

    assert response.status_code == 500
    data = response.json()
    assert data["details"]["correlation_id"] == "corr-backend-2"

    correlated = await client.get("/api/v1/errors/correlation/corr-backend-2")
    assert correlated.status_code == status.HTTP_200_OK
    body = correlated.json()
    assert body["total"] >= 1
    assert any(event["source"] == "backend" and event["error_type"] == "ValueError" for event in body["events"])


async def test_error_stats_include_frontend_and_backend(client) -> None:
    await client.post(
        "/api/v1/errors/frontend",
        json={
            "error_type": "NetworkError",
            "message": "frontend stats marker",
            "level": "WARNING",
            "correlation_id": "corr-stats-frontend",
        },
    )

    stats_response = await client.get("/api/v1/errors/stats")
    assert stats_response.status_code == status.HTTP_200_OK
    stats = stats_response.json()
    assert stats["total_count"] >= 1
    assert "frontend" in stats["by_source"] or "backend" in stats["by_source"]


async def test_bulk_frontend_error_report(client) -> None:
    response = await client.post(
        "/api/v1/errors/frontend/bulk",
        json={
            "errors": [
                {
                    "error_type": "ReferenceError",
                    "message": "bulk frontend error 1",
                    "level": "ERROR",
                    "correlation_id": "corr-bulk-1",
                },
                {
                    "error_type": "PromiseError",
                    "message": "bulk frontend error 2",
                    "level": "WARNING",
                    "correlation_id": "corr-bulk-2",
                },
            ]
        },
    )

    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert len(data) == 2
    assert {item["correlation_id"] for item in data} == {"corr-bulk-1", "corr-bulk-2"}
