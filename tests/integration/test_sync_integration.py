"""Integration tests for iOS sync Stage 10 MVP."""

import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient

from opti.app import create_app
from opti.domains.sync.models import ServiceType, SyncType
from opti.domains.sync.repository import SyncRepository
from opti.domains.sync.service import SyncService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.calendar.service import CalendarService
from opti.domains.inbox.repository import InboxRepository
from opti.core.errors import ConflictError


@pytest.fixture
def app():
    """Create test app."""
    return create_app()


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest_asyncio.fixture
async def sync_service(test_db):
    """Create sync service for tests."""
    sync_repo = SyncRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    inbox_repo = InboxRepository(test_db)
    return SyncService(sync_repo, calendar_repo, inbox_repo)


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


@pytest_asyncio.fixture
async def configured_reminders_sync(sync_service):
    """Configure reminders sync for tests."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.configure_reminders_sync(
            username="test@icloud.com",
            password="app-specific-password",
            reminders_list="Inbox",
            enabled=True,
        )
        return result


@pytest.mark.asyncio
async def test_configure_calendar_sync_success(sync_service):
    """Test successful calendar sync configuration."""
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

        assert result["service_type"] == "apple_calendar"
        assert result["enabled"] is True
        assert result["calendar_name"] == "Opti"
        assert "configured_at" in result


@pytest.mark.asyncio
async def test_configure_reminders_sync_success(sync_service):
    """Test successful reminders sync configuration."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.configure_reminders_sync(
            username="test@icloud.com",
            password="app-specific-password",
            reminders_list="Inbox",
            enabled=True,
        )

        assert result["service_type"] == "apple_reminders"
        assert result["enabled"] is True
        assert result["reminders_list"] == "Inbox"
        assert "configured_at" in result


@pytest.mark.asyncio
async def test_sync_calendar_imports_events(sync_service, configured_calendar_sync):
    """Test calendar sync imports Apple events to Opti."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = [
            {
                "uid": "apple-evt-1",
                "title": "Imported Event",
                "description": "From Apple Calendar",
                "start": datetime.now() + timedelta(hours=1),
                "end": datetime.now() + timedelta(hours=2),
                "location": "Office",
                "all_day": False,
            }
        ]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)

        assert result["service_type"] == "apple_calendar"
        assert result["status"] == "success"
        assert result["result"]["events_fetched"] == 1
        assert result["result"]["events_imported"] == 1
        assert result["result"]["events_skipped"] == 0


@pytest.mark.asyncio
async def test_sync_reminders_imports_incomplete_reminders(sync_service, configured_reminders_sync, test_db):
    """Test reminders sync imports incomplete reminders to inbox with sync metadata."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_reminders.return_value = [
            {
                "uid": "apple-rem-1",
                "title": "Buy groceries",
                "notes": "Milk and eggs",
                "completed": False,
                "due_date": None,
            },
            {
                "uid": "apple-rem-2",
                "title": "Completed task",
                "notes": "Already done",
                "completed": True,
                "due_date": None,
            }
        ]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)

        assert result["service_type"] == "apple_reminders"
        assert result["status"] == "success"
        assert result["result"]["reminders_fetched"] == 2
        assert result["result"]["reminders_imported"] == 1
        assert result["result"]["reminders_skipped"] == 1

        inbox_repo = InboxRepository(test_db)
        items = await inbox_repo.list_items(limit=1000)
        imported = next(item for item in items if item.text == "Buy groceries")
        assert imported.external_id == "apple-rem-1"
        assert imported.sync_status == "synced"
        assert imported.last_sync_at is not None
        assert imported.sync_direction == "from_external"
        assert imported.source == "apple_reminders"


