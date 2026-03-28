"""Unit tests for Stage 13 Phase 1: DayContext assembly."""

from datetime import date, datetime

import pytest

from opti.domains.calendar.models import CalendarSlot
from opti.domains.suggestions.day_context_service import DayContextService
from opti.domains.tasks.models import Task, TaskPriority, TaskStatus


def _task(
    title: str,
    status: TaskStatus = TaskStatus.PENDING,
    priority: TaskPriority = TaskPriority.MEDIUM,
    estimated_duration_minutes: int = 60,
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
async def test_day_context_assembly_basic():
    """Test basic day context assembly with no calendar slots."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    pending_tasks = [
        _task("Task 1", estimated_duration_minutes=60),
        _task("Task 2", estimated_duration_minutes=90),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    assert context.target_date == target_date
    assert context.current_time == current_time
    assert context.total_minutes_in_day == 720  # 09:00-21:00
    assert context.calendar_occupied_minutes == 0
    assert context.available_free_minutes == 720
    assert context.remaining_free_minutes == 660  # 11 hours from 10:00 to 21:00
    assert context.total_pending_work_minutes == 150
    assert context.workload_ratio == pytest.approx(150 / 720, rel=0.01)
    assert context.rentability_status == "rentable"


@pytest.mark.asyncio
async def test_day_context_workload_ratio_tight():
    """Test workload ratio classification: tight."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # 720 minutes available, 648 minutes of work = 0.90 ratio (tight threshold)
    pending_tasks = [
        _task("Task 1", estimated_duration_minutes=324),
        _task("Task 2", estimated_duration_minutes=324),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    assert context.workload_ratio == pytest.approx(648 / 720, rel=0.01)
    assert context.rentability_status == "tight"


@pytest.mark.asyncio
async def test_day_context_workload_ratio_overloaded():
    """Test workload ratio classification: overloaded."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # 720 minutes available, 900 minutes of work = 1.25 ratio (overloaded)
    pending_tasks = [
        _task("Task 1", estimated_duration_minutes=450),
        _task("Task 2", estimated_duration_minutes=450),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    assert context.workload_ratio == pytest.approx(900 / 720, rel=0.01)
    assert context.rentability_status == "overloaded"


@pytest.mark.asyncio
async def test_day_context_with_calendar_slots():
    """Test day context with calendar slots reducing available time."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    calendar_slots = [
        _slot("Meeting 1", datetime(2026, 3, 28, 11, 0), datetime(2026, 3, 28, 12, 0)),
        _slot("Meeting 2", datetime(2026, 3, 28, 14, 0), datetime(2026, 3, 28, 15, 30)),
    ]

    pending_tasks = [
        _task("Task 1", estimated_duration_minutes=60),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=calendar_slots,
    )

    # 60 + 90 = 150 minutes occupied
    assert context.calendar_occupied_minutes == 150
    assert context.available_free_minutes == 720 - 150
    # Remaining: 11 hours - 150 minutes = 660 - 150 = 510
    assert context.remaining_free_minutes == 510


@pytest.mark.asyncio
async def test_day_context_candidate_fits_today():
    """Test candidate_fits_today logic."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=[],
        candidate_duration_minutes=60,
    )

    # 660 minutes remaining, 60 minute candidate fits
    assert context.candidate_fits_today is True


@pytest.mark.asyncio
async def test_day_context_candidate_does_not_fit_today():
    """Test candidate_fits_today when remaining time is insufficient."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 20, 40)  # Only 20 minutes left

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=[],
        candidate_duration_minutes=60,
    )

    # Only 20 minutes remaining, below meaningful floor
    assert context.remaining_free_minutes == 20
    assert context.candidate_fits_today is False


@pytest.mark.asyncio
async def test_day_context_free_windows():
    """Test free window detection."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    calendar_slots = [
        _slot("Meeting 1", datetime(2026, 3, 28, 11, 0), datetime(2026, 3, 28, 12, 0)),
        _slot("Meeting 2", datetime(2026, 3, 28, 14, 0), datetime(2026, 3, 28, 15, 0)),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=calendar_slots,
    )

    # Expected windows: 09:00-11:00, 12:00-14:00, 15:00-21:00
    assert len(context.free_windows) == 3
    assert context.free_windows[0].start == datetime(2026, 3, 28, 9, 0)
    assert context.free_windows[0].end == datetime(2026, 3, 28, 11, 0)
    assert context.free_windows[1].start == datetime(2026, 3, 28, 12, 0)
    assert context.free_windows[1].end == datetime(2026, 3, 28, 14, 0)
    assert context.free_windows[2].start == datetime(2026, 3, 28, 15, 0)
    assert context.free_windows[2].end == datetime(2026, 3, 28, 21, 0)


@pytest.mark.asyncio
async def test_day_context_next_event():
    """Test next event detection."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    calendar_slots = [
        _slot("Past meeting", datetime(2026, 3, 28, 9, 0), datetime(2026, 3, 28, 9, 30)),
        _slot("Next meeting", datetime(2026, 3, 28, 11, 0), datetime(2026, 3, 28, 12, 0)),
        _slot("Later meeting", datetime(2026, 3, 28, 14, 0), datetime(2026, 3, 28, 15, 0)),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=calendar_slots,
    )

    assert context.next_event is not None
    assert context.next_event.title == "Next meeting"


