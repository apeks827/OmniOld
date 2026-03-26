"""Orchestration service - core execution engine."""

import json
import logging
import uuid
from datetime import datetime
from typing import Any, Awaitable, Callable, Dict, Optional

from opti.core.errors import DatabaseError
from opti.domains.orchestration.models import (
    OrchestrationRun,
    OrchestrationStatus,
    OrchestrationStep,
    OrchestrationStepAttempt,
    PipelineDefinition,
    StepDefinition,
)
from opti.domains.orchestration.repository import OrchestrationRepository

logger = logging.getLogger(__name__)

StepFunction = Callable[[str, str, Dict[str, Any]], Awaitable[Dict[str, Any]]]


class OrchestrationService:
    """Core orchestration engine with atomic locking and per-step transactions."""

    def __init__(
        self, 
        repository: OrchestrationRepository, 
        step_registry: Dict[str, StepFunction],
        error_event_service: Optional[Any] = None,
    ) -> None:
        self.repository = repository
        self.step_registry = step_registry
        self.error_event_service = error_event_service

    async def execute_pipeline(
        self,
        pipeline_def: PipelineDefinition,
        scope_key: str,
        metadata: Optional[Dict[str, Any]] = None,
        force_new_run: bool = False,
    ) -> OrchestrationRun:
        """
        Execute a pipeline with atomic scope locking and per-step transactions.

        - Acquires lock via orchestration_scope_locks
        - Resumes existing run if found (failed/running) unless force_new_run=True
        - Creates new run if none exists or force_new_run=True
        - Executes steps with dependency resolution
        - Passes context between steps via output_summary_json
        - Supports resume (skips completed steps)
        - Uses IMMEDIATE transactions per step
        
        Args:
            pipeline_def: Pipeline definition to execute
            scope_key: Scope key for locking and run identification
            metadata: Optional metadata to attach to the run
            force_new_run: If True, always create a new run (used for retry)
        """
        context: Dict[str, Any] = metadata.copy() if metadata else {}

        existing_run = None if force_new_run else await self.repository.find_active_run(scope_key)

        if existing_run:
            run_id = existing_run.run_id
            logger.info("Resuming existing run %s for scope %s", run_id, scope_key)
            acquired = await self.repository.acquire_lock(scope_key, run_id, expiry_minutes=60)
            if not acquired:
                raise DatabaseError(f"Failed to acquire lock for scope {scope_key} - another run is in progress")
        else:
            run_id = str(uuid.uuid4())
            logger.info("Acquiring lock for scope %s", scope_key)
            acquired = await self.repository.acquire_lock(scope_key, run_id, expiry_minutes=60)
            if not acquired:
                raise DatabaseError(f"Failed to acquire lock for scope {scope_key} - another run is in progress")

            try:
                run = OrchestrationRun(
                    run_id=run_id,
                    pipeline_type=pipeline_def.pipeline_type,
                    scope_key=scope_key,
                    status=OrchestrationStatus.PENDING,
                    started_at=datetime.now(),
                    steps_total=len(pipeline_def.steps),
                    metadata_json=json.dumps(metadata) if metadata else None,
                )
                await self.repository.create_run(run)
                logger.info("Created orchestration run %s for scope %s", run_id, scope_key)

                for step_def in pipeline_def.steps:
                    idempotency_key = f"{scope_key}:{step_def.name}"
                    step = OrchestrationStep(
                        run_id=run_id,
                        step_name=step_def.name,
                        status=OrchestrationStatus.PENDING,
                        depends_on_json=json.dumps(step_def.depends_on) if step_def.depends_on else None,
                        idempotency_key=idempotency_key,
                    )
                    await self.repository.create_step(step)
            except Exception:
                await self.repository.release_lock(scope_key, run_id)
                raise

        try:
            await self.repository.update_run(run_id, status=OrchestrationStatus.RUNNING)
            context = await self._build_execution_context(run_id, context)

            pending_steps = {step_def.name: step_def for step_def in pipeline_def.steps}
            executed_in_pass = True

            while pending_steps and executed_in_pass:
                executed_in_pass = False

                for step_name, step_def in list(pending_steps.items()):
                    stored_step = await self.repository.get_step(run_id, step_name)
                    if stored_step.status in {
                        OrchestrationStatus.COMPLETED,
                        OrchestrationStatus.FAILED,
                        OrchestrationStatus.BLOCKED,
                        OrchestrationStatus.SKIPPED,
                        OrchestrationStatus.CANCELLED,
                    }:
                        pending_steps.pop(step_name)
                        continue

                    if not await self._dependencies_satisfied(run_id, step_def):
                        continue

                    await self._execute_step(run_id, step_def, scope_key, context)
                    context = await self._build_execution_context(run_id, context)
                    pending_steps.pop(step_name)
                    executed_in_pass = True

            if pending_steps:
                await self._mark_blocked_steps(run_id, list(pending_steps.keys()))

            context = await self._build_execution_context(run_id, context)

            run = await self.repository.get_run(run_id)
            if run.steps_failed > 0:
                await self.repository.update_run(
                    run_id,
                    status=OrchestrationStatus.FAILED,
                    finished_at=datetime.now(),
                )
            else:
                await self.repository.update_run(
                    run_id,
                    status=OrchestrationStatus.COMPLETED,
                    finished_at=datetime.now(),
                )

            logger.info("Orchestration run %s completed", run_id)
            return await self.repository.get_run(run_id)
        finally:
            await self.repository.release_lock(scope_key, run_id)
            logger.info("Released lock for scope %s", scope_key)

    async def _execute_step(
        self,
        run_id: str,
        step_def: StepDefinition,
        scope_key: str,
        context: Dict[str, Any],
    ) -> None:
        """Execute a single step with transaction boundary."""
        step_name = step_def.name
        step = await self.repository.get_step(run_id, step_name)
        if step.status == OrchestrationStatus.COMPLETED:
            logger.info("Step %s already completed, skipping", step_name)
            return

        step_fn = self.step_registry.get(step_name)
        if not step_fn:
            logger.error("Step function %s not found in registry", step_name)
            await self._mark_step_failed(
                run_id,
                step_name,
                "step_not_found",
                f"Step function {step_name} not registered",
                scope_key=scope_key,
            )
            return

        attempt_number = step.attempt_count + 1
        attempt = OrchestrationStepAttempt(
            run_id=run_id,
            step_name=step_name,
            attempt_number=attempt_number,
            status=OrchestrationStatus.RUNNING,
            started_at=datetime.now(),
        )
        attempt = await self.repository.create_attempt(attempt)

        await self.repository.connection.execute("BEGIN IMMEDIATE")
        await self.repository.update_step(
            run_id,
            step_name,
            status=OrchestrationStatus.RUNNING,
            started_at=datetime.now(),
            attempt_count=attempt_number,
        )

        try:
            logger.info("Executing step %s (attempt %s)", step_name, attempt_number)
            result = await step_fn(run_id, scope_key, context)

            await self.repository.update_attempt(
                attempt.attempt_id,
                status=OrchestrationStatus.COMPLETED,
                finished_at=datetime.now(),
            )

            await self.repository.connection.execute("BEGIN IMMEDIATE")
            await self.repository.update_step(
                run_id,
                step_name,
                status=OrchestrationStatus.COMPLETED,
                finished_at=datetime.now(),
                output_summary_json=json.dumps(result) if result else None,
            )

            await self.repository.update_run(
                run_id,
                steps_completed=await self._count_completed_steps(run_id),
            )

            logger.info("Step %s completed successfully", step_name)
        except Exception as e:
            logger.error("Step %s failed: %s", step_name, e, exc_info=True)
            await self.repository.update_attempt(
                attempt.attempt_id,
                status=OrchestrationStatus.FAILED,
                error_code="step_execution_error",
                error_message=str(e),
                finished_at=datetime.now(),
            )
            await self._mark_step_failed(
                run_id, 
                step_name, 
                "step_execution_error", 
                str(e),
                scope_key=scope_key,
                attempt_number=attempt_number,
            )

    async def _mark_step_failed(
        self, 
        run_id: str, 
        step_name: str, 
        error_code: str, 
        error_message: str,
        scope_key: Optional[str] = None,
        attempt_number: Optional[int] = None,
    ) -> None:
        """Mark a step as failed and update run counters."""
        await self.repository.update_step(
            run_id,
            step_name,
            status=OrchestrationStatus.FAILED,
            finished_at=datetime.now(),
        )
        await self.repository.update_run(
            run_id,
            steps_failed=await self._count_failed_steps(run_id),
        )
        
        # Mirror failure to unified error storage
        if self.error_event_service:
            try:
                from opti.domains.error_events.models import ErrorLevel
                await self.error_event_service.capture_orchestration_error(
                    error_type=error_code,
                    message=error_message,
                    run_id=run_id,
                    step_name=step_name,
                    attempt_number=attempt_number,
                    scope_key=scope_key,
                    level=ErrorLevel.ERROR,
                    correlation_id=run_id,  # Use run_id as correlation_id for orchestration errors
                )
            except Exception as err:
                logger.warning("Failed to persist orchestration error to error_events: %s", err)

    async def _mark_blocked_steps(self, run_id: str, step_names: list[str]) -> None:
        """Persist unresolved downstream steps as blocked for UI visibility."""
        await self.repository.bulk_update_step_statuses(
            run_id,
            step_names,
            OrchestrationStatus.BLOCKED,
            finished_at=datetime.now(),
        )

    async def _count_completed_steps(self, run_id: str) -> int:
        """Count completed steps in a run."""
        steps = await self.repository.list_steps(run_id)
        return sum(1 for step in steps if step.status == OrchestrationStatus.COMPLETED)

    async def _count_failed_steps(self, run_id: str) -> int:
        """Count failed steps in a run."""
        steps = await self.repository.list_steps(run_id)
        return sum(1 for step in steps if step.status == OrchestrationStatus.FAILED)

    async def _dependencies_satisfied(self, run_id: str, step_def: StepDefinition) -> bool:
        """Check if all dependencies for a step are completed."""
        if not step_def.depends_on:
            return True

        for dep_name in step_def.depends_on:
            dep_step = await self.repository.get_step(run_id, dep_name)
            if dep_step.status != OrchestrationStatus.COMPLETED:
                return False
        return True

    async def _build_execution_context(self, run_id: str, base_context: Dict[str, Any]) -> Dict[str, Any]:
        """Aggregate output_summary_json from completed steps into context."""
        context = base_context.copy()
        steps = await self.repository.list_steps(run_id)

        for step in steps:
            if step.status == OrchestrationStatus.COMPLETED and step.output_summary_json:
                try:
                    summary = json.loads(step.output_summary_json)
                    if isinstance(summary, dict):
                        context[step.step_name] = summary
                except json.JSONDecodeError:
                    logger.warning("Failed to parse output_summary_json for step %s", step.step_name)

        return context

    async def retry_failed_run(self, run_id: str, pipeline_def: PipelineDefinition) -> OrchestrationRun:
        """
        Retry a failed orchestration run by creating a new run for the same scope.
        
        Args:
            run_id: The ID of the failed run to retry
            pipeline_def: The pipeline definition to execute
            
        Returns:
            The new orchestration run
            
        Raises:
            DatabaseError: If the run doesn't exist or cannot be retried
        """
        # Get the original run
        original_run = await self.repository.get_run(run_id)
        
        # Validate that the run can be retried
        if original_run.status not in {OrchestrationStatus.FAILED, OrchestrationStatus.CANCELLED}:
            raise DatabaseError(f"Cannot retry run {run_id} with status {original_run.status.value}")
        
        # Extract metadata and add retry information
        metadata = {}
        if original_run.metadata_json:
            try:
                metadata = json.loads(original_run.metadata_json)
            except json.JSONDecodeError:
                pass
        
        metadata["trigger_source"] = "manual_retry"
        metadata["original_run_id"] = run_id
        metadata["retry_timestamp"] = datetime.now().isoformat()
        
        # Execute a new pipeline run for the same scope
        logger.info("Retrying failed run %s for scope %s", run_id, original_run.scope_key)
        return await self.execute_pipeline(
            pipeline_def,
            original_run.scope_key,
            metadata=metadata,
            force_new_run=True
        )
