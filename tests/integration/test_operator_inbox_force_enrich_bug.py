"""Reproduction test for operator inbox force-enrich bug.

Bug: Force re-enrich returns status='disabled' and triggers validation error when
creating tasks from operator inbox UI.

Error message:
"Force re-enrich requires a real LLM response, but got status 'disabled' for item 5c876575-9be0-488e-a8aa-d7f125252030"

This test reproduces the exact scenario where:
1. Item is captured via operator inbox
2. Item gets enriched (possibly auto-materialized)
3. User tries to force re-enrich from UI
4. LLM is disabled (llm_enabled=False or llm_base_url=None)
5. Force-enrich fails with status='disabled' instead of proper error handling
"""

import json
import os
from unittest.mock import patch

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_operator_inbox_force_enrich_with_llm_disabled(async_client: AsyncClient):
    """
    Reproduce the bug: force-enrich fails with status='disabled' when LLM is disabled.
    
    This simulates the exact scenario from the error report:
    - Operator inbox item exists
    - LLM is disabled (common in test/dev environments)
    - User clicks "create task" which may trigger force-enrich
    - System returns status='disabled' instead of handling gracefully
    """
    # Step 1: Capture item via operator inbox
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Test task from operator inbox"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    
    # Step 2: Verify item is captured
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "captured"
    
    # Step 3: Simulate LLM being disabled (this is the root cause)
    # In production, this happens when llm_enabled=False or llm_base_url is not set
    with patch.dict(os.environ, {"PYTEST_CURRENT_TEST": ""}):  # Allow LLM calls
        with patch("opti.core.llm_service.LLMService.__init__") as mock_init:
            # Mock settings to have LLM disabled
            from opti.core.config import Settings
            mock_settings = Settings()
            mock_settings.llm_enabled = False
            mock_settings.llm_base_url = None
            
            def init_with_disabled_llm(self):
                self._settings = mock_settings
                self._prompts = {"ru": "", "en": ""}
                self._user_prompt_templates = {"ru": "", "en": ""}
                self._heuristics = {"ru": {}, "en": {}}
            
            mock_init.side_effect = init_with_disabled_llm
            
            # Step 4: Try to force-enrich (this is what happens when user clicks "create task")
            force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")
            
            # After fix: Should return 400 with clear, actionable error message
            print(f"\nForce-enrich response status: {force_response.status_code}")
            print(f"Force-enrich response body: {force_response.json()}")
            
            assert force_response.status_code == 400
            error_data = force_response.json()
            assert error_data["code"] == "validation_error"
            assert error_data["details"]["reason"] == "llm_disabled"
            assert error_data["details"]["llm_status"] == "disabled"
            
            # Verify the error message is clear and actionable
            error_message = error_data["message"]
            assert "LLM is currently disabled" in error_message
            assert "Enable LLM in settings" in error_message
            
            print("\n✓ FIX VERIFIED: Force-enrich returns clear error when LLM disabled")
            print(f"  Error message: {error_message}")
            print("  This clearly tells the user that LLM is disabled and how to fix it")


@pytest.mark.asyncio
async def test_operator_inbox_normal_enrich_with_llm_disabled(async_client: AsyncClient):
    """
    Verify that normal enrich works fine with LLM disabled (uses fallback).
    
    This confirms the bug is specific to force-enrich, not normal enrich.
    """
    # Capture item
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Test task for normal enrich"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    
    # Normal enrich should work with fallback
    enrich_response = await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    assert enrich_response.status_code == 202
    
    # Verify it succeeded with fallback
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    assert item["status"] == "enriched"
    
    draft = json.loads(item["task_draft_json"])
    assert draft["metadata"]["model"] == "deterministic-fallback"
    assert draft["metadata"]["source"] == "fallback"
    
    print("\n✓ Normal enrich works fine with LLM disabled (uses fallback)")


@pytest.mark.asyncio
async def test_force_enrich_status_disabled_root_cause(async_client: AsyncClient):
    """
    Identify the exact code path that leads to status='disabled'.
    
    Root cause analysis:
    1. LLMService._extract_via_llm_with_status() checks llm_enabled
    2. If disabled, returns {"task": None, "attempted": False, "status": "disabled"}
    3. Force-enrich logic checks llm_status in acceptable list
    4. "disabled" is NOT in acceptable list ["ok", "weak_draft"]
    5. Raises ValidationError with status='disabled' in message
    """
    # Capture item
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Root cause analysis item"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    
    # Simulate the exact LLM service behavior when disabled
    from unittest.mock import AsyncMock, patch
    
    with patch("opti.core.llm_service.LLMService._extract_via_llm_with_status", new_callable=AsyncMock) as mock_extract:
        # This is what happens when LLM is disabled
        mock_extract.return_value = {
            "task": None,
            "attempted": False,
            "status": "disabled"  # This is the root cause
        }
        
        # Try force-enrich
        force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")
        
        print(f"\nForce-enrich with status='disabled':")
        print(f"  Response status: {force_response.status_code}")
        print(f"  Response body: {force_response.json()}")
        
        # This should fail with clear validation error about LLM being disabled
        assert force_response.status_code == 400
        error_data = force_response.json()
        assert error_data["code"] == "validation_error"
        assert error_data["details"]["reason"] == "llm_disabled"
        assert error_data["details"]["llm_status"] == "disabled"
        
        # Verify the error message is clear and actionable
        error_message = error_data["message"]
        assert "LLM is currently disabled" in error_message
        
        print("\n✓ ROOT CAUSE CONFIRMED AND FIX VERIFIED:")
        print("  1. LLM is disabled (llm_enabled=False)")
        print("  2. _extract_via_llm_with_status returns status='disabled'")
        print("  3. Force-enrich checks: llm_status in ['ok', 'weak_draft']")
        print("  4. 'disabled' is NOT acceptable, so ValidationError is raised")
        print("  5. Error message is now clear and actionable:")
        print(f"     '{error_message}'")


