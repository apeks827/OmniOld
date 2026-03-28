"""Thin operator API for shared Telegram/WebApp surfaces."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

from opti.api.auth import require_telegram_auth
from opti.api.deps import (
    get_calendar_repository,
    get_db_connection,
    get_inbox_service,
    get_task_repository,
)
from opti.core.errors import ConflictError
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService
from opti.domains.notifications.models import NotificationType
from opti.domains.notifications.repository import NotificationRepository
from opti.domains.operator.actions import (
    OperatorActionRequest,
    OperatorActionResponse,
    build_operator_action_service,
)
from opti.domains.suggestions.models import SuggestionStatus
from opti.domains.suggestions.repository import SuggestionsRepository
from opti.domains.tasks.models import TaskStatus
from opti.domains.tasks.repository import TaskRepository

router = APIRouter(prefix="/operator", tags=["operator"])


class OperatorActor(BaseModel):
    kind: str = "user"
    id: Optional[str] = None
    display_name: Optional[str] = None


class OperatorCaptureRequest(BaseModel):
    text: str = Field(min_length=1)
    surface: str = "telegram"
    source_ref: Optional[str] = None
    idempotency_key: Optional[str] = None
    actor: Optional[OperatorActor] = None


class OperatorCaptureResponse(BaseModel):
    inbox_item_id: str
    status: str
    source: str
    accepted: bool = True
    duplicate_of: Optional[str] = None


class OperatorInboxItem(BaseModel):
    id: str
    text: str
    status: str
    source: str
    created_at: str


class OperatorTaskItem(BaseModel):
    id: str
    title: str
    status: str
    priority: str
    due_date: Optional[str] = None


class OperatorCalendarItem(BaseModel):
    id: str
    title: str
    start_time: str
    end_time: str
    all_day: bool
    source: str


class OperatorDailyReviewSummary(BaseModel):
    exists: bool
    review_id: Optional[str] = None
    pending_suggestions_count: int


class OperatorNotificationStatus(BaseModel):
    has_notification: bool
    id: Optional[str] = None
    type: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[str] = None
    delivered_at: Optional[str] = None
    error_message: Optional[str] = None


class OperatorTodayResponse(BaseModel):
    date: str
    tasks: list[OperatorTaskItem]
    calendar: list[OperatorCalendarItem]
    inbox_count: int
    daily_review: OperatorDailyReviewSummary
    notification_status: OperatorNotificationStatus


class OperatorInboxResponse(BaseModel):
    items: list[OperatorInboxItem]
    total: int
    limit: int
    offset: int


def _start_of_day(target_date: date) -> datetime:
    return datetime.combine(target_date, time.min)


def _end_of_day(target_date: date) -> datetime:
    return datetime.combine(target_date + timedelta(days=1), time.min)


@router.post(
    "/capture",
    response_model=OperatorCaptureResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
async def operator_capture(
    request: OperatorCaptureRequest,
    inbox_service: InboxService = Depends(get_inbox_service),
    auth_data: dict = Depends(require_telegram_auth),
):
    source_value = f"operator:{request.surface}"

    def _duplicate_response(
        item_id: str,
        status_value: str,
        source: str,
    ) -> OperatorCaptureResponse:
        return OperatorCaptureResponse(
            inbox_item_id=item_id,
            status=status_value,
            source=source,
            duplicate_of=item_id,
        )

    existing = await inbox_service.repository.get_operator_item(
        source=source_value,
        source_ref=request.source_ref,
        idempotency_key=request.idempotency_key,
    )
    if existing:
        return _duplicate_response(existing.id, existing.status.value, existing.source)

    try:
        item = await inbox_service.repository.create_item(
            text=request.text,
            source=source_value,
            operator_source_ref=request.source_ref,
            operator_idempotency_key=request.idempotency_key,
            operator_actor_json=json.dumps(request.actor.model_dump()) if request.actor else None,
        )
    except ConflictError:
        existing = await inbox_service.repository.get_operator_item(
            source=source_value,
            source_ref=request.source_ref,
            idempotency_key=request.idempotency_key,
        )
        if existing:
            return _duplicate_response(existing.id, existing.status.value, existing.source)
        raise

    return OperatorCaptureResponse(
        inbox_item_id=item.id,
        status=item.status.value,
        source=source_value,
    )


@router.get("/inbox", response_model=OperatorInboxResponse)
async def operator_inbox(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    inbox_service: InboxService = Depends(get_inbox_service),
    auth_data: dict = Depends(require_telegram_auth),
):
    items = await inbox_service.repository.list_operator_items(limit=limit, offset=offset)
    total = await inbox_service.repository.count_operator_items()
    return OperatorInboxResponse(
        items=[
            OperatorInboxItem(
                id=item.id,
                text=item.text,
                status=item.status.value,
                source=item.source,
                created_at=item.created_at.isoformat(),
            )
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/today", response_model=OperatorTodayResponse)
async def operator_today(
    target_date: Optional[date] = Query(default=None, alias="date"),
    task_repo: TaskRepository = Depends(get_task_repository),
    calendar_repo: CalendarRepository = Depends(get_calendar_repository),
    conn=Depends(get_db_connection),
    auth_data: dict = Depends(require_telegram_auth),
):
    inbox_repo = InboxRepository(conn)
    suggestions_repo = SuggestionsRepository(conn)
    notification_repo = NotificationRepository(conn)
    resolved_date = target_date or date.today()
    start_of_day = _start_of_day(resolved_date)
    end_of_day = _end_of_day(resolved_date)

    tasks = await task_repo.list_tasks(limit=200, offset=0)
    day_tasks = [
        task
        for task in tasks
        if task.status != TaskStatus.COMPLETED
        and task.due_date is not None
        and start_of_day <= task.due_date < end_of_day
    ][:10]

    slots = await calendar_repo.list_slots(
        start_date=start_of_day,
        end_date=end_of_day,
        limit=50,
        offset=0,
    )

    review = await suggestions_repo.get_daily_review_by_date(resolved_date.isoformat())
    pending_suggestions_count = 0
    if review:
        adaptation_candidates = await suggestions_repo.list_adaptation_candidates(
            review.id,
            status=SuggestionStatus.PENDING,
        )
        task_candidates = await suggestions_repo.list_task_candidates(
            review.id,
            status=SuggestionStatus.PENDING,
        )
        pending_suggestions_count = len(adaptation_candidates) + len(task_candidates)

    latest_notification = await notification_repo.get_latest_notification_for_date(
        NotificationType.MORNING_BRIEF,
        resolved_date.isoformat(),
    )

    inbox_count = await inbox_repo.count_operator_items_for_day(resolved_date)

    return OperatorTodayResponse(
        date=resolved_date.isoformat(),
        tasks=[
            OperatorTaskItem(
                id=task.id,
                title=task.title,
                status=task.status.value,
                priority=task.priority.value,
                due_date=task.due_date.isoformat() if task.due_date else None,
            )
            for task in day_tasks
        ],
        calendar=[
            OperatorCalendarItem(
                id=slot.id,
                title=slot.title,
                start_time=slot.start_time.isoformat(),
                end_time=slot.end_time.isoformat(),
                all_day=slot.all_day,
                source="apple_calendar" if slot.sync_direction == "from_external" else "opti",
            )
            for slot in slots[:10]
        ],
        inbox_count=inbox_count,
        daily_review=OperatorDailyReviewSummary(
            exists=review is not None,
            review_id=review.id if review else None,
            pending_suggestions_count=pending_suggestions_count,
        ),
        notification_status=OperatorNotificationStatus(
            has_notification=latest_notification is not None,
            id=latest_notification.id if latest_notification else None,
            type=latest_notification.type.value if latest_notification else None,
            status=latest_notification.status.value if latest_notification else None,
            created_at=(
                latest_notification.created_at.isoformat() if latest_notification else None
            ),
            delivered_at=(
                latest_notification.delivered_at.isoformat()
                if latest_notification and latest_notification.delivered_at
                else None
            ),
            error_message=latest_notification.error_message if latest_notification else None,
        ),
    )


@router.post("/actions", response_model=OperatorActionResponse)
async def operator_actions(
    request: OperatorActionRequest,
    conn=Depends(get_db_connection),
    auth_data: dict = Depends(require_telegram_auth),
):
    service = build_operator_action_service(conn)
    result = await service.execute(request)
    return OperatorActionResponse(result=result)
