"""Unit tests for suggestion agent."""
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from opti.agents.suggestion_agent import SuggestionAgent
from opti.domain.tasks.models import Task, TaskStatus
from opti.domain.calendar.models import CalendarSlot, SlotType, SlotStatus
from opti.domain.suggestions.models import Suggestion


@pytest.fixture
def mock_llm_client():
    """Mock LLM client."""
    client = AsyncMock()
    client.complete_json = AsyncMock()
    return client


@pytest.fixture
def mock_task_service():
    """Mock task service."""
    service = AsyncMock()
    service.list_tasks = AsyncMock()
    return service


@pytest.fixture
def mock_calendar_service():
    """Mock calendar service."""
    service = AsyncMock()
    service.list_slots = AsyncMock()
    return service


@pytest.fixture
def mock_suggestion_service():
    """Mock suggestion service."""
    service = AsyncMock()
    service.create_suggestion = AsyncMock()
    return service


@pytest.fixture
def suggestion_agent(
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
    mock_suggestion_service,
):
    """Create suggestion agent with mocked dependencies."""
    return SuggestionAgent(
        llm_client=mock_llm_client,
        task_service=mock_task_service,
        calendar_service=mock_calendar_service,
        suggestion_service=mock_suggestion_service,
    )


@pytest.mark.asyncio
async def test_generate_suggestions_no_context(suggestion_agent, mock_task_service, mock_calendar_service):
    """Test suggestion generation with no context."""
    mock_task_service.list_tasks.return_value = []
    mock_calendar_service.list_slots.return_value = []
    
    suggestions = await suggestion_agent.generate_suggestions(user_id="test_user")
    
    assert suggestions == []
    mock_task_service.list_tasks.assert_called_once()
    mock_calendar_service.list_slots.assert_called_once()


@pytest.mark.asyncio
async def test_generate_suggestions_with_tasks(
    suggestion_agent,
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
    mock_suggestion_service,
):
    """Test suggestion generation with tasks."""
    now = datetime.now(timezone.utc)
    
    # Mock tasks
    tasks = [
        Task(
            id="task_1",
            user_id="test_user",
            title="Important task",
            status=TaskStatus.CAPTURED,
            priority=5,
            due_date=now + timedelta(days=1),
            estimated_duration=60,
        )
    ]
    mock_task_service.list_tasks.return_value = tasks
    mock_calendar_service.list_slots.return_value = []
    
    # Mock LLM response
    llm_response = [
        {
            "suggestion_type": "schedule_task",
            "reasoning": "Task has high priority and deadline tomorrow",
            "confidence": 0.9,
            "suggested_action": {
                "task_id": "task_1",
                "start_time": (now + timedelta(hours=2)).isoformat(),
                "end_time": (now + timedelta(hours=3)).isoformat(),
            }
        }
    ]
    mock_llm_client.complete_json.return_value = llm_response
    
    # Mock suggestion creation
    mock_suggestion = Suggestion(
        id="suggestion_1",
        user_id="test_user",
        trigger_context={"test": "context"},
        reasoning="Test reasoning",
        confidence=0.9,
        expires_at=now + timedelta(hours=24),
    )
    mock_suggestion_service.create_suggestion.return_value = mock_suggestion
    
    suggestions = await suggestion_agent.generate_suggestions(user_id="test_user")
    
    assert len(suggestions) == 1
    assert suggestions[0].id == "suggestion_1"
    mock_llm_client.complete_json.assert_called_once()
    mock_suggestion_service.create_suggestion.assert_called_once()


