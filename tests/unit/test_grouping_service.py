"""Unit tests for Stage 13 Phase 4 grouping service."""

import pytest

from opti.domains.suggestions.grouping_service import GroupingService
from opti.domains.suggestions.models import AttachmentOpportunity, AttachmentType


@pytest.mark.asyncio
async def test_compute_errand_batch_group():
    """Errand candidates should be grouped together when 2+ are detected."""
    service = GroupingService()
    opportunities = [
        AttachmentOpportunity(
            candidate_id="cand-1",
            candidate_text="Buy milk",
            attachment_type=AttachmentType.ERRAND_BATCH,
            confidence=0.85,
            group_id="errand_batch",
            group_reason="Detected as errand task",
            reason="Errand signals: keyword_match",
        ),
        AttachmentOpportunity(
            candidate_id="cand-2",
            candidate_text="Pick up package",
            attachment_type=AttachmentType.ERRAND_BATCH,
            confidence=0.90,
            group_id="errand_batch",
            group_reason="Detected as errand task",
            reason="Errand signals: keyword_match",
        ),
    ]

    groups = await service.compute_candidate_groups(opportunities)

    assert len(groups) == 1
    assert groups[0].group_id == "errand_batch"
    assert groups[0].group_type == "errand_batch"
    assert set(groups[0].candidate_ids) == {"cand-1", "cand-2"}
    assert "errand" in groups[0].group_reason.lower()


@pytest.mark.asyncio
async def test_compute_related_work_group_by_shared_target_task():
    """Candidates related to the same existing task should be grouped together."""
    service = GroupingService()
    opportunities = [
        AttachmentOpportunity(
            candidate_id="cand-1",
            candidate_text="Update alpha timeline",
            attachment_type=AttachmentType.RELATED_WORK,
            confidence=0.85,
            target_task_id="task-123",
            target_task_title="Project alpha planning",
            reason="Shared tags: project:alpha, planning",
        ),
        AttachmentOpportunity(
            candidate_id="cand-2",
            candidate_text="Review alpha milestones",
            attachment_type=AttachmentType.RELATED_WORK,
            confidence=0.82,
            target_task_id="task-123",
            target_task_title="Project alpha planning",
            reason="Shared tags: project:alpha, review",
        ),
    ]

    groups = await service.compute_candidate_groups(opportunities)

    assert len(groups) == 1
    assert groups[0].group_id == "related_work_task-123"
    assert groups[0].group_type == "related_work"
    assert set(groups[0].candidate_ids) == {"cand-1", "cand-2"}
    assert "Project alpha planning" in groups[0].group_reason


@pytest.mark.asyncio
async def test_compute_event_attached_group_by_shared_event():
    """Candidates attached to the same event should be grouped together."""
    service = GroupingService()
    opportunities = [
        AttachmentOpportunity(
            candidate_id="cand-1",
            candidate_text="Prepare slides before standup",
            attachment_type=AttachmentType.EVENT_ATTACHED,
            confidence=0.85,
            target_task_id="event-1",
            target_task_title="Daily Standup",
            reason="Temporal hint matches event: standup",
        ),
        AttachmentOpportunity(
            candidate_id="cand-2",
            candidate_text="Send notes after standup",
            attachment_type=AttachmentType.EVENT_ATTACHED,
            confidence=0.86,
            target_task_id="event-1",
            target_task_title="Daily Standup",
            reason="Temporal hint matches event: standup",
        ),
    ]

    groups = await service.compute_candidate_groups(opportunities)

    assert len(groups) == 1
    assert groups[0].group_id == "event_attached_event-1"
    assert groups[0].group_type == "event_attached"
    assert set(groups[0].candidate_ids) == {"cand-1", "cand-2"}
    assert "Daily Standup" in groups[0].group_reason


@pytest.mark.asyncio
async def test_skip_singleton_group():
    """A single candidate should not create a presentation group."""
    service = GroupingService()
    opportunities = [
        AttachmentOpportunity(
            candidate_id="cand-1",
            candidate_text="Buy milk",
            attachment_type=AttachmentType.ERRAND_BATCH,
            confidence=0.85,
            group_id="errand_batch",
            group_reason="Detected as errand task",
            reason="Errand signals: keyword_match",
        ),
    ]

    groups = await service.compute_candidate_groups(opportunities)

    assert groups == []


