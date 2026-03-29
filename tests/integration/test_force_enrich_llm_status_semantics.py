"""Integration tests for truthful force-enrich LLM status semantics.

Force enrich should:
- succeed when the LLM responded with a real usable draft (llm_status=ok)
- succeed when the LLM responded but the service honestly chose deterministic fallback (llm_status=weak_draft)
- fail when the LLM did not produce a usable response at all (e.g. no_response)
"""

import json
from unittest.mock import AsyncMock, patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_force_enrich_succeeds_when_llm_returns_weak_draft(async_client: AsyncClient):
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Test task from API"},
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]

    with patch("opti.core.llm_service.LLMService._extract_via_llm_with_status", new_callable=AsyncMock) as mock_extract:
        mock_extract.return_value = {
            "task": None,
            "attempted": True,
            "status": "weak_draft",
        }
        force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")

    assert force_response.status_code == 202

    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "enriched"

    draft = json.loads(item["task_draft_json"])
    assert draft["metadata"]["source"] == "fallback"
    assert draft["metadata"]["model"] == "deterministic-fallback"
    assert draft["metadata"]["llm_attempted"] is True
    assert draft["metadata"]["llm_status"] == "weak_draft"


@pytest.mark.asyncio
async def test_force_enrich_fails_when_llm_returns_no_response(async_client: AsyncClient):
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Call dentist tomorrow at 2pm"},
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]

    with patch("opti.core.llm_service.LLMService._extract_via_llm_with_status", new_callable=AsyncMock) as mock_extract:
        mock_extract.return_value = {
            "task": None,
            "attempted": True,
            "status": "no_response",
        }
        force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")

    assert force_response.status_code == 400
    data = force_response.json()
    assert data["code"] == "validation_error"
    assert data["details"]["reason"] == "llm_failed"
    assert data["details"]["llm_status"] == "no_response"
    assert "did not return a response" in data["message"]

    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    # Item was auto-materialized during capture, so force-enrich failure restores to that state
    assert item["status"] in ("captured", "auto_materialized")
    # If it was auto-materialized, the draft should still be present
    if item["status"] == "auto_materialized":
        assert item["task_draft_json"] is not None


@pytest.mark.asyncio
async def test_force_enrich_succeeds_when_llm_returns_real_draft(async_client: AsyncClient):
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Call dentist tomorrow at 2pm"},
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]

    with patch("opti.core.llm_service.LLMService._extract_via_llm_with_status", new_callable=AsyncMock) as mock_extract:
        mock_extract.return_value = {
            "task": {
                "title": "Call dentist",
                "description": None,
                "priority": "high",
                "due_date": None,
                "tags": ["health"],
                "deadline_hint": "tomorrow at 2pm",
                "estimated_duration_minutes": 15,
            },
            "attempted": True,
            "status": "ok",
        }
        force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")

    assert force_response.status_code == 202

    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "enriched"

    draft = json.loads(item["task_draft_json"])
    assert draft["metadata"]["source"] == "llm"
    assert draft["metadata"]["model"] != "deterministic-fallback"
    assert draft["metadata"]["llm_attempted"] is True
    assert draft["metadata"]["llm_status"] == "ok"
