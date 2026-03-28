"""Integration tests for NotificationRepository."""

from datetime import datetime

import pytest

from opti.domains.notifications.models import Notification, NotificationStatus, NotificationType
from opti.domains.notifications.repository import NotificationRepository


@pytest.mark.asyncio
async def test_get_latest_notification_for_date_returns_most_recent(test_db):
    repo = NotificationRepository(test_db)

    notif1 = Notification(
        id="notif-1",
        type=NotificationType.MORNING_BRIEF,
        recipient="user@example.com",
        channel="telegram",
        payload_json='{"message": "First"}',
        status=NotificationStatus.DELIVERED,
        orchestration_run_id=None,
        created_at=datetime(2026, 3, 27, 6, 0, 0),
        delivered_at=datetime(2026, 3, 27, 6, 0, 10),
    )
    notif2 = Notification(
        id="notif-2",
        type=NotificationType.MORNING_BRIEF,
        recipient="user@example.com",
        channel="telegram",
        payload_json='{"message": "Second"}',
        status=NotificationStatus.DELIVERED,
        orchestration_run_id=None,
        created_at=datetime(2026, 3, 27, 6, 30, 0),
        delivered_at=datetime(2026, 3, 27, 6, 30, 15),
    )

    await repo.create_notification(notif1)
    await repo.create_notification(notif2)

    result = await repo.get_latest_notification_for_date(
        NotificationType.MORNING_BRIEF,
        "2026-03-27",
    )

    assert result is not None
    assert result.id == "notif-2"
    assert result.created_at == datetime(2026, 3, 27, 6, 30, 0)


@pytest.mark.asyncio
async def test_get_latest_notification_for_date_filters_by_type(test_db):
    repo = NotificationRepository(test_db)

    morning = Notification(
        id="notif-morning",
        type=NotificationType.MORNING_BRIEF,
        recipient="user@example.com",
        channel="telegram",
        payload_json='{"message": "Morning"}',
        status=NotificationStatus.DELIVERED,
        orchestration_run_id=None,
        created_at=datetime(2026, 3, 27, 6, 0, 0),
        delivered_at=datetime(2026, 3, 27, 6, 0, 10),
    )
    evening = Notification(
        id="notif-evening",
        type=NotificationType.EVENING_REVIEW,
        recipient="user@example.com",
        channel="telegram",
        payload_json='{"message": "Evening"}',
        status=NotificationStatus.DELIVERED,
        orchestration_run_id=None,
        created_at=datetime(2026, 3, 27, 18, 0, 0),
        delivered_at=datetime(2026, 3, 27, 18, 0, 15),
    )

    await repo.create_notification(morning)
    await repo.create_notification(evening)

    result = await repo.get_latest_notification_for_date(
        NotificationType.MORNING_BRIEF,
        "2026-03-27",
    )

    assert result is not None
    assert result.id == "notif-morning"
    assert result.type == NotificationType.MORNING_BRIEF


@pytest.mark.asyncio
async def test_get_latest_notification_for_date_filters_by_date(test_db):
    repo = NotificationRepository(test_db)

    today = Notification(
        id="notif-today",
        type=NotificationType.MORNING_BRIEF,
        recipient="user@example.com",
        channel="telegram",
        payload_json='{"message": "Today"}',
        status=NotificationStatus.DELIVERED,
        orchestration_run_id=None,
        created_at=datetime(2026, 3, 27, 6, 0, 0),
        delivered_at=datetime(2026, 3, 27, 6, 0, 10),
    )
    yesterday = Notification(
        id="notif-yesterday",
        type=NotificationType.MORNING_BRIEF,
        recipient="user@example.com",
        channel="telegram",
        payload_json='{"message": "Yesterday"}',
        status=NotificationStatus.DELIVERED,
        orchestration_run_id=None,
        created_at=datetime(2026, 3, 26, 6, 0, 0),
        delivered_at=datetime(2026, 3, 26, 6, 0, 10),
    )

    await repo.create_notification(today)
    await repo.create_notification(yesterday)

    result = await repo.get_latest_notification_for_date(
        NotificationType.MORNING_BRIEF,
        "2026-03-27",
    )

    assert result is not None
    assert result.id == "notif-today"


@pytest.mark.asyncio
async def test_get_latest_notification_for_date_returns_none_when_not_found(test_db):
    repo = NotificationRepository(test_db)

    result = await repo.get_latest_notification_for_date(
        NotificationType.MORNING_BRIEF,
        "2026-03-27",
    )

    assert result is None
