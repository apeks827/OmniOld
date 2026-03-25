"""Integration tests for Phase 7b: LLM-assisted task materialization with Russian-first confidence gating."""

import pytest
from httpx import AsyncClient

# --- Russian Language Scenarios ---

@pytest.mark.asyncio
async def test_high_confidence_auto_materialization_russian(async_client: AsyncClient):
    """Test that high-confidence Russian items are automatically materialized."""
    # Capture an item with a clear Russian action verb and date hint
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Отправить квартальный отчет к пятнице"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]

    # Enrich the item
    enrich_response = await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    assert enrich_response.status_code == 202

    # Check that item was auto-materialized
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    assert get_response.status_code == 200
    item = get_response.json()

    assert item["status"] == "auto_materialized"

    # Verify task_draft_json contains high confidence info
    import json
    draft = json.loads(item["task_draft_json"])
    assert "confidence" in draft
    assert draft["confidence"]["score"] >= 0.90, f"Score was {draft['confidence']['score']}"
    assert draft["confidence"]["can_auto_materialize"] is True
    assert draft["task"]["deadline_hint"] == "friday"

@pytest.mark.asyncio
async def test_high_confidence_auto_materialization_russian_time(async_client: AsyncClient):
    """Test another high-confidence Russian scenario with specific time."""
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Позвонить стоматологу завтра в 14:00"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]

    await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()

    assert item["status"] == "auto_materialized"
    import json
    draft = json.loads(item["task_draft_json"])
    assert draft["confidence"]["score"] >= 0.90
    assert draft["confidence"]["can_auto_materialize"] is True
    assert draft["task"]["deadline_hint"] == "tomorrow"


@pytest.mark.asyncio
async def test_medium_confidence_requires_review_russian(async_client: AsyncClient):
    """Test that vague Russian items stay in enriched status for review."""
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Подумать над проектом на следующей неделе"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]

    await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()

    assert item["status"] == "enriched"
    import json
    draft = json.loads(item["task_draft_json"])
    assert "confidence" in draft
    assert 0.60 <= draft["confidence"]["score"] < 0.90
    assert draft["confidence"]["can_auto_materialize"] is False


@pytest.mark.asyncio
async def test_low_confidence_marked_for_review_russian(async_client: AsyncClient):
    """Test that very vague Russian items are marked for review with low confidence."""
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Сделать что-нибудь"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]

    await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()

    assert item["status"] == "enriched"
    import json
    draft = json.loads(item["task_draft_json"])
    assert "confidence" in draft
    assert draft["confidence"]["score"] < 0.60
    assert draft["confidence"]["can_auto_materialize"] is False


# --- English Language Fallback Scenarios ---

@pytest.mark.asyncio
async def test_high_confidence_auto_materialization_english(async_client: AsyncClient):
    """Test that high-confidence English items are still materialized."""
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Buy groceries: milk, bread, eggs tomorrow"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "auto_materialized"
    import json
    draft = json.loads(item["task_draft_json"])
    assert draft["confidence"]["score"] >= 0.90


@pytest.mark.asyncio
async def test_medium_confidence_requires_review_english(async_client: AsyncClient):
    """Test that medium-confidence English items require review."""
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Something about the meeting"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "enriched"
    import json
    draft = json.loads(item["task_draft_json"])
    assert 0.60 <= draft["confidence"]["score"] < 0.90


# --- Generic Scenarios ---

@pytest.mark.asyncio
async def test_llm_failure_deterministic_fallback(async_client: AsyncClient):
    """Test that deterministic fallback works when LLM fails."""
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "This will fail the LLM"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "enriched"
    import json
    draft = json.loads(item["task_draft_json"])
    assert draft["task"]["title"] == "This will fail the LLM"


@pytest.mark.asyncio
async def test_manual_materialization_preserves_status(async_client: AsyncClient):
    """Test that manual materialization uses 'materialized' status."""
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Manual task"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    materialize_response = await async_client.post(
        f"/api/v1/inbox/{item_id}/materialize", json={}
    )
    assert materialize_response.status_code == 201
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "materialized"
