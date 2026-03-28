"""Integration tests for Stage 11 operator endpoints."""

import asyncio
import json
from datetime import datetime

import pytest
from httpx import AsyncClient

from opti.api.auth import SESSION_COOKIE_NAME, create_session_token
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.models import InboxItemStatus
from opti.domains.inbox.repository import InboxRepository
from opti.domains.notifications.models import Notification, NotificationStatus, NotificationType
from opti.domains.notifications.repository import NotificationRepository
from opti.domains.suggestions.models import (
    AdaptationActionSpec,
    AdaptationActionType,
    AdaptationCandidate,
    BottleneckType,
    CandidateKind,
    DailyReview,
    SuggestionStatus,
    TaskCandidate,
)
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskPriority, TaskStatus
from opti.domains.tasks.repository import TaskRepository

TEST_AUTH_COOKIES = {SESSION_COOKIE_NAME: create_session_token("105517177")}


@pytest.fixture(autouse=True)
def _authenticate_operator_client(async_client: AsyncClient) -> None:
    """Attach a valid Telegram session cookie for operator endpoints."""
    async_client.cookies.set(SESSION_COOKIE_NAME, TEST_AUTH_COOKIES[SESSION_COOKIE_NAME])


@pytest.mark.asyncio
async def test_operator_capture_creates_inbox_item(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/operator/capture",
        json={
            "text": "Buy milk on the way home",
            "surface": "telegram",
            "source_ref": "telegram:message:42",
            "idempotency_key": "telegram:42",
            "actor": {"kind": "telegram_user", "id": "123", "display_name": "Sergey"},
        },
    )

    assert response.status_code == 202
    data = response.json()
    assert data["accepted"] is True
    assert data["source"] == "operator:telegram"
    assert data["status"] == "captured"
    assert data["duplicate_of"] is None

    inbox_response = await async_client.get("/api/v1/operator/inbox")
    assert inbox_response.status_code == 200
    inbox_data = inbox_response.json()
    assert inbox_data["total"] == 1
    assert inbox_data["items"][0]["id"] == data["inbox_item_id"]
    assert inbox_data["items"][0]["text"] == "Buy milk on the way home"
    assert inbox_data["items"][0]["source"] == "operator:telegram"


@pytest.mark.asyncio
async def test_operator_capture_is_idempotent_by_source_ref(async_client: AsyncClient, test_db):
    payload = {
        "text": "Same telegram message",
        "surface": "telegram",
        "source_ref": "telegram:message:77",
        "idempotency_key": "telegram:77",
    }

    first = await async_client.post("/api/v1/operator/capture", json=payload)
    second = await async_client.post("/api/v1/operator/capture", json=payload)

    assert first.status_code == 202
    assert second.status_code == 202
    first_data = first.json()
    second_data = second.json()
    assert second_data["inbox_item_id"] == first_data["inbox_item_id"]
    assert second_data["duplicate_of"] == first_data["inbox_item_id"]

    inbox_response = await async_client.get("/api/v1/operator/inbox")
    assert inbox_response.status_code == 200
    assert inbox_response.json()["total"] == 1

    inbox_repo = InboxRepository(test_db)
    item = await inbox_repo.get_item_by_id(first_data["inbox_item_id"])
    assert item.operator_source_ref == "telegram:message:77"
    assert item.operator_idempotency_key == "telegram:77"
    assert item.external_id is None
    assert item.sync_error is None


@pytest.mark.asyncio
async def test_operator_capture_persists_actor_metadata_in_dedicated_columns(
    async_client: AsyncClient,
    test_db,
):
    response = await async_client.post(
        "/api/v1/operator/capture",
        json={
            "text": "Actor metadata test",
            "surface": "telegram",
            "source_ref": "telegram:message:88",
            "idempotency_key": "telegram:88",
            "actor": {"kind": "telegram_user", "id": "123", "display_name": "Sergey"},
        },
    )

    assert response.status_code == 202
    item_id = response.json()["inbox_item_id"]

    inbox_repo = InboxRepository(test_db)
    item = await inbox_repo.get_item_by_id(item_id)
    assert item.operator_source_ref == "telegram:message:88"
    assert item.operator_idempotency_key == "telegram:88"
    assert json.loads(item.operator_actor_json) == {
        "kind": "telegram_user",
        "id": "123",
        "display_name": "Sergey",
    }
    assert item.external_id is None
    assert item.sync_error is None


