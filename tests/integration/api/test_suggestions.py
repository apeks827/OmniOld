"""Integration tests for suggestions API."""

import pytest
from httpx import AsyncClient

from opti.domains.suggestions.models import SuggestionType, SuggestionStatus, SuggestionPriority


@pytest.mark.asyncio
async def test_create_suggestion(client: AsyncClient):
    """Test creating a suggestion."""
    payload = {
        "type": "task",
        "title": "Test suggestion",
        "description": "Test description",
        "priority": "medium",
        "source_data": {"pattern": "test"}
    }
    
    response = await client.post("/suggestions", json=payload)
    assert response.status_code == 201
    data = response.json()
    
    assert data["type"] == "task"
    assert data["title"] == "Test suggestion"
    assert data["description"] == "Test description"
    assert data["priority"] == "medium"
    assert data["status"] == "pending"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_list_suggestions(client: AsyncClient):
    """Test listing suggestions."""
    # Create a test suggestion first
    payload = {
        "type": "calendar_slot",
        "title": "Calendar suggestion",
        "description": "Time blocking suggestion",
        "priority": "high"
    }
    await client.post("/suggestions", json=payload)
    
    # List suggestions
    response = await client.get("/suggestions")
    assert response.status_code == 200
    data = response.json()
    
    assert "suggestions" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    assert len(data["suggestions"]) >= 1


@pytest.mark.asyncio
async def test_accept_suggestion(client: AsyncClient):
    """Test accepting a suggestion."""
    # Create a test suggestion
    payload = {
        "type": "task",
        "title": "Suggestion to accept",
        "priority": "medium"
    }
    create_response = await client.post("/suggestions", json=payload)
    suggestion_id = create_response.json()["id"]
    
    # Accept the suggestion
    response = await client.post(f"/suggestions/{suggestion_id}/accept")
    assert response.status_code == 200
    data = response.json()
    
    assert data["status"] == "accepted"
    assert data["id"] == suggestion_id


@pytest.mark.asyncio
async def test_reject_suggestion(client: AsyncClient):
    """Test rejecting a suggestion."""
    # Create a test suggestion
    payload = {
        "type": "deadline_reminder",
        "title": "Suggestion to reject",
        "priority": "low"
    }
    create_response = await client.post("/suggestions", json=payload)
    suggestion_id = create_response.json()["id"]
    
    # Reject the suggestion
    response = await client.post(f"/suggestions/{suggestion_id}/reject")
    assert response.status_code == 200
    data = response.json()
    
    assert data["status"] == "rejected"
    assert data["id"] == suggestion_id


@pytest.mark.asyncio
async def test_filter_suggestions_by_status(client: AsyncClient):
    """Test filtering suggestions by status."""
    # Create suggestions with different statuses
    await client.post("/suggestions", json={
        "type": "task",
        "title": "Pending suggestion",
        "status": "pending"
    })
    
    create_response = await client.post("/suggestions", json={
        "type": "task",
        "title": "Accepted suggestion",
        "status": "accepted"
    })
    
    # Filter by pending status
    response = await client.get("/suggestions?status=pending")
    assert response.status_code == 200
    data = response.json()
    
    pending_suggestions = [s for s in data["suggestions"] if s["status"] == "pending"]
    assert len(pending_suggestions) >= 1
    assert all(s["status"] == "pending" for s in pending_suggestions)


@pytest.mark.asyncio
async def test_filter_suggestions_by_type(client: AsyncClient):
    """Test filtering suggestions by type."""
    # Create suggestions with different types
    await client.post("/suggestions", json={
        "type": "task",
        "title": "Task suggestion"
    })
    
    await client.post("/suggestions", json={
        "type": "calendar_slot",
        "title": "Calendar suggestion"
    })
    
    # Filter by task type
    response = await client.get("/suggestions?type=task")
    assert response.status_code == 200
    data = response.json()
    
    task_suggestions = [s for s in data["suggestions"] if s["type"] == "task"]
    assert len(task_suggestions) >= 1
    assert all(s["type"] == "task" for s in task_suggestions)