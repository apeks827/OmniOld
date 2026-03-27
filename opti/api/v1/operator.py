"""Thin operator API for shared Telegram/WebApp surfaces."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from typing import Any, Literal, Optional

from fastapi import APIRouter, Depends, Query, status
from pydantic import BaseModel, Field

from opti.api.deps import (
    get_calendar_repository,
    get_db_connection,
    get_inbox_service,
    get_task_repository,
)
from opti.core.errors import ConflictError
from opti.domains.calendar.repository import CalendarRepository
from opti.domains.inbox.service import InboxService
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


class OperatorSuggestionItem(BaseModel):
    id: str
    kind: Literal["adaptation", "task_candidate"]
    text: str
    status: str


class OperatorTodayResponse(BaseModel):
    date: str
    tasks: list[OperatorTaskItem]
    calendar: list[OperatorCalendarItem]
    suggestions: list[OperatorSuggestionItem]
    inbox_count: int


class OperatorInboxResponse(BaseModel):
    items: list[OperatorInboxItem]
    total: int
    limit: int
    offset: int


class OperatorActionRequest(BaseModel):
    action: str
    target_type: Optional[str] = None
    target_id: Optional[str] = None
    payload: dict[str, Any] = Field(default_factory=dict)


class OperatorActionResponse(BaseModel):
    accepted: bool
    status: str
    message: str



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
):
    source_value = f"operator:{request.surface}"

    def _duplicate_response(item_id: str, status_value: str, source: str) -> OperatorCaptureResponse:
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
):
    items, total = await inbox_service.list_items(limit=limit, offset=offset)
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
):
    resolved_date = target_date or date.today()
    start_of_day = _start_of_day(resolved_date)
    end_of_day = _end_of_day(resolved_date)
    suggestions_repo = SuggestionsRepository(conn)

    tasks = await task_repo.list_tasks(limit=200, offset=0)
    day_tasks = [
        task for task in tasks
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
    suggestion_items: list[OperatorSuggestionItem] = []
    if review:
        adaptation_candidates = await suggestions_repo.list_adaptation_candidates(
            review.id,
            status=SuggestionStatus.PENDING,
        )
        task_candidates = await suggestions_repo.list_task_candidates(
            review.id,
            status=SuggestionStatus.PENDING,
        )
        suggestion_items.extend(
            OperatorSuggestionItem(
                id=candidate.id,
                kind="adaptation",
                text=candidate.proposed_change,
                status=candidate.status.value,
            )
            for candidate in adaptation_candidates[:5]
        )
        suggestion_items.extend(
            OperatorSuggestionItem(
                id=candidate.id,
                kind="task_candidate",
                text=candidate.text,
                status=candidate.status.value,
            )
            for candidate in task_candidates[:5]
        )

    inbox_count_cursor = await conn.execute(
        """
        SELECT COUNT(*)
        FROM inbox_items
        WHERE status != ?
          AND created_at >= ?
          AND created_at < ?
        """,
        ("discarded", start_of_day.isoformat(), end_of_day.isoformat()),
    )
    inbox_count = (await inbox_count_cursor.fetchone())[0]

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
        suggestions=suggestion_items[:10],
        inbox_count=inbox_count,
    )


@router.post("/actions", response_model=OperatorActionResponse)
async def operator_actions(request: OperatorActionRequest):
    return OperatorActionResponse(
        accepted=False,
        status="not_implemented",
        message="Operator actions skeleton only in this pass; deep-link/open-link tokens and action execution remain for follow-up.",
    )
