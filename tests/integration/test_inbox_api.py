"""Integration tests for inbox API endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_capture_valid_inbox_item(client: AsyncClient):
    """Test capturing a valid inbox item."""
    response = await client.post(
        "/api/v1/inbox/capture",
        json={"text": "Call John about the meeting tomorrow"}
    )
    
    assert response.status_code == 202
    data = response.json()
    assert "capture_id" in data
    assert data["status"] == "captured"
    
    # Verify we can retrieve the created item
    capture_id = data["capture_id"]
    # We can't directly get the item with the current API, but we know it was created successfully


@pytest.mark.asyncio
async def test_capture_empty_text_rejection(client: AsyncClient):
    """Test that empty text is rejected."""
    response = await client.post(
        "/api/v1/inbox/capture",
        json={"text": ""}
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "message" in data
    assert "cannot be empty" in data["message"]


@pytest.mark.asyncio
async def test_capture_whitespace_only_text_rejection(client: AsyncClient):
    """Test that whitespace-only text is rejected."""
    response = await client.post(
        "/api/v1/inbox/capture",
        json={"text": "   "}
    )
    
    assert response.status_code == 400
    data = response.json()
    assert "message" in data
    assert "cannot be empty" in data["message"]


@pytest.mark.asyncio
async def test_capture_long_text_accepted(client: AsyncClient):
    """Test that long text is accepted within limits."""
    long_text = "A" * 4999  # Just under the 5000 character limit
    response = await client.post(
        "/api/v1/inbox/capture",
        json={"text": long_text}
    )
    
    assert response.status_code == 202
    data = response.json()
    assert "capture_id" in data
    assert data["status"] == "captured"


@pytest.mark.asyncio
async def test_capture_max_length_text_rejection(client: AsyncClient):
    """Test that text exceeding max length is rejected."""
    too_long_text = "A" * 5001  # Exceeds the 5000 character limit
    response = await client.post(
        "/api/v1/inbox/capture",
        json={"text": too_long_text}
    )
    
    assert response.status_code == 422  # Validation error from Pydantic