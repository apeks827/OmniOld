"""Integration test for task duration estimation field."""

import pytest
from httpx import AsyncClient

from opti.core.db import get_db
from opti.domains.tasks.repository import TaskRepository


@pytest.mark.asyncio
async def test_create_task_with_duration(async_client: AsyncClient):
    """Test creating a task with estimated_duration_minutes."""
    payload = {
        "title": "Task with duration",
        "description": "Should take about 90 minutes",
        "estimated_duration_minutes": 90,
    }

    response = await async_client.post("/api/v1/tasks", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Task with duration"
    assert data["estimated_duration_minutes"] == 90


@pytest.mark.asyncio
async def test_create_task_without_duration(async_client: AsyncClient):
    """Test creating a task without estimated_duration_minutes (should be null)."""
    payload = {
        "title": "Task without duration",
        "description": "Duration unknown",
    }

    response = await async_client.post("/api/v1/tasks", json=payload)

    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Task without duration"
    assert data["estimated_duration_minutes"] is None


@pytest.mark.asyncio
async def test_update_task_duration(async_client: AsyncClient):
    """Test updating a task's estimated_duration_minutes."""
    # Create task without duration
    create_response = await async_client.post(
        "/api/v1/tasks",
        json={"title": "Task to update", "estimated_duration_minutes": None},
    )
    task_id = create_response.json()["id"]

    # Update with duration
    update_response = await async_client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"estimated_duration_minutes": 120},
    )

    assert update_response.status_code == 200
    data = update_response.json()
    assert data["estimated_duration_minutes"] == 120


@pytest.mark.asyncio
async def test_task_duration_persists_in_database(async_client: AsyncClient):
    """Test that estimated_duration_minutes is correctly persisted and retrieved."""
    # Create task via API
    create_response = await async_client.post(
        "/api/v1/tasks",
        json={
            "title": "Persistence test",
            "estimated_duration_minutes": 45,
        },
    )
    task_id = create_response.json()["id"]

    # Retrieve directly from repository
    task_repo = TaskRepository(get_db().get_connection())
    task = await task_repo.get_task_by_id(task_id)

    assert task.estimated_duration_minutes == 45


@pytest.mark.asyncio
async def test_list_tasks_includes_duration(async_client: AsyncClient):
    """Test that list endpoint includes estimated_duration_minutes."""
    await async_client.post(
        "/api/v1/tasks",
        json={"title": "Task 1", "estimated_duration_minutes": 30},
    )
    await async_client.post(
        "/api/v1/tasks",
        json={"title": "Task 2", "estimated_duration_minutes": 60},
    )

    response = await async_client.get("/api/v1/tasks")

    assert response.status_code == 200
    data = response.json()
    assert len(data["tasks"]) == 2
    assert all("estimated_duration_minutes" in task for task in data["tasks"])
    durations = {task["estimated_duration_minutes"] for task in data["tasks"]}
    assert durations == {30, 60}