@pytest.mark.asyncio
async def test_operator_capture_is_idempotent_by_idempotency_key_without_source_ref(
    async_client: AsyncClient,
):
    payload = {
        "text": "Same logical operator request",
        "surface": "telegram",
        "idempotency_key": "telegram:key-only:1",
    }

    first = await async_client.post("/api/v1/operator/capture", json=payload)
    second = await async_client.post("/api/v1/operator/capture", json=payload)

    assert first.status_code == 202
    assert second.status_code == 202
    assert second.json()["inbox_item_id"] == first.json()["inbox_item_id"]
    assert second.json()["duplicate_of"] == first.json()["inbox_item_id"]


@pytest.mark.asyncio
async def test_operator_capture_concurrent_duplicates_converge_to_duplicate_response(
    async_client: AsyncClient,
    test_db,
):
    payload = {
        "text": "Concurrent duplicate operator request",
        "surface": "telegram",
        "source_ref": "telegram:message:race-1",
        "idempotency_key": "telegram:race-1",
    }

    first, second = await asyncio.gather(
        async_client.post("/api/v1/operator/capture", json=payload),
        async_client.post("/api/v1/operator/capture", json=payload),
    )

    assert first.status_code == 202
    assert second.status_code == 202

    first_data = first.json()
    second_data = second.json()
    item_ids = {first_data["inbox_item_id"], second_data["inbox_item_id"]}
    assert len(item_ids) == 1

    duplicate_of_values = {first_data["duplicate_of"], second_data["duplicate_of"]}
    assert duplicate_of_values == {None, first_data["inbox_item_id"]}

    inbox_response = await async_client.get("/api/v1/operator/inbox")
    assert inbox_response.status_code == 200
    assert inbox_response.json()["total"] == 1

    inbox_repo = InboxRepository(test_db)
    item = await inbox_repo.get_operator_item(
        source="operator:telegram",
        source_ref="telegram:message:race-1",
        idempotency_key="telegram:race-1",
    )
    assert item is not None
    assert item.operator_source_ref == "telegram:message:race-1"
    assert item.operator_idempotency_key == "telegram:race-1"


@pytest.mark.asyncio
async def test_operator_inbox_lists_only_operator_origin_items(async_client: AsyncClient, test_db):
    operator_capture = await async_client.post(
        "/api/v1/operator/capture",
        json={
            "text": "Operator-origin item",
            "surface": "telegram",
            "source_ref": "telegram:message:operator-only",
        },
    )
    assert operator_capture.status_code == 202

    inbox_repo = InboxRepository(test_db)
    await inbox_repo.create_item(
        text="Generic inbox item should not leak",
        source="web_ui_capture",
    )

    response = await async_client.get("/api/v1/operator/inbox")

    assert response.status_code == 200
    data = response.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["id"] == operator_capture.json()["inbox_item_id"]
    assert data["items"][0]["source"] == "operator:telegram"


