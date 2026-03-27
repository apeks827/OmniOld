"""Integration tests for Apple Calendar projection semantics."""

from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import pytest
import pytest_asyncio

from opti.domains.sync.models import SyncType
from opti.domains.sync.repository import SyncRepository
from opti.domains.sync.service import SyncService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.inbox.repository import InboxRepository


@pytest_asyncio.fixture
async def sync_service(test_db):
    """Create sync service for tests."""
    sync_repo = SyncRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    inbox_repo = InboxRepository(test_db)
    return SyncService(sync_repo, calendar_repo, inbox_repo)


@pytest_asyncio.fixture
async def calendar_service(test_db):
    """Create calendar service for tests."""
    calendar_repo = CalendarRepository(test_db)
    return CalendarService(calendar_repo)


@pytest_asyncio.fixture
async def configured_calendar_sync(sync_service):
    """Configure calendar sync for tests."""
    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.list_calendars.return_value = [{"name": "Opti", "url": "https://example.com/calendar"}]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.configure_calendar_sync(
            username="test@icloud.com",
            password="app-specific-password",
            calendar_name="Opti",
            enabled=True,
        )
        return result


@pytest.mark.asyncio
async def test_opti_slots_default_to_projection_direction(calendar_service):
    """New local slots are Opti-owned projection candidates."""
    slot = await calendar_service.create_slot(
        title="Planning block",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
    )

    assert slot.sync_direction == "to_external"
    assert slot.is_imported_from_apple is False


@pytest.mark.asyncio
async def test_sync_calendar_rewrites_day_projection_instead_of_incremental_update(
    sync_service, calendar_service, configured_calendar_sync, test_db
):
    """A synced day is rebuilt by deleting prior exported events and recreating them from Opti truth."""
    day_start = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)

    slot = await calendar_service.create_slot(
        title="Original Title",
        start_time=day_start,
        end_time=day_start + timedelta(hours=1),
        description="Original description",
    )

    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = []
        mock_client.create_event.return_value = "apple-evt-123"
        mock_client.delete_event.return_value = None
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result1 = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)
        assert result1["result"]["events_pushed"] == 1
        assert result1["result"]["events_updated"] == 0

    calendar_repo = CalendarRepository(test_db)
    synced_slot = await calendar_repo.get_slot_by_id(slot.id)
    assert synced_slot.external_id == "apple-evt-123"
    assert synced_slot.sync_status == "synced"
    assert synced_slot.sync_direction == "to_external"

    updated_slot = await calendar_service.update_slot(
        slot.id,
        title="Edited Title",
        description="Edited description",
    )
    assert updated_slot.sync_status == "pending"

    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = [
            {
                "uid": "apple-evt-123",
                "title": "Original Title",
                "description": "Original description",
                "start": day_start,
                "end": day_start + timedelta(hours=1),
                "location": None,
                "all_day": False,
            }
        ]
        mock_client.delete_event.return_value = None
        mock_client.create_event.return_value = "apple-evt-456"
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result2 = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)

    assert result2["result"]["events_updated"] == 1
    assert result2["result"]["events_pushed"] == 1
    mock_client.delete_event.assert_called_once_with(calendar_name="Opti", uid="apple-evt-123")
    mock_client.create_event.assert_called_once()
    assert "update_event" not in [call[0] for call in mock_client.method_calls]

    final_slot = await calendar_repo.get_slot_by_id(slot.id)
    assert final_slot.external_id == "apple-evt-456"
    assert final_slot.sync_status == "synced"


@pytest.mark.asyncio
async def test_sync_calendar_rewrites_only_target_day_projection(
    sync_service, calendar_service, configured_calendar_sync, test_db
):
    """Deleting/recreating projection state is limited to days that currently have Opti slots."""
    day1 = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0) + timedelta(days=1)
    day2 = day1 + timedelta(days=1)

    slot_day1 = await calendar_service.create_slot(
        title="Day 1 Block",
        start_time=day1,
        end_time=day1 + timedelta(hours=1),
    )
    slot_day2 = await calendar_service.create_slot(
        title="Day 2 Block",
        start_time=day2,
        end_time=day2 + timedelta(hours=1),
    )

    calendar_repo = CalendarRepository(test_db)
    await calendar_repo.update_slot(slot_day1.id, external_id="uid-day1", sync_status="synced")
    await calendar_repo.update_slot(slot_day2.id, external_id="uid-day2", sync_status="synced")

    await calendar_service.delete_slot(slot_day2.id)

    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = [
            {
                "uid": "uid-day1",
                "title": "Day 1 Block",
                "description": None,
                "start": day1,
                "end": day1 + timedelta(hours=1),
                "location": None,
                "all_day": False,
            },
            {
                "uid": "uid-day2",
                "title": "Day 2 Block",
                "description": None,
                "start": day2,
                "end": day2 + timedelta(hours=1),
                "location": None,
                "all_day": False,
            },
        ]
        mock_client.delete_event.return_value = None
        mock_client.create_event.return_value = "uid-day1-rebuilt"
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)

    assert result["result"]["events_updated"] == 1
    assert result["result"]["events_pushed"] == 1
    mock_client.delete_event.assert_called_once_with(calendar_name="Opti", uid="uid-day1")

    rebuilt_slot = await calendar_repo.get_slot_by_id(slot_day1.id)
    assert rebuilt_slot.external_id == "uid-day1-rebuilt"
    assert rebuilt_slot.sync_direction == "to_external"


@pytest.mark.asyncio
async def test_imported_apple_slot_is_not_marked_pending_on_edit_attempt(
    sync_service, calendar_service, configured_calendar_sync, test_db
):
    """Imported Apple slots remain read-only."""
    calendar_repo = CalendarRepository(test_db)
    imported_slot = await calendar_service.create_slot(
        title="Imported Event",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
        description="From Apple",
    )
    await calendar_repo.update_slot(
        imported_slot.id,
        external_id="apple-evt-imported",
        sync_status="synced",
        last_sync_at=datetime.now(),
        sync_direction="from_external",
    )

    imported_slot = await calendar_repo.get_slot_by_id(imported_slot.id)
    assert imported_slot.sync_direction == "from_external"
    assert imported_slot.is_imported_from_apple is True

    from opti.core.errors import ConflictError

    with pytest.raises(ConflictError, match="read-only"):
        await calendar_service.update_slot(
            imported_slot.id,
            title="Hacked Title",
        )


@pytest.mark.asyncio
async def test_calendar_config_validates_calendar_exists(sync_service):
    """Calendar config validates selected calendar exists."""
    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.list_calendars.return_value = [
            {"name": "Personal", "url": "https://example.com/personal"},
            {"name": "Work", "url": "https://example.com/work"},
        ]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        from opti.core.errors import ValidationError

        with pytest.raises(ValidationError, match="Calendar 'NonExistent' not found"):
            await sync_service.configure_calendar_sync(
                username="test@icloud.com",
                password="app-specific-password",
                calendar_name="NonExistent",
                enabled=True,
            )
