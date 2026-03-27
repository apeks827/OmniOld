"""Integration tests for active Stage 11 sync/runtime surfaces."""

from datetime import datetime, timedelta
from unittest.mock import Mock, patch

import pytest
import pytest_asyncio

from opti.domains.sync.models import ServiceType, SyncType
from opti.domains.sync.repository import SyncRepository
from opti.domains.sync.service import SyncService
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.repository import InboxRepository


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
async def test_configure_calendar_sync_success(sync_service):
    """Successful calendar sync configuration."""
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

        assert result["service_type"] == "apple_calendar"
        assert result["enabled"] is True
        assert result["calendar_name"] == "Opti"
        assert "configured_at" in result


@pytest.mark.asyncio
async def test_sync_calendar_projects_opti_slots_to_apple(sync_service, configured_calendar_sync, test_db):
    """Calendar sync projects Opti-owned slots into Apple Calendar."""
    calendar_repo = CalendarRepository(test_db)
    slot = await calendar_repo.create_slot(
        title="Projected Event",
        start_time=datetime.now() + timedelta(hours=1),
        end_time=datetime.now() + timedelta(hours=2),
        description="From Opti",
    )

    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = []
        mock_client.create_event.return_value = "apple-evt-1"
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)

        assert result["service_type"] == "apple_calendar"
        assert result["status"] == "success"
        assert result["result"]["events_fetched"] == 0
        assert result["result"]["events_pushed"] == 1
        assert result["result"]["events_imported"] == 0
        synced_slot = await calendar_repo.get_slot_by_id(slot.id)
        assert synced_slot.external_id == "apple-evt-1"
        assert synced_slot.sync_direction == "to_external"


@pytest.mark.asyncio
async def test_sync_calendar_handles_errors(sync_service, configured_calendar_sync):
    """Calendar sync handles CalDAV errors gracefully."""
    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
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
async def test_sync_calendar_clears_stale_projection_day_when_opti_day_becomes_empty(sync_service, configured_calendar_sync, test_db):
    """Previously exported Opti day is cleared from Apple Calendar even when local day has no remaining slots."""
    calendar_repo = CalendarRepository(test_db)
    stale_slot = await calendar_repo.create_slot(
        title="Old projected block",
        start_time=datetime.now() + timedelta(hours=3),
        end_time=datetime.now() + timedelta(hours=4),
        description="Was projected before",
    )
    stale_slot = await calendar_repo.update_slot(
        stale_slot.id,
        external_id="opti-stale-uid@opti.local",
        sync_status="synced",
        last_sync_at=datetime.now(),
        sync_direction="to_external",
    )
    await calendar_repo.delete_slot(stale_slot.id)

    remote_event = {
        "uid": "opti-stale-uid@opti.local",
        "title": "Old projected block",
        "start": stale_slot.start_time,
        "end": stale_slot.end_time,
        "description": "Was projected before",
        "location": None,
        "all_day": False,
    }

    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.fetch_events.return_value = [remote_event]
        mock_client.delete_event.return_value = None
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        result = await sync_service.sync_calendar(sync_type=SyncType.MANUAL)

        assert result["status"] == "success"
        assert result["result"]["events_fetched"] == 1
        assert result["result"]["events_updated"] == 1
        assert result["result"]["events_pushed"] == 0
        mock_client.delete_event.assert_called_once_with(calendar_name="Opti", uid="opti-stale-uid@opti.local")
        mock_client.create_event.assert_not_called()


@pytest.mark.asyncio
async def test_get_sync_status_exposes_only_calendar(sync_service, configured_calendar_sync):
    """Sync status reflects Stage 11 active runtime boundary."""
    sync_status = await sync_service.get_sync_status()

    assert set(sync_status.keys()) == {"calendar"}
    assert sync_status["calendar"]["enabled"] is True
    assert "stats" in sync_status["calendar"]


@pytest.mark.asyncio
async def test_sync_history_tracking(sync_service, configured_calendar_sync):
    """Sync history is recorded with persisted duration."""
    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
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
