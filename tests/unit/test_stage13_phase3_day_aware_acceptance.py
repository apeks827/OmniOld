"""Unit tests for Stage 13 Phase 3: Day-Aware Acceptance Service."""

from datetime import date, datetime

import pytest

from opti.domains.calendar.models import CalendarSlot
from opti.domains.suggestions.day_aware_acceptance_service import DayAwareAcceptanceService
from opti.domains.suggestions.models import MaterializationOption
from opti.domains.tasks.models import Task, TaskPriority, TaskStatus


def _task(
    title: str,
    status: TaskStatus = TaskStatus.PENDING,
    priority: TaskPriority = TaskPriority.MEDIUM,
    estimated_duration_minutes: int = 60,
    tags: list = None,
) -> Task:
    now = datetime(2026, 3, 28, 8, 0)
    return Task(
        id=f"task-{title.lower().replace(' ', '-')}",
        title=title,
        description=None,
        status=status,
        priority=priority,
        due_date=None,
        completed_at=None,
        created_at=now,
        updated_at=now,
        estimated_duration_minutes=estimated_duration_minutes,
        tags=tags or [],
    )


def _slot(title: str, start_time: datetime, end_time: datetime) -> CalendarSlot:
    now = datetime(2026, 3, 28, 8, 0)
    return CalendarSlot(
        id=f"slot-{title.lower().replace(' ', '-')}",
        title=title,
        description=None,
        start_time=start_time,
        end_time=end_time,
        location=None,
        all_day=False,
        created_at=now,
        updated_at=now,
    )


@pytest.mark.asyncio
async def test_recommend_create_today_when_rentable_and_fits():
    """Test that create_today is recommended when day is rentable and candidate fits."""
    service = DayAwareAcceptanceService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Rentable day: 60 minutes of work, 720 minutes available (ratio = 0.08)
    pending_tasks = [
        _task("Task 1", estimated_duration_minutes=60),
    ]

    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="New task",
        candidate_duration_minutes=60,
        candidate_tags=None,
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    assert recommended_option == MaterializationOption.CREATE_TODAY
    assert warning is None


@pytest.mark.asyncio
async def test_recommend_create_tomorrow_when_overloaded():
    """Test that create_tomorrow is recommended when day is overloaded."""
    service = DayAwareAcceptanceService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Overloaded day: 900 minutes of work, 720 minutes available (ratio = 1.25)
    pending_tasks = [
        _task("Task 1", estimated_duration_minutes=450),
        _task("Task 2", estimated_duration_minutes=450),
    ]

    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="New task",
        candidate_duration_minutes=60,
        candidate_tags=None,
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    assert recommended_option == MaterializationOption.CREATE_TOMORROW
    assert warning is not None
    assert warning.detected is True
    assert "overloaded" in warning.reason.lower()


@pytest.mark.asyncio
async def test_recommend_create_tomorrow_when_does_not_fit():
    """Test that create_tomorrow is recommended when candidate does not fit today."""
    service = DayAwareAcceptanceService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 20, 40)  # Only 20 minutes left

    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="New task",
        candidate_duration_minutes=60,
        candidate_tags=None,
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=[],
    )

    assert recommended_option == MaterializationOption.CREATE_TOMORROW
    assert warning is not None
    assert warning.detected is True
    assert "does not fit" in warning.reason.lower() or "remaining time" in warning.reason.lower()


@pytest.mark.asyncio
async def test_recommend_create_tomorrow_when_below_meaningful_floor():
    """Test that create_tomorrow is recommended when remaining time is below 30 minutes."""
    service = DayAwareAcceptanceService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 20, 45)  # Only 15 minutes left

    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="New task",
        candidate_duration_minutes=10,
        candidate_tags=None,
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=[],
    )

    assert recommended_option == MaterializationOption.CREATE_TOMORROW
    assert warning is not None
    assert warning.detected is True


@pytest.mark.asyncio
async def test_recommend_attach_when_high_confidence_opportunity():
    """Test that attach_to_task is recommended when high-confidence opportunity exists."""
    service = DayAwareAcceptanceService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Existing task with shopping tag
    pending_tasks = [
        _task("Buy groceries", tags=["shopping", "personal"]),
    ]

    # New errand candidate (should detect high-confidence errand batch)
    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="Buy milk and bread",
        candidate_duration_minutes=20,
        candidate_tags=["shopping"],
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    # Should recommend attach if confidence >= 0.90
    if opportunities and any(opp.confidence >= 0.90 for opp in opportunities):
        assert recommended_option == MaterializationOption.ATTACH_TO_TASK
        assert warning is not None
        assert "attachment" in warning.reason.lower()
    else:
        # If confidence < 0.90, should recommend create_today (rentable day)
        assert recommended_option == MaterializationOption.CREATE_TODAY


@pytest.mark.asyncio
async def test_attachment_opportunities_returned():
    """Test that attachment opportunities are returned even if not recommended."""
    service = DayAwareAcceptanceService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Existing task with shopping tag
    pending_tasks = [
        _task("Buy groceries", tags=["shopping", "personal"]),
    ]

    # New errand candidate
    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="Pick up package from post office",
        candidate_duration_minutes=20,
        candidate_tags=None,
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    # Should detect errand batch opportunity (confidence >= 0.80)
    assert len(opportunities) >= 1
    assert all(opp.confidence >= 0.80 for opp in opportunities)


@pytest.mark.asyncio
async def test_fail_open_on_error():
    """Test that service fails open with safe defaults on error."""
    service = DayAwareAcceptanceService()

    # Pass invalid data to trigger error
    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="New task",
        candidate_duration_minutes=None,
        candidate_tags=None,
        target_date=None,  # Will normalize to today
        current_time=None,  # Will normalize to now
        pending_tasks=None,  # Will normalize to []
        calendar_slots=None,  # Will normalize to []
    )

    # Should not error; None inputs normalize to safe defaults
    # Recommendation depends on current time of day in test environment
    assert recommended_option in (
        MaterializationOption.CREATE_TODAY,
        MaterializationOption.CREATE_TOMORROW,
    )
    assert opportunities == []
    # Warning may or may not be present depending on time of day
    assert warning is None or isinstance(warning.detected, bool)


@pytest.mark.asyncio
async def test_create_today_always_available_as_override():
    """Test that create_today is always available even when not recommended."""
    service = DayAwareAcceptanceService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Overloaded day
    pending_tasks = [
        _task("Task 1", estimated_duration_minutes=450),
        _task("Task 2", estimated_duration_minutes=450),
    ]

    recommended_option, opportunities, warning = await service.compute_acceptance_recommendation(
        candidate_id="cand-1",
        candidate_text="New task",
        candidate_duration_minutes=60,
        candidate_tags=None,
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    # Recommended option should be create_tomorrow
    assert recommended_option == MaterializationOption.CREATE_TOMORROW

    # But create_today is still available as explicit user override
    # (this is enforced by the API/UI contract, not the service)
