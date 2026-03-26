"""Integration tests for tags materialization flow."""

import json
from datetime import datetime
from typing import Dict, Any

import pytest
from httpx import AsyncClient

from opti.domains.inbox.schemas import EnrichedTaskDraft, TaskDraft, Confidence
from opti.domains.tasks.models import TaskPriority


@pytest.mark.asyncio
async def test_tags_flow_from_ai_draft_to_task_creation(client: AsyncClient) -> None:
    """Test that tags flow correctly from AI draft through materialization to task creation."""
    
    # Step 1: Capture an inbox item
    response = await client.post("/api/v1/inbox", json={"text": "Buy groceries"})
    assert response.status_code == 201
    inbox_item = response.json()
    item_id = inbox_item["id"]
    
    # Step 2: Manually create an enriched task draft with tags for testing
    enriched_draft = EnrichedTaskDraft(
        task=TaskDraft(
            title="Grocery Shopping",
            description="Buy weekly groceries including milk, bread, and eggs",
            priority="medium",
            due_date=datetime(2024, 12, 31, 18, 0),
            tags=["shopping", "food", "weekly"],
            deadline_hint=None,
            estimated_duration_minutes=45
        ),
        confidence=Confidence(
            score=0.8,
            dimensions={"relevance": 0.9, "completeness": 0.7},
            can_auto_materialize=True,
            reason="Clear task with good context"
        ),
        metadata={"model": "test-model-v1", "timestamp": datetime.now().isoformat()}
    )
    
    # Step 3: Update the inbox item with the enriched draft (simulate LLM enrichment)
    # We'll use direct DB access since there's no public endpoint for this
    from opti.api.deps import get_inbox_repository
    from opti.core.db import get_connection
    from opti.domains.inbox.repository import InboxRepository
    
    async with get_connection() as conn:
        repo = InboxRepository(conn)
        await repo.update_item(item_id, task_draft_json=enriched_draft.model_dump_json())
    
    # Step 4: Retrieve the item to verify draft was saved
    response = await client.get(f"/api/v1/inbox/{item_id}")
    assert response.status_code == 200
    retrieved_item = response.json()
    assert retrieved_item["task_draft_json"] is not None
    
    # Step 5: Materialize the item with tags (simulating user editing in modal)
    materialize_payload = {
        "title": "Weekly Grocery Shopping",
        "description": "Buy weekly groceries including milk, bread, eggs, and vegetables",
        "priority": "high",
        "due_date": "2024-12-30T10:00:00",
        "estimated_duration_minutes": 60,
        "tags": ["shopping", "food", "urgent", "health"]  # Modified tags
    }
    
    response = await client.post(f"/api/v1/inbox/{item_id}/materialize", json=materialize_payload)
    assert response.status_code == 201
    materialize_result = response.json()
    
    task_id = materialize_result["task_id"]
    
    # Step 6: Verify the created task has the correct tags
    response = await client.get(f"/api/v1/tasks/{task_id}")
    assert response.status_code == 200
    task = response.json()
    
    assert task["title"] == "Weekly Grocery Shopping"
    assert task["description"] == "Buy weekly groceries including milk, bread, eggs, and vegetables"
    assert task["priority"] == "high"
    assert task["due_date"] == "2024-12-30T10:00:00"
    assert task["estimated_duration_minutes"] == 60
    assert task["tags"] == ["shopping", "food", "urgent", "health"]
    
    print("✓ Tags flow from AI draft → materialization → task creation works correctly")


@pytest.mark.asyncio
async def test_tags_clearing_during_materialization(client: AsyncClient) -> None:
    """Test that user can clear tags during materialization."""
    
    # Step 1: Capture an inbox item
    response = await client.post("/api/v1/inbox", json={"text": "Meeting prep"})
    assert response.status_code == 201
    inbox_item = response.json()
    item_id = inbox_item["id"]
    
    # Step 2: Create enriched draft with tags
    enriched_draft = EnrichedTaskDraft(
        task=TaskDraft(
            title="Prepare for Meeting",
            description="Prepare slides and agenda for quarterly meeting",
            priority="high",
            tags=["work", "meeting", "important"],
            deadline_hint="tomorrow",
            estimated_duration_minutes=120
        ),
        confidence=Confidence(
            score=0.9,
            can_auto_materialize=True,
            reason="High confidence task"
        )
    )
    
    # Step 3: Update inbox item with draft
    from opti.api.deps import get_inbox_repository
    from opti.core.db import get_connection
    from opti.domains.inbox.repository import InboxRepository
    
    async with get_connection() as conn:
        repo = InboxRepository(conn)
        await repo.update_item(item_id, task_draft_json=enriched_draft.model_dump_json())
    
    # Step 4: Materialize with tags cleared (null)
    materialize_payload = {
        "title": "Prepare for Meeting",
        "tags": None  # Clear the tags
    }
    
    response = await client.post(f"/api/v1/inbox/{item_id}/materialize", json=materialize_payload)
    assert response.status_code == 201
    materialize_result = response.json()
    
    task_id = materialize_result["task_id"]
    
    # Step 5: Verify task has no tags
    response = await client.get(f"/api/v1/tasks/{task_id}")
    assert response.status_code == 200
    task = response.json()
    
    assert task["title"] == "Prepare for Meeting"
    assert task["tags"] is None  # Should be null when cleared
    
    print("✓ Tags clearing during materialization works correctly")


@pytest.mark.asyncio
async def test_tags_default_behavior(client: AsyncClient) -> None:
    """Test that tags from AI draft are preserved when not explicitly overridden."""
    
    # Step 1: Capture an inbox item
    response = await client.post("/api/v1/inbox", json={"text": "Review documents"})
    assert response.status_code == 201
    inbox_item = response.json()
    item_id = inbox_item["id"]
    
    # Step 2: Create enriched draft with tags
    enriched_draft = EnrichedTaskDraft(
        task=TaskDraft(
            title="Review Quarterly Documents",
            description="Review all quarterly financial documents",
            priority="medium",
            tags=["work", "documents", "review", "finance"],
            due_date=datetime(2024, 12, 15, 17, 0),
            estimated_duration_minutes=90
        ),
        confidence=Confidence(
            score=0.75,
            can_auto_materialize=False,
            reason="Good task but needs review"
        )
    )
    
    # Step 3: Update inbox item with draft
    from opti.api.deps import get_inbox_repository
    from opti.core.db import get_connection
    from opti.domains.inbox.repository import InboxRepository
    
    async with get_connection() as conn:
        repo = InboxRepository(conn)
        await repo.update_item(item_id, task_draft_json=enriched_draft.model_dump_json())
    
    # Step 4: Materialize with only title change (no tags specified)
    materialize_payload = {
        "title": "URGENT: Review Quarterly Documents"  # Only change title
        # Note: tags field is not specified, so should come from draft
    }
    
    response = await client.post(f"/api/v1/inbox/{item_id}/materialize", json=materialize_payload)
    assert response.status_code == 201
    materialize_result = response.json()
    
    task_id = materialize_result["task_id"]
    
    # Step 5: Verify task preserves draft tags
    response = await client.get(f"/api/v1/tasks/{task_id}")
    assert response.status_code == 200
    task = response.json()
    
    assert task["title"] == "URGENT: Review Quarterly Documents"
    assert task["tags"] == ["work", "documents", "review", "finance"]  # Should preserve draft tags
    
    print("✓ Tags default behavior (preserving draft tags when not overridden) works correctly")