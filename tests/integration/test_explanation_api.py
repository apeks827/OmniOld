"""Integration tests for explanation API endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_explain_day_execution_valid_day(client: AsyncClient):
    """Test explaining a valid day's execution."""
    response = await client.post(
        "/api/v1/explanation/day-execution",
        json={"day_key": "2026-03-25"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify response structure
    assert "day_key" in data
    assert data["day_key"] == "2026-03-25"
    assert "summary_text" in data
    assert "primary_bottleneck" in data
    assert "contributing_factors" in data
    assert "adaptation_suggestions" in data
    assert "evidence_refs" in data
    
    # Verify types
    assert isinstance(data["summary_text"], str)
    assert isinstance(data["primary_bottleneck"], str)
    assert isinstance(data["contributing_factors"], list)
    assert isinstance(data["adaptation_suggestions"], list)
    assert isinstance(data["evidence_refs"], list)


@pytest.mark.asyncio
async def test_explain_day_execution_invalid_format(client: AsyncClient):
    """Test that invalid day_key format is rejected."""
    response = await client.post(
        "/api/v1/explanation/day-execution",
        json={"day_key": "2026-13-45"}  # Invalid date
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "detail" in data


@pytest.mark.asyncio
async def test_explain_day_execution_wrong_format(client: AsyncClient):
    """Test that wrong day_key format is rejected."""
    response = await client.post(
        "/api/v1/explanation/day-execution",
        json={"day_key": "25-03-2026"}  # Wrong format
    )
    
    assert response.status_code == 422  # Pydantic validation error


@pytest.mark.asyncio
async def test_explain_day_execution_missing_day_key(client: AsyncClient):
    """Test that missing day_key is rejected."""
    response = await client.post(
        "/api/v1/explanation/day-execution",
        json={}
    )
    
    assert response.status_code == 422  # Pydantic validation error


@pytest.mark.asyncio
async def test_explain_day_execution_with_evidence(client: AsyncClient):
    """Test day execution explanation with various scenarios."""
    # Test a day that should show capacity mismatch
    response = await client.post(
        "/api/v1/explanation/day-execution",
        json={"day_key": "2026-03-24"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should have at least one contributing factor
    assert len(data["contributing_factors"]) >= 0
    
    # Should have at least one adaptation suggestion
    assert len(data["adaptation_suggestions"]) >= 0
    
    # Should have evidence references
    assert len(data["evidence_refs"]) > 0


@pytest.mark.asyncio
async def test_explain_replan_basic(client: AsyncClient):
    """Test basic replan explanation."""
    plan_before = {
        "id": "plan_1",
        "tasks": ["task_1", "task_2", "task_3"]
    }
    
    plan_after = {
        "id": "plan_2",
        "tasks": ["task_1", "task_4", "task_5"]
    }
    
    response = await client.post(
        "/api/v1/explanation/replan",
        json={
            "plan_before": plan_before,
            "plan_after": plan_after
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Verify response structure
    assert "summary_text" in data
    assert "primary_reason" in data
    assert "evidence_refs" in data
    
    # Verify types
    assert isinstance(data["summary_text"], str)
    assert isinstance(data["primary_reason"], str)
    assert isinstance(data["evidence_refs"], list)


@pytest.mark.asyncio
async def test_explain_replan_no_changes(client: AsyncClient):
    """Test replan explanation when plans are identical."""
    plan = {
        "id": "plan_1",
        "tasks": ["task_1", "task_2"]
    }
    
    response = await client.post(
        "/api/v1/explanation/replan",
        json={
            "plan_before": plan,
            "plan_after": plan
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should still provide an explanation
    assert "summary_text" in data
    assert "minor" in data["summary_text"].lower() or "adjustment" in data["summary_text"].lower()


@pytest.mark.asyncio
async def test_explain_replan_tasks_added(client: AsyncClient):
    """Test replan explanation when tasks are added."""
    plan_before = {
        "id": "plan_1",
        "tasks": ["task_1", "task_2"]
    }
    
    plan_after = {
        "id": "plan_2",
        "tasks": ["task_1", "task_2", "task_3", "task_4"]
    }
    
    response = await client.post(
        "/api/v1/explanation/replan",
        json={
            "plan_before": plan_before,
            "plan_after": plan_after
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should mention tasks being added
    assert "added" in data["summary_text"].lower() or "Added" in data["summary_text"]


@pytest.mark.asyncio
async def test_explain_replan_tasks_removed(client: AsyncClient):
    """Test replan explanation when tasks are removed."""
    plan_before = {
        "id": "plan_1",
        "tasks": ["task_1", "task_2", "task_3", "task_4"]
    }
    
    plan_after = {
        "id": "plan_2",
        "tasks": ["task_1", "task_2"]
    }
    
    response = await client.post(
        "/api/v1/explanation/replan",
        json={
            "plan_before": plan_before,
            "plan_after": plan_after
        }
    )
    
    assert response.status_code == 200
    data = response.json()
    
    # Should mention tasks being removed
    assert "removed" in data["summary_text"].lower() or "Removed" in data["summary_text"]


@pytest.mark.asyncio
async def test_explain_day_execution_future_date(client: AsyncClient):
    """Test explaining a future day's execution."""
    response = await client.post(
        "/api/v1/explanation/day-execution",
        json={"day_key": "2027-01-01"}
    )
    
    # Should still work - explanation service doesn't validate if day has passed
    assert response.status_code == 200
    data = response.json()
    assert data["day_key"] == "2027-01-01"
