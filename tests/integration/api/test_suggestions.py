"""Integration tests for the suggestion API."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_create_suggestion(async_client: AsyncClient):
    """Test creating a suggestion."""
    payload = {
        "type": "task",
        "title": "Test suggestion",
        "description": "Test description",
        "priority": "medium",
        "source_data": {"pattern": "test"}
    }
    response = await async_client.post("/api/v1/suggestions", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test suggestion"
    assert data["status"] == "pending"


@pytest.mark.asyncio
async def test_list_suggestions(async_client: AsyncClient):
    """Test listing suggestions."""
    # Create a test suggestion first
    payload = {
        "type": "calendar_slot",
        "title": "Calendar suggestion",
        "description": "Time blocking suggestion",
        "priority": "high"
    }
    await async_client.post("/api/v1/suggestions", json=payload)

    response = await async_client.get("/api/v1/suggestions")
    assert response.status_code == 200
    data = response.json()
    assert len(data["suggestions"]) > 0
    assert "Calendar suggestion" in [s["title"] for s in data["suggestions"]]


@pytest.mark.asyncio
async def test_accept_suggestion(async_client: AsyncClient):
    """Test accepting a suggestion."""
    # Create a test suggestion
    payload = {
        "type": "task",
        "title": "Suggestion to accept",
        "priority": "medium"
    }
    create_response = await async_client.post("/api/v1/suggestions", json=payload)
    suggestion_id = create_response.json()["id"]

    # Accept the suggestion
    accept_response = await async_client.post(f"/api/v1/suggestions/{suggestion_id}/accept")
    assert accept_response.status_code == 200
    assert accept_response.json()["status"] == "accepted"


@pytest.mark.asyncio
async def test_reject_suggestion(async_client: AsyncClient):
    """Test rejecting a suggestion."""
    # Create a test suggestion
    payload = {
        "type": "deadline_reminder",
        "title": "Suggestion to reject",
        "priority": "low"
    }
    create_response = await async_client.post("/api/v1/suggestions", json=payload)
    suggestion_id = create_response.json()["id"]

    # Reject the suggestion
    reject_response = await async_client.post(f"/api/v1/suggestions/{suggestion_id}/reject")
    assert reject_response.status_code == 200
    assert reject_response.json()["status"] == "rejected"


@pytest.mark.asyncio
async def test_filter_suggestions_by_status(async_client: AsyncClient):
    """Test filtering suggestions by status."""
    # Create suggestions with different statuses
    await async_client.post("/api/v1/suggestions", json={
        "type": "task", "title": "Pending suggestion", "priority": "low"
    })
    
    # Create and accept a suggestion
    res = await async_client.post("/api/v1/suggestions", json={
        "type": "task", "title": "Accepted suggestion", "priority": "low"
    })
    suggestion_id = res.json()["id"]
    await async_client.post(f"/api/v1/suggestions/{suggestion_id}/accept")

    # Verify filtering
    pending_response = await async_client.get("/api/v1/suggestions?status=pending")
    assert pending_response.status_code == 200
    pending_data = pending_response.json()
    assert all(s["status"] == "pending" for s in pending_data["suggestions"])
    assert "Pending suggestion" in [s["title"] for s in pending_data["suggestions"]]

    accepted_response = await async_client.get("/api/v1/suggestions?status=accepted")
    assert accepted_response.status_code == 200
    accepted_data = accepted_response.json()
    assert all(s["status"] == "accepted" for s in accepted_data["suggestions"])
    assert "Accepted suggestion" in [s["title"] for s in accepted_data["suggestions"]]


@pytest.mark.asyncio
async def test_filter_suggestions_by_type(async_client: AsyncClient):
    """Test filtering suggestions by type."""
    # Create suggestions of different types
    await async_client.post("/api/v1/suggestions", json={
        "type": "task", "title": "Task suggestion", "priority": "high"
    })
    await async_client.post("/api/v1/suggestions", json={
        "type": "calendar_slot", "title": "Calendar suggestion", "priority": "medium"
    })

    # Filter by type=task
    task_response = await async_client.get("/api/v1/suggestions?type=task")
    assert task_response.status_code == 200
    task_data = task_response.json()
    assert all(s["type"] == "task" for s in task_data["suggestions"])
    assert "Task suggestion" in [s["title"] for s in task_data["suggestions"]]

    # Filter by type=calendar_slot
    calendar_response = await async_client.get("/api/v1/suggestions?type=calendar_slot")
    assert calendar_response.status_code == 200
    calendar_data = calendar_response.json()
    assert all(s["type"] == "calendar_slot" for s in calendar_data["suggestions"])
    assert "Calendar suggestion" in [s["title"] for s in calendar_data["suggestions"]]