@pytest.mark.asyncio
async def test_generate_suggestions_filters_completed_tasks(
    suggestion_agent,
    mock_task_service,
    mock_calendar_service,
    mock_llm_client,
):
    """Test that completed tasks are filtered out."""
    now = datetime.now(timezone.utc)
    
    tasks = [
        Task(
            id="task_1",
            user_id="test_user",
            title="Active task",
            status=TaskStatus.CAPTURED,
            priority=3,
        ),
        Task(
            id="task_2",
            user_id="test_user",
            title="Completed task",
            status=TaskStatus.COMPLETED,
            priority=3,
            completed_at=now,
        ),
        Task(
            id="task_3",
            user_id="test_user",
            title="Cancelled task",
            status=TaskStatus.CANCELLED,
            priority=3,
        ),
    ]
    mock_task_service.list_tasks.return_value = tasks
    mock_calendar_service.list_slots.return_value = []
    mock_llm_client.complete_json.return_value = []
    
    await suggestion_agent.generate_suggestions(user_id="test_user")
    
    # Check that LLM was called with only active task
    call_args = mock_llm_client.complete_json.call_args
    messages = call_args.kwargs["messages"]
    user_message = messages[1].content
    
    assert "Active task" in user_message
    assert "Completed task" not in user_message
    assert "Cancelled task" not in user_message


@pytest.mark.asyncio
async def test_generate_suggestions_with_calendar(
    suggestion_agent,
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
    mock_suggestion_service,
):
    """Test suggestion generation with calendar slots."""
    now = datetime.now(timezone.utc)
    
    mock_task_service.list_tasks.return_value = []
    
    # Mock calendar slots
    slots = [
        CalendarSlot(
            id="slot_1",
            user_id="test_user",
            title="Meeting",
            start_time=now + timedelta(hours=2),
            end_time=now + timedelta(hours=3),
            slot_type=SlotType.MEETING,
            status=SlotStatus.SCHEDULED,
        )
    ]
    mock_calendar_service.list_slots.return_value = slots
    
    # Mock LLM response
    llm_response = [
        {
            "suggestion_type": "reminder",
            "reasoning": "Meeting in 2 hours",
            "confidence": 0.8,
            "suggested_action": {"message": "Prepare for meeting"}
        }
    ]
    mock_llm_client.complete_json.return_value = llm_response
    
    mock_suggestion = Suggestion(
        id="suggestion_1",
        user_id="test_user",
        trigger_context={"test": "context"},
        reasoning="Meeting in 2 hours",
        confidence=0.8,
        expires_at=now + timedelta(hours=24),
    )
    mock_suggestion_service.create_suggestion.return_value = mock_suggestion
    
    suggestions = await suggestion_agent.generate_suggestions(user_id="test_user")
    
    assert len(suggestions) == 1
    mock_calendar_service.list_slots.assert_called_once()


@pytest.mark.asyncio
async def test_generate_suggestions_max_limit(
    suggestion_agent,
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
    mock_suggestion_service,
):
    """Test that max_suggestions limit is respected."""
    now = datetime.now(timezone.utc)
    
    mock_task_service.list_tasks.return_value = [
        Task(id=f"task_{i}", user_id="test_user", title=f"Task {i}", status=TaskStatus.CAPTURED, priority=3)
        for i in range(5)
    ]
    mock_calendar_service.list_slots.return_value = []
    
    # LLM returns 5 suggestions
    llm_response = [
        {
            "suggestion_type": "create_task",
            "reasoning": f"Suggestion {i}",
            "confidence": 0.7,
            "suggested_action": {"title": f"New task {i}"}
        }
        for i in range(5)
    ]
    mock_llm_client.complete_json.return_value = llm_response
    
    mock_suggestion_service.create_suggestion.return_value = Suggestion(
        id="suggestion_1",
        user_id="test_user",
        trigger_context={},
        reasoning="Test",
        confidence=0.7,
        expires_at=now + timedelta(hours=24),
    )
    
    # Request only 2 suggestions
    suggestions = await suggestion_agent.generate_suggestions(user_id="test_user", max_suggestions=2)
    
    # Should create only 2 suggestions
    assert mock_suggestion_service.create_suggestion.call_count == 2