@pytest.mark.asyncio
async def test_day_context_time_of_day_hints():
    """Test time-of-day availability hints."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Block afternoon
    calendar_slots = [
        _slot("Afternoon block", datetime(2026, 3, 28, 12, 0), datetime(2026, 3, 28, 18, 0)),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=calendar_slots,
    )

    assert context.has_morning_free_time is True
    assert context.has_afternoon_free_time is False
    assert context.has_evening_free_time is True


@pytest.mark.asyncio
async def test_day_context_high_priority_count():
    """Test high priority task counting."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    pending_tasks = [
        _task("Task 1", priority=TaskPriority.HIGH),
        _task("Task 2", priority=TaskPriority.URGENT),
        _task("Task 3", priority=TaskPriority.MEDIUM),
        _task("Task 4", priority=TaskPriority.LOW),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=pending_tasks,
        calendar_slots=[],
    )

    assert context.high_priority_pending_count == 2


@pytest.mark.asyncio
async def test_day_context_future_date_full_availability():
    """Test that future dates return full day availability."""
    service = DayContextService()
    target_date = date(2026, 3, 29)  # Tomorrow
    current_time = datetime(2026, 3, 28, 20, 0)  # Late today

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=[],
        candidate_duration_minutes=60,
    )

    # Future date should have full 720 minutes available
    assert context.remaining_free_minutes == 720
    assert context.candidate_fits_today is True


@pytest.mark.asyncio
async def test_day_context_overlapping_events_no_double_count():
    """Test that overlapping calendar events are not double-counted."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Two overlapping meetings: 11:00-12:30 and 12:00-13:00
    # Merged interval: 11:00-13:00 = 120 minutes (not 90+60=150)
    calendar_slots = [
        _slot("Meeting 1", datetime(2026, 3, 28, 11, 0), datetime(2026, 3, 28, 12, 30)),
        _slot("Meeting 2", datetime(2026, 3, 28, 12, 0), datetime(2026, 3, 28, 13, 0)),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=calendar_slots,
    )

    # Should count 120 minutes (merged), not 150 (sum of both)
    assert context.calendar_occupied_minutes == 120
    assert context.available_free_minutes == 720 - 120
    # Remaining: 11 hours from 10:00 - 120 minutes = 660 - 120 = 540
    assert context.remaining_free_minutes == 540


@pytest.mark.asyncio
async def test_day_context_fully_overlapping_events():
    """Test that fully overlapping events (one inside another) are handled correctly."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # One event fully contains another: 11:00-14:00 contains 12:00-13:00
    # Merged interval: 11:00-14:00 = 180 minutes (not 180+60=240)
    calendar_slots = [
        _slot("Long meeting", datetime(2026, 3, 28, 11, 0), datetime(2026, 3, 28, 14, 0)),
        _slot("Nested meeting", datetime(2026, 3, 28, 12, 0), datetime(2026, 3, 28, 13, 0)),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=calendar_slots,
    )

    # Should count 180 minutes (merged), not 240 (sum of both)
    assert context.calendar_occupied_minutes == 180
    assert context.available_free_minutes == 720 - 180
    assert context.remaining_free_minutes == 660 - 180


@pytest.mark.asyncio
async def test_day_context_multiple_overlapping_chains():
    """Test multiple overlapping event chains are merged correctly."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Chain 1: 11:00-12:00, 11:30-12:30 → merged 11:00-12:30 (90 min)
    # Chain 2: 14:00-15:00, 14:30-15:30 → merged 14:00-15:30 (90 min)
    # Total: 180 minutes (not 240)
    calendar_slots = [
        _slot("Meeting 1a", datetime(2026, 3, 28, 11, 0), datetime(2026, 3, 28, 12, 0)),
        _slot("Meeting 1b", datetime(2026, 3, 28, 11, 30), datetime(2026, 3, 28, 12, 30)),
        _slot("Meeting 2a", datetime(2026, 3, 28, 14, 0), datetime(2026, 3, 28, 15, 0)),
        _slot("Meeting 2b", datetime(2026, 3, 28, 14, 30), datetime(2026, 3, 28, 15, 30)),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=calendar_slots,
    )

    assert context.calendar_occupied_minutes == 180
    assert context.available_free_minutes == 720 - 180
    assert context.remaining_free_minutes == 660 - 180


@pytest.mark.asyncio
async def test_day_context_overlapping_remaining_time():
    """Test that overlapping events in remaining time are handled correctly."""
    service = DayContextService()
    target_date = date(2026, 3, 28)
    current_time = datetime(2026, 3, 28, 10, 0)

    # Two overlapping events after current_time: 11:00-12:00 and 11:30-12:30
    # Merged: 11:00-12:30 = 90 minutes
    calendar_slots = [
        _slot("Meeting 1", datetime(2026, 3, 28, 11, 0), datetime(2026, 3, 28, 12, 0)),
        _slot("Meeting 2", datetime(2026, 3, 28, 11, 30), datetime(2026, 3, 28, 12, 30)),
    ]

    context = await service.assemble_day_context(
        target_date=target_date,
        current_time=current_time,
        pending_tasks=[],
        calendar_slots=calendar_slots,
    )

    # Remaining: 11 hours (660 min) - 90 min = 570 min
    assert context.remaining_free_minutes == 570
