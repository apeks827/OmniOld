"""Day-Aware Acceptance Service for Stage 13 Phase 3.

Computes bounded acceptance recommendations based on DayContext and attachment opportunities.
"""

from __future__ import annotations

import logging
from datetime import date, datetime
from typing import List, Optional

from opti.domains.calendar.models import CalendarSlot
from opti.domains.suggestions.attachment_detection_service import AttachmentDetectionService
from opti.domains.suggestions.day_context_service import DayContextService
from opti.domains.suggestions.models import (
    AttachmentOpportunity,
    DayContextWarning,
    MaterializationOption,
)
from opti.domains.tasks.models import Task

logger = logging.getLogger(__name__)


class DayAwareAcceptanceService:
    """Compute day-aware acceptance recommendations for task candidates."""

    def __init__(
        self,
        day_context_service: Optional[DayContextService] = None,
        attachment_detection_service: Optional[AttachmentDetectionService] = None,
    ):
        self.day_context_service = day_context_service or DayContextService()
        self.attachment_detection_service = (
            attachment_detection_service or AttachmentDetectionService()
        )

    async def compute_acceptance_recommendation(
        self,
        candidate_id: str,
        candidate_text: str,
        candidate_duration_minutes: Optional[int],
        candidate_tags: Optional[List[str]],
        target_date: Optional[date] = None,
        current_time: Optional[datetime] = None,
        pending_tasks: Optional[List[Task]] = None,
        calendar_slots: Optional[List[CalendarSlot]] = None,
    ) -> tuple[
        Optional[MaterializationOption],
        List[AttachmentOpportunity],
        Optional[DayContextWarning],
    ]:
        """
        Compute day-aware acceptance recommendation for a task candidate.

        Args:
            candidate_id: Task candidate ID
            candidate_text: Task candidate text
            candidate_duration_minutes: Estimated duration in minutes
            candidate_tags: Task candidate tags
            target_date: Target date for acceptance (defaults to today)
            current_time: Current datetime (defaults to now)
            pending_tasks: List of pending tasks (defaults to empty)
            calendar_slots: List of calendar slots (defaults to empty)

        Returns:
            Tuple of (recommended_option, attachment_opportunities, day_context_warning)
        """
        # Default values
        if target_date is None:
            target_date = datetime.now().date()
        if current_time is None:
            current_time = datetime.now()
        if pending_tasks is None:
            pending_tasks = []
        if calendar_slots is None:
            calendar_slots = []

        try:
            # Assemble day context
            day_context = await self.day_context_service.assemble_day_context(
                target_date=target_date,
                current_time=current_time,
                pending_tasks=pending_tasks,
                calendar_slots=calendar_slots,
                candidate_duration_minutes=candidate_duration_minutes,
            )

            # Detect attachment opportunities
            candidate_dict = {
                "id": candidate_id,
                "text": candidate_text,
                "tags": candidate_tags or [],
                "estimated_duration_minutes": candidate_duration_minutes,
            }
            attachment_opportunities = (
                await self.attachment_detection_service.detect_attachment_opportunities(
                    candidates=[candidate_dict],
                    existing_tasks=pending_tasks,
                    calendar_events=None,  # Stage 13 MVP: no event-attached detection yet
                )
            )

            # Compute recommended option
            recommended_option = self._compute_recommended_option(
                day_context=day_context,
                attachment_opportunities=attachment_opportunities,
                target_date=target_date,
                current_time=current_time,
            )

            # Compute day context warning
            day_context_warning = self._compute_day_context_warning(
                day_context=day_context,
                recommended_option=recommended_option,
            )

            logger.info(
                "Day-aware acceptance recommendation computed: candidate_id=%s "
                "recommended_option=%s rentability=%s candidate_fits_today=%s "
                "attachment_count=%d",
                candidate_id,
                recommended_option.value if recommended_option else None,
                day_context.rentability_status,
                day_context.candidate_fits_today,
                len(attachment_opportunities),
            )

            return recommended_option, attachment_opportunities, day_context_warning

        except Exception as e:
            logger.warning(
                "Day-aware acceptance recommendation failed: candidate_id=%s error=%s (fail-open)",
                candidate_id,
                e,
                exc_info=True,
            )
            # Fail-open: return safe defaults
            return MaterializationOption.CREATE_TODAY, [], None

    def _compute_recommended_option(
        self,
        day_context,
        attachment_opportunities: List[AttachmentOpportunity],
        target_date: date,
        current_time: datetime,
    ) -> MaterializationOption:
        """
        Compute recommended materialization option based on day context
        and attachment opportunities.

        Rules (from Stage 13 docs):
        1. `create_today` is recommended when:
           - rentability_status == "rentable", and
           - candidate_fits_today is True
        2. `create_tomorrow` is recommended when:
           - rentability_status == "overloaded", or
           - candidate_fits_today is False, or
           - remaining_free_minutes < meaningful_today_floor (30 minutes)
        3. `attach_to_task` is recommended when:
           - attachment confidence >= 0.90 (auto-offer threshold)

        Priority: attach_to_task > create_tomorrow > create_today
        """
        # Rule 3: Recommend attach_to_task if high-confidence opportunity exists
        high_confidence_attachments = [
            opp for opp in attachment_opportunities if opp.confidence >= 0.90
        ]
        if high_confidence_attachments:
            logger.debug(
                "Recommending attach_to_task: high-confidence attachment "
                "detected (confidence=%.2f)",
                high_confidence_attachments[0].confidence,
            )
            return MaterializationOption.ATTACH_TO_TASK

        # Rule 2: Recommend create_tomorrow if overloaded or doesn't fit today
        if day_context.rentability_status == "overloaded":
            logger.debug(
                "Recommending create_tomorrow: day is overloaded (ratio=%.2f)",
                day_context.workload_ratio,
            )
            return MaterializationOption.CREATE_TOMORROW

        if not day_context.candidate_fits_today:
            logger.debug(
                "Recommending create_tomorrow: candidate does not fit today (remaining=%d minutes)",
                day_context.remaining_free_minutes,
            )
            return MaterializationOption.CREATE_TOMORROW

        if day_context.remaining_free_minutes < 30:
            logger.debug(
                "Recommending create_tomorrow: remaining time below meaningful "
                "floor (remaining=%d minutes)",
                day_context.remaining_free_minutes,
            )
            return MaterializationOption.CREATE_TOMORROW

        # Rule 1: Recommend create_today if rentable and fits
        if day_context.rentability_status == "rentable" and day_context.candidate_fits_today:
            logger.debug("Recommending create_today: day is rentable and candidate fits")
            return MaterializationOption.CREATE_TODAY

        # Default: create_today (always available as override)
        logger.debug("Recommending create_today: default fallback")
        return MaterializationOption.CREATE_TODAY

    def _compute_day_context_warning(
        self,
        day_context,
        recommended_option: Optional[MaterializationOption],
    ) -> Optional[DayContextWarning]:
        """
        Compute day context warning if recommendation differs from create_today.

        Returns:
            DayContextWarning if warning should be shown, None otherwise
        """
        if recommended_option == MaterializationOption.CREATE_TODAY:
            return None

        if recommended_option == MaterializationOption.CREATE_TOMORROW:
            if day_context.rentability_status == "overloaded":
                return DayContextWarning(
                    detected=True,
                    reason=f"Day is overloaded (workload ratio: {day_context.workload_ratio:.2f})",
                    suggestion="Consider creating this task for tomorrow",
                )
            if not day_context.candidate_fits_today:
                return DayContextWarning(
                    detected=True,
                    reason=(
                        f"Task does not fit in remaining time today "
                        f"({day_context.remaining_free_minutes} minutes remaining)"
                    ),
                    suggestion="Consider creating this task for tomorrow",
                )
            if day_context.remaining_free_minutes < 30:
                return DayContextWarning(
                    detected=True,
                    reason=(
                        f"Remaining time is below meaningful threshold "
                        f"({day_context.remaining_free_minutes} minutes)"
                    ),
                    suggestion="Consider creating this task for tomorrow",
                )

        if recommended_option == MaterializationOption.ATTACH_TO_TASK:
            return DayContextWarning(
                detected=True,
                reason="High-confidence attachment opportunity detected",
                suggestion="Consider attaching this to an existing task",
            )

        return None
