"""Integration tests for Stage 12 Phase 1: Generation-time deduplication."""

import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch

from opti.domains.suggestions.service import PlanExplanationService
from opti.domains.suggestions.deduplication_service import DeduplicationService
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.models import TaskStatus, TaskPriority
from opti.domains.calendar.repository import CalendarRepository


@pytest.mark.asyncio
async def test_exact_duplicate_against_active_task_is_suppressed(test_db):
    """Exact/normalized duplicate against active task should be suppressed."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    
    target_date = datetime.now().strftime("%Y-%m-%d")
    
    # Create existing active task
    await task_repo.create_task(
        title="Buy bread",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
    )
    
    # Mock LLM to return a duplicate candidate
    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": []
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Buy bread",  # Exact duplicate
                "priority": "medium",
                "reason_summary": "Need bread",
                "estimated_duration_minutes": 30
            },
            {
                "text": "Buy Bread",  # Case-insensitive duplicate
                "priority": "medium",
                "reason_summary": "Need bread",
                "estimated_duration_minutes": 30
            },
            {
                "text": "Buy milk",  # Non-duplicate
                "priority": "medium",
                "reason_summary": "Need milk",
                "estimated_duration_minutes": 30
            }
        ]
    }
    
    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation
        from opti.domains.suggestions.models import BottleneckType
        
        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"]
        )
        
        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")
    
    # Verify: only non-duplicate candidate persisted
    assert len(payload.task_candidates) == 1
    assert payload.task_candidates[0]["text"] == "Buy milk"


@pytest.mark.asyncio
async def test_same_batch_duplicate_candidates_suppressed_first_kept(test_db):
    """Same-batch duplicate candidates should be suppressed, first kept."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    
    target_date = datetime.now().strftime("%Y-%m-%d")
    
    # Mock LLM to return duplicate candidates in same batch
    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": []
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Call dentist",
                "priority": "high",
                "reason_summary": "Dental checkup",
                "estimated_duration_minutes": 15
            },
            {
                "text": "Call dentist",  # Exact duplicate in same batch
                "priority": "high",
                "reason_summary": "Dental checkup",
                "estimated_duration_minutes": 15
            },
            {
                "text": "Call dentist office",  # High overlap (>80%): 2/3 = 66.67% is NOT >80%, so this will pass
                "priority": "high",
                "reason_summary": "Dental checkup",
                "estimated_duration_minutes": 15
            },
            {
                "text": "Schedule meeting",  # Non-duplicate
                "priority": "medium",
                "reason_summary": "Team sync",
                "estimated_duration_minutes": 30
            }
        ]
    }
    
    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation
        
        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"]
        )
        
        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")
    
    # Verify: exact duplicate suppressed, first kept
    # Note: "Call dentist office" has 66.67% overlap (2/3 tokens), below 80% threshold, so it passes
    assert len(payload.task_candidates) == 3
    titles = [c["text"] for c in payload.task_candidates]
    assert "Call dentist" in titles
    assert "Call dentist office" in titles
    assert "Schedule meeting" in titles
    assert titles.count("Call dentist") == 1  # Only first occurrence


@pytest.mark.asyncio
async def test_routine_recurring_task_exemption_bypasses_blocking(test_db):
    """Routine/recurring tasks should bypass dedup blocking."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    
    target_date = datetime.now().strftime("%Y-%m-%d")
    
    # Create existing routine task with proper list tags
    await task_repo.create_task(
        title="Take vitamins",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        tags=["routine", "recurring"]
    )
    
    # Mock LLM to return duplicate routine candidate
    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": []
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Take vitamins",  # Duplicate but routine
                "priority": "medium",
                "reason_summary": "Daily routine",
                "estimated_duration_minutes": 5,
                "tags": ["routine", "recurring"]
            },
            {
                "text": "Drink water",  # Another routine task
                "priority": "low",
                "reason_summary": "Daily hydration",
                "estimated_duration_minutes": 2,
                "tags": ["daily"]
            }
        ]
    }
    
    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation
        
        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"]
        )
        
        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")
    
    # Verify: routine tasks are NOT suppressed despite duplication
    assert len(payload.task_candidates) == 2
    titles = [c["text"] for c in payload.task_candidates]
    assert "Take vitamins" in titles
    assert "Drink water" in titles


@pytest.mark.asyncio
async def test_routine_existing_task_tags_exempt_duplicate_even_without_candidate_tags(test_db):
    """Routine exemption should work from matched existing task tags even when candidate has no tags."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)

    target_date = datetime.now().strftime("%Y-%m-%d")

    await task_repo.create_task(
        title="Take vitamins",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        tags=["daily"],
    )

    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": [],
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Take vitamins",
                "priority": "medium",
                "reason_summary": "Daily routine",
                "estimated_duration_minutes": 5,
            }
        ],
    }

    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation

        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"],
        )

        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")

    assert len(payload.task_candidates) == 1
    assert payload.task_candidates[0]["text"] == "Take vitamins"


