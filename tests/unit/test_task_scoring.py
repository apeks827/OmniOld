"""Unit tests for task scheduling scoring."""

from datetime import datetime, timedelta

from opti.domains.tasks.models import Task, TaskPriority, TaskStatus
from opti.domains.tasks.scoring import calculate_scheduling_score


BASE_TIME = datetime(2026, 3, 26, 12, 0, 0)


def make_task(
    *,
    priority: TaskPriority = TaskPriority.MEDIUM,
    status: TaskStatus = TaskStatus.PENDING,
    due_date: datetime | None = None,
    created_at: datetime | None = None,
) -> Task:
    created = created_at or BASE_TIME
    return Task(
        id="task-1",
        title="Test task",
        description=None,
        status=status,
        priority=priority,
        due_date=due_date,
        completed_at=None,
        created_at=created,
        updated_at=created,
        inbox_item_id=None,
        estimated_duration_minutes=None,
    )


def test_returns_zero_for_non_pending_task() -> None:
    task = make_task(status=TaskStatus.COMPLETED)

    assert calculate_scheduling_score(task, BASE_TIME) == 0


def test_base_priority_scores_without_due_date_or_age_penalty() -> None:
    assert calculate_scheduling_score(make_task(priority=TaskPriority.LOW), BASE_TIME) == 10
    assert calculate_scheduling_score(make_task(priority=TaskPriority.MEDIUM), BASE_TIME) == 30
    assert calculate_scheduling_score(make_task(priority=TaskPriority.HIGH), BASE_TIME) == 50
    assert calculate_scheduling_score(make_task(priority=TaskPriority.URGENT), BASE_TIME) == 70


def test_overdue_task_gets_max_urgency_boost() -> None:
    task = make_task(
        priority=TaskPriority.MEDIUM,
        due_date=BASE_TIME - timedelta(hours=1),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 55  # Medium (30) + Overdue (25)


def test_due_within_24_hours_gets_24h_boost() -> None:
    task = make_task(
        priority=TaskPriority.HIGH,
        due_date=BASE_TIME + timedelta(hours=12),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 70


def test_due_within_three_days_gets_mid_boost() -> None:
    task = make_task(
        priority=TaskPriority.LOW,
        due_date=BASE_TIME + timedelta(days=2),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 20


def test_due_within_week_gets_small_boost() -> None:
    task = make_task(
        priority=TaskPriority.MEDIUM,
        due_date=BASE_TIME + timedelta(days=5),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 35


def test_no_due_date_has_no_urgency_boost() -> None:
    task = make_task(priority=TaskPriority.MEDIUM)

    assert calculate_scheduling_score(task, BASE_TIME) == 30


def test_recency_penalty_for_three_to_seven_day_old_task() -> None:
    task = make_task(
        priority=TaskPriority.HIGH,
        created_at=BASE_TIME - timedelta(days=4),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 45


def test_recency_penalty_for_seven_to_fourteen_day_old_task() -> None:
    task = make_task(
        priority=TaskPriority.HIGH,
        created_at=BASE_TIME - timedelta(days=10),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 40


def test_recency_penalty_for_older_than_fourteen_days() -> None:
    task = make_task(
        priority=TaskPriority.MEDIUM,
        created_at=BASE_TIME - timedelta(days=20),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 20  # Medium (30) - Recency penalty (10)


def test_score_clamped_to_zero_when_penalty_exceeds_base() -> None:
    task = make_task(
        priority=TaskPriority.LOW,
        created_at=BASE_TIME - timedelta(days=30),
        due_date=BASE_TIME + timedelta(days=30),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 0


def test_score_clamped_to_hundred_when_boosts_exceed_limit() -> None:
    task = make_task(
        priority=TaskPriority.URGENT,
        due_date=BASE_TIME - timedelta(days=1),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 95  # Urgent (70) + Overdue (25)


def test_combines_priority_urgency_and_recency() -> None:
    task = make_task(
        priority=TaskPriority.MEDIUM,
        due_date=BASE_TIME + timedelta(hours=10),
        created_at=BASE_TIME - timedelta(days=8),
    )

    assert calculate_scheduling_score(task, BASE_TIME) == 40