@pytest.mark.asyncio
async def test_sync_reminders_allows_same_title_with_different_external_ids(sync_service, configured_reminders_sync, test_db):
    """Test reminders dedupe uses external_id, not title-only, for synced reminders."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_reminders.return_value = [
            {
                "uid": "apple-rem-1",
                "title": "Buy groceries",
                "notes": "First",
                "completed": False,
                "due_date": None,
            }
        ]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        first_result = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)
        assert first_result["result"]["reminders_imported"] == 1

        mock_client.fetch_reminders.return_value = [
            {
                "uid": "apple-rem-2",
                "title": "Buy groceries",
                "notes": "Second",
                "completed": False,
                "due_date": None,
            }
        ]

        second_result = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)
        assert second_result["result"]["reminders_imported"] == 1
        assert second_result["result"]["reminders_skipped"] == 0

        inbox_repo = InboxRepository(test_db)
        items = [item for item in await inbox_repo.list_items(limit=1000) if item.text == "Buy groceries"]
        external_ids = sorted(item.external_id for item in items)
        assert external_ids == ["apple-rem-1", "apple-rem-2"]


@pytest.mark.asyncio
async def test_sync_reminders_skips_existing_external_id_even_if_title_matches(sync_service, configured_reminders_sync):
    """Test reminders idempotency is keyed by external_id."""
    reminder_data = {
        "uid": "apple-rem-1",
        "title": "Idempotent Reminder",
        "notes": "Should import only once",
        "completed": False,
        "due_date": None,
    }

    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_reminders.return_value = [reminder_data]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result1 = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)
        assert result1["result"]["reminders_imported"] == 1

        result2 = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)
        assert result2["result"]["reminders_imported"] == 0
        assert result2["result"]["reminders_skipped"] == 1

        mock_client.fetch_reminders.return_value = [{**reminder_data, "uid": "apple-rem-2"}]
        result3 = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)
        assert result3["result"]["reminders_imported"] == 1
        assert result3["result"]["reminders_skipped"] == 0


@pytest.mark.asyncio
async def test_sync_calendar_is_idempotent(sync_service, configured_calendar_sync):
    """Test calendar sync doesn't create duplicates on repeated runs."""
    event_data = {
        "uid": "apple-evt-1",
        "title": "Idempotent Event",
        "description": "Should import only once",
        "start": datetime.now() + timedelta(hours=1),
        "end": datetime.now() + timedelta(hours=2),
        "location": "Home",
        "all_day": False,
    }

    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = [event_data]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        # First sync
        result1 = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)
        assert result1["result"]["events_imported"] == 1

        # Second sync with same event
        result2 = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)
        assert result2["result"]["events_imported"] == 0
        assert result2["result"]["events_skipped"] == 1


@pytest.mark.asyncio
async def test_sync_reminders_is_idempotent(sync_service, configured_reminders_sync, test_db):
    """Test reminders sync doesn't create duplicates on repeated runs."""
    reminder_data = {
        "uid": "apple-rem-1",
        "title": "Idempotent Reminder",
        "notes": "Should import only once",
        "completed": False,
        "due_date": None,
    }

    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_reminders.return_value = [reminder_data]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        # First sync
        result1 = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)
        assert result1["result"]["reminders_imported"] == 1

        # Second sync with same reminder
        result2 = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)
        assert result2["result"]["reminders_imported"] == 0
        assert result2["result"]["reminders_skipped"] == 1

        # Verify sync metadata persisted
        inbox_repo = InboxRepository(test_db)
        items = await inbox_repo.list_items(limit=1000)
        imported = next(item for item in items if item.text == "Idempotent Reminder")
        assert imported.external_id == "apple-rem-1"
        assert imported.sync_status == "synced"
        assert imported.last_sync_at is not None
        assert imported.sync_direction == "from_external"


@pytest.mark.asyncio
async def test_sync_calendar_handles_errors(sync_service, configured_calendar_sync):
    """Test calendar sync handles CalDAV errors gracefully."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.side_effect = Exception("Network timeout")
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)

        assert result["service_type"] == "apple_calendar"
        assert result["status"] == "failed"
        assert result["error"]["code"] == "sync_failed"
        assert result["error"]["message"] == "Calendar sync failed"
        assert "Network timeout" in result["error"]["details"]


@pytest.mark.asyncio
async def test_sync_reminders_handles_errors(sync_service, configured_reminders_sync):
    """Test reminders sync handles CalDAV errors gracefully."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.side_effect = Exception("Authentication failed")
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)

        assert result["service_type"] == "apple_reminders"
        assert result["status"] == "failed"
        assert result["error"]["code"] == "sync_failed"
        assert "Authentication failed" in result["error"]["message"]


@pytest.mark.asyncio
async def test_get_sync_status(sync_service, configured_calendar_sync, configured_reminders_sync):
    """Test getting sync status for all services."""
    sync_status = await sync_service.get_sync_status()

    assert "calendar" in sync_status
    assert "reminders" in sync_status
    assert sync_status["calendar"]["enabled"] is True
    assert sync_status["reminders"]["enabled"] is True
    assert "stats" in sync_status["calendar"]
    assert "stats" in sync_status["reminders"]


@pytest.mark.asyncio
async def test_sync_history_tracking(sync_service, configured_calendar_sync):
    """Test sync history is recorded with persisted duration."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = []
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        await sync_service.sync_calendar(sync_type=SyncType.MANUAL)

        history = await sync_service.get_sync_history(service_type=ServiceType.APPLE_CALENDAR)
        assert history["total"] >= 1
        assert len(history["history"]) >= 1
        assert history["history"][0]["service_type"] == "apple_calendar"
        assert history["history"][0]["duration_seconds"] is not None
        assert history["history"][0]["duration_seconds"] >= 0


@pytest.mark.asyncio
async def test_sync_history_persists_duration_for_reminders(sync_service, configured_reminders_sync):
    """Test reminders sync persists duration_seconds to sync_history."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_reminders.return_value = []
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_reminders(sync_type=SyncType.MANUAL)

        history = await sync_service.get_sync_history(service_type=ServiceType.APPLE_REMINDERS)
        latest = history["history"][0]
        assert latest["service_type"] == "apple_reminders"
        assert latest["duration_seconds"] is not None
        assert latest["duration_seconds"] == result["duration_seconds"]