@pytest.mark.asyncio
async def test_operator_today_returns_compact_domain_summary(async_client: AsyncClient, test_db):
    task_repo = TaskRepository(test_db)
    calendar_repo = CalendarRepository(test_db)
    suggestions_repo = SuggestionsRepository(test_db)
    notification_repo = NotificationRepository(test_db)

    await task_repo.create_task(
        title="Finish Stage 11 pass",
        status=TaskStatus.PENDING,
        priority=TaskPriority.HIGH,
        due_date=datetime(2026, 3, 27, 14, 0, 0),
    )
    await task_repo.create_task(
        title="Tomorrow task",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
        due_date=datetime(2026, 3, 28, 9, 0, 0),
    )
    await task_repo.create_task(
        title="Already done",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.LOW,
        due_date=datetime(2026, 3, 27, 18, 0, 0),
    )

    await calendar_repo.create_slot(
        title="Planning block",
        start_time=datetime(2026, 3, 27, 9, 0, 0),
        end_time=datetime(2026, 3, 27, 10, 0, 0),
        description="Focus time",
    )
    imported_slot = await calendar_repo.create_slot(
        title="Imported Apple event",
        start_time=datetime(2026, 3, 27, 11, 0, 0),
        end_time=datetime(2026, 3, 27, 12, 0, 0),
        description="Read-only external event",
    )
    await calendar_repo.update_slot(
        imported_slot.id,
        external_id="apple-imported-1",
        sync_status="synced",
        sync_direction="from_external",
    )

    review = DailyReview(
        id="review-1",
        date="2026-03-27",
        summary_text="Heavy day",
        primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
    )
    await suggestions_repo.create_daily_review(review)
    await suggestions_repo.create_adaptation_candidate(
        AdaptationCandidate(
            id="adapt-1",
            review_id=review.id,
            candidate_kind=CandidateKind.SCHEDULE_BUFFER,
            proposed_change="Add a 30m buffer before lunch",
            reason_summary="Meetings expanded",
            status=SuggestionStatus.PENDING,
        )
    )
    await suggestions_repo.create_task_candidate(
        TaskCandidate(
            id="taskcand-1",
            review_id=review.id,
            text="Prepare revised plan",
            priority=TaskPriority.MEDIUM,
            reason_summary="Follow-up from review",
            status=SuggestionStatus.PENDING,
        )
    )

    morning_notification = Notification(
        id="notif-morning-1",
        type=NotificationType.MORNING_BRIEF,
        recipient="user@example.com",
        channel="telegram",
        payload_json='{"message": "Good morning"}',
        status=NotificationStatus.DELIVERED,
        orchestration_run_id=None,
        created_at=datetime(2026, 3, 27, 6, 0, 0),
        delivered_at=datetime(2026, 3, 27, 6, 0, 15),
    )
    await notification_repo.create_notification(morning_notification)

    inbox_repo = InboxRepository(test_db)
    today_item = await inbox_repo.create_item(
        text="Inbox thing",
        source="operator:telegram",
        operator_source_ref="telegram:message:99",
    )
    older_item = await inbox_repo.create_item(
        text="Older inbox thing",
        source="operator:telegram",
        operator_source_ref="telegram:message:100",
    )
    await inbox_repo.update_item(
        today_item.id,
        created_at="2026-03-27T08:00:00",
        updated_at="2026-03-27T08:00:00",
    )
    await inbox_repo.update_item(
        older_item.id,
        created_at="2026-03-26T08:00:00",
        updated_at="2026-03-26T08:00:00",
    )
    non_operator_today_item = await inbox_repo.create_item(
        text="Generic inbox item on same day",
        source="web_ui_capture",
    )
    await inbox_repo.update_item(
        non_operator_today_item.id,
        created_at="2026-03-27T09:00:00",
        updated_at="2026-03-27T09:00:00",
    )

    response = await async_client.get(
        "/api/v1/operator/today",
        params={"date": "2026-03-27"},
    )
    assert response.status_code == 200
    data = response.json()

    assert data["date"] == "2026-03-27"
    assert len(data["tasks"]) == 1
    assert data["tasks"][0]["title"] == "Finish Stage 11 pass"
    assert len(data["calendar"]) == 2
    assert data["calendar"][0]["title"] == "Planning block"
    assert data["calendar"][0]["source"] == "opti"
    assert data["calendar"][1]["title"] == "Imported Apple event"
    assert data["calendar"][1]["source"] == "apple_calendar"
    assert "suggestions" not in data
    assert data["inbox_count"] == 1
    assert data["daily_review"] == {
        "exists": True,
        "review_id": "review-1",
        "pending_suggestions_count": 2,
    }
    assert data["notification_status"] == {
        "has_notification": True,
        "id": "notif-morning-1",
        "type": "morning_brief",
        "status": "delivered",
        "created_at": "2026-03-27T06:00:00",
        "delivered_at": "2026-03-27T06:00:15",
        "error_message": None,
    }


@pytest.mark.asyncio
async def test_operator_today_rejects_malformed_date(async_client: AsyncClient):
    response = await async_client.get(
        "/api/v1/operator/today",
        params={"date": "not-a-date"},
    )

    assert response.status_code == 422


