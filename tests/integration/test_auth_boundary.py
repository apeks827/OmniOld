"""Integration tests for auth boundary and local dev bypass."""

from __future__ import annotations

from contextlib import asynccontextmanager

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient


def create_test_lifespan():
    @asynccontextmanager
    async def test_lifespan(app: FastAPI):
        yield

    return test_lifespan


async def build_client(
    initialized_db,
    test_settings,
    *,
    bypass_enabled: bool,
    client_host: str,
) -> AsyncClient:
    import opti.core.db
    from opti.app import create_app

    test_settings.local_dev_bypass_enabled = bypass_enabled
    opti.core.db._db = initialized_db

    app = create_app()
    app.router.lifespan_context = create_test_lifespan()
    transport = ASGITransport(app=app, client=(client_host, 12345))
    return AsyncClient(transport=transport, base_url="http://testserver")


@pytest.mark.asyncio
async def test_health_endpoint_is_public(client: AsyncClient) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_api_v1_health_endpoint_is_public(client: AsyncClient) -> None:
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


@pytest.mark.asyncio
async def test_telegram_login_is_public_but_validates_input(client: AsyncClient) -> None:
    response = await client.post("/api/v1/auth/telegram/login", json={"init_data": ""})
    assert response.status_code == 422

    response = await client.post("/api/v1/auth/telegram/login", json={})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_protected_endpoint_requires_auth_by_default(test_settings, initialized_db) -> None:
    async with await build_client(
        initialized_db,
        test_settings,
        bypass_enabled=False,
        client_host="10.0.0.5",
    ) as remote_client:
        response = await remote_client.get("/api/v1/tasks")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_session_endpoint_requires_auth_by_default(test_settings, initialized_db) -> None:
    async with await build_client(
        initialized_db,
        test_settings,
        bypass_enabled=False,
        client_host="10.0.0.5",
    ) as remote_client:
        response = await remote_client.get("/api/v1/auth/telegram/session")

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_docs_remain_exposed_in_debug(client: AsyncClient) -> None:
    response = await client.get("/docs")
    assert response.status_code == 200

    response = await client.get("/redoc")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_local_dev_bypass_allows_protected_endpoint(test_settings, initialized_db) -> None:
    async with await build_client(
        initialized_db,
        test_settings,
        bypass_enabled=True,
        client_host="127.0.0.1",
    ) as local_client:
        response = await local_client.get("/api/v1/tasks")

    assert response.status_code == 200


@pytest.mark.asyncio
async def test_local_dev_bypass_does_not_allow_non_whitelisted_host(
    test_settings,
    initialized_db,
) -> None:
    async with await build_client(
        initialized_db,
        test_settings,
        bypass_enabled=True,
        client_host="10.0.0.5",
    ) as remote_client:
        response = await remote_client.get("/api/v1/tasks")

    assert response.status_code == 401
