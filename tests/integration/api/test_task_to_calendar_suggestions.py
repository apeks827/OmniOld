"""Integration tests for task-to-calendar suggestions (Stage 8)."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient

from opti.core.db import get_db
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.suggestions.models import (
    AdaptationActionSpec,
    AdaptationActionType,
    AdaptationCandidate,
    BottleneckType,
    CandidateKind,
    DailyReview,
    SuggestionStatus,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskPriority
from opti.domains.tasks.repository import TaskRepository


@pytest.mark.asyncio
async def test_generate_task_to_calendar_suggestions_for_high_scored_tasks(async_client: AsyncClient):
    """Generate task-to-calendar suggestions for high scored pending tasks with duration."""
    # Create high priority tasks with duration
    task_repo = TaskRepository(get_db().get_connection())
    
    # High priority urgent task with due date and duration - should get suggestion
    important_task = await task_repo.create_task(
        title="Важная встреча с подготовкой",
        priority=TaskPriority.URGENT,
        due_date=datetime.now() + timedelta(hours=12),
        estimated_duration_minutes=90,
    )
    
    # High priority task with duration but no due date - should get suggestion
    high_task = await task_repo.create_task(
        title="Подготовить презентацию",
        priority=TaskPriority.HIGH,
        estimated_duration_minutes=120,
    )
    
    # Low priority task - should not get suggestion
    await task_repo.create_task(
        title="Прочитать статью",
        priority=TaskPriority.LOW,
        estimated_duration_minutes=30,
    )
    
    # High priority task without duration - should get suggestion with default duration
    no_duration_task = await task_repo.create_task(
        title="Проверить почту",
        priority=TaskPriority.HIGH,
    )

    # Generate suggestions for today
    today = datetime.now().strftime("%Y-%m-%d")
    response = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=ru")

    assert response.status_code == 200
    data = response.json()
    
    # Should have execution explanation
    assert "execution_explanation" in data
    assert "adaptation_candidates" in data
    assert "task_candidates" in data
    
    # Should include task-to-calendar suggestions for high scored tasks
    task_to_calendar_candidates = [
        c for c in data["adaptation_candidates"]
        if c["candidate_kind"] == "task_to_calendar"
    ]
    
    assert len(task_to_calendar_candidates) == 3  # Should suggest for all 3 high-scored tasks (including no-duration with default)
    
    # Verify structure of task-to-calendar candidates
    for candidate in task_to_calendar_candidates:
        assert candidate["target_ref"] in [important_task.id, high_task.id, no_duration_task.id]
        assert "Зарезервировать время в календаре" in candidate["proposed_change"]
        assert "высокий приоритет" in candidate["reason_summary"].lower()
        assert candidate["action_spec"] is not None
        assert candidate["action_spec"]["action_type"] == "create_calendar_slot"
        assert "payload" in candidate["action_spec"]
        
        payload = candidate["action_spec"]["payload"]
        assert "title" in payload
        assert "description" in payload
        assert "start_time" in payload
        assert "end_time" in payload
        assert payload["title"] in [important_task.title, high_task.title, no_duration_task.title]
        assert payload["description"] == f"Зарезервированное время для задачи '{payload['title']}'"


@pytest.mark.asyncio
async def test_accept_task_to_calendar_candidate_creates_calendar_slot(async_client: AsyncClient):
    """Accepting a task-to-calendar candidate should create a calendar slot for the task."""
    # Create a high priority task with duration
    task_repo = TaskRepository(get_db().get_connection())
    task = await task_repo.create_task(
        title="Важная задача",
        priority=TaskPriority.HIGH,
        estimated_duration_minutes=60,
    )

    # Generate suggestions for today
    today = datetime.now().strftime("%Y-%m-%d")
    gen_response = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=en")
    
    assert gen_response.status_code == 200
    gen_data = gen_response.json()
    
    # Find task-to-calendar candidate for our task
    task_to_calendar_candidates = [
        c for c in gen_data["adaptation_candidates"]
        if c["candidate_kind"] == "task_to_calendar" and c["target_ref"] == task.id
    ]
    
    assert len(task_to_calendar_candidates) == 1
    candidate = task_to_calendar_candidates[0]
    
    # Accept the candidate
    accept_response = await async_client.patch(
        f"/api/v1/suggestions/adaptation-candidates/{candidate['id']}/status?status=accepted"
    )
    
    assert accept_response.status_code == 200
    accept_data = accept_response.json()
    assert accept_data["mutation_applied"] is True
    assert accept_data["applied_entity_type"] == "calendar_slot"
    assert accept_data["applied_entity_id"] is not None
    
    # Verify calendar slot was created
    calendar_repo = CalendarRepository(get_db().get_connection())
    slot = await calendar_repo.get_slot_by_id(accept_data["applied_entity_id"])
    assert slot.title == task.title
    # The description may be localized; this test generates suggestions with language=en.
    assert slot.description in [
        f"Зарезервированное время для задачи '{task.title}'",
        f"Reserved time for task '{task.title}'",
    ]
    assert slot.start_time is not None
    assert slot.end_time is not None
    assert (slot.end_time - slot.start_time).total_seconds() == 60 * 60  # 60 minutes duration


@pytest.mark.asyncio
async def test_generate_no_task_to_calendar_suggestions_for_low_scored_tasks(async_client: AsyncClient):
    """Should not generate task-to-calendar suggestions for low scored tasks."""
    # Create only low priority tasks
    task_repo = TaskRepository(get_db().get_connection())
    
    await task_repo.create_task(
        title="Обычная задача",
        priority=TaskPriority.LOW,
        estimated_duration_minutes=30,
    )
    
    await task_repo.create_task(
        title="Второстепенная задача",
        priority=TaskPriority.MEDIUM,
        estimated_duration_minutes=45,
    )

    # Generate suggestions for today
    today = datetime.now().strftime("%Y-%m-%d")
    response = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=ru")

    assert response.status_code == 200
    data = response.json()
    
    # Should not have task-to-calendar suggestions
    task_to_calendar_candidates = [
        c for c in data["adaptation_candidates"]
        if c["candidate_kind"] == "task_to_calendar"
    ]
    
    assert len(task_to_calendar_candidates) == 0


@pytest.mark.asyncio
async def test_generate_task_to_calendar_suggestions_with_english_locale(async_client: AsyncClient):
    """Generate task-to-calendar suggestions with English locale."""
    # Create high priority task with duration
    task_repo = TaskRepository(get_db().get_connection())
    task = await task_repo.create_task(
        title="Important meeting preparation",
        priority=TaskPriority.URGENT,
        estimated_duration_minutes=90,
    )

    # Generate suggestions for today in English
    today = datetime.now().strftime("%Y-%m-%d")
    response = await async_client.post(f"/api/v1/suggestions/daily-review/{today}?language=en")

    assert response.status_code == 200
    data = response.json()
    
    # Should include task-to-calendar suggestions with English text
    task_to_calendar_candidates = [
        c for c in data["adaptation_candidates"]
        if c["candidate_kind"] == "task_to_calendar"
    ]
    
    assert len(task_to_calendar_candidates) >= 1
    
    for candidate in task_to_calendar_candidates:
        if candidate["target_ref"] == task.id:
            assert "Reserve calendar time" in candidate["proposed_change"]
            assert "high priority" in candidate["reason_summary"].lower()
            assert candidate["action_spec"] is not None
            assert candidate["action_spec"]["action_type"] == "create_calendar_slot"
            
            payload = candidate["action_spec"]["payload"]
            assert payload["title"] == task.title
            assert payload["description"] == f"Reserved time for task '{task.title}'"
            break
    else:
        pytest.fail("Did not find task-to-calendar candidate for urgent task")