@pytest.mark.asyncio
async def test_groups_do_not_mix_attachment_types():
    """Different attachment types should produce separate groups."""
    service = GroupingService()
    opportunities = [
        AttachmentOpportunity(
            candidate_id="cand-1",
            candidate_text="Buy milk",
            attachment_type=AttachmentType.ERRAND_BATCH,
            confidence=0.85,
            group_id="errand_batch",
            group_reason="Detected as errand task",
            reason="Errand signals: keyword_match",
        ),
        AttachmentOpportunity(
            candidate_id="cand-2",
            candidate_text="Pick up package",
            attachment_type=AttachmentType.ERRAND_BATCH,
            confidence=0.90,
            group_id="errand_batch",
            group_reason="Detected as errand task",
            reason="Errand signals: keyword_match",
        ),
        AttachmentOpportunity(
            candidate_id="cand-3",
            candidate_text="Update alpha timeline",
            attachment_type=AttachmentType.RELATED_WORK,
            confidence=0.85,
            target_task_id="task-123",
            target_task_title="Project alpha planning",
            reason="Shared tags: project:alpha, planning",
        ),
        AttachmentOpportunity(
            candidate_id="cand-4",
            candidate_text="Review alpha milestones",
            attachment_type=AttachmentType.RELATED_WORK,
            confidence=0.82,
            target_task_id="task-123",
            target_task_title="Project alpha planning",
            reason="Shared tags: project:alpha, review",
        ),
    ]

    groups = await service.compute_candidate_groups(opportunities)

    assert len(groups) == 2
    group_types = {g.group_type for g in groups}
    assert group_types == {"errand_batch", "related_work"}

    for group in groups:
        # Bounded metadata only
        assert hasattr(group, "group_id")
        assert hasattr(group, "group_type")
        assert hasattr(group, "candidate_ids")
        assert hasattr(group, "group_reason")
        assert not hasattr(group, "parent_task_id")
        assert not hasattr(group, "subtasks")
        assert not hasattr(group, "children")
        assert not hasattr(group, "materialize")
        assert not hasattr(group, "auto_accept")
        assert not hasattr(group, "planner_action")
        assert not hasattr(group, "route_plan")
        assert not hasattr(group, "energy_model")
        assert not hasattr(group, "batch_task_id")
        assert not hasattr(group, "parent_id")
        assert not hasattr(group, "subtask_ids")
        assert not hasattr(group, "child_task_ids")
        assert not hasattr(group, "task_relationships")
        assert not hasattr(group, "autonomous")
        assert not hasattr(group, "accept_all")
        assert not hasattr(group, "grouped_materialization")
        assert not hasattr(group, "parent_task")
        assert not hasattr(group, "group_action")
        assert not hasattr(group, "bulk_apply")
        assert not hasattr(group, "mutations")
        assert not hasattr(group, "shared_task_id")
        assert not hasattr(group, "calendar_mutation")
        assert not hasattr(group, "same_day_route")
        assert not hasattr(group, "subtask_model")
        assert not hasattr(group, "parent_subtask")
        assert not hasattr(group, "schema_change")
        assert not hasattr(group, "relationship_type")
        assert not hasattr(group, "task_ids")  # docs call for candidate_ids only
        assert isinstance(group.candidate_ids, list)
        assert len(group.candidate_ids) >= 2
        assert isinstance(group.group_reason, str)
        assert group.group_reason
        assert isinstance(group.group_id, str)
        assert isinstance(group.group_type, str)
        assert group.group_type in {"errand_batch", "related_work", "event_attached"}
        # Recommendation/presentation only; no confidence aggregate contract yet
        assert not hasattr(group, "confidence")
        assert not hasattr(group, "recommended_option")
        assert not hasattr(group, "materialization_option")
        assert not hasattr(group, "shared_batch_tag")
        assert not hasattr(group, "batch_tag")
        assert not hasattr(group, "created_task_ids")
        assert not hasattr(group, "accepted_count")
        assert not hasattr(group, "selection_state")
        assert not hasattr(group, "ui_state")
        assert not hasattr(group, "display_order")
        assert not hasattr(group, "priority")
        assert not hasattr(group, "title")
        assert not hasattr(group, "summary")
        assert not hasattr(group, "llm_reasoning")
        assert not hasattr(group, "rationale_tokens")
        assert not hasattr(group, "future_plan")
        assert not hasattr(group, "next_action")
        assert not hasattr(group, "action_spec")
        assert not hasattr(group, "persistence")
        assert not hasattr(group, "stored")
        assert not hasattr(group, "db_id")
        assert not hasattr(group, "review_id")
        assert not hasattr(group, "candidate_count")
        assert not hasattr(group, "member_count")
        assert not hasattr(group, "group_status")
        assert not hasattr(group, "same_review")
        assert not hasattr(group, "same_batch")
        assert not hasattr(group, "event_id")
        assert not hasattr(group, "task_id")
        assert not hasattr(group, "target_task_id")
        assert not hasattr(group, "target_task_title")
        assert not hasattr(group, "group_members")
        assert not hasattr(group, "members")
        assert not hasattr(group, "items")
        assert not hasattr(group, "candidate_texts")
        assert not hasattr(group, "explanation")
        assert not hasattr(group, "presentation_only")  # implicit by bounded shape
        assert not hasattr(group, "materialization_contract")
        assert not hasattr(group, "accept_contract")
        assert not hasattr(group, "bulk_accept_contract")
        assert not hasattr(group, "frontend_only")
        assert not hasattr(group, "ui_only")
        assert not hasattr(group, "planner_hint")
        assert not hasattr(group, "same_event")
        assert not hasattr(group, "same_project")
        assert not hasattr(group, "same_location")
        assert not hasattr(group, "route_optimization")
        assert not hasattr(group, "calendar_event_id")
        assert not hasattr(group, "target_ref")
        assert not hasattr(group, "parent")
        assert not hasattr(group, "child")
        assert not hasattr(group, "subtask")
        assert not hasattr(group, "autonomous_grouping")
        assert not hasattr(group, "auto_materialize")
        assert not hasattr(group, "auto_group")
        assert not hasattr(group, "same_review_cluster_reason")
        assert not hasattr(group, "cluster_id")
        assert not hasattr(group, "batch_id")
        assert not hasattr(group, "batch_reason")

        # Core contract stays intentionally minimal
        assert set(group.model_dump().keys()) == {
            "group_id",
            "group_type",
            "candidate_ids",
            "group_reason",
        }
