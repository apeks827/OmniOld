"""Suggestion agent for generating smart recommendations."""
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from .llm_client import LLMClient, LLMMessage, LLMClientError
from .prompts import build_system_prompt, build_context_prompt
from ..domain.tasks.models import Task
from ..domain.tasks.service import TaskService
from ..domain.calendar.models import CalendarSlot
from ..domain.calendar.service import CalendarSlotService
from ..domain.suggestions.models import Suggestion, SuggestionCreate
from ..domain.suggestions.service import SuggestionService
from ..shared.logging import get_logger
from ..shared.config import get_config

logger = get_logger(__name__)


class SuggestionAgent:
    """Agent for generating smart suggestions based on tasks and calendar."""
    
    def __init__(
        self,
        llm_client: LLMClient,
        task_service: TaskService,
        calendar_service: CalendarSlotService,
        suggestion_service: SuggestionService,
    ):
        self.llm_client = llm_client
        self.task_service = task_service
        self.calendar_service = calendar_service
        self.suggestion_service = suggestion_service
    
    async def generate_suggestions(
        self,
        user_id: str,
        max_suggestions: int = 3,
        language: Optional[str] = None,
    ) -> List[Suggestion]:
        """
        Generate suggestions for a user based on their tasks and calendar.
        
        Args:
            user_id: User ID to generate suggestions for
            max_suggestions: Maximum number of suggestions to generate
            language: Language for prompts (defaults to config)
            
        Returns:
            List of created suggestions
        """
        if language is None:
            language = get_config().localization.default_language
        
        logger.info(f"Generating suggestions for user {user_id}")
        
        # Gather context
        context = await self._gather_context(user_id)
        
        if not context["tasks"] and not context["calendar_slots"]:
            logger.info(f"No context available for user {user_id}, skipping suggestions")
            return []
        
        # Generate suggestions via LLM
        try:
            raw_suggestions = await self._call_llm(context, language)
        except LLMClientError as e:
            logger.error(f"LLM call failed: {e}")
            return []
        
        # Validate and create suggestions
        suggestions = []
        for raw_suggestion in raw_suggestions[:max_suggestions]:
            try:
                suggestion = await self._create_suggestion_from_raw(
                    user_id=user_id,
                    raw_suggestion=raw_suggestion,
                    context=context,
                )
                if suggestion:
                    suggestions.append(suggestion)
            except Exception as e:
                logger.error(f"Failed to create suggestion: {e}", exc_info=True)
                continue
        
        logger.info(f"Generated {len(suggestions)} suggestions for user {user_id}")
        return suggestions
    
    async def _gather_context(self, user_id: str) -> Dict[str, Any]:
        """Gather current context: tasks and calendar."""
        now = datetime.now(timezone.utc)
        
        # Get active tasks
        tasks = await self.task_service.list_tasks(
            user_id=user_id,
            status=None,  # All statuses except completed
            limit=50,
        )
        
        # Filter out completed/cancelled
        active_tasks = [
            t for t in tasks
            if t.status not in ["completed", "cancelled"]
        ]
        
        # Get upcoming calendar slots (next 7 days)
        end_time = now + timedelta(days=7)
        calendar_slots = await self.calendar_service.list_slots(
            user_id=user_id,
            start_time=now,
            end_time=end_time,
            limit=50,
        )
        
        return {
            "current_time": now,
            "tasks": active_tasks,
            "calendar_slots": calendar_slots,
        }
    
    async def _call_llm(
        self,
        context: Dict[str, Any],
        language: str,
    ) -> List[Dict[str, Any]]:
        """Call LLM to generate suggestions."""
        system_prompt = build_system_prompt(language)
        context_prompt = build_context_prompt(
            tasks=context["tasks"],
            calendar_slots=context["calendar_slots"],
            current_time=context["current_time"],
            language=language,
        )
        
        messages = [
            LLMMessage(role="system", content=system_prompt),
            LLMMessage(role="user", content=context_prompt),
        ]
        
        logger.debug(f"Calling LLM with {len(context['tasks'])} tasks and {len(context['calendar_slots'])} slots")
        
        response_data = await self.llm_client.complete_json(
            messages=messages,
            temperature=0.7,
            max_tokens=2000,
        )
        
        # Response should be a list of suggestions
        if isinstance(response_data, list):
            return response_data
        elif isinstance(response_data, dict) and "suggestions" in response_data:
            return response_data["suggestions"]
        else:
            logger.warning(f"Unexpected LLM response format: {response_data}")
            return []
    
    async def _create_suggestion_from_raw(
        self,
        user_id: str,
        raw_suggestion: Dict[str, Any],
        context: Dict[str, Any],
    ) -> Optional[Suggestion]:
        """Create a Suggestion from raw LLM output."""
        suggestion_type = raw_suggestion.get("suggestion_type")
        reasoning = raw_suggestion.get("reasoning", "")
        confidence = raw_suggestion.get("confidence", 0.5)
        suggested_action = raw_suggestion.get("suggested_action", {})
        
        if not suggestion_type or not reasoning:
            logger.warning(f"Invalid suggestion format: {raw_suggestion}")
            return None
        
        # Validate confidence
        if not (0.0 <= confidence <= 1.0):
            confidence = max(0.0, min(1.0, confidence))
        
        # Build trigger context
        trigger_context = {
            "suggestion_type": suggestion_type,
            "generated_at": context["current_time"].isoformat(),
            "tasks_count": len(context["tasks"]),
            "slots_count": len(context["calendar_slots"]),
        }
        
        # Determine expiration (suggestions expire in 24 hours by default)
        expires_at = context["current_time"] + timedelta(hours=24)
        
        # Separate task and slot suggestions
        suggested_task = None
        suggested_slot = None
        
        if suggestion_type in ["schedule_task", "create_task", "change_priority"]:
            suggested_task = suggested_action
        elif suggestion_type in ["optimize_schedule"]:
            suggested_slot = suggested_action
        
        suggestion_data = SuggestionCreate(
            trigger_context=trigger_context,
            suggested_task=suggested_task,
            suggested_slot=suggested_slot,
            reasoning=reasoning,
            confidence=confidence,
            expires_at=expires_at,
            metadata={"suggestion_type": suggestion_type},
        )
        
        return await self.suggestion_service.create_suggestion(
            user_id=user_id,
            suggestion_data=suggestion_data,
        )
