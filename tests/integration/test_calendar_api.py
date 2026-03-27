"""Integration tests for Calendar API."""

from datetime import datetime, timedelta
from typing import Any, Dict

import pytest
from httpx import AsyncClient


async def create_slot(client: AsyncClient, **kwargs) -> Dict[str, Any]:
    """Helper to create a slot via API."""
    now = datetime.now()
    default_payload = {
        "title": "Test Slot",
        "description": "Test Description",
        "start_time": now.isoformat(),
        "end_time": (now + timedelta(hours=1)).isoformat(),
        "location": "Test Room",
        "all_day": False
    }
    payload = {**default_payload, **kwargs}
    response = await client.post("/api/v1/calendar/slots", json=payload)
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_create_slot(client: AsyncClient):
    """Test creating a new slot."""
    start_time = datetime.now().isoformat()
    end_time = (datetime.now() + timedelta(hours=1)).isoformat()

    payload = {
        "title": "New Meeting",
        "description": "Important discussion",
        "start_time": start_time,
        "end_time": end_time,
        "location": "Conference Room B",
        "all_day": False
    }

    response = await client.post("/api/v1/calendar/slots", json=payload)
    assert response.status_code == 201

    data = response.json()
    assert data["title"] == payload["title"]
    assert data["description"] == payload["description"]
    assert data["start_time"] == payload["start_time"]
    assert data["end_time"] == payload["end_time"]
    assert data["location"] == payload["location"]
    assert data["all_day"] == payload["all_day"]
    assert "id" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_slot_validation(client: AsyncClient):
    """Test slot creation validation (start_time > end_time)."""
    start_time = datetime.now()
    end_time = start_time - timedelta(hours=1)

    payload = {
        "title": "Invalid Meeting",
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }

    response = await client.post("/api/v1/calendar/slots", json=payload)
    assert response.status_code == 400

    data = response.json()
    assert data["code"] == "validation_error"


@pytest.mark.asyncio
async def test_get_slot(client: AsyncClient):
    """Test retrieving a slot by ID."""
    slot = await create_slot(client, title="Fetch Me")

    response = await client.get(f"/api/v1/calendar/slots/{slot['id']}")
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == slot["id"]
    assert data["title"] == "Fetch Me"


@pytest.mark.asyncio
async def test_get_slot_not_found(client: AsyncClient):
    """Test retrieving a non-existent slot."""
    response = await client.get("/api/v1/calendar/slots/non-existent-id")
    assert response.status_code == 404

    data = response.json()
    assert data["code"] == "not_found"


@pytest.mark.asyncio
async def test_list_slots(client: AsyncClient):
    """Test listing slots."""
    # Create a few slots
    await create_slot(client, title="Slot 1")
    await create_slot(client, title="Slot 2")
    await create_slot(client, title="Slot 3")

    response = await client.get("/api/v1/calendar/slots")
    assert response.status_code == 200

    data = response.json()
    assert len(data["slots"]) >= 3
    assert data["total"] >= 3
    assert data["limit"] == 100
    assert data["offset"] == 0


@pytest.mark.asyncio
async def test_list_slots_with_date_filter(client: AsyncClient):
    """Test filtering slots by date range."""
    now = datetime.now()
    yesterday = now - timedelta(days=1)
    tomorrow = now + timedelta(days=1)

    # Create slots on different days
    await create_slot(
        client,
        title="Yesterday Slot",
        start_time=yesterday.isoformat(),
        end_time=(yesterday + timedelta(hours=1)).isoformat()
    )

    await create_slot(
        client,
        title="Today Slot",
        start_time=now.isoformat(),
        end_time=(now + timedelta(hours=1)).isoformat()
    )

    await create_slot(
        client,
        title="Tomorrow Slot",
        start_time=tomorrow.isoformat(),
        end_time=(tomorrow + timedelta(hours=1)).isoformat()
    )

    # Filter for today only
    start_filter = (now - timedelta(hours=1)).isoformat()
    end_filter = (now + timedelta(hours=2)).isoformat()

    response = await client.get(
        f"/api/v1/calendar/slots?start_date={start_filter}"
        f"&end_date={end_filter}"
    )
    assert response.status_code == 200

    data = response.json()
    assert len(data["slots"]) == 1
    assert data["slots"][0]["title"] == "Today Slot"