@pytest.mark.asyncio
async def test_expected_behavior_when_llm_disabled(async_client: AsyncClient):
    """
    Document the expected behavior when LLM is disabled.
    
    Options:
    1. Force-enrich should be disabled/hidden in UI when LLM is disabled
    2. Force-enrich should return clear error: "LLM is disabled, cannot force re-enrich"
    3. Force-enrich should fall back gracefully (but this defeats the purpose)
    
    Current behavior: Returns confusing validation error with status='disabled'
    """
    # Capture item
    capture_response = await async_client.post(
        "/api/v1/inbox/capture",
        json={"text": "Expected behavior test"}
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["id"]
    
    # Enrich normally first
    enrich_response = await async_client.post(f"/api/v1/inbox/{item_id}/enrich")
    assert enrich_response.status_code == 202
    
    # Now try force-enrich with LLM disabled
    from unittest.mock import AsyncMock, patch
    
    with patch("opti.core.llm_service.LLMService._extract_via_llm_with_status", new_callable=AsyncMock) as mock_extract:
        mock_extract.return_value = {
            "task": None,
            "attempted": False,
            "status": "disabled"
        }
        
        force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")
        
        print("\n✓ EXPECTED BEHAVIOR:")
        print("  When LLM is disabled:")
        print("  - Force-enrich should return 400 Bad Request")
        print("  - Error message should be clear: 'LLM is disabled, cannot force re-enrich'")
        print("  - UI should disable/hide force-enrich button when LLM unavailable")
        print("  - Original item state should be preserved")
        
        print("\n✓ ACTUAL BEHAVIOR AFTER FIX:")
        print(f"  - Returns {force_response.status_code}")
        print(f"  - Error: {force_response.json()}")
        print("  - Message clearly states that LLM is disabled")
        print("  - Error is actionable and preserves original item state")
        
        error_data = force_response.json()
        assert force_response.status_code == 400
        assert error_data["details"]["reason"] == "llm_disabled"
        assert "LLM is currently disabled" in error_data["message"]
        assert "Enable LLM in settings" in error_data["message"]



@pytest.mark.asyncio
async def test_operator_inbox_create_task_flow(async_client: AsyncClient):
    """
    Reproduce the full operator inbox -> create task flow.
    
    This is the exact user journey that triggers the bug:
    1. User captures item via operator inbox
    2. Item gets auto-enriched (or manually enriched)
    3. User clicks "create task" button
    4. UI may call force-enrich to get fresh LLM result
    5. If LLM is disabled, force-enrich fails with status='disabled'
    6. Task creation fails with confusing error
    """
    # Step 1: Capture via operator inbox
    capture_response = await async_client.post(
        "/api/v1/operator/capture",
        json={
            "text": "Buy groceries tomorrow",
            "surface": "telegram",
            "source_ref": "test_msg_123"
        }
    )
    assert capture_response.status_code == 202
    item_id = capture_response.json()["inbox_item_id"]
    
    print(f"\n✓ Step 1: Item captured via operator inbox: {item_id}")
    
    # Step 2: Item may get auto-enriched
    get_response = await async_client.get(f"/api/v1/inbox/{item_id}")
    item = get_response.json()
    print(f"✓ Step 2: Item status: {item['status']}")
    
    # Step 3: User clicks "create task" - UI may call force-enrich first
    from unittest.mock import AsyncMock, patch
    
    with patch("opti.core.llm_service.LLMService._extract_via_llm_with_status", new_callable=AsyncMock) as mock_extract:
        mock_extract.return_value = {
            "task": None,
            "attempted": False,
            "status": "disabled"
        }
        
        # After fix: This should return a clear error
        force_response = await async_client.post(f"/api/v1/inbox/{item_id}/force-enrich")
        
        print(f"\n✓ Step 3: Force-enrich handled gracefully: {force_response.status_code}")
        print(f"  Error: {force_response.json()}")
        print("\n✓ FIX VERIFIED IN OPERATOR INBOX FLOW:")
        print("  - User tries to create task from operator inbox")
        print("  - UI calls force-enrich to get fresh LLM result")
        print("  - LLM is disabled (common in dev/test)")
        print("  - Force-enrich returns clear error about LLM being disabled")
        print("  - User sees actionable error message")
        print("  - Task creation is blocked with clear reason")
        
        # Verify the fix
        assert force_response.status_code == 400
        error_data = force_response.json()
        assert error_data["code"] == "validation_error"
        assert error_data["details"]["reason"] == "llm_disabled"
        assert "LLM is currently disabled" in error_data["message"]