@pytest.mark.asyncio
async def test_generate_suggestions_llm_error(
    suggestion_agent,
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
):
    """Test handling of LLM errors."""
    from opti.agents.llm_client import LLMClientError
    
    mock_task_service.list_tasks.return_value = [
        Task(id="task_1", user_id="test_user", title="Task", status=TaskStatus.CAPTURED, priority=3)
    ]
    mock_calendar_service.list_slots.return_value = []
    
    # LLM raises error
    mock_llm_client.complete_json.side_effect = LLMClientError("API error")
    
    suggestions = await suggestion_agent.generate_suggestions(user_id="test_user")
    
    # Should return empty list on error
    assert suggestions == []


@pytest.mark.asyncio
async def test_generate_suggestions_invalid_format(
    suggestion_agent,
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
    mock_suggestion_service,
):
    """Test handling of invalid suggestion format from LLM."""
    mock_task_service.list_tasks.return_value = [
        Task(id="task_1", user_id="test_user", title="Task", status=TaskStatus.CAPTURED, priority=3)
    ]
    mock_calendar_service.list_slots.return_value = []
    
    # LLM returns invalid format (missing required fields)
    llm_response = [
        {"suggestion_type": "create_task"},  # Missing reasoning and confidence
        {"reasoning": "Test"},  # Missing suggestion_type
    ]
    mock_llm_client.complete_json.return_value = llm_response
    
    suggestions = await suggestion_agent.generate_suggestions(user_id="test_user")
    
    # Should skip invalid suggestions
    assert suggestions == []
    mock_suggestion_service.create_suggestion.assert_not_called()


@pytest.mark.asyncio
async def test_generate_suggestions_confidence_validation(
    suggestion_agent,
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
    mock_suggestion_service,
):
    """Test confidence score validation."""
    now = datetime.now(timezone.utc)
    
    mock_task_service.list_tasks.return_value = [
        Task(id="task_1", user_id="test_user", title="Task", status=TaskStatus.CAPTURED, priority=3)
    ]
    mock_calendar_service.list_slots.return_value = []
    
    # LLM returns invalid confidence scores
    llm_response = [
        {
            "suggestion_type": "create_task",
            "reasoning": "Test",
            "confidence": 1.5,  # > 1.0
            "suggested_action": {"title": "Task"}
        }
    ]
    mock_llm_client.complete_json.return_value = llm_response
    
    mock_suggestion_service.create_suggestion.return_value = Suggestion(
        id="suggestion_1",
        user_id="test_user",
        trigger_context={},
        reasoning="Test",
        confidence=1.0,  # Should be clamped to 1.0
        expires_at=now + timedelta(hours=24),
    )
    
    suggestions = await suggestion_agent.generate_suggestions(user_id="test_user")
    
    # Should clamp confidence to valid range
    assert len(suggestions) == 1
    call_args = mock_suggestion_service.create_suggestion.call_args
    suggestion_data = call_args.kwargs["suggestion_data"]
    assert 0.0 <= suggestion_data.confidence <= 1.0


@pytest.mark.asyncio
async def test_generate_suggestions_language_parameter(
    suggestion_agent,
    mock_llm_client,
    mock_task_service,
    mock_calendar_service,
):
    """Test language parameter is passed to prompts."""
    mock_task_service.list_tasks.return_value = [
        Task(id="task_1", user_id="test_user", title="Task", status=TaskStatus.CAPTURED, priority=3)
    ]
    mock_calendar_service.list_slots.return_value = []
    mock_llm_client.complete_json.return_value = []
    
    await suggestion_agent.generate_suggestions(user_id="test_user", language="en")
    
    # Check that messages contain English text
    call_args = mock_llm_client.complete_json.call_args
    messages = call_args.kwargs["messages"]
    system_message = messages[0].content
    
    # English system prompt should contain "You are"
    assert "You are" in system_message or "TASKS" in messages[1].content
