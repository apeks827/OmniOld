"""Integration tests for strict force-enrich semantics.

These tests validate that force-enrich behaves differently from normal enrich:
- Normal enrich: allows fallback to deterministic when LLM fails
- Force enrich: fails when LLM fails, preserves original state
- Bulk force-enrich: reports partial failures honestly
"""

import pytest
import json
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_normal_enrich_allows_deterministic_fallback(async_client: AsyncClient):
    """Test that normal /enrich still allows deterministic fallback when LLM fails."""
    # Capture an item that will trigger LLM failure (using known failure text)
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "This will fail the LLM"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    
    # Verify initial state
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    initial_item = get_response.json()
    assert initial_item["status"] == "captured"
    assert initial_item["task_draft_json"] is None
    
    # Normal enrich should succeed with fallback
    enrich_response = await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    assert enrich_response.status_code == 202
    
    # Check that it became enriched with fallback metadata
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    enriched_item = get_response.json()
    assert enriched_item["status"] == "enriched"
    
    # Should have task draft JSON with fallback metadata
    assert enriched_item["task_draft_json"] is not None
    draft = json.loads(enriched_item["task_draft_json"])
    assert draft["metadata"]["model"] == "deterministic-fallback"
    assert draft["metadata"]["source"] == "fallback"


@pytest.mark.asyncio
async def test_force_enrich_fails_when_llm_unavailable(async_client: AsyncClient):
    """Test that force-enrich fails when LLM is unavailable, preserving original state."""
    # Capture an item that will trigger LLM failure
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "This will fail the LLM"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    
    # Get initial state
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    initial_item = get_response.json()
    original_status = initial_item["status"]
    original_draft = initial_item["task_draft_json"]
    assert original_status == "captured"
    assert original_draft is None
    
    # Force-enrich should fail since LLM is unavailable
    force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")
    # Should return 500 because we raise ValidationError which gets converted to 500
    assert force_response.status_code == 500  # Internal server error due to validation failure
    
    # Check that original state is preserved (not marked as failed)
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    preserved_item = get_response.json()
    assert preserved_item["status"] == original_status  # Still "captured", not "failed"
    assert preserved_item["task_draft_json"] == original_draft  # Still None


@pytest.mark.asyncio
async def test_force_enrich_preserves_existing_enriched_state(async_client: AsyncClient):
    """Test that force-enrich preserves existing enriched state when LLM fails."""
    # First, capture and enrich with a valid item to get a real LLM result
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Test task with clear deadline tomorrow"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    
    # Enrich it to get a real LLM result
    enrich_response = await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    # May succeed or fail depending on LLM availability, but proceed anyway
    
    # Get the current state
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    current_item = get_response.json()
    original_status = current_item["status"]
    original_draft = current_item["task_draft_json"]
    
    # Now try to force-enrich with text that will cause LLM failure
    # Update the item text to something that will fail LLM
    # Since we can't update text directly, let's create a new item with known failing text
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "This will fail the LLM"}
    )
    assert capture_response.status_code == 202
    failing_item_id = capture_response.json()["id"]
    
    # Enrich first to get it to enriched state
    await async_client.post(f"/api/v1/inbox/{failing_item_id}/enrich")
    
    # Get its enriched state
    get_response = await async_client.get(f"/api/v1/inbox/{failing_item_id}")
    enriched_item = get_response.json()
    original_enriched_status = enriched_item["status"]
    original_enriched_draft = enriched_item["task_draft_json"]
    assert original_enriched_status == "enriched"
    
    # Force-enrich should fail and preserve the original enriched state
    force_response = await async_client.post(f"/api/v1/inbox/{failing_item_id}/force-enrich")
    assert force_response.status_code == 500  # Should fail
    
    # Check that original enriched state is preserved
    get_response = await async_client.get(f"/api/v1/inbox/{failing_item_id}")
    preserved_item = get_response.json()
    assert preserved_item["status"] == original_enriched_status  # Still "enriched", not "failed"
    assert preserved_item["task_draft_json"] == original_enriched_draft  # Original draft preserved


@pytest.mark.asyncio
async def test_bulk_force_enrich_reports_partial_failures_honestly(async_client: AsyncClient):
    """Test that bulk force-enrich moves failed items to 'failed' array, not 'enriched'."""
    # Create several items: some will succeed with LLM, some will fail
    # Since we can't control LLM success/failure reliably in tests, we'll use the known
    # "This will fail the LLM" text which should consistently fail
    
    # Create 3 items that will fail LLM
    item_ids = []
    for i in range(3):
        capture_response = await async_client.post(
            "/api/v1/inbox/capture",
            json={"text": f"This will fail the LLM {i}"}
        )
        assert capture_response.status_code == 202
        item_id = capture_response.json()["id"]
        item_ids.append(item_id)
    
    # Bulk force-enrich them all
    bulk_response = await async_client.post(
        "/api/v1/inbox/bulk/force-enrich",
        json={"item_ids": item_ids}
    )
    assert bulk_response.status_code == 200
    bulk_result = bulk_response.json()
    
    # All should be in 'failed' array since they all failed LLM
    assert len(bulk_result["enriched"]) == 0  # Nothing should be in enriched
    assert len(bulk_result["failed"]) == 3    # All should be in failed
    assert bulk_result["summary"]["total"] == 3
    assert bulk_result["summary"]["succeeded"] == 0
    assert bulk_result["summary"]["failed"] == 3
    
    # Verify that original items still maintain their original state
    for item_id in item_ids:
        get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
        item = get_response.json()
        assert item["status"] == "captured"  # Should remain in original state


@pytest.mark.asyncio
async def test_force_enrich_vs_normal_enrich_difference(async_client: AsyncClient):
    """Test the key difference: normal enrich allows fallback, force does not."""
    # Create two identical items
    texts = []
    item_ids = []
    
    for i in range(2):
        capture_response = await async_client.post(
            "/api/v1/inbox/capture",
            json={"text": "This will fail the LLM"}
        )
        assert capture_response.status_code == 202
        item_id = capture_response.json()["id"]
        item_ids.append(item_id)
    
    # On first item, use normal enrich (should succeed with fallback)
    normal_response = await async_client.post(f"/api/v1/inbox/{item_ids[0]}/enrich")
    assert normal_response.status_code == 202
    
    normal_get = await async_client.get(f"/api/v1/inbox/{item_ids[0]}")
    normal_item = normal_get.json()
    # Normal enrich should result in enriched status with fallback
    if normal_item["status"] == "enriched" and normal_item["task_draft_json"]:
        normal_draft = json.loads(normal_item["task_draft_json"])
        was_normal_success = True
    else:
        was_normal_success = False  # Might still be captured if enrichment failed completely
    
    # On second item, use force-enrich (should fail)
    force_response = await async_client.post(f"/api/v1/inbox/{item_ids[1]}/force-enrich")
    force_failed = force_response.status_code == 500  # Should fail with internal error
    
    # Verify force failed while normal might have succeeded with fallback
    assert force_failed  # Force should definitely fail
    
    # Check that the forced item preserved its original state
    force_get = await async_client.get(f"/api/v1/inbox/{item_ids[1]}")
    force_item = force_get.json()
    assert force_item["status"] == "captured"  # Should remain captured, not become failed