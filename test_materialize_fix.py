#!/usr/bin/env python3

"""
Quick test to verify the materialize endpoint works with empty request body.
"""

import asyncio
import aiohttp
import json

async def test_materialize_endpoint():
    """Test that materialize endpoint accepts empty request body."""
    
    base_url = "http://localhost:8000"
    
    # First, capture an item
    capture_data = {
        "text": "Test task for materialization"
    }
    
    async with aiohttp.ClientSession() as session:
        # Capture a task
        async with session.post(f"{base_url}/api/v1/inbox/capture", json=capture_data) as response:
            if response.status != 202:
                print(f"Capture failed: {response.status}")
                return False
                
            capture_result = await response.json()
            item_id = capture_result.get("id")
            print(f"Captured item: {item_id}")
            
        # Enrich the item
        async with session.post(f"{base_url}/api/v1/inbox/{item_id}/enrich") as response:
            if response.status != 202:
                print(f"Enrich failed: {response.status}")
                return False
            print("Enriched item")
            
        # Try to materialize with empty body (the fix)
        async with session.post(f"{base_url}/api/v1/inbox/{item_id}/materialize", json={}) as response:
            print(f"Materialize response: {response.status}")
            if response.status == 200:
                print("SUCCESS: Materialize worked with empty body!")
                return True
            else:
                response_text = await response.text()
                print(f"FAILED: Materialize failed: {response.status} - {response_text}")
                return False

if __name__ == "__main__":
    result = asyncio.run(test_materialize_endpoint())
    exit(0 if result else 1)