@pytest.mark.asyncio
async def test_update_slot(client: AsyncClient):
    """Test updating a slot."""
    slot = await create_slot(client, title="Old Title")

    payload = {
        "title": "New Title",
        "location": "New Location",
        "all_day": True
    }

    response = await client.patch(f"/api/v1/calendar/slots/{slot['id']}", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["id"] == slot["id"]
    assert data["title"] == "New Title"
    assert data["location"] == "New Location"
    assert data["all_day"] is True
    assert data["start_time"] == slot["start_time"]  # Unchanged
    assert data["updated_at"] > slot["updated_at"]


@pytest.mark.asyncio
async def test_update_slot_validation(client: AsyncClient):
    """Test slot update validation."""
    start_time = datetime.now()
    end_time = start_time + timedelta(hours=1)
    slot = await create_slot(
        client,
        start_time=start_time.isoformat(),
        end_time=end_time.isoformat()
    )

    # Try to update start_time to be after end_time
    invalid_start = end_time + timedelta(hours=1)
    payload = {
        "start_time": invalid_start.isoformat()
    }

    response = await client.patch(f"/api/v1/calendar/slots/{slot['id']}", json=payload)
    assert response.status_code == 400

    data = response.json()
    assert data["code"] == "validation_error"


@pytest.mark.asyncio
async def test_delete_slot(client: AsyncClient):
    """Test deleting a slot."""
    slot = await create_slot(client, title="To Be Deleted")

    response = await client.delete(f"/api/v1/calendar/slots/{slot['id']}")
    assert response.status_code == 204

    # Verify it's gone
    get_response = await client.get(f"/api/v1/calendar/slots/{slot['id']}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_list_slots_overlap_semantics(client: AsyncClient):
    """Test that list_slots uses overlap semantics for day filtering."""
    # Day boundaries: 2026-03-27 00:00:00 to 2026-03-28 00:00:00
    day_start = datetime(2026, 3, 27, 0, 0, 0)
    day_end = datetime(2026, 3, 28, 0, 0, 0)

    # Event 1: starts before day, ends during day (should be included)
    await create_slot(
        client,
        title="Overlaps Start",
        start_time=datetime(2026, 3, 26, 23, 0, 0).isoformat(),
        end_time=datetime(2026, 3, 27, 1, 0, 0).isoformat()
    )

    # Event 2: starts during day, ends after day (should be included)
    await create_slot(
        client,
        title="Overlaps End",
        start_time=datetime(2026, 3, 27, 23, 0, 0).isoformat(),
        end_time=datetime(2026, 3, 28, 1, 0, 0).isoformat()
    )

    # Event 3: fully contained within day (should be included)
    await create_slot(
        client,
        title="Fully Contained",
        start_time=datetime(2026, 3, 27, 10, 0, 0).isoformat(),
        end_time=datetime(2026, 3, 27, 11, 0, 0).isoformat()
    )

    # Event 4: spans entire day (should be included)
    await create_slot(
        client,
        title="Spans Day",
        start_time=datetime(2026, 3, 26, 12, 0, 0).isoformat(),
        end_time=datetime(2026, 3, 28, 12, 0, 0).isoformat()
    )

    # Event 5: completely before day (should NOT be included)
    await create_slot(
        client,
        title="Before Day",
        start_time=datetime(2026, 3, 26, 10, 0, 0).isoformat(),
        end_time=datetime(2026, 3, 26, 11, 0, 0).isoformat()
    )

    # Event 6: completely after day (should NOT be included)
    await create_slot(
        client,
        title="After Day",
        start_time=datetime(2026, 3, 28, 10, 0, 0).isoformat(),
        end_time=datetime(2026, 3, 28, 11, 0, 0).isoformat()
    )

    # Query for the day using overlap semantics
    response = await client.get(
        f"/api/v1/calendar/slots?start_date={day_start.isoformat()}&end_date={day_end.isoformat()}"
    )
    assert response.status_code == 200

    data = response.json()
    titles = [slot["title"] for slot in data["slots"]]

    # Should include events that overlap with the day
    assert "Overlaps Start" in titles
    assert "Overlaps End" in titles
    assert "Fully Contained" in titles
    assert "Spans Day" in titles

    # Should NOT include events outside the day
    assert "Before Day" not in titles
    assert "After Day" not in titles

    assert len(data["slots"]) == 4


@pytest.mark.asyncio
async def test_slot_response_includes_source_fields(client: AsyncClient):
    """Test that slot responses include source and read_only fields."""
    slot = await create_slot(client, title="Test Source Fields")

    response = await client.get(f"/api/v1/calendar/slots/{slot['id']}")
    assert response.status_code == 200

    data = response.json()
    assert "source" in data
    assert "read_only" in data
    assert data["source"] == "opti"  # Default for created slots
    assert data["read_only"] is False  # Default for Opti-owned slots
    assert "sync_status" in data
    assert "sync_error" in data
