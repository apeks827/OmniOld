"""Grouping Service for Stage 13 Phase 4.

Deterministic grouping of task candidates for presentation and batch materialization.

Bounded behavior:
- group task candidates by attachment type (errand_batch, related_work, event_attached)
- produce bounded grouping metadata for API response
- no schema changes for parent/subtask
- no automatic bulk materialization beyond exposing grouping hints
- preserve recommendation-first posture
"""

from __future__ import annotations

import logging
from typing import Dict, List, Optional

from opti.domains.suggestions.attachment_detection_service import (
    AttachmentDetectionService,
)
from opti.domains.suggestions.models import (
    AttachmentOpportunity,
    AttachmentType,
    TaskCandidateGroup,
)

logger = logging.getLogger(__name__)


class GroupingService:
    """Deterministic grouping service for task candidates."""

    def __init__(
        self,
        attachment_detection_service: Optional[AttachmentDetectionService] = None,
    ):
        self.attachment_detection_service = (
            attachment_detection_service or AttachmentDetectionService()
        )

    async def compute_candidate_groups(
        self,
        attachment_opportunities: List[AttachmentOpportunity],
    ) -> List[TaskCandidateGroup]:
        """Compute task candidate groups from attachment opportunities.

        Grouping rules:
        1. Errand batch: all candidates with attachment_type=ERRAND_BATCH
        2. Related work: candidates with same target_task_id
        3. Event-attached: candidates with same target_task_id (event)

        Args:
            attachment_opportunities: List of attachment opportunities from Phase 2

        Returns:
            List of TaskCandidateGroup objects
        """
        groups: List[TaskCandidateGroup] = []

        errand_candidates = [
            opp.candidate_id
            for opp in attachment_opportunities
            if opp.attachment_type == AttachmentType.ERRAND_BATCH
        ]
        if len(errand_candidates) >= 2:
            groups.append(
                TaskCandidateGroup(
                    group_id="errand_batch",
                    group_type="errand_batch",
                    candidate_ids=errand_candidates,
                    group_reason=(
                        f"Detected {len(errand_candidates)} errand tasks "
                        "that can be done together"
                    ),
                )
            )
            logger.info(
                "Errand batch group created: candidate_count=%d",
                len(errand_candidates),
            )

        related_work_by_target: Dict[str, List[str]] = {}
        for opp in attachment_opportunities:
            if opp.attachment_type == AttachmentType.RELATED_WORK and opp.target_task_id:
                related_work_by_target.setdefault(opp.target_task_id, []).append(
                    opp.candidate_id
                )

        for target_task_id, candidate_ids in related_work_by_target.items():
            if len(candidate_ids) < 2:
                continue
            target_title = None
            for opp in attachment_opportunities:
                if opp.target_task_id == target_task_id:
                    target_title = opp.target_task_title
                    break

            groups.append(
                TaskCandidateGroup(
                    group_id=f"related_work_{target_task_id}",
                    group_type="related_work",
                    candidate_ids=candidate_ids,
                    group_reason=(
                        f"Related to existing task: {target_title or target_task_id}"
                    ),
                )
            )
            logger.info(
                "Related work group created: target_task_id=%s candidate_count=%d",
                target_task_id,
                len(candidate_ids),
            )

        event_attached_by_target: Dict[str, List[str]] = {}
        for opp in attachment_opportunities:
            if opp.attachment_type == AttachmentType.EVENT_ATTACHED and opp.target_task_id:
                event_attached_by_target.setdefault(opp.target_task_id, []).append(
                    opp.candidate_id
                )

        for event_id, candidate_ids in event_attached_by_target.items():
            if len(candidate_ids) < 2:
                continue
            event_title = None
            for opp in attachment_opportunities:
                if opp.target_task_id == event_id:
                    event_title = opp.target_task_title
                    break

            groups.append(
                TaskCandidateGroup(
                    group_id=f"event_attached_{event_id}",
                    group_type="event_attached",
                    candidate_ids=candidate_ids,
                    group_reason=f"Attached to event: {event_title or event_id}",
                )
            )
            logger.info(
                "Event-attached group created: event_id=%s candidate_count=%d",
                event_id,
                len(candidate_ids),
            )

        logger.info(
            "Grouping complete: total_groups=%d errand_groups=%d related=%d event=%d",
            len(groups),
            len([g for g in groups if g.group_type == "errand_batch"]),
            len([g for g in groups if g.group_type == "related_work"]),
            len([g for g in groups if g.group_type == "event_attached"]),
        )
        return groups

