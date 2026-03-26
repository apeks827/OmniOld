import pytest

from opti.core.db import Database
from opti.domains.orchestration.registry import daily_explanation_step_factory


@pytest.mark.asyncio
async def test_daily_explanation_uses_scope_key_not_context_date_str(initialized_db: Database) -> None:
    """daily_explanation must derive day_key from scope_key, not polluted context metadata."""
    conn = initialized_db.get_connection()
    step_fn = await daily_explanation_step_factory(conn)

    run_id = "test-run-scope-parsing"
    scope_key = "day:2026-03-26"
    context = {
        "date_str": "run",  # polluted/invalid metadata that previously broke the step
        "inbox_batch": {"step": "inbox_batch", "processed_count": 0},
        "task_scoring": {"step": "task_scoring", "scored_count": 0, "top_scoring_tasks": []},
    }

    result = await step_fn(run_id, scope_key, context)

    assert result["step"] == "daily_explanation"
    assert result["day_key"] == "2026-03-26"


@pytest.mark.asyncio
async def test_adaptive_suggestions_uses_scope_key_not_context_date_str(initialized_db: Database) -> None:
    """adaptive_suggestions must derive target date from scope_key, not polluted context metadata."""
    from opti.domains.orchestration.registry import adaptive_suggestions_step_factory

    conn = initialized_db.get_connection()
    step_fn = await adaptive_suggestions_step_factory(conn)

    run_id = "test-run-adaptive-scope-parsing"
    scope_key = "day:2026-03-26"
    context = {
        "date_str": "run",  # polluted/invalid metadata
        "daily_explanation": {
            "step": "daily_explanation",
            "day_key": "2026-03-26",
            "bottleneck": "admin_leakage",
            "narrative": "Test narrative",
            "adaptation_vector": ["Reduce meetings"],
        },
    }

    result = await step_fn(run_id, scope_key, context)

    assert result["step"] == "adaptive_suggestions"
    assert "adaptation_candidates_count" in result
    assert "task_candidates_count" in result
    # adaptive_suggestions generates its own bottleneck from evidence, not from context
    assert "primary_bottleneck" in result
