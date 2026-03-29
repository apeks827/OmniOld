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
        return await self._run_enrichment(
            item_id,
            force=False,
            allow_auto_materialize=True,
        )

    async def force_enrich_item(self, item_id: str) -> InboxItem:
        """
        Force re-enrich an inbox item, bypassing status checks.
        
        Always re-runs LLM extraction and updates metadata.model.
        Never auto-materializes to prevent duplicate tasks.
        """
        return await self._run_enrichment(
            item_id,
            force=True,
            allow_auto_materialize=False,
        )

    async def _run_enrichment(
        self,
        item_id: str,
        *,
        force: bool,
        allow_auto_materialize: bool,
    ) -> InboxItem:
        """
        Internal enrichment implementation shared by normal and force paths.
        
        Args:
            item_id: ID of the item to enrich
            force: If True, bypass status gate and require LLM success (no fallback)
            allow_auto_materialize: If True, auto-materialize high-confidence items
        
        Raises:
            ValidationError: When force=True and LLM fails to return valid output
        """
        from opti.core.errors import ConflictError
        
        # Get the item
        item = await self.get_item(item_id)
        
        # Preserve original state for force-enrich rollback
        original_status = item.status
        original_draft = item.task_draft_json
        
        # Status gate logic
        if not force:
            # Normal enrich: only allow captured or failed
            if item.status not in [InboxItemStatus.CAPTURED, InboxItemStatus.FAILED]:
                logger.warning(f"Item {item_id} not in capturable state (status: {item.status}). Skipping enrichment.")
                return item
        else:
            # Force enrich: reject if already enriching to avoid race
            if item.status == InboxItemStatus.ENRICHING:
                raise ConflictError(
                    f"Item {item_id} is already being enriched",
                    {"item_id": item_id, "status": item.status.value}
                )
             
        # Transition to enriching
        await self.repository.update_item(item_id, status=InboxItemStatus.ENRICHING.value)
        
        try:
            # Deterministic extraction logic (for fallback)
            deterministic_draft = self._extract_deterministic(item.text)
            
            # LLM extraction with appropriate timeout (no aggressive cutoff)
            # Allow natural completion as per Stage 7 approach - don't force premature fallback
            enriched_draft_dict = await self.llm_service.extract_task_draft_with_confidence(item.text)
            
            # --- Start of Phase 7b: Gating Logic ---
            if enriched_draft_dict:
                try:
                    # Validate against strict schema
                    enriched_draft = EnrichedTaskDraft.model_validate(enriched_draft_dict)
                    
                    # Force-enrich must distinguish honest LLM states:
                    # - ok: real LLM draft => succeed
                    # - weak_draft: LLM responded but fallback was used => succeed truthfully
                    # - disabled / pytest_disabled / no_response / invalid_json / invalid_shape:
                    #   LLM did not provide a usable response => fail honestly
                    llm_status = enriched_draft.metadata.get("llm_status", "unknown")
                    llm_acceptable_for_force = llm_status in {"ok", "weak_draft"}
                    
                    if force and not llm_acceptable_for_force:
                        logger.warning(f"Force-enrich for item {item_id} failed: unacceptable LLM status={llm_status}")
                        # Restore original state instead of marking as failed
                        await self.repository.update_item(
                            item_id, 
                            status=original_status.value,
                            task_draft_json=original_draft
                        )
                        
                        # Provide clear, actionable error messages based on LLM state
                        if llm_status in {"disabled", "pytest_disabled"}:
                            error_msg = (
                                f"Cannot force re-enrich item {item_id}: LLM is currently disabled. "
                                "Enable LLM in settings (llm_enabled=True and configure llm_base_url) to use force re-enrich."
                            )
                            error_reason = "llm_disabled"
                        elif llm_status in {"no_response"}:
                            error_msg = (
                                f"Force re-enrich failed for item {item_id}: LLM did not return a response."
                            )
                            error_reason = "llm_failed"
                        else:
                            error_msg = (
                                f"Force re-enrich failed for item {item_id}: LLM returned unusable output (status '{llm_status}')."
                            )
                            error_reason = "llm_output_invalid"
                        
                        raise ValidationError(
                            error_msg,
                            {"item_id": item_id, "reason": error_reason, "llm_status": llm_status}
                        )

                    
                    # Store validated, enriched JSON
                    await self.repository.update_item(
                        item_id, 
                        status=InboxItemStatus.ENRICHED.value,
                        task_draft_json=enriched_draft.model_dump_json()
                    )
                    
                    # High-confidence: auto-materialize (only if allowed)
                    if allow_auto_materialize and enriched_draft.confidence.can_auto_materialize:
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
                    
                    # Force-enrich: fail hard on validation failure, restore original state
                    if force:
                        await self.repository.update_item(
                            item_id, 
                            status=original_status.value,
                            task_draft_json=original_draft
                        )
                        raise ValidationError(
                            f"Force re-enrich requires valid LLM output, but validation failed for item {item_id}",
                            {"item_id": item_id, "reason": "llm_output_invalid", "validation_error": str(e)}
                        )
                    
                    # Normal enrich: fallback to deterministic on validation failure
                    await self.repository.update_item(
                        item_id,
                        status=InboxItemStatus.ENRICHED.value,
                        task_draft_json=json.dumps({
                            "version": "1.1",
                            "task": deterministic_draft,
                            "confidence": {
                                "score": 0.1,
                                "can_auto_materialize": False,
                                "reason": "LLM output invalid"
                            },
                            "metadata": {
                                "model": "deterministic-fallback",
                                "timestamp": datetime.now().isoformat(),
                                "input_length": len(item.text),
                                "source": "fallback",
                            },
                        })
                    )
            else:
                # LLM returned None
                if force:
                    # Force-enrich: fail hard when LLM unavailable, restore original state
                    logger.warning(f"Force-enrich for item {item_id} failed: LLM returned None")
                    await self.repository.update_item(
                        item_id, 
                        status=original_status.value,
                        task_draft_json=original_draft
                    )
                    
                    # Check if LLM is disabled to provide clear error message
                    if not self.llm_service.settings.llm_enabled:
                        error_msg = (
                            f"Cannot force re-enrich item {item_id}: LLM is currently disabled. "
                            "Enable LLM in settings (llm_enabled=True and configure llm_base_url) to use force re-enrich."
                        )
                    else:
                        error_msg = f"Force re-enrich requires LLM output, but LLM returned None for item {item_id}"
                    
                    raise ValidationError(
                        error_msg,
                        {"item_id": item_id, "reason": "llm_returned_none"}
                    )
                
                # Normal enrich: fallback to deterministic
                logger.info(f"LLM enrichment failed for item {item_id}, using deterministic fallback.")
                await self.repository.update_item(
                    item_id,
                    status=InboxItemStatus.ENRICHED.value,
                    task_draft_json=json.dumps({
                        "version": "1.1",
                        "task": deterministic_draft,
                        "confidence": {
                            "score": 0.0,
                            "can_auto_materialize": False,
                            "reason": "LLM failed"
                        },
                        "metadata": {
                            "model": "deterministic-fallback",
                            "timestamp": datetime.now().isoformat(),
                            "input_length": len(item.text),
                            "source": "fallback",
                        },
                    })
                )
            # --- End of Phase 7b: Gating Logic ---
            
            return await self.get_item(item_id)
        except PydanticValidationError:
            raise
        except Exception as e:
            from opti.core.errors import AppError
            if isinstance(e, AppError):
                raise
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
        tags: Optional[List[str]] = None,
        provided_fields: Optional[set[str]] = None,
        is_auto_materialization: bool = False
    ) -> Task:
        """Convert an inbox item to a task and mark the inbox item as materialized."""
        inbox_item = await self.get_item(item_id)

        task_draft: dict[str, Any] = {}
        if inbox_item.task_draft_json:
            try:
                parsed = json.loads(inbox_item.task_draft_json)
                if "task" in parsed and "confidence" in parsed:
                    enriched_draft = EnrichedTaskDraft.model_validate(parsed)
                    task_draft = enriched_draft.task.model_dump()
                else:
                    task_draft = parsed
            except (json.JSONDecodeError, PydanticValidationError) as e:
                logger.warning(f"Failed to parse task_draft_json for item {item_id}: {e}")

        final_task: dict[str, Any] = {
            "title": task_draft.get("title") or inbox_item.text,
            "description": task_draft.get("description"),
            "priority": task_draft.get("priority"),
            "due_date": task_draft.get("due_date"),
            "estimated_duration_minutes": task_draft.get("estimated_duration_minutes"),
            "tags": task_draft.get("tags"),  # This can be None initially
        }

        if final_task["due_date"] is None and task_draft.get("deadline_hint"):
            from datetime import timedelta
            hint = task_draft["deadline_hint"]
            if hint == "today":
                final_task["due_date"] = datetime.now().replace(hour=23, minute=59, second=59, microsecond=0)
            elif hint == "tomorrow":
                final_task["due_date"] = (datetime.now() + timedelta(days=1)).replace(hour=23, minute=59, second=59, microsecond=0)

        draft_priority = final_task.get("priority")
        if isinstance(draft_priority, str):
            try:
                final_task["priority"] = TaskPriority(draft_priority.lower())
            except (ValueError, AttributeError):
                final_task["priority"] = TaskPriority.MEDIUM
        elif isinstance(draft_priority, TaskPriority):
            final_task["priority"] = draft_priority
        else:
            final_task["priority"] = TaskPriority.MEDIUM

        provided_fields = provided_fields or set()
        overrides = {
            "title": title,
            "description": description,
            "priority": priority,
            "due_date": due_date,
            "estimated_duration_minutes": estimated_duration_minutes,
            "tags": tags,
        }
        # Apply overrides based on provided_fields, including null values
        for field_name in provided_fields:
            if field_name in overrides:
                final_task[field_name] = overrides[field_name]

        final_title = (final_task.get("title") or "").strip() or inbox_item.text

        from opti.domains.tasks.service import TaskService
        from opti.api.deps import get_task_repository

        conn = self.repository.connection
        task_repo = await get_task_repository(conn)
        task_service = TaskService(task_repo)

        task = await task_service.create_task(
            title=final_title,
            description=final_task.get("description"),
            priority=final_task.get("priority"),
            due_date=final_task.get("due_date"),
            estimated_duration_minutes=final_task.get("estimated_duration_minutes"),
            tags=final_task.get("tags"),
            inbox_item_id=item_id,
        )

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

    async def force_bulk_enrich(self, item_ids: List[str]) -> Dict[str, Any]:
        """Force re-enrich multiple inbox items with partial failure handling."""
        if not item_ids:
            raise ValidationError("item_ids cannot be empty")

        enriched: List[Dict[str, Any]] = []
        failed: List[Dict[str, str]] = []

        for item_id in item_ids:
            try:
                item = await self.force_enrich_item(item_id)

                # Only include in 'enriched' if it has real LLM result
                parsed_draft = None
                metadata: Dict[str, Any] = {}
                if item.task_draft_json:
                    try:
                        parsed_draft = json.loads(item.task_draft_json)
                        if isinstance(parsed_draft, dict):
                            metadata = parsed_draft.get("metadata", {}) or {}
                    except json.JSONDecodeError:
                        parsed_draft = item.task_draft_json

                # Bulk force-enrich should count only truthful LLM responses as success.
                # Accept:
                # - ok: real LLM draft
                # - weak_draft: LLM responded, fallback used honestly
                llm_status = metadata.get("llm_status", "unknown")
                
                if llm_status in {"ok", "weak_draft"}:
                    enriched.append({
                        "id": item.id,
                        "task_draft_json": parsed_draft,
                        "metadata": metadata,
                    })
                else:
                    failed.append({
                        "id": item_id, 
                        "error": f"Force re-enrich did not get acceptable LLM response (status: {llm_status})"
                    })
            except ValidationError as e:
                # ValidationError from force_enrich means LLM failed, add to failed
                failed.append({"id": item_id, "error": str(e)})
            except Exception as e:
                # Other exceptions also go to failed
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
