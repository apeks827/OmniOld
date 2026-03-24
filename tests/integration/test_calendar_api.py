"""Integration tests for Calendar API."""

import pytest
from datetime import datetime, timedelta
from starlette.testclient import TestClient
from typing import Dict, Any


def create_slot(client: TestClient, **kwargs) -> Dict[str, Any]:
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
    response = client.post("/api/v1/calendar/slots", json=payload)
    assert response.status_code == 201
    return response.json()


def test_create_slot(client: TestClient):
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
    
    response = client.post("/api/v1/calendar/slots", json=payload)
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


def test_create_slot_validation(client: TestClient):
    """Test slot creation validation (start_time > end_time)."""
    start_time = datetime.now()
    end_time = start_time - timedelta(hours=1)
    
    payload = {
        "title": "Invalid Meeting",
        "start_time": start_time.isoformat(),
        "end_time": end_time.isoformat()
    }
    
    response = client.post("/api/v1/calendar/slots", json=payload)
    assert response.status_code == 400
    
    data = response.json()
    assert data["code"] == "validation_error"


def test_get_slot(client: TestClient):
    """Test retrieving a slot by ID."""
    slot = create_slot(client, title="Fetch Me")
    
    response = client.get(f"/api/v1/calendar/slots/{slot['id']}")
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == slot["id"]
    assert data["title"] == "Fetch Me"


def test_get_slot_not_found(client: TestClient):
    """Test retrieving a non-existent slot."""
    response = client.get("/api/v1/calendar/slots/non-existent-id")
    assert response.status_code == 404
    
    data = response.json()
    assert data["code"] == "not_found"


def test_list_slots(client: TestClient):
    """Test listing slots."""
    # Create a few slots
    create_slot(client, title="Slot 1")
    create_slot(client, title="Slot 2")
    create_slot(client, title="Slot 3")
    
    response = client.get("/api/v1/calendar/slots")
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["slots"]) >= 3
    assert data["total"] >= 3
    assert data["limit"] == 100
    assert data["offset"] == 0


def test_list_slots_with_date_filter(client: TestClient):
    """Test filtering slots by date range."""
    now = datetime.now()
    yesterday = now - timedelta(days=1)
    tomorrow = now + timedelta(days=1)
    
    # Create slots on different days
    create_slot(
        client, 
        title="Yesterday Slot",
        start_time=yesterday.isoformat(),
        end_time=(yesterday + timedelta(hours=1)).isoformat()
    )
    
    today_slot = create_slot(
        client,
        title="Today Slot",
        start_time=now.isoformat(),
        end_time=(now + timedelta(hours=1)).isoformat()
    )
    
    create_slot(
        client,
        title="Tomorrow Slot",
        start_time=tomorrow.isoformat(),
        end_time=(tomorrow + timedelta(hours=1)).isoformat()
    )
    
    # Filter for today only
    start_filter = (now - timedelta(hours=1)).isoformat()
    end_filter = (now + timedelta(hours=2)).isoformat()
    
    response = client.get(f"/api/v1/calendar/slots?start_date={start_filter}&end_date={end_filter}")
    assert response.status_code == 200
    
    data = response.json()
    assert len(data["slots"]) == 1
    assert data["slots"][0]["title"] == "Today Slot"


def test_update_slot(client: TestClient):
    """Test updating a slot."""
    slot = create_slot(client, title="Old Title")
    
    payload = {
        "title": "New Title",
        "location": "New Location",
        "all_day": True
    }
    
    response = client.patch(f"/api/v1/calendar/slots/{slot['id']}", json=payload)
    assert response.status_code == 200
    
    data = response.json()
    assert data["id"] == slot["id"]
    assert data["title"] == "New Title"
    assert data["location"] == "New Location"
    assert data["all_day"] is True
    assert data["start_time"] == slot["start_time"]  # Unchanged
    assert data["updated_at"] > slot["updated_at"]


def test_update_slot_validation(client: TestClient):
    """Test slot update validation."""
    start_time = datetime.now()
    end_time = start_time + timedelta(hours=1)
    slot = create_slot(
        client, 
        start_time=start_time.isoformat(),
        end_time=end_time.isoformat()
    )
    
    # Try to update start_time to be after end_time
    invalid_start = end_time + timedelta(hours=1)
    payload = {
        "start_time": invalid_start.isoformat()
    }
    
    response = client.patch(f"/api/v1/calendar/slots/{slot['id']}", json=payload)
    assert response.status_code == 400
    
    data = response.json()
    assert data["code"] == "validation_error"


def test_delete_slot(client: TestClient):
    """Test deleting a slot."""
    slot = create_slot(client, title="To Be Deleted")
    
    response = client.delete(f"/api/v1/calendar/slots/{slot['id']}")
    assert response.status_code == 204
    
    # Verify it's gone
    get_response = client.get(f"/api/v1/calendar/slots/{slot['id']}")
    assert get_response.status_code == 404