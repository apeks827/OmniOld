"""API tests for Stage 11 operator + calendar sync surfaces."""

import pytest
from unittest.mock import Mock, patch

from httpx import AsyncClient

from opti.domains.sync.models import ServiceType, SyncType
from opti.domains.sync.repository import SyncRepository
from opti.domains.sync.service import SyncService


@pytest.mark.asyncio
async def test_get_sync_config_not_configured(async_client: AsyncClient):
    """GET /sync/apple/config exposes only active calendar sync surface."""
    response = await async_client.get("/api/v1/sync/apple/config")
    assert response.status_code == 200
    data = response.json()

    assert set(data.keys()) == {"calendar"}
    assert data["calendar"]["configured"] is False
    assert data["calendar"]["enabled"] is False
    assert data["calendar"]["calendar_name"] is None
    assert data["calendar"]["sync_status"] == "not_configured"


@pytest.mark.asyncio
async def test_patch_and_delete_sync_config(async_client: AsyncClient):
    """PATCH and DELETE sync config endpoints still work for calendar."""
    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.list_calendars.return_value = [{"name": "Opti", "url": "https://example.com/calendar"}]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        create_resp = await async_client.post(
            "/api/v1/sync/apple/calendar/config",
            json={
                "username": "test@icloud.com",
                "password": "app-specific-password",
                "calendar_name": "Opti",
                "enabled": True,
            },
        )
        assert create_resp.status_code == 200

    patch_resp = await async_client.patch(
        "/api/v1/sync/apple/config",
        json={"service_type": "apple_calendar", "enabled": False},
    )
    assert patch_resp.status_code == 200
    patch_data = patch_resp.json()
    assert patch_data["success"] is True
    assert patch_data["config"]["service_type"] == "apple_calendar"
    assert patch_data["config"]["enabled"] is False
    assert "updated_at" in patch_data["config"]

    delete_resp = await async_client.delete("/api/v1/sync/apple/config/apple_calendar")
    assert delete_resp.status_code == 200
    delete_data = delete_resp.json()
    assert delete_data == {
        "success": True,
        "message": "Apple Calendar sync configuration deleted",
    }


@pytest.mark.asyncio
async def test_get_sync_stats(async_client: AsyncClient):
    """GET /sync/apple/stats returns only calendar aggregate stats."""
    response = await async_client.get("/api/v1/sync/apple/stats")
    assert response.status_code == 200
    data = response.json()

    assert set(data.keys()) == {"calendar"}
    assert set(data["calendar"].keys()) == {
        "total_syncs",
        "successful_syncs",
        "failed_syncs",
        "success_rate",
    }


@pytest.mark.asyncio
async def test_removed_reminders_endpoints_return_404(async_client: AsyncClient):
    """Apple Reminders dedicated runtime endpoints are removed from active API surface."""
    for method, path, payload in (
        (async_client.post, "/api/v1/sync/apple/reminders/config", {"username": "u", "password": "p"}),
        (async_client.post, "/api/v1/sync/apple/reminders/sync", {"force": False}),
    ):
        response = await method(path, json=payload)
        assert response.status_code == 404


@pytest.mark.asyncio
async def test_generic_sync_endpoints_reject_legacy_reminders_service(async_client: AsyncClient):
    """Generic sync endpoints do not expose legacy reminders service anymore."""
    patch_resp = await async_client.patch(
        "/api/v1/sync/apple/config",
        json={"service_type": "apple_reminders", "enabled": False},
    )
    assert patch_resp.status_code == 404

    delete_resp = await async_client.delete("/api/v1/sync/apple/config/apple_reminders")
    assert delete_resp.status_code == 404

    history_resp = await async_client.get("/api/v1/sync/apple/history?service_type=apple_reminders")
    assert history_resp.status_code == 404