async def _seed_operator_review_candidates(test_db):
    suggestions_repo = SuggestionsRepository(test_db)
    task_repo = TaskRepository(test_db)

    review = DailyReview(
        id="operator-review-1",
        date="2026-03-27",
        summary_text="Operator action review",
        primary_bottleneck=BottleneckType.CAPACITY_MISMATCH,
    )
    await suggestions_repo.create_daily_review(review)

    source_task = await task_repo.create_task(
        title="Overloaded task",
        status=TaskStatus.PENDING,
        priority=TaskPriority.HIGH,
        due_date=datetime(2026, 3, 28, 12, 0, 0),
    )

    task_candidate = TaskCandidate(
        id="operator-task-candidate-1",
        review_id=review.id,
        text="Prepare bounded operator action follow-up",
        priority=TaskPriority.HIGH,
        reason_summary="Suggested by review",
        status=SuggestionStatus.PENDING,
        estimated_duration_minutes=45,
    )
    await suggestions_repo.create_task_candidate(task_candidate)

    action_spec = AdaptationActionSpec(
        action_type=AdaptationActionType.CREATE_CALENDAR_SLOT,
        payload={
            "title": "Buffer block",
            "description": "Protect focus after overload",
            "start_time": "2026-03-28T14:00:00",
            "end_time": "2026-03-28T15:00:00",
            "location": None,
            "all_day": False,
        },
    )
    adaptation_candidate = AdaptationCandidate(
        id="operator-adaptation-candidate-1",
        review_id=review.id,
        candidate_kind=CandidateKind.SCHEDULE_BUFFER,
        target_ref=source_task.id,
        proposed_change="Add a focus buffer",
        reason_summary="Too many interruptions",
        status=SuggestionStatus.PENDING,
        action_spec=action_spec,
    )
    await suggestions_repo.create_adaptation_candidate(adaptation_candidate)

    unsupported_adaptation_candidate = AdaptationCandidate(
        id="operator-adaptation-candidate-unsupported",
        review_id=review.id,
        candidate_kind=CandidateKind.INCREASE_ENERGY,
        target_ref=None,
        proposed_change="Take more breaks",
        reason_summary="Energy dips",
        status=SuggestionStatus.PENDING,
        action_spec=None,
    )
    await suggestions_repo.create_adaptation_candidate(unsupported_adaptation_candidate)

    return {
        "review_id": review.id,
        "source_task_id": source_task.id,
        "task_candidate_id": task_candidate.id,
        "adaptation_candidate_id": adaptation_candidate.id,
        "unsupported_adaptation_candidate_id": unsupported_adaptation_candidate.id,
    }


@pytest.mark.asyncio
async def test_operator_actions_complete_task_happy_path(async_client: AsyncClient, test_db):
    task_repo = TaskRepository(test_db)
    task = await task_repo.create_task(
        title="Complete me",
        status=TaskStatus.PENDING,
        priority=TaskPriority.MEDIUM,
    )

    response = await async_client.post(
        "/api/v1/operator/actions",
        json={"action": "task.complete", "target_type": "task", "target_id": task.id},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["ok"] is True
    assert data["result"]["status"] == "applied"
    assert data["result"]["entity_type"] == "task"
    assert data["result"]["entity_id"] == task.id

    reloaded = await task_repo.get_task_by_id(task.id)
    assert reloaded.status == TaskStatus.COMPLETED
    assert reloaded.completed_at is not None


@pytest.mark.asyncio
async def test_operator_actions_complete_task_noop_when_already_completed(
    async_client: AsyncClient,
    test_db,
):
    task_repo = TaskRepository(test_db)
    task = await task_repo.create_task(
        title="Already complete",
        status=TaskStatus.COMPLETED,
        priority=TaskPriority.MEDIUM,
    )

    response = await async_client.post(
        "/api/v1/operator/actions",
        json={"action": "task.complete", "target_type": "task", "target_id": task.id},
    )

    assert response.status_code == 200
    assert response.json()["result"]["status"] == "noop"


@pytest.mark.asyncio
async def test_operator_actions_discard_inbox_item_happy_path_and_noop(
    async_client: AsyncClient,
    test_db,
):
    create_response = await async_client.post(
        "/api/v1/operator/capture",
        json={
            "text": "Discard me",
            "surface": "telegram",
            "source_ref": "telegram:message:discard-1",
        },
    )
    item_id = create_response.json()["inbox_item_id"]

    first = await async_client.post(
        "/api/v1/operator/actions",
        json={"action": "inbox.discard", "target_type": "inbox_item", "target_id": item_id},
    )
    second = await async_client.post(
        "/api/v1/operator/actions",
        json={"action": "inbox.discard", "target_type": "inbox_item", "target_id": item_id},
    )

    assert first.status_code == 200
    assert first.json()["result"]["status"] == "applied"
    assert second.status_code == 200
    assert second.json()["result"]["status"] == "noop"

    inbox_repo = InboxRepository(test_db)
    item = await inbox_repo.get_item_by_id(item_id)
    assert item.status == InboxItemStatus.DISCARDED


@pytest.mark.asyncio
async def test_operator_actions_accept_task_candidate_happy_path_and_noop(
    async_client: AsyncClient,
    test_db,
):
    seeded = await _seed_operator_review_candidates(test_db)

    first = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.task_candidate.set_status",
            "target_type": "task_candidate",
            "target_id": seeded["task_candidate_id"],
            "payload": {"status": "accepted"},
        },
    )
    second = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.task_candidate.set_status",
            "target_type": "task_candidate",
            "target_id": seeded["task_candidate_id"],
            "payload": {"status": "accepted"},
        },
    )

    assert first.status_code == 200
    assert first.json()["result"]["status"] == "applied"
    assert first.json()["result"]["entity_type"] == "task"
    assert first.json()["result"]["applied_result"]["task_created"] is True

    assert second.status_code == 200
    assert second.json()["result"]["status"] == "noop"
    assert second.json()["result"]["applied_result"]["task_created"] is False


