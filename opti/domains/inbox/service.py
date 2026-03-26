"""Inbox service (business rules only)."""

from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from pydantic import ValidationError as PydanticValidationError

from opti.domains.inbox.models import InboxItem, InboxItemStatus
from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.schemas import EnrichedTaskDraft
from opti.domains.tasks.models import Task, TaskPriority
from opti.core.errors import ValidationError
from opti.core.llm_service import LLMService
import json

logger = logging.getLogger(__name__)


class InboxService:
    """Service for inbox business logic."""

    def __init__(self, repository: InboxRepository, llm_service: LLMService = None) -> None:
        self.repository = repository
        self.llm_service = llm_service or LLMService()
        self.auto_materialize_counter = 0

    async def capture(
        self,
        text: str,
        source: str = "web_ui_capture"
    ) -> InboxItem:
        """Capture a new inbox item."""
        if not text or not text.strip():
            raise ValidationError("Inbox text cannot be empty.")
            
        return await self.repository.create_item(
            text=text,
            source=source
        )

    async def get_item(self, item_id: str) -> InboxItem:
        """Get an inbox item by its ID."""
        return await self.repository.get_item_by_id(item_id)

    async def enrich_item(self, item_id: str) -> InboxItem:
        """
        Enrich an inbox item with structured data.
        
        Transitions status: captured -> enriching -> enriched (or failed).
        """
        # Get the item
        item = await self.get_item(item_id)
        
        # Check current status
        if item.status not in [InboxItemStatus.CAPTURED, InboxItemStatus.FAILED]:
             logger.warning(f"Item {item_id} not in capturable state (status: {item.status}). Skipping enrichment.")
             return item
             
        # Transition to enriching
        await self.repository.update_item(item_id, status=InboxItemStatus.ENRICHING.value)
        
        try:
            # Deterministic extraction logic (for fallback)
            deterministic_draft = self._extract_deterministic(item.text)
            
            # Bounded LLM extraction with confidence
            enriched_draft_dict = await self.llm_service.extract_task_draft_with_confidence(item.text)
            
            # --- Start of Phase 7b: Gating Logic ---
            if enriched_draft_dict:
                try:
                    # Validate against strict schema
                    enriched_draft = EnrichedTaskDraft.model_validate(enriched_draft_dict)
                    
                    # Store validated, enriched JSON
                    await self.repository.update_item(
                        item_id, 
                        status=InboxItemStatus.ENRICHED.value,
                        task_draft_json=enriched_draft.model_dump_json()
                    )
                    
                    # High-confidence: auto-materialize
                    if enriched_draft.confidence.can_auto_materialize:
                        self.auto_materialize_counter += 1
                        logger.info(
                            f"Auto-materializing item {item_id} due to high confidence.",
                            extra={
                                "event": "auto_materialize_triggered",
                                "item_id": item_id,
                                "confidence_score": enriched_draft.confidence.score,
                                "routing_decision": "auto_materialize"
                            }
                        )
                        await self.materialize_item(item_id, is_auto_materialization=True)
                    else:
                        logger.info(f"Item {item_id} enriched, requires manual review (confidence: {enriched_draft.confidence.score}).")

                    return await self.get_item(item_id)

                except PydanticValidationError as e:
                    logger.warning(f"LLM output validation failed for item {item_id}: {e}")
                    # Fallback to deterministic on validation failure
                    await self.repository.update_item(
                        item_id,
                        status=InboxItemStatus.ENRICHED.value,
                        task_draft_json=json.dumps({"task": deterministic_draft, "confidence": {"score": 0.1, "can_auto_materialize": False, "reason": "LLM output invalid"}})
                    )
            else:
                # LLM failed, fallback to deterministic
                logger.info(f"LLM enrichment failed for item {item_id}, using deterministic fallback.")
                await self.repository.update_item(
                    item_id,
                    status=InboxItemStatus.ENRICHED.value,
                    task_draft_json=json.dumps({"task": deterministic_draft, "confidence": {"score": 0.0, "can_auto_materialize": False, "reason": "LLM failed"}})
                )
            # --- End of Phase 7b: Gating Logic ---
            
            return await self.get_item(item_id)
        except Exception as e:
            # Handle failures gracefully
            logger.error(f"Error enriching item {item_id}: {e}", exc_info=True)
            await self.repository.update_item(item_id, status=InboxItemStatus.FAILED.value)
            return await self.get_item(item_id)

    def _extract_deterministic(self, text: str) -> dict:
        """Extract information using simple rules."""
        draft = {
            "title": text.strip(),
            "description": None,
            "priority": "medium",
            "deadline_hint": None,
            "tags": [],
        }
        
        text_lower = text.lower()
        
        # Simple priority extraction
        if "urgent" in text_lower or "asap" in text_lower:
            draft["priority"] = "high"
            draft["tags"].append("urgent")
            
        # Simple date hints
        if "завтра" in text_lower or "tomorrow" in text_lower:
            draft["deadline_hint"] = "tomorrow"
        elif "сегодня" in text_lower or "today" in text_lower:
            draft["deadline_hint"] = "today"
            
        return draft

    async def list_items(
        self,
        status: Optional[InboxItemStatus] = None,
        limit: int = 100,
        offset: int = 0
    ) -> tuple[List[InboxItem], int]:
        """Get list of inbox items and total count."""
        items = await self.repository.list_items(status, limit, offset)
        total = await self.repository.count_items(status)
        
        return items, total

    async def materialize_item(
        self,
        item_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[TaskPriority] = None,
        due_date: Optional[datetime] = None,
        estimated_duration_minutes: Optional[int] = None,
        is_auto_materialization: bool = False
    ) -> Task:
        """Convert an inbox item to a task and mark the inbox item as materialized."""
        # Get the inbox item
        inbox_item = await self.get_item(item_id)
        
        # Parse the task draft if available
        task_draft = {}
        enriched_draft = None
        if inbox_item.task_draft_json:
            try:
                parsed = json.loads(inbox_item.task_draft_json)
                # Check if it's an EnrichedTaskDraft or legacy format
                if "task" in parsed and "confidence" in parsed:
                    enriched_draft = EnrichedTaskDraft.model_validate(parsed)
                    task_draft = enriched_draft.task.model_dump()
                else:
                    # Legacy format
                    task_draft = parsed
            except (json.JSONDecodeError, PydanticValidationError) as e:
                logger.warning(f"Failed to parse task_draft_json for item {item_id}: {e}")
        
        # Use provided overrides or fall back to draft or defaults
        final_title = title or task_draft.get('title') or inbox_item.text
        final_description = description or task_draft.get('description')
        
        # Handle priority with proper enum conversion
        final_priority = priority
        if not final_priority:
            draft_priority = task_draft.get('priority')
            if draft_priority:
                # Convert string to enum if needed
                if isinstance(draft_priority, str):
                    try:
                        final_priority = TaskPriority(draft_priority.lower())
                    except (ValueError, AttributeError):
                        final_priority = TaskPriority.MEDIUM
                elif isinstance(draft_priority, TaskPriority):
                    final_priority = draft_priority
                else:
                    final_priority = TaskPriority.MEDIUM
            else:
                final_priority = TaskPriority.MEDIUM
        
        # Handle due date - if provided by user, use that; otherwise parse from draft
        final_due_date = due_date
        if not final_due_date and task_draft.get('deadline_hint'):
            # Simple date parsing from hint
            from datetime import timedelta
            hint = task_draft['deadline_hint']
            if hint == 'today':
                final_due_date = datetime.now().replace(hour=23, minute=59, second=59)
            elif hint == 'tomorrow':
                final_due_date = (datetime.now() + timedelta(days=1)).replace(hour=23, minute=59, second=59)
        
        # Handle estimated duration - if provided by user, use that; otherwise get from draft
        final_estimated_duration_minutes = estimated_duration_minutes
        if not final_estimated_duration_minutes and enriched_draft and hasattr(enriched_draft.task, 'estimated_duration_minutes'):
            # Try to get from enriched draft if available
            final_estimated_duration_minutes = getattr(enriched_draft.task, 'estimated_duration_minutes', None)
        
        # Create the task using the task service
        from opti.domains.tasks.service import TaskService
        from opti.api.deps import get_task_repository
        
        # We need to create a temporary task service instance
        # In a real scenario, we might want to inject the task service
        # For now, we'll create it from the same connection
        conn = self.repository.connection
        task_repo = await get_task_repository(conn)
        task_service = TaskService(task_repo)
        
        task = await task_service.create_task(
            title=final_title,
            description=final_description,
            priority=final_priority,
            due_date=final_due_date,
            estimated_duration_minutes=final_estimated_duration_minutes,  # Pass the duration
            inbox_item_id=item_id  # Link the task to the inbox item
        )
        
        # Mark the inbox item as materialized (with auto flag)
        status_value = InboxItemStatus.AUTO_MATERIALIZED.value if is_auto_materialization else InboxItemStatus.MATERIALIZED.value
        await self.repository.update_item(item_id, status=status_value)
        
        logger.info(f"Item {item_id} materialized to task {task.id} (auto={is_auto_materialization})")
        
        return task

    async def discard_item(self, item_id: str) -> InboxItem:
        """Mark an inbox item as discarded so it won't appear in future lists."""
        # Get the inbox item
        inbox_item = await self.get_item(item_id)
        
        # Update the status to discarded
        updated_item = await self.repository.update_item(
            item_id, 
            status=InboxItemStatus.DISCARDED.value
        )
        
        logger.info(f"Item {item_id} marked as discarded")
        
        return updated_item

    async def bulk_delete(self, item_ids: List[str]) -> Dict[str, Any]:
        """Delete multiple inbox items with partial failure handling."""
        if not item_ids:
            raise ValidationError("item_ids cannot be empty")

        deleted: List[str] = []
        failed: List[Dict[str, str]] = []

        for item_id in item_ids:
            try:
                await self.get_item(item_id)
                await self.repository.connection.execute(
                    "DELETE FROM inbox_items WHERE id = ?", (item_id,)
                )
                deleted.append(item_id)
            except Exception as e:
                failed.append({"id": item_id, "error": str(e)})

        await self.repository.connection.commit()

        return {
            "deleted": deleted,
            "failed": failed,
            "summary": {
                "total": len(item_ids),
                "succeeded": len(deleted),
                "failed": len(failed),
            },
        }

    async def bulk_materialize(self, item_ids: List[str]) -> Dict[str, Any]:
        """Materialize multiple inbox items with partial failure handling."""
        if not item_ids:
            raise ValidationError("item_ids cannot be empty")

        materialized: List[Dict[str, str]] = []
        failed: List[Dict[str, str]] = []

        for item_id in item_ids:
            try:
                task = await self.materialize_item(item_id=item_id, is_auto_materialization=False)
                materialized.append({
                    "inbox_id": item_id,
                    "task_id": task.id,
                })
            except Exception as e:
                failed.append({"id": item_id, "error": str(e)})

        return {
            "materialized": materialized,
            "failed": failed,
            "summary": {
                "total": len(item_ids),
                "succeeded": len(materialized),
                "failed": len(failed),
            },
        }

    async def bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]:
        """Enrich multiple inbox items with partial failure handling."""
        if not item_ids:
            raise ValidationError("item_ids cannot be empty")

        enriched: List[Dict[str, Any]] = []
        failed: List[Dict[str, str]] = []

        for item_id in item_ids:
            try:
                item = await self.enrich_item(item_id)

                parsed_draft = None
                metadata: Dict[str, Any] = {}
                if item.task_draft_json:
                    try:
                        parsed_draft = json.loads(item.task_draft_json)
                        if isinstance(parsed_draft, dict):
                            metadata = parsed_draft.get("metadata", {}) or {}
                    except json.JSONDecodeError:
                        parsed_draft = item.task_draft_json

                enriched.append({
                    "id": item.id,
                    "task_draft_json": parsed_draft,
                    "metadata": metadata,
                })
            except Exception as e:
                failed.append({"id": item_id, "error": str(e)})

        return {
            "enriched": enriched,
            "failed": failed,
            "summary": {
                "total": len(item_ids),
                "succeeded": len(enriched),
                "failed": len(failed),
            },
        }

    async def bulk_delete_items(self, item_ids: List[str]) -> Dict[str, Any]:
        """Backward-compatible alias for bulk_delete."""
        return await self.bulk_delete(item_ids)

    async def bulk_materialize_items(self, item_ids: List[str]) -> Dict[str, Any]:
        """Backward-compatible alias for bulk_materialize."""
        return await self.bulk_materialize(item_ids)

    async def bulk_enrich_items(self, item_ids: List[str]) -> Dict[str, Any]:
        """Backward-compatible alias for bulk_enrich."""
        return await self.bulk_enrich(item_ids)