@pytest.mark.asyncio
async def test_survivor_order_is_preserved_when_routine_exemption_applies(test_db):
    """Dedup should preserve original relative order of surviving candidates."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)

    target_date = datetime.now().strftime("%Y-%m-%d")

    await task_repo.create_task(
        title="Take vitamins",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        tags=["daily"],
    )
    await task_repo.create_task(
        title="Buy bread",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
    )

    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": [],
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Email Alice",
                "priority": "medium",
                "reason_summary": "Follow up",
                "estimated_duration_minutes": 20,
            },
            {
                "text": "Take vitamins",
                "priority": "low",
                "reason_summary": "Daily routine",
                "estimated_duration_minutes": 5,
            },
            {
                "text": "Buy bread",
                "priority": "medium",
                "reason_summary": "Duplicate should be suppressed",
                "estimated_duration_minutes": 10,
            },
            {
                "text": "Schedule meeting",
                "priority": "high",
                "reason_summary": "Planning",
                "estimated_duration_minutes": 30,
            },
        ],
    }

    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation

        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"],
        )

        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")

    assert [c["text"] for c in payload.task_candidates] == [
        "Email Alice",
        "Take vitamins",
        "Schedule meeting",
    ]


@pytest.mark.asyncio
async def test_persistence_does_not_suppress_against_completed_or_old_exact_title_matches(test_db):
    """Persistence should not re-apply broad exact-title suppression outside Phase 1 corpus."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)

    target_date = datetime.now().strftime("%Y-%m-%d")

    completed_today = await task_repo.create_task(
        title="Buy bread",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.MEDIUM,
    )
    old_pending = await task_repo.create_task(
        title="Old reminder",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
    )
    await task_repo.update_task(
        old_pending.id,
        created_at=datetime.now() - timedelta(days=3),
    )
    await task_repo.update_task(
        completed_today.id,
        created_at=datetime.now(),
    )

    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": [],
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Buy bread",
                "priority": "medium",
                "reason_summary": "Allowed because only completed match exists",
                "estimated_duration_minutes": 15,
            },
            {
                "text": "Old reminder",
                "priority": "medium",
                "reason_summary": "Allowed because old same-title task is out of same-day scope",
                "estimated_duration_minutes": 15,
            },
        ],
    }

    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation

        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"],
        )

        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")

    assert [c["text"] for c in payload.task_candidates] == ["Buy bread", "Old reminder"]

    review = await suggestions_repo.get_daily_review_by_date(target_date)
    persisted = await suggestions_repo.list_task_candidates(review.id)
    assert [c.text for c in persisted] == ["Buy bread", "Old reminder"]


@pytest.mark.asyncio
async def test_semantic_comparison_bounded_fail_open_on_llm_failure(test_db):
    """Semantic comparison should be bounded and fail-open on LLM failure/timeout."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)

    target_date = datetime.now().strftime("%Y-%m-%d")

    # Create existing task on target date so semantic dedup path is exercised.
    await task_repo.create_task(
        title="Review quarterly report",
        status=TaskStatus.PENDING,
        priority=TaskPriority.HIGH,
    )

    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": [],
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Check quarterly report",  # not deterministic duplicate
                "priority": "high",
                "reason_summary": "Need to review",
                "estimated_duration_minutes": 60,
            }
        ],
    }

    with patch.object(PlanExplanationService, "_try_llm_generation", new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation

        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"],
        )

        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)

        # Raise from the underlying LLM call so DeduplicationService's own fail-open
        # timeout/error handling is exercised instead of bypassed.
        import asyncio

        with patch.object(
            service.dedup_service.llm_service,
            "generate_suggestions_raw",
            new_callable=AsyncMock,
        ) as mock_semantic_llm:
            mock_semantic_llm.side_effect = asyncio.TimeoutError()
            payload = await service.generate_for_review(target_date, user_language="en")

    # Verify: candidate is NOT suppressed (fail-open behavior)
    assert len(payload.task_candidates) == 1
    assert payload.task_candidates[0]["text"] == "Check quarterly report"


@pytest.mark.asyncio
async def test_non_duplicate_candidates_persist(test_db):
    """Non-duplicate candidates should persist normally."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    
    target_date = datetime.now().strftime("%Y-%m-%d")
    
    # Create existing task
    await task_repo.create_task(
        title="Existing task",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
    )
    
    # Mock LLM to return non-duplicate candidates
    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": []
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "New task A",
                "priority": "high",
                "reason_summary": "Important work",
                "estimated_duration_minutes": 45
            },
            {
                "text": "New task B",
                "priority": "medium",
                "reason_summary": "Follow-up",
                "estimated_duration_minutes": 30
            },
            {
                "text": "New task C",
                "priority": "low",
                "reason_summary": "Nice to have",
                "estimated_duration_minutes": 15
            }
        ]
    }
    
    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation
        
        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"]
        )
        
        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")
    
    # Verify: all non-duplicate candidates persisted
    assert len(payload.task_candidates) == 3
    titles = [c["text"] for c in payload.task_candidates]
    assert "New task A" in titles
    assert "New task B" in titles
    assert "New task C" in titles


