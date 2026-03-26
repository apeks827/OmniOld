"""Orchestration service - core execution engine."""

import logging
import uuid
import json
from datetime import datetime
from typing import Optional, Callable, Awaitable, Any, Dict

from opti.domains.orchestration.models import (
    OrchestrationRun,
    OrchestrationStep,
    OrchestrationStepAttempt,
    OrchestrationStatus,
    PipelineDefinition,
    StepDefinition
)
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.core.errors import DatabaseError

logger = logging.getLogger(__name__)

StepFunction = Callable[[str, str, Dict[str, Any]], Awaitable[Dict[str, Any]]]


class OrchestrationService:
    """Core orchestration engine with atomic locking and per-step transactions."""

    def __init__(self, repository: OrchestrationRepository, step_registry: Dict[str, StepFunction]) -> None:
        self.repository = repository
        self.step_registry = step_registry

    async def execute_pipeline(
        self,
        pipeline_def: PipelineDefinition,
        scope_key: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> OrchestrationRun:
        """
        Execute a pipeline with atomic scope locking and per-step transactions.
        
        - Acquires lock via orchestration_scope_locks
        - Resumes existing run if found (failed/running)
        - Creates new run if none exists
        - Executes steps with dependency resolution
        - Passes context between steps via output_summary_json
        - Supports resume (skips completed steps)
        - Uses IMMEDIATE transactions per step
        """
        
        # Initialize orchestration context
        context: Dict[str, Any] = metadata.copy() if metadata else {}
        
        # 1. Check for existing run to resume
        existing_run = await self.repository.find_active_run(scope_key)
        
        if existing_run:
            run_id = existing_run.run_id
            logger.info(f"Resuming existing run {run_id} for scope {scope_key}")
            
            # Acquire lock for resume
            acquired = await self.repository.acquire_lock(scope_key, run_id, expiry_minutes=60)
            if not acquired:
                raise DatabaseError(f"Failed to acquire lock for scope {scope_key} - another run is in progress")
        else:
            # Create new run
            run_id = str(uuid.uuid4())
            
            # Acquire lock for new run
            logger.info(f"Acquiring lock for scope {scope_key}")
            acquired = await self.repository.acquire_lock(scope_key, run_id, expiry_minutes=60)
            if not acquired:
                raise DatabaseError(f"Failed to acquire lock for scope {scope_key} - another run is in progress")
            
            try:
                # Create run record
                run = OrchestrationRun(
                    run_id=run_id,
                    pipeline_type=pipeline_def.pipeline_type,
                    scope_key=scope_key,
                    status=OrchestrationStatus.PENDING,
                    started_at=datetime.now(),
                    steps_total=len(pipeline_def.steps),
                    metadata_json=json.dumps(metadata) if metadata else None
                )
                run = await self.repository.create_run(run)
                logger.info(f"Created orchestration run {run_id} for scope {scope_key}")
                
                # Create step records
                for step_def in pipeline_def.steps:
                    idempotency_key = f"{scope_key}:{step_def.name}"
                    step = OrchestrationStep(
                        run_id=run_id,
                        step_name=step_def.name,
                        status=OrchestrationStatus.PENDING,
                        depends_on_json=json.dumps(step_def.depends_on) if step_def.depends_on else None,
                        idempotency_key=idempotency_key
                    )
                    await self.repository.create_step(step)
                
            except Exception as e:
                # Release lock on failure
                await self.repository.release_lock(scope_key, run_id)
                raise
        
        try:
            # Update run status to running
            await self.repository.update_run(run_id, status=OrchestrationStatus.RUNNING)
            
            # Hydrate context from already completed steps (resume support)
            context = await self._build_execution_context(run_id, context)
            
            # Execute steps respecting dependency graph
            pending_steps = {step_def.name: step_def for step_def in pipeline_def.steps}
            executed_in_pass = True
            
            while pending_steps and executed_in_pass:
                executed_in_pass = False
                
                for step_name, step_def in list(pending_steps.items()):
                    if not await self._dependencies_satisfied(run_id, step_def):
                        continue
                    
                    await self._execute_step(run_id, step_def, scope_key, context)
                    context = await self._build_execution_context(run_id, context)
                    pending_steps.pop(step_name)
                    executed_in_pass = True
            
            if pending_steps:
                unresolved = ", ".join(sorted(pending_steps.keys()))
                raise DatabaseError(f"Could not resolve dependencies for steps: {unresolved}")
            
            # Final context refresh after execution
            context = await self._build_execution_context(run_id, context)
            
            # Update run status to completed
            run = await self.repository.get_run(run_id)
            if run.steps_failed > 0:
                await self.repository.update_run(
                    run_id,
                    status=OrchestrationStatus.FAILED,
                    finished_at=datetime.now()
                )
            else:
                await self.repository.update_run(
                    run_id,
                    status=OrchestrationStatus.COMPLETED,
                    finished_at=datetime.now()
                )
            
            logger.info(f"Orchestration run {run_id} completed")
            return await self.repository.get_run(run_id)
            
        finally:
            # Release lock
            await self.repository.release_lock(scope_key, run_id)
            logger.info(f"Released lock for scope {scope_key}")

    async def _execute_step(
        self,
        run_id: str,
        step_def: StepDefinition,
        scope_key: str,
        context: Dict[str, Any]
    ) -> None:
        """Execute a single step with transaction boundary."""
        step_name = step_def.name
        
        # Check if step is already completed (resume capability)
        step = await self.repository.get_step(run_id, step_name)
        if step.status == OrchestrationStatus.COMPLETED:
            logger.info(f"Step {step_name} already completed, skipping")
            return
        
        # Get step function from registry
        step_fn = self.step_registry.get(step_name)
        if not step_fn:
            logger.error(f"Step function {step_name} not found in registry")
            await self._mark_step_failed(
                run_id, step_name, "step_not_found", f"Step function {step_name} not registered"
            )
            return
        
        # Start attempt
        attempt_number = step.attempt_count + 1
        attempt = OrchestrationStepAttempt(
            run_id=run_id,
            step_name=step_name,
            attempt_number=attempt_number,
            status=OrchestrationStatus.RUNNING,
            started_at=datetime.now()
        )
        attempt = await self.repository.create_attempt(attempt)
        
        # Update step status to running inside IMMEDIATE transaction
        await self.repository.connection.execute("BEGIN IMMEDIATE")
        await self.repository.update_step(
            run_id, step_name,
            status=OrchestrationStatus.RUNNING,
            started_at=datetime.now(),
            attempt_count=attempt_number
        )
        
        try:
            # Execute step function
            logger.info(f"Executing step {step_name} (attempt {attempt_number})")
            result = await step_fn(run_id, scope_key, context)
            
            # Mark attempt as completed
            await self.repository.update_attempt(
                attempt.attempt_id,
                status=OrchestrationStatus.COMPLETED,
                finished_at=datetime.now()
            )
            
            # Mark step as completed inside IMMEDIATE transaction
            await self.repository.connection.execute("BEGIN IMMEDIATE")
            await self.repository.update_step(
                run_id, step_name,
                status=OrchestrationStatus.COMPLETED,
                finished_at=datetime.now(),
                output_summary_json=json.dumps(result) if result else None
            )
            
            # Update run counters
            await self.repository.update_run(
                run_id,
                steps_completed=await self._count_completed_steps(run_id)
            )
            
            logger.info(f"Step {step_name} completed successfully")
            
        except Exception as e:
            logger.error(f"Step {step_name} failed: {e}", exc_info=True)
            
            # Mark attempt as failed
            await self.repository.update_attempt(
                attempt.attempt_id,
                status=OrchestrationStatus.FAILED,
                error_code="step_execution_error",
                error_message=str(e),
                finished_at=datetime.now()
            )
            
            # Mark step as failed
            await self._mark_step_failed(run_id, step_name, "step_execution_error", str(e))

    async def _mark_step_failed(self, run_id: str, step_name: str, error_code: str, error_message: str) -> None:
        """Mark a step as failed and update run counters."""
        await self.repository.update_step(
            run_id, step_name,
            status=OrchestrationStatus.FAILED,
            finished_at=datetime.now()
        )
        
        await self.repository.update_run(
            run_id,
            steps_failed=await self._count_failed_steps(run_id)
        )

    async def _count_completed_steps(self, run_id: str) -> int:
        """Count completed steps in a run."""
        steps = await self.repository.list_steps(run_id)
        return sum(1 for s in steps if s.status == OrchestrationStatus.COMPLETED)

    async def _count_failed_steps(self, run_id: str) -> int:
        """Count failed steps in a run."""
        steps = await self.repository.list_steps(run_id)
        return sum(1 for s in steps if s.status == OrchestrationStatus.FAILED)

    async def _dependencies_satisfied(self, run_id: str, step_def: StepDefinition) -> bool:
        """Check if all dependencies for a step are completed."""
        if not step_def.depends_on:
            return True
        
        for dep_name in step_def.depends_on:
            dep_step = await self.repository.get_step(run_id, dep_name)
            if not dep_step or dep_step.status != OrchestrationStatus.COMPLETED:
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
                        # Merge step summary into context under its own name
                        context[step.step_name] = summary
                except json.JSONDecodeError:
                    logger.warning(f"Failed to parse output_summary_json for step {step.step_name}")
        
        return context

