"""Integration tests for bidirectional calendar sync behavior."""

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
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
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
async def test_opti_edited_slot_is_re_exported_on_next_sync(
    sync_service, calendar_service, configured_calendar_sync, test_db
):
    """Test that Opti-edited slots with external_id are marked pending and re-exported."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = []
        mock_client.create_event.return_value = "apple-evt-123"
        mock_client.update_event.return_value = None
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        # Create Opti slot
        slot = await calendar_service.create_slot(
            title="Original Title",
            start_time=datetime.now() + timedelta(hours=1),
            end_time=datetime.now() + timedelta(hours=2),
            description="Original description",
        )

        # First sync: export to Apple
        result1 = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)
        assert result1["result"]["events_pushed"] == 1

        # Verify slot now has external_id and is synced
        calendar_repo = CalendarRepository(test_db)
        synced_slot = await calendar_repo.get_slot_by_id(slot.id)
        assert synced_slot.external_id == "apple-evt-123"
        assert synced_slot.sync_status == "synced"

        # Edit the slot in Opti
        updated_slot = await calendar_service.update_slot(
            slot.id,
            title="Edited Title",
            description="Edited description",
        )

        # Verify slot is now marked pending for re-export
        assert updated_slot.sync_status == "pending"
        assert updated_slot.sync_error is None

        # Second sync: should update Apple Calendar
        result2 = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)
        assert result2["result"]["events_updated"] == 1
        assert result2["result"]["events_pushed"] == 0

        # Verify update_event was called with correct params
        mock_client.update_event.assert_called_once()
        call_args = mock_client.update_event.call_args
        assert call_args[1]["uid"] == "apple-evt-123"
        assert call_args[1]["title"] == "Edited Title"
        assert call_args[1]["description"] == "Edited description"

        # Verify slot is synced again
        final_slot = await calendar_repo.get_slot_by_id(slot.id)
        assert final_slot.sync_status == "synced"


@pytest.mark.asyncio
async def test_imported_apple_slot_is_not_marked_pending_on_edit_attempt(
    sync_service, calendar_service, configured_calendar_sync, test_db
):
    """Test that imported Apple slots cannot be edited (409 ConflictError)."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = [
            {
                "uid": "apple-evt-imported",
                "title": "Imported Event",
                "description": "From Apple",
                "start": datetime.now() + timedelta(hours=1),
                "end": datetime.now() + timedelta(hours=2),
                "location": "Office",
                "all_day": False,
            }
        ]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        # Import event from Apple
        result = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)
        assert result["result"]["events_imported"] == 1

        # Find imported slot
        calendar_repo = CalendarRepository(test_db)
        slots = await calendar_repo.list_slots(limit=1000)
        imported_slot = next(s for s in slots if s.title == "Imported Event")
        assert imported_slot.sync_direction == "from_external"
        assert imported_slot.is_imported_from_apple is True

        # Attempt to edit should raise ConflictError
        from opti.core.errors import ConflictError
        with pytest.raises(ConflictError, match="read-only"):
            await calendar_service.update_slot(
                imported_slot.id,
                title="Hacked Title",
            )


@pytest.mark.asyncio
async def test_calendar_config_validates_calendar_exists(sync_service):
    """Test that calendar config validates the selected calendar exists."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.list_calendars.return_value = [
            {"name": "Personal", "url": "https://example.com/personal"},
            {"name": "Work", "url": "https://example.com/work"},
        ]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        # Attempt to configure with non-existent calendar
        from opti.core.errors import ValidationError
        with pytest.raises(ValidationError, match="Calendar 'NonExistent' not found"):
            await sync_service.configure_calendar_sync(
                username="test@icloud.com",
                password="app-specific-password",
                calendar_name="NonExistent",
                enabled=True,
            )


@pytest.mark.asyncio
async def test_reminders_config_validates_list_exists(sync_service):
    """Test that reminders config validates the selected list exists."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_reminders.side_effect = Exception("List 'NonExistent' not found")
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        # Attempt to configure with non-existent list
        from opti.core.errors import ValidationError
        with pytest.raises(ValidationError, match="Failed to validate credentials"):
            await sync_service.configure_reminders_sync(
                username="test@icloud.com",
                password="app-specific-password",
                reminders_list="NonExistent",
                enabled=True,
            )
