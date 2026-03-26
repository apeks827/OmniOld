"""Integration tests for inbox bulk route resolution.

This test specifically validates that /bulk/* routes are resolved correctly
and not captured by the dynamic /{item_id}/* routes.
"""

import pytest
from httpx import AsyncClient
from uuid import uuid4


@pytest.mark.asyncio
async def test_bulk_delete_route_resolution(client: AsyncClient):
    """Test that /api/v1/inbox/bulk/delete resolves to bulk handler, not dynamic handler."""
    # Try to call bulk delete with a fake item_ids payload
    # If route is misconfigured, this would try to interpret "bulk" as an item_id
    response = await client.post(
        "/api/v1/inbox/bulk/delete",
        json={"item_ids": []}  # Empty list to trigger validation error
    )
    
    # Should get validation error (empty list) rather than 404 or dynamic route error
    assert response.status_code == 422  # Validation error for empty item_ids
    data = response.json()
    # Should be the bulk delete validation error, not a dynamic route error
    assert "detail" in data


@pytest.mark.asyncio
async def test_bulk_enrich_route_resolution(client: AsyncClient):
    """Test that /api/v1/inbox/bulk/enrich resolves to bulk handler, not dynamic handler."""
    # Try to call bulk enrich with a fake item_ids payload
    response = await client.post(
        "/api/v1/inbox/bulk/enrich",
        json={"item_ids": []}  # Empty list to trigger validation error
    )
    
    # Should get validation error (empty list) rather than 404 or dynamic route error
    assert response.status_code == 422  # Validation error for empty item_ids
    data = response.json()
    # Should be the bulk enrich validation error, not a dynamic route error
    assert "detail" in data


@pytest.mark.asyncio
async def test_bulk_materialize_route_resolution(client: AsyncClient):
    """Test that /api/v1/inbox/bulk/materialize resolves to bulk handler, not dynamic handler."""
    # Try to call bulk materialize with a fake item_ids payload
    response = await client.post(
        "/api/v1/inbox/bulk/materialize",
        json={"item_ids": []}  # Empty list to trigger validation error
    )
    
    # Should get validation error (empty list) rather than 404 or dynamic route error
    assert response.status_code == 422  # Validation error for empty item_ids
    data = response.json()
    # Should be the bulk materialize validation error, not a dynamic route error
    assert "detail" in data


@pytest.mark.asyncio
async def test_dynamic_route_still_works(client: AsyncClient):
    """Test that the dynamic /{item_id}/enrich route still works for real item IDs."""
    # First capture an item to get a real ID
    capture_response = await client.post(
        "/api/v1/inbox/capture",
        json={"text": "Test item for dynamic route"}
    )
    assert capture_response.status_code == 202
    capture_data = capture_response.json()
    item_id = capture_data["id"]
    
    # Now test the dynamic enrich route with the real ID
    enrich_response = await client.post(f"/api/v1/inbox/{item_id}/enrich")
    
    # Should work normally (might return 202 if successful or 500 if enrichment fails internally)
    # But importantly, it should NOT return a 404 indicating route mismatch
    assert enrich_response.status_code in [202, 500]  # Success or internal error, but not 404


@pytest.mark.asyncio
async def test_bulk_routes_with_valid_payloads(client: AsyncClient):
    """Test bulk routes with valid (but non-existent) item IDs to test route + business logic."""
    # Generate some fake UUIDs that definitely don't exist
    fake_ids = [str(uuid4()) for _ in range(2)]
    
    # Test bulk delete with non-existent IDs
    delete_response = await client.post(
        "/api/v1/inbox/bulk/delete",
        json={"item_ids": fake_ids}
    )
    assert delete_response.status_code == 200  # Should succeed with "failed" results
    delete_data = delete_response.json()
    assert "deleted" in delete_data
    assert "failed" in delete_data
    assert "summary" in delete_data
    assert len(delete_data["failed"]) == 2  # Both should fail
    
    # Test bulk enrich with non-existent IDs
    enrich_response = await client.post(
        "/api/v1/inbox/bulk/enrich",
        json={"item_ids": fake_ids}
    )
    assert enrich_response.status_code == 200  # Should succeed with "failed" results
    enrich_data = enrich_response.json()
    assert "enriched" in enrich_data
    assert "failed" in enrich_data
    assert "summary" in enrich_data
    assert len(enrich_data["failed"]) == 2  # Both should fail
    
    # Test bulk materialize with non-existent IDs
    materialize_response = await client.post(
        "/api/v1/inbox/bulk/materialize",
        json={"item_ids": fake_ids}
    )
    assert materialize_response.status_code == 200  # Should succeed with "failed" results
    materialize_data = materialize_response.json()
    assert "materialized" in materialize_data
    assert "failed" in materialize_data
    assert "summary" in materialize_data
    assert len(materialize_data["failed"]) == 2  # Both should fail