@pytest.mark.asyncio
async def test_token_overlap_similarity_matches_design_contract(test_db):
    """Verify token-overlap/Jaccard similarity implementation matches design intent."""
    from opti.domains.suggestions.deduplication_service import DeduplicationService
    
    dedup_service = DeduplicationService()
    
    # Test exact match
    tokens1 = dedup_service._tokenize(dedup_service._normalize_text("Buy bread"))
    tokens2 = dedup_service._tokenize(dedup_service._normalize_text("Buy bread"))
    overlap = dedup_service._calculate_token_overlap(tokens1, tokens2)
    assert overlap == 1.0
    
    # Test high overlap (>80%) - need 4/5 or better
    # "Call the dentist office" vs "Call dentist office" = 3/4 = 75% (NOT >80%)
    # "Review quarterly report" vs "Review the quarterly report" = 3/4 = 75% (NOT >80%)
    # Need better example: "Buy fresh bread" vs "Buy bread" = 2/3 = 66.67% (NOT >80%)
    # "Schedule team meeting today" vs "Schedule team meeting" = 3/4 = 75% (NOT >80%)
    # "Review quarterly financial report" vs "Review quarterly report" = 3/4 = 75% (NOT >80%)
    
    # For >80% we need at least 5/6 tokens matching
    tokens1 = dedup_service._tokenize(dedup_service._normalize_text("Review the quarterly financial report document"))
    tokens2 = dedup_service._tokenize(dedup_service._normalize_text("Review the quarterly financial report"))
    overlap = dedup_service._calculate_token_overlap(tokens1, tokens2)
    assert overlap > 0.8  # 5/6 = 83.33%
    
    # Test low overlap
    tokens1 = dedup_service._tokenize(dedup_service._normalize_text("Buy bread"))
    tokens2 = dedup_service._tokenize(dedup_service._normalize_text("Schedule meeting"))
    overlap = dedup_service._calculate_token_overlap(tokens1, tokens2)
    assert overlap < 0.3


@pytest.mark.asyncio
async def test_dedup_only_checks_pending_and_in_progress_tasks(test_db):
    """Dedup should only check pending/in_progress tasks, not completed/cancelled."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    
    target_date = datetime.now().strftime("%Y-%m-%d")
    
    # Create completed task (should NOT block duplicate)
    await task_repo.create_task(
        title="Buy bread",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.MEDIUM,
    )
    
    # Mock LLM to return duplicate of completed task
    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": []
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Buy bread",  # Duplicate of completed task
                "priority": "medium",
                "reason_summary": "Need bread again",
                "estimated_duration_minutes": 30
            }
        ]
    }
    
    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation
        
        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"]
        )
        
        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")
    
    # Verify: candidate is NOT suppressed (completed task doesn't block)
    assert len(payload.task_candidates) == 1
    assert payload.task_candidates[0]["text"] == "Buy bread"


@pytest.mark.asyncio
async def test_high_token_overlap_threshold_80_percent(test_db):
    """Verify >80% token overlap triggers suppression."""
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    
    target_date = datetime.now().strftime("%Y-%m-%d")
    
    # Create existing task
    await task_repo.create_task(
        title="Review the quarterly financial report document",
        status=TaskStatus.PENDING,
        priority=TaskPriority.HIGH,
    )
    
    # Mock LLM to return high-overlap candidate (5/6 tokens = 83.33%)
    mock_llm_response = {
        "execution_explanation": {
            "summary_text": "Test summary",
            "primary_bottleneck": "capacity_mismatch",
            "contributing_factors": [],
            "evidence_refs": []
        },
        "adaptation_candidates": [],
        "task_candidates": [
            {
                "text": "Review the quarterly financial report",  # 5/6 tokens match = 83.33% overlap
                "priority": "high",
                "reason_summary": "Need to review",
                "estimated_duration_minutes": 60
            }
        ]
    }
    
    with patch.object(PlanExplanationService, '_try_llm_generation', new_callable=AsyncMock) as mock_llm:
        from opti.domains.suggestions.service import AdaptiveSuggestionsPayload, ExecutionExplanation
        
        mock_llm.return_value = AdaptiveSuggestionsPayload(
            execution_explanation=ExecutionExplanation(**mock_llm_response["execution_explanation"]),
            adaptation_candidates=mock_llm_response["adaptation_candidates"],
            task_candidates=mock_llm_response["task_candidates"]
        )
        
        service = PlanExplanationService(suggestions_repo, task_repo, calendar_repo)
        payload = await service.generate_for_review(target_date, user_language="en")
    
    # Verify: high-overlap candidate is suppressed
    assert len(payload.task_candidates) == 0
