"""Attachment Detection Service for Stage 13 Phase 2.

Deterministic-first heuristics to detect when a new suggestion/candidate likely belongs
with an existing pending/in-progress task or a small same-review cluster.

Bounded behavior:
- detect attachment opportunities for task candidates
- produce bounded attachment hints / grouping recommendations
- no schema changes for parent/subtask
- no automatic mutation of existing tasks
- no bulk acceptance UX (backend contract scaffolding only)
"""

from __future__ import annotations

import logging
import re
from typing import List, Optional, Set

from opti.domains.suggestions.models import AttachmentOpportunity, AttachmentType
from opti.domains.tasks.models import Task

logger = logging.getLogger(__name__)


class AttachmentDetectionService:
    """Deterministic attachment detection for task candidates."""

    # Errand detection keywords
    ERRAND_KEYWORDS = {
        "buy",
        "pick up",
        "get",
        "shop",
        "shopping",
        "store",
        "post office",
        "bank",
        "pharmacy",
        "groceries",
        "grocery",
        "mail",
        "package",
        "return",
        "exchange",
        "purchase",
    }

    # Errand tags
    ERRAND_TAGS = {"shopping", "errand", "errands", "groceries"}

    # Confidence thresholds (from Stage 13 docs)
    SURFACE_THRESHOLD = 0.80  # surface attach option at >= 0.80
    RECOMMEND_THRESHOLD = 0.90  # recommend attach by default at >= 0.90

    # Max duration for errands (minutes)
    MAX_ERRAND_DURATION = 60

    def __init__(self):
        pass

    async def detect_attachment_opportunities(
        self,
        candidates: List[dict],
        existing_tasks: List[Task],
        calendar_events: Optional[List[dict]] = None,
    ) -> List[AttachmentOpportunity]:
        """
        Detect attachment opportunities for task candidates.

        Args:
            candidates: List of task candidate dicts with 'id', 'text', 'tags',
                'estimated_duration_minutes'
            existing_tasks: List of existing pending/in-progress tasks
            calendar_events: Optional list of calendar events for event-attached
                detection

        Returns:
            List of AttachmentOpportunity objects
        """
        opportunities: List[AttachmentOpportunity] = []

        # Phase 1: Detect errands
        errand_candidates = self._detect_errands(candidates)

        # Phase 2: Detect related work (shared tags, title similarity, project reference)
        for candidate in candidates:
            candidate_id = candidate.get("id", "")
            candidate_text = candidate.get("text", "")
            candidate_tags = set(candidate.get("tags", []) or [])

            # Skip if already identified as errand
            if candidate_id in {c.candidate_id for c in errand_candidates}:
                continue

            # Check for related work with existing tasks
            related_opportunity = self._detect_related_work(
                candidate_id=candidate_id,
                candidate_text=candidate_text,
                candidate_tags=candidate_tags,
                existing_tasks=existing_tasks,
            )

            if related_opportunity:
                opportunities.append(related_opportunity)

        # Phase 3: Detect event-attached candidates (if calendar events provided)
        if calendar_events:
            for candidate in candidates:
                candidate_id = candidate.get("id", "")
                candidate_text = candidate.get("text", "")

                # Skip if already has an opportunity
                if any(opp.candidate_id == candidate_id for opp in opportunities):
                    continue

                event_opportunity = self._detect_event_attached(
                    candidate_id=candidate_id,
                    candidate_text=candidate_text,
                    calendar_events=calendar_events,
                )

                if event_opportunity:
                    opportunities.append(event_opportunity)

        # Add errand batch opportunities
        opportunities.extend(errand_candidates)

        # Filter by confidence threshold
        filtered_opportunities = [
            opp for opp in opportunities if opp.confidence >= self.SURFACE_THRESHOLD
        ]

        logger.info(
            "Attachment detection complete: %d opportunities found (%d above threshold)",
            len(opportunities),
            len(filtered_opportunities),
        )

        return filtered_opportunities

    def _detect_errands(self, candidates: List[dict]) -> List[AttachmentOpportunity]:
        """
        Detect errand candidates using deterministic heuristics.

        Errand signals:
        - keyword matching: buy, pick up, get, shop, post office, bank, pharmacy
        - tag matching: shopping, errand
        - duration check: < 60 minutes

        Returns:
            List of AttachmentOpportunity for errand batch grouping
        """
        errand_opportunities: List[AttachmentOpportunity] = []

        for candidate in candidates:
            candidate_id = candidate.get("id", "")
            candidate_text = candidate.get("text", "")
            candidate_tags = set(candidate.get("tags", []) or [])
            duration = candidate.get("estimated_duration_minutes")

            if not candidate_text:
                continue

            # Normalize text for keyword matching
            normalized_text = candidate_text.lower()

            # Check keyword match
            keyword_match = any(keyword in normalized_text for keyword in self.ERRAND_KEYWORDS)

            # Check tag match
            tag_match = bool(candidate_tags & self.ERRAND_TAGS)

            # Check duration
            duration_match = duration is not None and 0 < duration <= self.MAX_ERRAND_DURATION

            # Compute confidence
            confidence = 0.0
            signals = []

            if keyword_match:
                confidence += 0.80
                signals.append("keyword_match")

            if tag_match:
                confidence += 0.15
                signals.append("tag_match")

            if duration_match:
                confidence += 0.05
                signals.append("duration_match")

            # Require at least keyword or tag match
            if confidence >= 0.50:
                errand_opportunities.append(
                    AttachmentOpportunity(
                        candidate_id=candidate_id,
                        candidate_text=candidate_text,
                        attachment_type=AttachmentType.ERRAND_BATCH,
                        confidence=min(confidence, 1.0),
                        group_id="errand_batch",
                        group_reason="Detected as errand task",
                        reason=f"Errand signals: {', '.join(signals)}",
                    )
                )

                logger.debug(
                    "Errand detected: candidate_id=%s text=%r confidence=%.2f signals=%s",
                    candidate_id,
                    candidate_text[:50],
                    confidence,
                    signals,
                )

        return errand_opportunities

    def _detect_related_work(
        self,
        candidate_id: str,
        candidate_text: str,
        candidate_tags: Set[str],
        existing_tasks: List[Task],
    ) -> Optional[AttachmentOpportunity]:
        """
        Detect related work attachment to existing tasks.

        Related work signals:
        - shared tags (at least 2 common tags)
        - title similarity > 60% token overlap
        - same project reference (if project tags exist)

        Returns:
            AttachmentOpportunity if related work detected, None otherwise
        """
        best_match: Optional[tuple[Task, float, str]] = None

        for task in existing_tasks:
            # Only consider pending/in_progress tasks
            if task.status.value not in ("pending", "in_progress"):
                continue

            task_tags = set(task.tags or [])

            # Signal 1: Shared tags (at least 2 common tags)
            common_tags = candidate_tags & task_tags
            if len(common_tags) >= 2:
                confidence = 0.80 + (len(common_tags) - 2) * 0.05
                confidence = min(confidence, 0.95)

                if best_match is None or confidence > best_match[1]:
                    best_match = (
                        task,
                        confidence,
                        f"Shared tags: {', '.join(sorted(common_tags))}",
                    )
                continue

            # Signal 2: Title similarity > 50% token overlap (lowered threshold)
            similarity = self._calculate_token_overlap(candidate_text, task.title)
            if similarity > 0.50:
                # Scale: 0.50->0.80, 0.70->0.85, 1.0->0.95
                confidence = 0.80 + (similarity - 0.50) * 0.30
                confidence = min(confidence, 0.95)

                if best_match is None or confidence > best_match[1]:
                    best_match = (
                        task,
                        confidence,
                        f"Title similarity: {similarity:.0%}",
                    )
                continue

            # Signal 3: Same project reference (project: prefix in tags)
            candidate_projects = {tag for tag in candidate_tags if tag.startswith("project:")}
            task_projects = {tag for tag in task_tags if tag.startswith("project:")}

            if candidate_projects and task_projects:
                common_projects = candidate_projects & task_projects
                if common_projects:
                    confidence = 0.85

                    if best_match is None or confidence > best_match[1]:
                        best_match = (
                            task,
                            confidence,
                            f"Same project: {', '.join(sorted(common_projects))}",
                        )

        if best_match:
            task, confidence, reason = best_match
            return AttachmentOpportunity(
                candidate_id=candidate_id,
                candidate_text=candidate_text,
                attachment_type=AttachmentType.RELATED_WORK,
                confidence=confidence,
                target_task_id=task.id,
                target_task_title=task.title,
                reason=reason,
            )

        return None

    def _detect_event_attached(
        self,
        candidate_id: str,
        candidate_text: str,
        calendar_events: List[dict],
    ) -> Optional[AttachmentOpportunity]:
        """
        Detect event-attached candidates using temporal hint parsing.

        Reuses Stage 12 temporal hint parsing logic to match candidates
        to calendar events.

        Returns:
            AttachmentOpportunity if event match detected, None otherwise
        """
        # Parse temporal hints from candidate text
        temporal_hints = self._parse_temporal_hints(candidate_text)

        if not temporal_hints:
            return None

        # Match against calendar events
        for event in calendar_events:
            event_title = event.get("title", "").lower()
            event_id = event.get("id", "")

            # Check if any temporal hint matches event title
            for hint in temporal_hints:
                if hint in event_title or event_title in hint:
                    return AttachmentOpportunity(
                        candidate_id=candidate_id,
                        candidate_text=candidate_text,
                        attachment_type=AttachmentType.EVENT_ATTACHED,
                        confidence=0.85,
                        target_task_id=event_id,
                        target_task_title=event.get("title", ""),
                        reason=f"Temporal hint matches event: {hint}",
                    )

        return None

    def _parse_temporal_hints(self, text: str) -> List[str]:
        """
        Parse temporal hints from text (Stage 12 temporal hint parsing).

        Examples:
        - "before meeting"
        - "after standup"
        - "during lunch"

        Returns:
            List of temporal hint strings
        """
        hints = []
        normalized_text = text.lower()

        # Pattern: before/after/during <event>
        patterns = [
            r"before\s+(\w+(?:\s+\w+)?)",
            r"after\s+(\w+(?:\s+\w+)?)",
            r"during\s+(\w+(?:\s+\w+)?)",
        ]

        for pattern in patterns:
            matches = re.findall(pattern, normalized_text)
            hints.extend(matches)

        return hints

    def _calculate_token_overlap(self, text1: str, text2: str) -> float:
        """
        Calculate token overlap similarity between two texts.

        Returns:
            Similarity score between 0.0 and 1.0
        """
        tokens1 = set(self._tokenize(text1))
        tokens2 = set(self._tokenize(text2))

        if not tokens1 or not tokens2:
            return 0.0

        intersection = tokens1 & tokens2
        union = tokens1 | tokens2

        return len(intersection) / len(union) if union else 0.0

    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into normalized words."""
        normalized = text.lower()
        normalized = re.sub(r"[^\w\s]", " ", normalized)
        tokens = normalized.split()
        return [t for t in tokens if len(t) > 2]

    def should_recommend_attach(self, opportunity: AttachmentOpportunity) -> bool:
        """
        Determine if attachment should be recommended by default.

        Recommendation threshold: >= 0.90 confidence
        """
        return opportunity.confidence >= self.RECOMMEND_THRESHOLD

    def should_surface_attach(self, opportunity: AttachmentOpportunity) -> bool:
        """
        Determine if attachment option should be surfaced to user.

        Surface threshold: >= 0.80 confidence
        """
        return opportunity.confidence >= self.SURFACE_THRESHOLD
