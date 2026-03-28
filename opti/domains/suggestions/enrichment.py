"""Task enrichment service for adaptive suggestions (Stage 11)."""

import asyncio
import json
import logging
from typing import Optional

from opti.core.llm_service import LLMService
from opti.domains.suggestions.models import TaskPriority

logger = logging.getLogger(__name__)


class TaskEnrichmentService:
    """Service for enriching task candidates with duration and tags."""

    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service

    async def estimate_duration(
        self,
        title: str,
        description: Optional[str],
        priority: TaskPriority,
        reason_summary: str,
    ) -> int:
        """
        Estimate task duration in minutes.
        
        Aggressive timeout/fallback posture: 3s LLM timeout, deterministic fallback on any failure.
        Stage 11 treats enrichment as optional metadata, not a blocking gate.
        """
        try:
            sys_prompt = (
                "You are a task duration estimator. Given a task title and description, "
                "estimate how long it will take in minutes. Return only a JSON object: "
                '{"estimated_duration_minutes": <integer>}. Rules: typical range 15-240 minutes; '
                "if uncertain, return 60; preserve input language; no explanations."
            )
            usr_prompt = (
                f"task_title: {title}\n"
                f"task_description: {description or '(none)'}\n"
                f"task_priority: {priority.value}\n"
                f"reason_summary: {reason_summary}\n\n"
                "Estimate duration in minutes as JSON."
            )

            response = await asyncio.wait_for(
                self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt),
                timeout=3.0
            )

            if not response:
                logger.info("LLM duration estimation returned None, using fallback")
                return self._fallback_duration_estimate(title, priority)

            payload = json.loads(response)
            duration = payload.get("estimated_duration_minutes")

            if not isinstance(duration, int) or not (15 <= duration <= 240):
                logger.warning(
                    "LLM duration estimation returned invalid value: %s, using fallback",
                    duration
                )
                return self._fallback_duration_estimate(title, priority)

            logger.info("LLM duration estimation: %d minutes", duration)
            return duration

        except asyncio.TimeoutError:
            logger.warning("LLM duration estimation timed out after 3s, using fallback")
            return self._fallback_duration_estimate(title, priority)
        except json.JSONDecodeError as e:
            logger.warning("LLM duration estimation returned invalid JSON: %s, using fallback", e)
            return self._fallback_duration_estimate(title, priority)
        except Exception as e:
            logger.error("LLM duration estimation failed: %s, using fallback", e, exc_info=True)
            return self._fallback_duration_estimate(title, priority)

    def _fallback_duration_estimate(self, title: str, priority: TaskPriority) -> int:
        """Deterministic fallback when LLM is unavailable."""
        title_lower = title.lower()

        # Quick tasks (15-30 min)
        quick_keywords = ['call', 'email', 'message', 'check', 'review', 'quick',
                          'позвонить', 'написать', 'проверить', 'посмотреть']
        if any(kw in title_lower for kw in quick_keywords):
            return 30

        # Long tasks (120-180 min)
        long_keywords = ['implement', 'design', 'write', 'create', 'build', 'develop',
                         'реализовать', 'разработать', 'создать', 'написать', 'спроектировать']
        if any(kw in title_lower for kw in long_keywords):
            return 120

        # Priority-based
        if priority == TaskPriority.HIGH:
            return 45  # High priority tasks tend to be shorter and focused
        if priority == TaskPriority.MEDIUM:
            return 60
        if priority == TaskPriority.LOW:
            return 90

        return 60  # Default

    async def extract_tags(self, title: str) -> list[str]:
        """
        Extract relevant tags from task title.
        
        Aggressive timeout/fallback posture: 2s LLM timeout, deterministic fallback on any failure.
        Stage 11 prefers predictable accept latency over richer-but-slower metadata.
        """
        try:
            sys_prompt = (
                "You are a task tag extractor. Given a task title, extract 1-3 relevant tags. "
                'Return only a JSON object: {"tags": ["tag1", "tag2"]}. Rules: tags should be '
                "lowercase, single words or short phrases; common categories: work, personal, shopping, "
                "health, admin, communication, learning; preserve input language; no explanations."
            )
            usr_prompt = f"task_title: {title}\n\nExtract tags as JSON."

            response = await asyncio.wait_for(
                self.llm_service.generate_suggestions_raw(sys_prompt, usr_prompt),
                timeout=2.0
            )

            if not response:
                logger.info("LLM tag extraction returned None, using fallback")
                return self._fallback_tag_extraction(title)

            payload = json.loads(response)
            tags = payload.get("tags", [])

            if not isinstance(tags, list) or not tags:
                logger.warning("LLM tag extraction returned invalid value, using fallback")
                return self._fallback_tag_extraction(title)

            # Validate and clean tags
            clean_tags = []
            for tag in tags[:3]:  # Max 3 tags
                if isinstance(tag, str) and tag.strip():
                    clean_tags.append(tag.strip().lower())

            if not clean_tags:
                logger.warning("LLM tag extraction returned no valid tags, using fallback")
                return self._fallback_tag_extraction(title)

            logger.info("LLM tag extraction: %s", clean_tags)
            return clean_tags

        except asyncio.TimeoutError:
            logger.warning("LLM tag extraction timed out after 2s, using fallback")
            return self._fallback_tag_extraction(title)
        except json.JSONDecodeError as e:
            logger.warning("LLM tag extraction returned invalid JSON: %s, using fallback", e)
            return self._fallback_tag_extraction(title)
        except Exception as e:
            logger.error("LLM tag extraction failed: %s, using fallback", e, exc_info=True)
            return self._fallback_tag_extraction(title)

    def _fallback_tag_extraction(self, title: str) -> list[str]:
        """Deterministic fallback for tag extraction."""
        title_lower = title.lower()
        tags = []

        # Category keywords (Russian + English)
        if any(kw in title_lower for kw in ['buy', 'shop', 'purchase', 'get', 'купить', 'магазин', 'приобрести']):
            tags.append('shopping')
        if any(kw in title_lower for kw in ['call', 'email', 'message', 'meet', 'позвонить', 'написать', 'встреча']):
            tags.append('communication')
        if any(kw in title_lower for kw in ['read', 'learn', 'study', 'research', 'читать', 'изучить', 'исследовать']):
            tags.append('learning')
        if any(kw in title_lower for kw in ['fix', 'repair', 'maintain', 'починить', 'исправить', 'обслуживание']):
            tags.append('maintenance')
        if any(kw in title_lower for kw in ['plan', 'organize', 'schedule', 'планировать', 'организовать', 'запланировать']):
            tags.append('planning')
        if any(kw in title_lower for kw in ['health', 'doctor', 'exercise', 'здоровье', 'врач', 'тренировка']):
            tags.append('health')
        if any(kw in title_lower for kw in ['work', 'project', 'task', 'работа', 'проект', 'задача']):
            tags.append('work')
        if any(kw in title_lower for kw in ['home', 'house', 'clean', 'дом', 'уборка', 'домашний']):
            tags.append('personal')

        # Default if no matches
        if not tags:
            tags.append('general')

        return tags[:3]  # Max 3 tags