@pytest.mark.asyncio
async def test_sync_history_defaults_to_calendar_only(async_client: AsyncClient, initialized_db):
    """Default history listing quarantines legacy reminders rows from active surface."""
    sync_repo = SyncRepository(initialized_db.get_connection())
    calendar_history = await sync_repo.create_history(ServiceType.APPLE_CALENDAR, SyncType.MANUAL)
    await sync_repo.create_history(ServiceType.APPLE_REMINDERS, SyncType.MANUAL)

    response = await async_client.get("/api/v1/sync/apple/history")
    assert response.status_code == 200
    data = response.json()

    assert data["total"] == 1
    assert len(data["history"]) == 1
    assert data["history"][0]["sync_id"] == calendar_history.id
    assert data["history"][0]["service_type"] == "apple_calendar"


@pytest.mark.asyncio
async def test_sync_details_hide_legacy_reminders_history(async_client: AsyncClient, initialized_db):
    """Legacy reminders history rows are quarantined from active detail surface."""
    sync_repo = SyncRepository(initialized_db.get_connection())
    history = await sync_repo.create_history(ServiceType.APPLE_REMINDERS, SyncType.MANUAL)

    response = await async_client.get(f"/api/v1/sync/apple/history/{history.id}")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_manual_calendar_sync_api_success(async_client: AsyncClient):
    """Manual calendar sync endpoint works end-to-end with mocked CalDAV."""
    with patch.object(SyncService, "_create_caldav_client") as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.list_calendars.return_value = [{"name": "Opti", "url": "https://example.com/calendar"}]
        mock_client.fetch_events.return_value = []
        mock_client.create_event.return_value = "opti-export-123@opti.local"
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

        create_resp = await async_client.post(
            "/api/v1/calendar/slots",
            json={
                "title": "Export Me",
                "start_time": "2026-03-27T10:00:00",
                "end_time": "2026-03-27T11:00:00",
                "description": "Local slot",
                "location": "Desk",
                "all_day": False,
            },
        )
        assert create_resp.status_code == 201

        config_resp = await async_client.post(
            "/api/v1/sync/apple/calendar/config",
            json={
                "username": "test@icloud.com",
                "password": "app-specific-password",
                "calendar_name": "Opti",
                "enabled": True,
            },
        )
        assert config_resp.status_code == 200

        sync_resp = await async_client.post("/api/v1/sync/apple/calendar/sync", json={"force": False})
        assert sync_resp.status_code == 200
        sync_data = sync_resp.json()

        assert sync_data["status"] == "success"
        assert sync_data["result"]["events_pushed"] == 1
        assert sync_data["result"]["events_updated"] == 0
        assert sync_data["service_type"] == "apple_calendar"


@pytest.mark.asyncio
async def test_imported_calendar_slot_is_read_only_via_api(async_client: AsyncClient, initialized_db):
    """Legacy/imported Apple slot cannot be modified through calendar API."""
    from datetime import datetime

    from opti.domains.calendar.repository import CalendarRepository

    calendar_repo = CalendarRepository(initialized_db.get_connection())
    slot = await calendar_repo.create_slot(
        title="Imported Event",
        start_time=datetime(2026, 3, 27, 12, 0, 0),
        end_time=datetime(2026, 3, 27, 13, 0, 0),
        description="From Apple",
        location="Office",
    )
    await calendar_repo.update_slot(
        slot.id,
        external_id="apple-evt-1",
        sync_status="synced",
        sync_direction="from_external",
    )

    list_resp = await async_client.get("/api/v1/calendar/slots")
    assert list_resp.status_code == 200
    slots = list_resp.json()["slots"]
    imported = next(slot for slot in slots if slot["title"] == "Imported Event")

    patch_resp = await async_client.patch(
        f"/api/v1/calendar/slots/{imported['id']}",
        json={"title": "Hacked Title"},
    )
    assert patch_resp.status_code == 409

    delete_resp = await async_client.delete(f"/api/v1/calendar/slots/{imported['id']}")
    assert delete_resp.status_code == 409
