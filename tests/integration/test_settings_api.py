"""Integration tests for settings API endpoints."""

from fastapi.testclient import TestClient


def test_list_settings_initially_empty(client: TestClient) -> None:
    """GET /api/v1/settings should return empty list initially."""
    response = client.get("/api/v1/settings")
    
    assert response.status_code == 200
    data = response.json()
    
    assert "settings" in data
    assert "total" in data
    assert data["total"] == 0
    assert data["settings"] == []


def test_get_nonexistent_setting_returns_404(client: TestClient) -> None:
    """GET /api/v1/settings/{key} should return 404 for non-existent setting."""
    response = client.get("/api/v1/settings/theme")
    
    assert response.status_code == 404
    data = response.json()
    assert data["code"] == "not_found"


def test_create_and_get_setting_works(client: TestClient) -> None:
    """Creating a setting should allow retrieval."""
    # Create a setting
    create_response = client.patch(
        "/api/v1/settings/test_theme",
        json={"value": "dark"}
    )
    assert create_response.status_code == 200
    
    # Get the setting
    response = client.get("/api/v1/settings/test_theme")
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["key"] == "test_theme"
    assert data["value"] == "dark"
    assert "updated_at" in data


def test_get_nonexistent_setting_returns_404(client: TestClient) -> None:
    """GET /api/v1/settings/{key} should return 404 for non-existent setting."""
    response = client.get("/api/v1/settings/nonexistent")
    
    assert response.status_code == 404
    data = response.json()
    assert data["code"] == "not_found"


def test_update_existing_setting(client: TestClient) -> None:
    """PATCH /api/v1/settings/{key} should update an existing setting."""
    response = client.patch(
        "/api/v1/settings/theme",
        json={"value": "dark"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["key"] == "theme"
    assert data["value"] == "dark"
    assert "updated_at" in data
    
    # Verify it was persisted
    get_response = client.get("/api/v1/settings/theme")
    assert get_response.status_code == 200
    assert get_response.json()["value"] == "dark"


def test_update_nonexistent_setting_creates_it(client: TestClient) -> None:
    """PATCH /api/v1/settings/{key} should create a setting if it doesn't exist."""
    response = client.patch(
        "/api/v1/settings/custom_setting",
        json={"value": "custom_value"}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["key"] == "custom_setting"
    assert data["value"] == "custom_value"
    assert "updated_at" in data
    
    # Verify it was created
    get_response = client.get("/api/v1/settings/custom_setting")
    assert get_response.status_code == 200
    assert get_response.json()["value"] == "custom_value"


def test_delete_setting(client: TestClient) -> None:
    """DELETE /api/v1/settings/{key} should delete a setting."""
    # First create a setting to delete
    create_response = client.patch(
        "/api/v1/settings/temp_setting",
        json={"value": "temp_value"}
    )
    assert create_response.status_code == 200
    
    # Delete it
    response = client.delete("/api/v1/settings/temp_setting")
    assert response.status_code == 204
    
    # Verify it was deleted
    get_response = client.get("/api/v1/settings/temp_setting")
    assert get_response.status_code == 404


def test_delete_nonexistent_setting_returns_404(client: TestClient) -> None:
    """DELETE /api/v1/settings/{key} should return 404 for non-existent setting."""
    response = client.delete("/api/v1/settings/nonexistent")
    
    assert response.status_code == 404
    data = response.json()
    assert data["code"] == "not_found"


def test_update_setting_with_invalid_payload_returns_422(client: TestClient) -> None:
    """PATCH /api/v1/settings/{key} should validate payload."""
    response = client.patch(
        "/api/v1/settings/theme",
        json={}  # Missing required 'value' field
    )
    
    assert response.status_code == 422


def test_setting_value_can_store_json_string(client: TestClient) -> None:
    """Settings should be able to store JSON strings as values."""
    json_value = '{"enabled": true, "providers": ["email", "push"]}'
    
    response = client.patch(
        "/api/v1/settings/notification_preferences",
        json={"value": json_value}
    )
    
    assert response.status_code == 200
    data = response.json()
    
    assert data["key"] == "notification_preferences"
    assert data["value"] == json_value
    
    # Verify retrieval
    get_response = client.get("/api/v1/settings/notification_preferences")
    assert get_response.status_code == 200
    assert get_response.json()["value"] == json_value
