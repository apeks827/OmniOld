"""API tests for Stage 10 sync endpoints."""

import pytest
import pytest_asyncio
from unittest.mock import Mock, patch

from httpx import AsyncClient

from opti.domains.sync.service import SyncService


@pytest.mark.asyncio
async def test_get_sync_config_not_configured(async_client: AsyncClient):
    """GET /sync/apple/config returns not configured shape."""
    response = await async_client.get("/api/v1/sync/apple/config")
    assert response.status_code == 200
    data = response.json()

    assert data["calendar"]["configured"] is False
    assert data["calendar"]["enabled"] is False
    assert data["calendar"]["calendar_name"] is None
    assert data["calendar"]["sync_status"] == "not_configured"
    assert data["reminders"]["configured"] is False
    assert data["reminders"]["reminders_list"] is None


@pytest.mark.asyncio
async def test_patch_and_delete_sync_config(async_client: AsyncClient):
    """PATCH and DELETE sync config endpoints work."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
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
    """GET /sync/apple/stats returns aggregate stats shape."""
    response = await async_client.get("/api/v1/sync/apple/stats")
    assert response.status_code == 200
    data = response.json()

    assert "calendar" in data
    assert "reminders" in data
    for section in ("calendar", "reminders"):
        assert set(data[section].keys()) == {
            "total_syncs",
            "successful_syncs",
            "failed_syncs",
            "success_rate",
        }


@pytest.mark.asyncio
async def test_manual_calendar_sync_api_success(async_client: AsyncClient):
    """Manual calendar sync endpoint works end-to-end with mocked CalDAV."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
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
async def test_imported_calendar_slot_is_read_only_via_api(async_client: AsyncClient):
    """Imported Apple slot cannot be modified through calendar API."""
    with patch.object(SyncService, '_create_caldav_client') as mock_client_class:
        mock_client = Mock()
        mock_client.connect.return_value = None
        mock_client.list_calendars.return_value = [{"name": "Opti", "url": "https://example.com/calendar"}]
        mock_client.fetch_events.return_value = [
            {
                "uid": "apple-evt-1",
                "title": "Imported Event",
                "description": "From Apple",
                "start": __import__('datetime').datetime(2026, 3, 27, 12, 0, 0),
                "end": __import__('datetime').datetime(2026, 3, 27, 13, 0, 0),
                "location": "Office",
                "all_day": False,
            }
        ]
        mock_client.disconnect.return_value = None
        mock_client_class.return_value = mock_client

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
