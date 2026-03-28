from __future__ import annotations

from datetime import datetime

import pytest

from opti.domains.calendar.models import CalendarSlot
from opti.domains.suggestions.placement import PlacementService


def _slot(title: str, start_time: datetime, end_time: datetime) -> CalendarSlot:
    now = datetime(2026, 3, 28, 8, 0)
    return CalendarSlot(
        id=f"slot-{title.lower().replace(' ', '-')}",
        title=title,
        description=None,
        start_time=start_time,
        end_time=end_time,
        location=None,
        all_day=False,
        created_at=now,
        updated_at=now,
    )


@pytest.mark.asyncio
async def test_default_heuristic_uses_current_overlapping_window_for_today() -> None:
    service = PlacementService()
    current_time = datetime(2026, 3, 28, 10, 30)

    placement = await service.recommend_placement(
        task_title="Review quarterly budget",
        estimated_duration_minutes=30,
        tags=None,
        target_date=current_time.date(),
        calendar_slots=[],
        current_time=current_time,
    )

    assert placement is not None
    assert placement["recommended_start_time"] == current_time.isoformat()
    assert placement["free_window"] == {
        "start": "2026-03-28T09:00:00",
        "end": "2026-03-28T21:00:00",
    }
    assert placement["reason"] == "First available free window"


@pytest.mark.asyncio
async def test_default_heuristic_skips_overlapping_window_when_remaining_time_is_too_short() -> None:
    service = PlacementService()
    current_time = datetime(2026, 3, 28, 10, 50)

    placement = await service.recommend_placement(
        task_title="Review quarterly budget",
        estimated_duration_minutes=30,
        tags=None,
        target_date=current_time.date(),
        calendar_slots=[
            _slot(
                "Morning block",
                datetime(2026, 3, 28, 9, 0),
                datetime(2026, 3, 28, 10, 0),
            ),
            _slot(
                "Next event",
                datetime(2026, 3, 28, 11, 10),
                datetime(2026, 3, 28, 12, 0),
            ),
        ],
        current_time=current_time,
    )

    assert placement is not None
    assert placement["recommended_start_time"] == "2026-03-28T12:00:00"
    assert placement["free_window"] == {
        "start": "2026-03-28T12:00:00",
        "end": "2026-03-28T21:00:00",
    }
    assert placement["reason"] == "First available free window"


@pytest.mark.asyncio
async def test_temporal_hint_does_not_recommend_start_when_window_tail_is_too_short() -> None:
    service = PlacementService()
    current_time = datetime(2026, 3, 28, 9, 0)

    placement = await service.recommend_placement(
        task_title="Follow up after call",
        estimated_duration_minutes=30,
        tags=None,
        target_date=current_time.date(),
        calendar_slots=[
            _slot(
                "Client call",
                datetime(2026, 3, 28, 10, 0),
                datetime(2026, 3, 28, 10, 30),
            ),
            _slot(
                "Next meeting",
                datetime(2026, 3, 28, 11, 0),
                datetime(2026, 3, 28, 12, 0),
            ),
        ],
        current_time=current_time,
    )

    assert placement is None


@pytest.mark.asyncio
async def test_temporal_hint_recommends_start_when_full_duration_fits_window_tail() -> None:
    service = PlacementService()
    current_time = datetime(2026, 3, 28, 9, 0)

    placement = await service.recommend_placement(
        task_title="Follow up after call",
        estimated_duration_minutes=30,
        tags=None,
        target_date=current_time.date(),
        calendar_slots=[
            _slot(
                "Client call",
                datetime(2026, 3, 28, 10, 0),
                datetime(2026, 3, 28, 10, 30),
            ),
            _slot(
                "Next meeting",
                datetime(2026, 3, 28, 11, 30),
                datetime(2026, 3, 28, 12, 0),
            ),
        ],
        current_time=current_time,
    )

    assert placement is not None
    assert placement["recommended_start_time"] == "2026-03-28T10:45:00"
    assert placement["context_hint"] == "after_meeting"
    assert placement["free_window"] == {
        "start": "2026-03-28T10:30:00",
        "end": "2026-03-28T11:30:00",
    }
    assert placement["reason"] == "15 minutes after Client call"
