"""Integration tests for task scoring API endpoints."""

from datetime import datetime, timedelta

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_get_pending_tasks_scored_api(async_client: AsyncClient) -> None:
    """Test the GET /api/v1/tasks/scored endpoint."""
    # Create test tasks with various properties
    task_data_1 = {
        "title": "Urgent overdue task",
        "priority": "urgent",
        "due_date": (datetime.now() - timedelta(days=1)).isoformat(),
        "estimated_duration_minutes": 30,
    }
    task_data_2 = {
        "title": "Low priority distant due date",
        "priority": "low",
        "due_date": (datetime.now() + timedelta(days=30)).isoformat(),
        "estimated_duration_minutes": 60,
    }
    task_data_3 = {
        "title": "Medium priority due soon",
        "priority": "medium",
        "due_date": (datetime.now() + timedelta(hours=12)).isoformat(),
        "estimated_duration_minutes": 45,
    }
    task_data_4 = {
        "title": "Completed task (should be excluded)",
        "priority": "high",
        "status": "completed",
        "estimated_duration_minutes": 90,
    }
    
    # Create tasks
    response1 = await async_client.post("/api/v1/tasks", json=task_data_1)
    assert response1.status_code == 201
    task1_id = response1.json()["id"]
    
    response2 = await async_client.post("/api/v1/tasks", json=task_data_2)
    assert response2.status_code == 201
    task2_id = response2.json()["id"]
    
    response3 = await async_client.post("/api/v1/tasks", json=task_data_3)
    assert response3.status_code == 201
    task3_id = response3.json()["id"]
    
    response4 = await async_client.post("/api/v1/tasks", json=task_data_4)
    assert response4.status_code == 201
    task4_id = response4.json()["id"]
    
    # Mark task 4 as completed
    response4_complete = await async_client.post(f"/api/v1/tasks/{task4_id}/complete")
    assert response4_complete.status_code == 200
    
    # Get scored tasks
    response = await async_client.get("/api/v1/tasks/scored")
    assert response.status_code == 200
    
    data = response.json()
    assert "tasks" in data
    assert "total" in data
    assert data["total"] == 3  # Should exclude completed task
    
    scored_tasks = data["tasks"]
    assert len(scored_tasks) == 3
    
    # Verify that tasks are sorted by score descending
    scores = [item["scheduling_score"] for item in scored_tasks]
    assert scores == sorted(scores, reverse=True)
    
    # Verify that the urgent overdue task has the highest score
    highest_scored = scored_tasks[0]
    assert highest_scored["task"]["id"] == task1_id
    assert highest_scored["scheduling_score"] == 95  # Urgent (70) + Overdue (25)
    
    # Verify that the low priority distant due date has the lowest score among pending
    lowest_scored = scored_tasks[-1]
    assert lowest_scored["task"]["id"] == task2_id
    assert lowest_scored["scheduling_score"] == 10  # Low (10) + No urgency (0)
    
    # Verify that the medium priority due soon has middle score
    middle_scored = scored_tasks[1]
    assert middle_scored["task"]["id"] == task3_id
    assert middle_scored["scheduling_score"] == 50  # Medium (30) + Due <24h (20)


@pytest.mark.asyncio
async def test_get_pending_tasks_scored_api_empty_when_no_pending_tasks(async_client: AsyncClient) -> None:
    """Test the GET /api/v1/tasks/scored endpoint when no pending tasks exist."""
    # Create a completed task only
    task_data = {
        "title": "Completed task only",
        "priority": "high",
        "estimated_duration_minutes": 60,
    }
    response = await async_client.post("/api/v1/tasks", json=task_data)
    assert response.status_code == 201
    task_id = response.json()["id"]
    
    # Complete the task
    response_complete = await async_client.post(f"/api/v1/tasks/{task_id}/complete")
    assert response_complete.status_code == 200
    
    # Get scored tasks
    response = await async_client.get("/api/v1/tasks/scored")
    assert response.status_code == 200
    
    data = response.json()
    assert data["tasks"] == []
    assert data["total"] == 0


@pytest.mark.asyncio
async def test_get_pending_tasks_scored_api_respects_limit(async_client: AsyncClient) -> None:
    """Test the GET /api/v1/tasks/scored endpoint respects limit parameter."""
    # Create multiple tasks
    for i in range(5):
        task_data = {
            "title": f"Task {i}",
            "priority": "medium",
            "estimated_duration_minutes": 30,
        }
        response = await async_client.post("/api/v1/tasks", json=task_data)
        assert response.status_code == 201
    
    # Get scored tasks with limit
    response = await async_client.get("/api/v1/tasks/scored?limit=3")
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["tasks"]) == 3
    assert data["total"] == 3  # Total reflects what was returned with limit


@pytest.mark.asyncio
async def test_get_pending_tasks_scored_api_sorts_by_score_desc(async_client: AsyncClient) -> None:
    """Test the GET /api/v1/tasks/scored endpoint sorts tasks by score descending."""
    # Create tasks with different expected scores
    # Task 1: Urgent + overdue = 70 + 25 = 95
    task_data_1 = {
        "title": "Urgent overdue task",
        "priority": "urgent",
        "due_date": (datetime.now() - timedelta(days=1)).isoformat(),
        "estimated_duration_minutes": 30,
    }
    # Task 2: High + due in 2 days = 50 + 10 = 60
    task_data_2 = {
        "title": "High priority due in 2 days",
        "priority": "high",
        "due_date": (datetime.now() + timedelta(days=2)).isoformat(),
        "estimated_duration_minutes": 30,
    }
    # Task 3: Medium + due in 20 hours = 30 + 20 = 50
    task_data_3 = {
        "title": "Medium priority due in 20 hours",
        "priority": "medium",
        "due_date": (datetime.now() + timedelta(hours=20)).isoformat(),
        "estimated_duration_minutes": 30,
    }
    # Task 4: Low + no due date = 10 + 0 = 10
    task_data_4 = {
        "title": "Low priority no due date",
        "priority": "low",
        "estimated_duration_minutes": 30,
    }
    
    response1 = await async_client.post("/api/v1/tasks", json=task_data_1)
    response2 = await async_client.post("/api/v1/tasks", json=task_data_2)
    response3 = await async_client.post("/api/v1/tasks", json=task_data_3)
    response4 = await async_client.post("/api/v1/tasks", json=task_data_4)
    
    assert response1.status_code == 201
    assert response2.status_code == 201
    assert response3.status_code == 201
    assert response4.status_code == 201
    
    # Get scored tasks
    response = await async_client.get("/api/v1/tasks/scored")
    assert response.status_code == 200
    
    data = response.json()
    scores = [item["scheduling_score"] for item in data["tasks"]]
    
    # Should be in descending order: 95, 60, 50, 10
    expected_scores = [95, 60, 50, 10]
    assert scores == expected_scores
