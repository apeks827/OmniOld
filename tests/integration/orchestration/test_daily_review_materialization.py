"""Integration tests for daily_review_materialization step."""

import pytest
from uuid import uuid4

from opti.domains.orchestration.materialization import daily_review_materialization_step_factory
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.suggestions.models import BottleneckType


@pytest.mark.asyncio
async def test_materialization_preserves_admin_leakage_bottleneck(initialized_db):
    """Test that admin_leakage from daily_explanation is preserved in materialization."""
    connection = initialized_db.get_connection()
    step_fn = await daily_review_materialization_step_factory(connection)
    
    run_id = str(uuid4())
    scope_key = "day:2026-03-26"
    
    # Context with admin_leakage bottleneck from daily_explanation
    context = {
        "daily_explanation": {
            "step": "daily_explanation",
            "day_key": "2026-03-26",
            "bottleneck": "admin_leakage",
            "narrative": "Administrative tasks consumed excessive time.",
            "adaptation_vector": ["Batch admin tasks"]
        },
        "inbox_batch": {
            "step": "inbox_batch",
            "processed_count": 5,
            "failed_count": 0,
            "total_items": 5
        },
        "task_scoring": {
            "step": "task_scoring",
            "scored_count": 10,
            "top_scoring_tasks": []
        }
    }
    
    result = await step_fn(run_id, scope_key, context)
    
    assert result["step"] == "daily_review_materialization"
    assert result["primary_bottleneck"] == "admin_leakage"
    
    # Verify persisted review
    repo = SuggestionsRepository(connection)
    review = await repo.get_daily_review_by_date("2026-03-26")
    
    assert review is not None
    assert review.primary_bottleneck == BottleneckType.ADMIN_LEAKAGE


@pytest.mark.asyncio
async def test_materialization_preserves_unexpected_events_bottleneck(initialized_db):
    """Test that unexpected_events from daily_explanation is preserved."""
    connection = initialized_db.get_connection()
    step_fn = await daily_review_materialization_step_factory(connection)
    
    run_id = str(uuid4())
    scope_key = "day:2026-03-27"
    
    context = {
        "daily_explanation": {
            "step": "daily_explanation",
            "day_key": "2026-03-27",
            "bottleneck": "unexpected_events",
            "narrative": "Unplanned events disrupted the day.",
            "adaptation_vector": []
        }
    }
    
    result = await step_fn(run_id, scope_key, context)
    
    assert result["primary_bottleneck"] == "unexpected_events"
    
    repo = SuggestionsRepository(connection)
    review = await repo.get_daily_review_by_date("2026-03-27")
    
    assert review.primary_bottleneck == BottleneckType.UNEXPECTED_EVENTS


@pytest.mark.asyncio
async def test_materialization_handles_invalid_bottleneck_gracefully(initialized_db):
    """Test that invalid bottleneck values fall back to default."""
    connection = initialized_db.get_connection()
    step_fn = await daily_review_materialization_step_factory(connection)
    
    run_id = str(uuid4())
    scope_key = "day:2026-03-28"
    
    context = {
        "daily_explanation": {
            "step": "daily_explanation",
            "day_key": "2026-03-28",
            "bottleneck": "invalid_bottleneck_value",
            "narrative": "Test invalid bottleneck.",
            "adaptation_vector": []
        }
    }
    
    result = await step_fn(run_id, scope_key, context)
    
    # Should fall back to default
    assert result["primary_bottleneck"] == "capacity_mismatch"
    
    repo = SuggestionsRepository(connection)
    review = await repo.get_daily_review_by_date("2026-03-28")
    
    assert review.primary_bottleneck == BottleneckType.CAPACITY_MISMATCH


@pytest.mark.asyncio
async def test_materialization_handles_missing_bottleneck(initialized_db):
    """Test that missing bottleneck field falls back to default."""
    connection = initialized_db.get_connection()
    step_fn = await daily_review_materialization_step_factory(connection)
    
    run_id = str(uuid4())
    scope_key = "day:2026-03-29"
    
    context = {
        "daily_explanation": {
            "step": "daily_explanation",
            "day_key": "2026-03-29",
            "narrative": "No bottleneck specified.",
            "adaptation_vector": []
        }
    }
    
    result = await step_fn(run_id, scope_key, context)
    
    assert result["primary_bottleneck"] == "capacity_mismatch"
    
    repo = SuggestionsRepository(connection)
    review = await repo.get_daily_review_by_date("2026-03-29")
    
    assert review.primary_bottleneck == BottleneckType.CAPACITY_MISMATCH


@pytest.mark.asyncio
async def test_materialization_all_extended_bottlenecks(initialized_db):
    """Test that all extended bottleneck values are preserved correctly."""
    connection = initialized_db.get_connection()
    step_fn = await daily_review_materialization_step_factory(connection)
    
    extended_bottlenecks = [
        "switching_overload",
        "admin_leakage",
        "unexpected_events",
        "procrastination",
        "technical_blocks"
    ]
    
    for idx, bottleneck in enumerate(extended_bottlenecks):
        run_id = str(uuid4())
        date_str = f"2026-04-{str(idx + 1).zfill(2)}"
        scope_key = f"day:{date_str}"
        
        context = {
            "daily_explanation": {
                "step": "daily_explanation",
                "day_key": date_str,
                "bottleneck": bottleneck,
                "narrative": f"Testing {bottleneck}.",
                "adaptation_vector": []
            }
        }
        
        result = await step_fn(run_id, scope_key, context)
        assert result["primary_bottleneck"] == bottleneck
        
        repo = SuggestionsRepository(connection)
        review = await repo.get_daily_review_by_date(date_str)
        
        assert review.primary_bottleneck.value == bottleneck
