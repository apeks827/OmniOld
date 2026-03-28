"""Unit tests for Stage 13 Phase 2 attachment detection service."""

from datetime import datetime

import pytest

from opti.domains.suggestions.attachment_detection_service import AttachmentDetectionService
from opti.domains.suggestions.models import AttachmentType
from opti.domains.tasks.models import Task, TaskPriority, TaskStatus


@pytest.fixture
def service():
    return AttachmentDetectionService()


@pytest.fixture
def sample_tasks():
    """Sample existing tasks for attachment detection."""
    return [
        Task(
            id="task-1",
            title="Review project proposal",
            description="",
            status=TaskStatus.PENDING,
            priority=TaskPriority.HIGH,
            due_date=None,
            completed_at=None,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            tags=["work", "project:alpha", "review"],
        ),
        Task(
            id="task-2",
            title="Buy groceries",
            description="",
            status=TaskStatus.PENDING,
            priority=TaskPriority.MEDIUM,
            due_date=None,
            completed_at=None,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            tags=["shopping", "personal"],
        ),
        Task(
            id="task-3",
            title="Finalize project alpha documentation",
            description="",
            status=TaskStatus.IN_PROGRESS,
            priority=TaskPriority.HIGH,
            due_date=None,
            completed_at=None,
            created_at=datetime.now(),
            updated_at=datetime.now(),
            tags=["work", "project:alpha", "documentation"],
        ),
    ]


@pytest.mark.asyncio
async def test_detect_errand_batch_by_keyword(service):
    """Test errand detection using keyword matching."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Buy milk and bread",
            "tags": [],
            "estimated_duration_minutes": 30,
        },
        {
            "id": "cand-2",
            "text": "Pick up package from post office",
            "tags": [],
            "estimated_duration_minutes": 20,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=[],
    )

    assert len(opportunities) == 2
    assert all(opp.attachment_type == AttachmentType.ERRAND_BATCH for opp in opportunities)
    assert all(opp.group_id == "errand_batch" for opp in opportunities)
    assert all(opp.confidence >= 0.50 for opp in opportunities)


@pytest.mark.asyncio
async def test_detect_errand_batch_by_tag(service):
    """Test errand detection using tag matching."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Get some items",
            "tags": ["shopping"],
            "estimated_duration_minutes": 30,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=[],
    )

    assert len(opportunities) == 1
    assert opportunities[0].attachment_type == AttachmentType.ERRAND_BATCH
    assert opportunities[0].confidence >= 0.40


@pytest.mark.asyncio
async def test_detect_related_work_by_shared_tags(service, sample_tasks):
    """Test related work detection using shared tags."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Update project alpha timeline",
            "tags": ["work", "project:alpha", "planning"],
            "estimated_duration_minutes": 45,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=sample_tasks,
    )

    assert len(opportunities) == 1
    assert opportunities[0].attachment_type == AttachmentType.RELATED_WORK
    assert opportunities[0].target_task_id in ["task-1", "task-3"]
    assert opportunities[0].confidence >= 0.70


@pytest.mark.asyncio
async def test_detect_related_work_by_title_similarity(service, sample_tasks):
    """Test related work detection using title similarity."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Review the project proposal draft",
            "tags": [],
            "estimated_duration_minutes": 30,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=sample_tasks,
    )

    assert len(opportunities) == 1
    assert opportunities[0].attachment_type == AttachmentType.RELATED_WORK
    assert opportunities[0].target_task_id == "task-1"
    assert opportunities[0].confidence >= 0.60


@pytest.mark.asyncio
async def test_detect_related_work_by_project_tag(service, sample_tasks):
    """Test related work detection using project: tag."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Schedule project alpha kickoff",
            "tags": ["project:alpha"],
            "estimated_duration_minutes": 15,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=sample_tasks,
    )

    assert len(opportunities) == 1
    assert opportunities[0].attachment_type == AttachmentType.RELATED_WORK
    assert opportunities[0].target_task_id in ["task-1", "task-3"]
    assert opportunities[0].confidence >= 0.85


@pytest.mark.asyncio
async def test_confidence_threshold_filtering(service):
    """Test that only opportunities above threshold are returned."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Some random task",
            "tags": [],
            "estimated_duration_minutes": 30,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=[],
    )

    # Should return empty list since no signals match
    assert len(opportunities) == 0


@pytest.mark.asyncio
async def test_no_duplicate_opportunities(service, sample_tasks):
    """Test that each candidate gets at most one opportunity."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Buy groceries at the store",
            "tags": ["shopping"],
            "estimated_duration_minutes": 30,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=sample_tasks,
    )

    # Should only get errand batch, not related work
    assert len(opportunities) == 1
    assert opportunities[0].attachment_type == AttachmentType.ERRAND_BATCH


@pytest.mark.asyncio
async def test_event_attached_detection(service):
    """Test event-attached detection using temporal hints."""
    candidates = [
        {
            "id": "cand-1",
            "text": "Prepare slides before standup",
            "tags": [],
            "estimated_duration_minutes": 20,
        },
    ]

    calendar_events = [
        {
            "id": "event-1",
            "title": "Daily Standup",
            "start_time": "2026-03-28T10:00:00",
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=[],
        calendar_events=calendar_events,
    )

    assert len(opportunities) == 1
    assert opportunities[0].attachment_type == AttachmentType.EVENT_ATTACHED
    assert opportunities[0].target_task_id == "event-1"
    assert opportunities[0].confidence >= 0.85


@pytest.mark.asyncio
async def test_should_recommend_attach(service):
    """Test recommendation threshold logic."""
    from opti.domains.suggestions.models import AttachmentOpportunity

    high_confidence = AttachmentOpportunity(
        candidate_id="c1",
        candidate_text="test",
        attachment_type=AttachmentType.ERRAND_BATCH,
        confidence=0.95,
    )

    medium_confidence = AttachmentOpportunity(
        candidate_id="c2",
        candidate_text="test",
        attachment_type=AttachmentType.RELATED_WORK,
        confidence=0.85,
    )

    assert service.should_recommend_attach(high_confidence) is True
    assert service.should_recommend_attach(medium_confidence) is False


@pytest.mark.asyncio
async def test_should_surface_attach(service):
    """Test surface threshold logic."""
    from opti.domains.suggestions.models import AttachmentOpportunity

    above_threshold = AttachmentOpportunity(
        candidate_id="c1",
        candidate_text="test",
        attachment_type=AttachmentType.ERRAND_BATCH,
        confidence=0.85,
    )

    below_threshold = AttachmentOpportunity(
        candidate_id="c2",
        candidate_text="test",
        attachment_type=AttachmentType.RELATED_WORK,
        confidence=0.75,
    )

    assert service.should_surface_attach(above_threshold) is True
    assert service.should_surface_attach(below_threshold) is False


@pytest.mark.asyncio
async def test_skip_completed_tasks(service):
    """Test that completed tasks are not considered for attachment."""
    completed_task = Task(
        id="task-completed",
        title="Review project proposal",
        description="",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.HIGH,
        due_date=None,
        completed_at=datetime.now(),
        created_at=datetime.now(),
        updated_at=datetime.now(),
        tags=["work", "project:alpha"],
    )

    candidates = [
        {
            "id": "cand-1",
            "text": "Update project alpha timeline",
            "tags": ["work", "project:alpha"],
            "estimated_duration_minutes": 30,
        },
    ]

    opportunities = await service.detect_attachment_opportunities(
        candidates=candidates,
        existing_tasks=[completed_task],
    )

    # Should not attach to completed task
    assert len(opportunities) == 0