@pytest.mark.asyncio
async def test_operator_actions_dismiss_task_candidate_happy_path_and_invalid_transition(
    async_client: AsyncClient,
    test_db,
):
    seeded = await _seed_operator_review_candidates(test_db)

    dismiss_response = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.task_candidate.set_status",
            "target_type": "task_candidate",
            "target_id": seeded["task_candidate_id"],
            "payload": {"status": "dismissed"},
        },
    )
    assert dismiss_response.status_code == 200
    assert dismiss_response.json()["result"]["status"] == "applied"

    conflict_response = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.task_candidate.set_status",
            "target_type": "task_candidate",
            "target_id": seeded["task_candidate_id"],
            "payload": {"status": "accepted"},
        },
    )
    assert conflict_response.status_code == 409


@pytest.mark.asyncio
async def test_operator_actions_accept_adaptation_candidate_happy_path_and_noop(
    async_client: AsyncClient,
    test_db,
):
    seeded = await _seed_operator_review_candidates(test_db)

    first = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.adaptation_candidate.set_status",
            "target_type": "adaptation_candidate",
            "target_id": seeded["adaptation_candidate_id"],
            "payload": {"status": "accepted"},
        },
    )
    second = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.adaptation_candidate.set_status",
            "target_type": "adaptation_candidate",
            "target_id": seeded["adaptation_candidate_id"],
            "payload": {"status": "accepted"},
        },
    )

    assert first.status_code == 200
    assert first.json()["result"]["status"] == "applied"
    assert first.json()["result"]["entity_type"] == "calendar_slot"
    assert first.json()["result"]["applied_result"]["mutation_applied"] is True

    assert second.status_code == 200
    assert second.json()["result"]["status"] == "noop"
    assert second.json()["result"]["applied_result"]["mutation_applied"] is False


@pytest.mark.asyncio
async def test_operator_actions_dismiss_adaptation_candidate_happy_path_and_invalid_transition(
    async_client: AsyncClient,
    test_db,
):
    seeded = await _seed_operator_review_candidates(test_db)

    dismiss_response = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.adaptation_candidate.set_status",
            "target_type": "adaptation_candidate",
            "target_id": seeded["adaptation_candidate_id"],
            "payload": {"status": "dismissed"},
        },
    )
    assert dismiss_response.status_code == 200
    assert dismiss_response.json()["result"]["status"] == "applied"

    conflict_response = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.adaptation_candidate.set_status",
            "target_type": "adaptation_candidate",
            "target_id": seeded["adaptation_candidate_id"],
            "payload": {"status": "accepted"},
        },
    )
    assert conflict_response.status_code == 409


@pytest.mark.asyncio
async def test_operator_actions_rejects_invalid_target_combination_with_400(
    async_client: AsyncClient,
):
    response = await async_client.post(
        "/api/v1/operator/actions",
        json={"action": "task.complete", "target_type": "inbox_item", "target_id": "x"},
    )

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_operator_actions_returns_404_for_missing_target(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/operator/actions",
        json={"action": "task.complete", "target_type": "task", "target_id": "missing-task"},
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_operator_actions_returns_409_for_non_materializable_adaptation_accept(
    async_client: AsyncClient,
    test_db,
):
    seeded = await _seed_operator_review_candidates(test_db)

    response = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.adaptation_candidate.set_status",
            "target_type": "adaptation_candidate",
            "target_id": seeded["unsupported_adaptation_candidate_id"],
            "payload": {"status": "accepted"},
        },
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_operator_actions_returns_422_for_malformed_payload(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/operator/actions",
        json={
            "action": "suggestion.task_candidate.set_status",
            "target_type": "task_candidate",
            "target_id": "candidate-1",
            "payload": {},
        },
    )

    assert response.status_code == 422


@pytest.mark.asyncio
async def test_operator_actions_returns_422_for_unknown_action(async_client: AsyncClient):
    response = await async_client.post(
        "/api/v1/operator/actions",
        json={"action": "open_link", "target_type": "task", "target_id": "task-1"},
    )

    assert response.status_code == 422
