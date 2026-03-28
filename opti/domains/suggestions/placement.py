"""Placement recommendation service for Stage 12 Phase 3.

Deterministic placement logic that recommends start times for accepted tasks
based on calendar context, temporal hints, and rentability checks.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, List, Optional

from opti.domains.calendar.models import CalendarSlot

logger = logging.getLogger(__name__)


@dataclass
class TemporalHint:
    """Parsed temporal hint from task title."""
    hint_type: str  # "after_event", "before_event", "morning", "evening", "afternoon"
    event_keyword: Optional[str] = None  # e.g., "call", "lunch", "meeting"


@dataclass
class FreeWindow:
    """A free time window in the calendar."""
    start: datetime
    end: datetime
    duration_minutes: int


@dataclass
class RentabilityCheck:
    """Result of rentability analysis."""
    is_rentable: bool
    confidence_penalty: Optional[str] = None  # "low" if not rentable
    reason: Optional[str] = None


class PlacementService:
    """Deterministic placement recommendation service."""

    def __init__(self):
        pass

    async def recommend_placement(
        self,
        task_title: str,
        estimated_duration_minutes: Optional[int],
        tags: Optional[List[str]],
        target_date: date,
        calendar_slots: List[CalendarSlot],
        current_time: datetime,
    ) -> Optional[Dict[str, Any]]:
        """
        Compute placement recommendation for a task.

        Returns placement_json dict or None if placement cannot be computed.

        Schema:
        {
            "recommended_start_time": "2026-03-28T14:00:00Z",
            "confidence": "high" | "medium" | "low",
            "reason": "string (max 200 chars)",
            "context_hint": "after_meeting" | "morning_block" | "evening_slot" | null,
            "free_window": {
                "start": "2026-03-28T14:00:00Z",
                "end": "2026-03-28T16:00:00Z"
            } (optional)
        }
        """
        # Fail-open: if no duration, cannot compute placement
        if estimated_duration_minutes is None or estimated_duration_minutes <= 0:
            logger.debug("Placement skipped: no valid duration. task_title=%r", task_title)
            return None

        try:
            # 1. Parse temporal hints from title
            temporal_hint = self._parse_temporal_hints(task_title)

            # 2. Find free windows
            free_windows = self._find_free_windows(
                calendar_slots=calendar_slots,
                duration_minutes=estimated_duration_minutes,
                target_date=target_date,
            )

            # 3. Check rentability
            rentability = self._check_rentability(
                target_date=target_date,
                current_time=current_time,
                free_windows=free_windows,
                duration_minutes=estimated_duration_minutes,
            )

            # 4. Compute placement based on temporal hint or default heuristic
            if temporal_hint:
                placement = self._place_with_temporal_hint(
                    temporal_hint=temporal_hint,
                    calendar_slots=calendar_slots,
                    free_windows=free_windows,
                    duration_minutes=estimated_duration_minutes,
                    target_date=target_date,
                    current_time=current_time,
                )
            else:
                placement = self._place_with_default_heuristic(
                    tags=tags,
                    free_windows=free_windows,
                    duration_minutes=estimated_duration_minutes,
                    target_date=target_date,
                    current_time=current_time,
                )

            # 5. Apply rentability penalty if needed
            if not rentability.is_rentable and placement:
                placement["confidence"] = "low"
                placement["reason"] = rentability.reason or placement["reason"]

            logger.debug(
                "Placement computed: task_title=%r recommended_start=%s confidence=%s",
                task_title,
                placement.get("recommended_start_time") if placement else None,
                placement.get("confidence") if placement else None,
            )

            return placement

        except Exception as e:
            logger.warning("Placement computation failed: %s (fail-open)", e, exc_info=True)
            return None

    def _parse_temporal_hints(self, title: str) -> Optional[TemporalHint]:
        """Parse temporal hints from task title."""
        title_lower = title.lower()

        # "after X" patterns
        after_patterns = [
            (r"after\s+(call|meeting|lunch|breakfast|dinner)", "after_event"),
            (r"после\s+(звонка|встречи|обеда|завтрака|ужина)", "after_event"),
        ]
        for pattern, hint_type in after_patterns:
            match = re.search(pattern, title_lower)
            if match:
                return TemporalHint(hint_type=hint_type, event_keyword=match.group(1))

        # "before X" patterns
        before_patterns = [
            (r"before\s+(call|meeting|lunch|breakfast|dinner)", "before_event"),
            (r"до\s+(звонка|встречи|обеда|завтрака|ужина)", "before_event"),
        ]
        for pattern, hint_type in before_patterns:
            match = re.search(pattern, title_lower)
            if match:
                return TemporalHint(hint_type=hint_type, event_keyword=match.group(1))

        # Time-of-day patterns
        if re.search(r"\bmorning\b|\bутр", title_lower):
            return TemporalHint(hint_type="morning")
        if re.search(r"\bevening\b|\bвечер", title_lower):
            return TemporalHint(hint_type="evening")
        if re.search(r"\bafternoon\b|\bдн[её]м", title_lower):
            return TemporalHint(hint_type="afternoon")

        return None

    def _find_free_windows(
        self,
        calendar_slots: List[CalendarSlot],
        duration_minutes: int,
        target_date: date,
    ) -> List[FreeWindow]:
        """Find free windows in the calendar that can fit the task."""
        # Define business hours: 09:00 - 21:00
        day_start = datetime.combine(target_date, time(9, 0))
        day_end = datetime.combine(target_date, time(21, 0))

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
                if gap_minutes >= duration_minutes:
                    free_windows.append(FreeWindow(
                        start=gap_start,
                        end=gap_end,
                        duration_minutes=gap_minutes,
                    ))

            current_time = max(current_time, slot.end_time)

        # Gap after last slot
        if current_time < day_end:
            gap_minutes = int((day_end - current_time).total_seconds() / 60)
            if gap_minutes >= duration_minutes:
                free_windows.append(FreeWindow(
                    start=current_time,
                    end=day_end,
                    duration_minutes=gap_minutes,
                ))

        return free_windows

    def _check_rentability(
        self,
        target_date: date,
        current_time: datetime,
        free_windows: List[FreeWindow],
        duration_minutes: int,
    ) -> RentabilityCheck:
        """Check if placement is rentable (makes sense given time constraints)."""
        # If target date is today and current time > 18:00, low confidence
        if target_date == current_time.date() and current_time.hour >= 18:
            return RentabilityCheck(
                is_rentable=False,
                confidence_penalty="low",
                reason="Late in day, consider tomorrow",
            )

        # If no free windows, low confidence
        if not free_windows:
            return RentabilityCheck(
                is_rentable=False,
                confidence_penalty="low",
                reason="No free windows available today",
            )

        # If target date is today, check remaining free time
        if target_date == current_time.date():
            remaining_minutes = sum(
                int((w.end - max(w.start, current_time)).total_seconds() / 60)
                for w in free_windows
                if w.end > current_time
            )
            if remaining_minutes < duration_minutes:
                return RentabilityCheck(
                    is_rentable=False,
                    confidence_penalty="low",
                    reason="Insufficient free time remaining today",
                )

        return RentabilityCheck(is_rentable=True)

    def _place_with_temporal_hint(
        self,
        temporal_hint: TemporalHint,
        calendar_slots: List[CalendarSlot],
        free_windows: List[FreeWindow],
        duration_minutes: int,
        target_date: date,
        current_time: datetime,
    ) -> Optional[Dict[str, Any]]:
        """Place task based on temporal hint."""
        if temporal_hint.hint_type == "after_event" and temporal_hint.event_keyword:
            # Find matching calendar event
            matching_slot = self._find_event_by_keyword(
                calendar_slots, temporal_hint.event_keyword
            )
            if matching_slot:
                # Place 15 minutes after event end
                recommended_start = matching_slot.end_time + timedelta(minutes=15)

                # Check if this time falls in a free window with enough remaining time
                matching_window = self._find_window_containing(
                    free_windows, recommended_start, duration_minutes
                )

                if matching_window:
                    return {
                        "recommended_start_time": recommended_start.isoformat(),
                        "confidence": "high",
                        "reason": f"15 minutes after {matching_slot.title}",
                        "context_hint": "after_meeting",
                        "free_window": {
                            "start": matching_window.start.isoformat(),
                            "end": matching_window.end.isoformat(),
                        },
                    }

        if temporal_hint.hint_type == "before_event" and temporal_hint.event_keyword:
            # Find matching calendar event
            matching_slot = self._find_event_by_keyword(
                calendar_slots, temporal_hint.event_keyword
            )
            if matching_slot:
                # Place 30 minutes before event start
                recommended_start = matching_slot.start_time - timedelta(
                    minutes=duration_minutes + 30
                )

                # Check if this time falls in a free window with enough remaining time
                matching_window = self._find_window_containing(
                    free_windows, recommended_start, duration_minutes
                )

                if matching_window:
                    return {
                        "recommended_start_time": recommended_start.isoformat(),
                        "confidence": "high",
                        "reason": f"30 minutes before {matching_slot.title}",
                        "context_hint": "before_meeting",
                        "free_window": {
                            "start": matching_window.start.isoformat(),
                            "end": matching_window.end.isoformat(),
                        },
                    }

        if temporal_hint.hint_type == "morning":
            # Place at 09:00 if free
            morning_start = datetime.combine(target_date, time(9, 0))
            if target_date == current_time.date() and current_time > morning_start:
                morning_start = current_time + timedelta(minutes=15)

            matching_window = self._find_window_containing(
                free_windows, morning_start, duration_minutes
            )
            if matching_window:
                return {
                    "recommended_start_time": morning_start.isoformat(),
                    "confidence": "medium",
                    "reason": "Morning time slot",
                    "context_hint": "morning_block",
                    "free_window": {
                        "start": matching_window.start.isoformat(),
                        "end": matching_window.end.isoformat(),
                    },
                }

        if temporal_hint.hint_type == "evening":
            # Place at 18:00 if free
            evening_start = datetime.combine(target_date, time(18, 0))
            if target_date == current_time.date() and current_time > evening_start:
                evening_start = current_time + timedelta(minutes=15)

            matching_window = self._find_window_containing(
                free_windows, evening_start, duration_minutes
            )
            if matching_window:
                return {
                    "recommended_start_time": evening_start.isoformat(),
                    "confidence": "medium",
                    "reason": "Evening time slot",
                    "context_hint": "evening_slot",
                    "free_window": {
                        "start": matching_window.start.isoformat(),
                        "end": matching_window.end.isoformat(),
                    },
                }

        if temporal_hint.hint_type == "afternoon":
            # Place at 14:00 if free
            afternoon_start = datetime.combine(target_date, time(14, 0))
            if target_date == current_time.date() and current_time > afternoon_start:
                afternoon_start = current_time + timedelta(minutes=15)

            matching_window = self._find_window_containing(
                free_windows, afternoon_start, duration_minutes
            )
            if matching_window:
                return {
                    "recommended_start_time": afternoon_start.isoformat(),
                    "confidence": "medium",
                    "reason": "Afternoon time slot",
                    "context_hint": "afternoon_block",
                    "free_window": {
                        "start": matching_window.start.isoformat(),
                        "end": matching_window.end.isoformat(),
                    },
                }

        # Temporal hint was parsed but could not be satisfied safely in the current calendar state.
        # Phase 3 keeps this conservative and returns no recommendation instead of silently
        # discarding the hint and falling back to the default heuristic.
        return None

    def _place_with_default_heuristic(
        self,
        tags: Optional[List[str]],
        free_windows: List[FreeWindow],
        duration_minutes: int,
        target_date: date,
        current_time: datetime,
    ) -> Optional[Dict[str, Any]]:
        """Place task using default heuristic based on tags."""
        if not free_windows:
            return None

        # Filter windows that are available (either start in future OR overlap with current time)
        available_windows = free_windows
        if target_date == current_time.date():
            available_windows = [w for w in free_windows if w.end > current_time]
            if not available_windows:
                return None

        # Tag-based time preferences
        tags_lower = [t.lower() for t in (tags or [])]

        # Morning tasks (09:00-12:00): focus, deep-work
        if any(tag in tags_lower for tag in ["focus", "deep-work", "deep_work"]):
            morning_window = self._find_window_in_range(
                available_windows, target_date, time(9, 0), time(12, 0)
            )
            if morning_window:
                return {
                    "recommended_start_time": morning_window.start.isoformat(),
                    "confidence": "medium",
                    "reason": "Morning slot for focused work",
                    "context_hint": "morning_block",
                    "free_window": {
                        "start": morning_window.start.isoformat(),
                        "end": morning_window.end.isoformat(),
                    },
                }

        # Afternoon tasks (14:00-17:00): admin, calls
        if any(tag in tags_lower for tag in ["admin", "calls", "meeting"]):
            afternoon_window = self._find_window_in_range(
                available_windows, target_date, time(14, 0), time(17, 0)
            )
            if afternoon_window:
                return {
                    "recommended_start_time": afternoon_window.start.isoformat(),
                    "confidence": "medium",
                    "reason": "Afternoon slot for administrative work",
                    "context_hint": "afternoon_block",
                    "free_window": {
                        "start": afternoon_window.start.isoformat(),
                        "end": afternoon_window.end.isoformat(),
                    },
                }

        # Evening tasks (18:00-21:00): personal, home
        if any(tag in tags_lower for tag in ["personal", "home", "evening"]):
            evening_window = self._find_window_in_range(
                available_windows, target_date, time(18, 0), time(21, 0)
            )
            if evening_window:
                return {
                    "recommended_start_time": evening_window.start.isoformat(),
                    "confidence": "medium",
                    "reason": "Evening slot for personal tasks",
                    "context_hint": "evening_slot",
                    "free_window": {
                        "start": evening_window.start.isoformat(),
                        "end": evening_window.end.isoformat(),
                    },
                }

        # Default: first available free window that can fully fit the task duration
        for window in available_windows:
            recommended_start = window.start

            # If target_date is today and window started in the past, adjust start to current_time
            if target_date == current_time.date() and window.start < current_time:
                recommended_start = current_time

            # Ensure the adjusted start still leaves enough time for the full task duration
            remaining_minutes = int((window.end - recommended_start).total_seconds() / 60)
            if remaining_minutes >= duration_minutes:
                return {
                    "recommended_start_time": recommended_start.isoformat(),
                    "confidence": "medium",
                    "reason": "First available free window",
                    "context_hint": None,
                    "free_window": {
                        "start": window.start.isoformat(),
                        "end": window.end.isoformat(),
                    },
                }

        return None

    def _find_event_by_keyword(
        self, calendar_slots: List[CalendarSlot], keyword: str
    ) -> Optional[CalendarSlot]:
        """Find calendar event containing keyword in title."""
        keyword_lower = keyword.lower()
        for slot in calendar_slots:
            if keyword_lower in slot.title.lower():
                return slot
        return None

    def _find_window_containing(
        self, free_windows: List[FreeWindow], target_time: datetime, duration_minutes: int
    ) -> Optional[FreeWindow]:
        """Find free window that contains the target time AND has enough remaining time for the full duration."""
        for window in free_windows:
            if window.start <= target_time < window.end:
                # Check if there's enough time remaining in the window for the full task duration
                remaining_minutes = int((window.end - target_time).total_seconds() / 60)
                if remaining_minutes >= duration_minutes:
                    return window
        return None

    def _find_window_in_range(
        self,
        free_windows: List[FreeWindow],
        target_date: date,
        start_time: time,
        end_time: time,
    ) -> Optional[FreeWindow]:
        """Find first free window that overlaps with the given time range."""
        range_start = datetime.combine(target_date, start_time)
        range_end = datetime.combine(target_date, end_time)

        for window in free_windows:
            # Check if window overlaps with range
            if window.start < range_end and window.end > range_start:
                # Return window with start adjusted to be within range
                adjusted_start = max(window.start, range_start)
                return FreeWindow(
                    start=adjusted_start,
                    end=window.end,
                    duration_minutes=window.duration_minutes,
                )

        return None
