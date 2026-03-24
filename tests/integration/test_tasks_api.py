"""Integration tests for Tasks API endpoints."""

import pytest
from datetime import datetime
from fastapi.testclient import TestClient

from opti.domains.tasks.models import TaskStatus, TaskPriority


def test_create_task_success(client: TestClient):
    """Test successful task creation."""
    payload = {
        "title": "Test Task",
        "description": "Test Description",
        "status": "pending",
        "priority": "medium",
        "due_date": "2024-12-31T23:59:59"
    }
    
    response = client.post("/api/v1/tasks", json=payload)
    
    assert response.status_code == 201
    data = response.json()
    assert data["title"] == "Test Task"
    assert data["description"] == "Test Description"
    assert data["status"] == "pending"
    assert data["priority"] == "medium"
    assert data["due_date"] == "2024-12-31T23:59:59"
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


def test_create_task_validation_error(client: TestClient):
    """Test task creation with validation error."""
    payload = {
        "title": "",  # Empty title should fail
        "description": "Test Description"
    }
    
    response = client.post("/api/v1/tasks", json=payload)
    
    assert response.status_code == 422
    data = response.json()
    assert "detail" in data


def test_list_tasks_empty(client: TestClient):
    """Test listing tasks when none exist."""
    response = client.get("/api/v1/tasks")
    
    assert response.status_code == 200
    data = response.json()
    assert data["tasks"] == []
    assert data["total"] == 0
    assert data["limit"] == 100
    assert data["offset"] == 0


def test_list_tasks_with_data(client: TestClient):
    """Test listing tasks with existing data."""
    # Create a few tasks first
    client.post("/api/v1/tasks", json={"title": "Task 1"})
    client.post("/api/v1/tasks", json={"title": "Task 2"})
    
    response = client.get("/api/v1/tasks")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data["tasks"]) == 2
    assert data["total"] == 2
    assert data["limit"] == 100
    assert data["offset"] == 0
    # Tasks should be sorted by created_at DESC (most recent first)
    assert data["tasks"][0]["title"] == "Task 2"
    assert data["tasks"][1]["title"] == "Task 1"


def test_list_tasks_with_status_filter(client: TestClient):
    """Test listing tasks with status filter."""
    # Create tasks with different statuses
    client.post("/api/v1/tasks", json={"title": "Pending Task", "status": "pending"})
    client.post("/api/v1/tasks", json={"title": "Completed Task", "status": "completed"})
    
    # Filter by pending status
    response = client.get("/api/v1/tasks?status=pending")
    
    assert response.status_code == 200
    data = response.json()
    assert len(data["tasks"]) == 1
    assert data["tasks"][0]["title"] == "Pending Task"
    assert data["tasks"][0]["status"] == "pending"
    assert data["total"] == 1


def test_get_task_success(client: TestClient):
    """Test getting a single task by ID."""
    # Create a task first
    create_response = client.post("/api/v1/tasks", json={"title": "Test Task"})
    task_id = create_response.json()["id"]
    
    response = client.get(f"/api/v1/tasks/{task_id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == task_id
    assert data["title"] == "Test Task"
    assert data["status"] == "pending"


def test_get_task_not_found(client: TestClient):
    """Test getting a non-existent task."""
    response = client.get("/api/v1/tasks/nonexistent-id")
    
    assert response.status_code == 404
    data = response.json()
    assert "code" in data
    assert data["message"] == "Task not found"


def test_update_task_success(client: TestClient):
    """Test updating a task."""
    # Create a task first
    create_response = client.post("/api/v1/tasks", json={
        "title": "Original Title",
        "description": "Original Description"
    })
    task_id = create_response.json()["id"]
    
    # Update the task
    update_payload = {
        "title": "Updated Title",
        "description": "Updated Description",
        "status": "completed",
        "priority": "high"
    }
    
    response = client.patch(f"/api/v1/tasks/{task_id}", json=update_payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == task_id
    assert data["title"] == "Updated Title"
    assert data["description"] == "Updated Description"
    assert data["status"] == "completed"
    assert data["priority"] == "high"


def test_complete_task_success(client: TestClient):
    """Test completing a task."""
    # Create a task first
    create_response = client.post("/api/v1/tasks", json={"title": "Test Task"})
    task_id = create_response.json()["id"]
    
    # Complete the task
    response = client.post(f"/api/v1/tasks/{task_id}/complete")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == task_id
    assert data["status"] == "completed"
    assert data["completed_at"] is not None


def test_complete_already_completed_task(client: TestClient):
    """Test completing an already completed task (should be idempotent)."""
    # Create and complete a task
    create_response = client.post("/api/v1/tasks", json={"title": "Test Task"})
    task_id = create_response.json()["id"]
    
    # Complete it first time
    client.post(f"/api/v1/tasks/{task_id}/complete")
    
    # Try to complete it again
    response = client.post(f"/api/v1/tasks/{task_id}/complete")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == task_id
    assert data["status"] == "completed"


def test_delete_task_success(client: TestClient):
    """Test deleting a task."""
    # Create a task first
    create_response = client.post("/api/v1/tasks", json={"title": "Test Task"})
    task_id = create_response.json()["id"]
    
    # Delete the task
    response = client.delete(f"/api/v1/tasks/{task_id}")
    
    assert response.status_code == 204
    
    # Verify task is gone
    get_response = client.get(f"/api/v1/tasks/{task_id}")
    assert get_response.status_code == 404


def test_delete_task_not_found(client: TestClient):
    """Test deleting a non-existent task."""
    response = client.delete("/api/v1/tasks/nonexistent-id")
    
    # DELETE should be idempotent, so it might return 204 even if not found
    # But let's check the actual behavior
    # Based on our implementation, it should raise NotFoundError
    assert response.status_code == 404


def test_pagination_limit_and_offset(client: TestClient):
    """Test pagination with limit and offset."""
    # Create several tasks
    for i in range(5):
        client.post("/api/v1/tasks", json={"title": f"Task {i}"})
    
    # Get first 2 tasks
    response = client.get("/api/v1/tasks?limit=2&offset=0")
    data = response.json()
    assert len(data["tasks"]) == 2
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 0
    
    # Get next 2 tasks
    response = client.get("/api/v1/tasks?limit=2&offset=2")
    data = response.json()
    assert len(data["tasks"]) == 2
    assert data["total"] == 5
    assert data["limit"] == 2
    assert data["offset"] == 2


def test_pagination_validation(client: TestClient):
    """Test pagination parameter validation."""
    # Test invalid limit (too high)
    response = client.get("/api/v1/tasks?limit=2000")
    assert response.status_code == 400  # Changed from 422 to 400 (custom validation error)
    
    # Test invalid limit (negative)
    response = client.get("/api/v1/tasks?limit=-1")
    assert response.status_code == 400  # Changed from 422 to 400 (custom validation error)
    
    # Test invalid offset (negative)
    response = client.get("/api/v1/tasks?offset=-1")
    assert response.status_code == 400  # Changed from 422 to 400 (custom validation error)