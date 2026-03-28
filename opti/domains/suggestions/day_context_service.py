"""Day Context Assembly Service for Stage 13 Phase 1.

Deterministic day-context assembly that computes workload ratio, rentability status,
and free windows for day-aware suggestions and acceptance.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime, time
from typing import List, Optional

from opti.domains.calendar.models import CalendarSlot
from opti.domains.tasks.models import Task

logger = logging.getLogger(__name__)


@dataclass
class FreeWindow:
    """A free time window in the calendar."""
    start: datetime
    end: datetime
    duration_minutes: int


@dataclass
class DayContext:
    """Full day context for suggestions and accept-time recommendations."""
    target_date: date
    current_time: datetime

    # Time analysis
    total_minutes_in_day: int  # e.g. 720 (09:00-21:00)
    calendar_occupied_minutes: int
    available_free_minutes: int
    remaining_free_minutes: int  # from current_time to end of day

    # Task analysis
    pending_tasks: List[Task]
    total_pending_work_minutes: int
    high_priority_pending_count: int

    # Calendar analysis
    calendar_slots: List[CalendarSlot]
    next_event: Optional[CalendarSlot]
    free_windows: List[FreeWindow]

    # Workload assessment
    workload_ratio: float  # total_pending_work_minutes / max(available_free_minutes, 1)
    rentability_status: str  # "rentable", "tight", "overloaded"
    candidate_fits_today: bool

    # Context hints
    has_morning_free_time: bool
    has_afternoon_free_time: bool
    has_evening_free_time: bool

    # Deterministic acceptance thresholds (Stage 13 contract)
    attachment_recommendation_threshold: float = 0.80
    attachment_auto_offer_threshold: float = 0.90


class DayContextService:
    """Deterministic day context assembly service."""

    # Business hours: 09:00 - 21:00
    BUSINESS_START_HOUR = 9
    BUSINESS_END_HOUR = 21

    # Rentability thresholds
    RENTABLE_THRESHOLD = 0.90
    TIGHT_THRESHOLD = 1.20

    # Meaningful remaining time floor (minutes)
    MEANINGFUL_TODAY_FLOOR = 30

    def __init__(self):
        pass

    async def assemble_day_context(
        self,
        target_date: date,
        current_time: datetime,
        pending_tasks: List[Task],
        calendar_slots: List[CalendarSlot],
        candidate_duration_minutes: Optional[int] = None,
    ) -> DayContext:
        """
        Assemble full day context from multiple data sources.

        Args:
            target_date: Date to analyze
            current_time: Current datetime
            pending_tasks: List of pending tasks
            calendar_slots: List of calendar slots for target_date
            candidate_duration_minutes: Optional duration for candidate_fits_today check

        Returns:
            DayContext with all computed fields
        """
        try:
            # Define business hours for target date
            day_start = datetime.combine(target_date, time(self.BUSINESS_START_HOUR, 0))
            day_end = datetime.combine(target_date, time(self.BUSINESS_END_HOUR, 0))
            total_minutes_in_day = int((day_end - day_start).total_seconds() / 60)

            # Filter calendar slots to target date only
            filtered_slots = [
                slot for slot in calendar_slots
                if slot.start_time.date() == target_date or slot.end_time.date() == target_date
            ]

            # Compute calendar occupied minutes
            calendar_occupied_minutes = self._compute_calendar_occupied_minutes(
                filtered_slots, day_start, day_end
            )

            # Compute available free minutes (total - occupied)
            available_free_minutes = max(0, total_minutes_in_day - calendar_occupied_minutes)

            # Compute remaining free minutes from current_time
            remaining_free_minutes = self._compute_remaining_free_minutes(
                current_time, target_date, day_start, day_end, filtered_slots
            )

            # Task analysis
            total_pending_work_minutes = sum(
                task.estimated_duration_minutes or 0
                for task in pending_tasks
            )
            high_priority_pending_count = sum(
                1 for task in pending_tasks
                if task.priority.value in ("high", "urgent")
            )

            # Find next event
            next_event = self._find_next_event(current_time, filtered_slots)

            # Find free windows
            free_windows = self._find_free_windows(
                filtered_slots, day_start, day_end
            )

            # Compute workload ratio
            workload_ratio = self._compute_workload_ratio(
                total_pending_work_minutes, available_free_minutes
            )

            # Determine rentability status
            rentability_status = self._determine_rentability_status(workload_ratio)

            # Check if candidate fits today
            candidate_fits_today = self._check_candidate_fits_today(
                candidate_duration_minutes,
                remaining_free_minutes,
                target_date,
                current_time,
            )

            # Time-of-day availability hints
            has_morning_free_time = self._has_time_of_day_free(
                free_windows, day_start, time(12, 0)
            )
            has_afternoon_free_time = self._has_time_of_day_free(
                free_windows, datetime.combine(target_date, time(12, 0)), time(18, 0)
            )
            has_evening_free_time = self._has_time_of_day_free(
                free_windows, datetime.combine(target_date, time(18, 0)), time(21, 0)
            )

            context = DayContext(
                target_date=target_date,
                current_time=current_time,
                total_minutes_in_day=total_minutes_in_day,
                calendar_occupied_minutes=calendar_occupied_minutes,
                available_free_minutes=available_free_minutes,
                remaining_free_minutes=remaining_free_minutes,
                pending_tasks=pending_tasks,
                total_pending_work_minutes=total_pending_work_minutes,
                high_priority_pending_count=high_priority_pending_count,
                calendar_slots=filtered_slots,
                next_event=next_event,
                free_windows=free_windows,
                workload_ratio=workload_ratio,
                rentability_status=rentability_status,
                candidate_fits_today=candidate_fits_today,
                has_morning_free_time=has_morning_free_time,
                has_afternoon_free_time=has_afternoon_free_time,
                has_evening_free_time=has_evening_free_time,
            )

            logger.debug(
                "Day context assembled: date=%s workload_ratio=%.2f "
                "rentability=%s remaining_free=%d",
                target_date,
                workload_ratio,
                rentability_status,
                remaining_free_minutes,
            )

            return context

        except Exception as e:
            logger.error("Day context assembly failed: %s", e, exc_info=True)
            raise

    def _merge_overlapping_intervals(
        self,
        intervals: List[tuple[datetime, datetime]],
    ) -> List[tuple[datetime, datetime]]:
        """Merge overlapping time intervals to avoid double-counting.

        Args:
            intervals: List of (start, end) datetime tuples

        Returns:
            List of merged non-overlapping intervals, sorted by start time
        """
        if not intervals:
            return []

        # Sort by start time
        sorted_intervals = sorted(intervals, key=lambda x: x[0])
        merged = [sorted_intervals[0]]

        for current_start, current_end in sorted_intervals[1:]:
            last_start, last_end = merged[-1]

            # If current interval overlaps with last merged interval, merge them
            if current_start <= last_end:
                merged[-1] = (last_start, max(last_end, current_end))
            else:
                # No overlap, add as new interval
                merged.append((current_start, current_end))

        return merged

    def _collect_clipped_intervals(
        self,
        calendar_slots: List[CalendarSlot],
        range_start: datetime,
        range_end: datetime,
    ) -> List[tuple[datetime, datetime]]:
        """Collect calendar slot intervals clipped to a target time range."""
        intervals = []

        for slot in calendar_slots:
            if slot.end_time <= range_start or slot.start_time >= range_end:
                continue

            slot_start = max(slot.start_time, range_start)
            slot_end = min(slot.end_time, range_end)
            if slot_end > slot_start:
                intervals.append((slot_start, slot_end))

        return intervals

    def _sum_interval_minutes(self, intervals: List[tuple[datetime, datetime]]) -> int:
        """Sum interval durations in whole minutes."""
        return sum(
            int((end - start).total_seconds() / 60)
            for start, end in intervals
        )

    def _compute_calendar_occupied_minutes(
        self,
        calendar_slots: List[CalendarSlot],
        day_start: datetime,
        day_end: datetime,
    ) -> int:
        """Compute total minutes occupied by calendar slots within business hours.

        Handles overlapping events correctly by merging intervals before summing.
        """
        intervals = self._collect_clipped_intervals(calendar_slots, day_start, day_end)
        merged_intervals = self._merge_overlapping_intervals(intervals)
        return self._sum_interval_minutes(merged_intervals)

    def _compute_remaining_free_minutes(
        self,
        current_time: datetime,
        target_date: date,
        day_start: datetime,
        day_end: datetime,
        calendar_slots: List[CalendarSlot],
    ) -> int:
        """Compute remaining free minutes from current_time to end of day.

        Handles overlapping events correctly by merging intervals before summing.
        """
        # If target date is not today, return full available time
        if target_date != current_time.date():
            # For future dates, compute full day available time
            occupied = self._compute_calendar_occupied_minutes(calendar_slots, day_start, day_end)
            total = int((day_end - day_start).total_seconds() / 60)
            return max(0, total - occupied)

        # For today, compute from current_time
        effective_start = max(current_time, day_start)
        if effective_start >= day_end:
            return 0

        # Total remaining time in business hours
        total_remaining = int((day_end - effective_start).total_seconds() / 60)
        intervals = self._collect_clipped_intervals(calendar_slots, effective_start, day_end)
        merged_intervals = self._merge_overlapping_intervals(intervals)
        occupied_remaining = self._sum_interval_minutes(merged_intervals)

        return max(0, total_remaining - occupied_remaining)

    def _find_next_event(
        self,
        current_time: datetime,
        calendar_slots: List[CalendarSlot],
    ) -> Optional[CalendarSlot]:
        """Find the next calendar event after current_time."""
        upcoming_slots = [
            slot for slot in calendar_slots
            if slot.start_time > current_time
        ]

        if not upcoming_slots:
            return None

        return min(upcoming_slots, key=lambda s: s.start_time)

    def _find_free_windows(
        self,
        calendar_slots: List[CalendarSlot],
        day_start: datetime,
        day_end: datetime,
    ) -> List[FreeWindow]:
        """Find free windows in the calendar."""
        # Sort slots by start time
        sorted_slots = sorted(calendar_slots, key=lambda s: s.start_time)

        free_windows = []
        current_time = day_start

        for slot in sorted_slots:
            # Skip slots outside business hours
            if slot.end_time <= day_start or slot.start_time >= day_end:
                continue

            # Gap before this slot
            gap_start = max(current_time, day_start)
            gap_end = min(slot.start_time, day_end)

            if gap_end > gap_start:
                gap_minutes = int((gap_end - gap_start).total_seconds() / 60)
                if gap_minutes > 0:
                    free_windows.append(FreeWindow(
                        start=gap_start,
                        end=gap_end,
                        duration_minutes=gap_minutes,
                    ))

            current_time = max(current_time, slot.end_time)

        # Gap after last slot
        if current_time < day_end:
            gap_minutes = int((day_end - current_time).total_seconds() / 60)
            if gap_minutes > 0:
                free_windows.append(FreeWindow(
                    start=current_time,
                    end=day_end,
                    duration_minutes=gap_minutes,
                ))

        return free_windows

    def _compute_workload_ratio(
        self,
        total_pending_work_minutes: int,
        available_free_minutes: int,
    ) -> float:
        """Compute workload ratio: pending work / available time."""
        if available_free_minutes <= 0:
            return float('inf') if total_pending_work_minutes > 0 else 0.0

        return total_pending_work_minutes / available_free_minutes

    def _determine_rentability_status(self, workload_ratio: float) -> str:
        """Determine rentability status based on workload ratio."""
        if workload_ratio < self.RENTABLE_THRESHOLD:
            return "rentable"
        elif workload_ratio <= self.TIGHT_THRESHOLD:
            return "tight"
        else:
            return "overloaded"

    def _check_candidate_fits_today(
        self,
        candidate_duration_minutes: Optional[int],
        remaining_free_minutes: int,
        target_date: date,
        current_time: datetime,
    ) -> bool:
        """Check if a candidate task fits in remaining time today."""
        if candidate_duration_minutes is None or candidate_duration_minutes <= 0:
            return False

        # If target date is not today, assume it fits (future date)
        if target_date != current_time.date():
            return True

        # Check if remaining time is meaningful and sufficient
        if remaining_free_minutes < self.MEANINGFUL_TODAY_FLOOR:
            return False

        return candidate_duration_minutes <= remaining_free_minutes

    def _has_time_of_day_free(
        self,
        free_windows: List[FreeWindow],
        start_time: datetime,
        end_time_of_day: time,
    ) -> bool:
        """Check if there's free time in a specific time-of-day window."""
        if isinstance(start_time, datetime):
            target_date = start_time.date()
            start_dt = start_time
        else:
            # Should not happen with current usage, but handle gracefully
            return False

        end_dt = datetime.combine(target_date, end_time_of_day)

        for window in free_windows:
            # Check if window overlaps with time-of-day range
            if window.end > start_dt and window.start < end_dt:
                # Check if overlap is meaningful (at least 30 minutes)
                overlap_start = max(window.start, start_dt)
                overlap_end = min(window.end, end_dt)
                overlap_minutes = int((overlap_end - overlap_start).total_seconds() / 60)
                if overlap_minutes >= 30:
                    return True

        return False
