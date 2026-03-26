"""Integration tests for orchestration error storage."""

import json
from datetime import datetime
from typing import Any, Dict

import pytest

from opti.core.db import Database
from opti.domains.orchestration.models import (
    OrchestrationStatus,
    PipelineDefinition,
    StepDefinition,
)
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.error_events.repository import ErrorEventRepository
from opti.domains.error_events.service import ErrorEventService
from opti.domains.error_events.models import ErrorSource, ErrorLevel, ErrorEventQuery


async def failing_step(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """A step that always fails."""
    raise ValueError("Intentional test failure")


async def successful_step(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """A step that always succeeds."""
    return {"step": "successful_step", "status": "ok"}


@pytest.mark.asyncio
async def test_orchestration_failure_creates_error_event(initialized_db: Database) -> None:
    """Test that orchestration step failures are mirrored to error_events."""
    conn = initialized_db.get_connection()
    
    # Setup repositories and services
    orch_repo = OrchestrationRepository(conn)
    error_repo = ErrorEventRepository(conn)
    error_service = ErrorEventService(error_repo)
    
    # Create a simple pipeline with one failing step
    pipeline = PipelineDefinition(
        pipeline_type="test_pipeline",
        steps=[
            StepDefinition(name="failing_step", depends_on=[]),
        ],
    )
    
    step_registry = {
        "failing_step": failing_step,
    }
    
    orch_service = OrchestrationService(orch_repo, step_registry, error_service)
    
    # Execute the pipeline
    scope_key = "day:2026-03-26"
    run = await orch_service.execute_pipeline(
        pipeline,
        scope_key,
        metadata={"test": "orchestration_error_storage"},
    )
    
    # Verify orchestration run failed
    assert run.status == OrchestrationStatus.FAILED
    assert run.steps_failed == 1
    
    # Verify error_events contains the failure
    events = await error_repo.list_error_events(
        ErrorEventQuery(source=ErrorSource.ORCHESTRATION, limit=100)
    )
    
    assert len(events) >= 1, "Expected at least one orchestration error event"
    
    # Find the event for this run
    run_events = [e for e in events if e.correlation_id == run.run_id]
    assert len(run_events) >= 1, f"Expected error event with correlation_id={run.run_id}"
    
    event = run_events[0]
    
    # Verify error event properties
    assert event.source == ErrorSource.ORCHESTRATION
    assert event.level == ErrorLevel.ERROR
    assert event.error_type == "step_execution_error"
    assert "Intentional test failure" in event.message
    assert event.correlation_id == run.run_id
    
    # Verify context includes orchestration metadata
    assert event.context is not None
    assert event.context["run_id"] == run.run_id
    assert event.context["step_name"] == "failing_step"
    assert event.context["scope_key"] == scope_key
    assert event.context["scope_date"] == "2026-03-26"
    assert "attempt_number" in event.context


@pytest.mark.asyncio
async def test_orchestration_success_does_not_create_error_event(initialized_db: Database) -> None:
    """Test that successful orchestration steps do not create error events."""
    conn = initialized_db.get_connection()
    
    # Setup repositories and services
    orch_repo = OrchestrationRepository(conn)
    error_repo = ErrorEventRepository(conn)
    error_service = ErrorEventService(error_repo)
    
    # Create a simple pipeline with one successful step
    pipeline = PipelineDefinition(
        pipeline_type="test_pipeline_success",
        steps=[
            StepDefinition(name="successful_step", depends_on=[]),
        ],
    )
    
    step_registry = {
        "successful_step": successful_step,
    }
    
    orch_service = OrchestrationService(orch_repo, step_registry, error_service)
    
    # Count orchestration errors before
    count_before = await error_repo.count_error_events(
        ErrorEventQuery(source=ErrorSource.ORCHESTRATION)
    )
    
    # Execute the pipeline
    scope_key = "day:2026-03-27"
    run = await orch_service.execute_pipeline(
        pipeline,
        scope_key,
        metadata={"test": "orchestration_success"},
    )
    
    # Verify orchestration run succeeded
    assert run.status == OrchestrationStatus.COMPLETED
    assert run.steps_failed == 0
    assert run.steps_completed == 1
    
    # Verify no new orchestration error events were created
    count_after = await error_repo.count_error_events(
        ErrorEventQuery(source=ErrorSource.ORCHESTRATION)
    )
    
    assert count_after == count_before, "Successful steps should not create error events"


@pytest.mark.asyncio
async def test_orchestration_partial_failure_creates_only_failed_step_events(
    initialized_db: Database,
) -> None:
    """Test that only failed steps create error events, not successful ones."""
    conn = initialized_db.get_connection()
    
    # Setup repositories and services
    orch_repo = OrchestrationRepository(conn)
    error_repo = ErrorEventRepository(conn)
    error_service = ErrorEventService(error_repo)
    
    # Create a pipeline with mixed success/failure
    pipeline = PipelineDefinition(
        pipeline_type="test_pipeline_mixed",
        steps=[
            StepDefinition(name="successful_step", depends_on=[]),
            StepDefinition(name="failing_step", depends_on=["successful_step"]),
        ],
    )
    
    step_registry = {
        "successful_step": successful_step,
        "failing_step": failing_step,
    }
    
    orch_service = OrchestrationService(orch_repo, step_registry, error_service)
    
    # Execute the pipeline
    scope_key = "day:2026-03-28"
    run = await orch_service.execute_pipeline(
        pipeline,
        scope_key,
        metadata={"test": "orchestration_partial_failure"},
    )
    
    # Verify orchestration run failed
    assert run.status == OrchestrationStatus.FAILED
    assert run.steps_completed == 1
    assert run.steps_failed == 1
    
    # Verify error_events contains only the failed step
    run_events = await error_repo.list_error_events(
        ErrorEventQuery(correlation_id=run.run_id, limit=100)
    )
    
    assert len(run_events) == 1, "Expected exactly one error event for the failed step"
    
    event = run_events[0]
    assert event.context["step_name"] == "failing_step"
    assert event.context["run_id"] == run.run_id


@pytest.mark.asyncio
async def test_orchestration_error_without_error_service_does_not_crash(
    initialized_db: Database,
) -> None:
    """Test that orchestration failures work even without error service injected."""
    conn = initialized_db.get_connection()
    
    # Setup repositories WITHOUT error service
    orch_repo = OrchestrationRepository(conn)
    
    # Create a simple pipeline with one failing step
    pipeline = PipelineDefinition(
        pipeline_type="test_pipeline_no_error_service",
        steps=[
            StepDefinition(name="failing_step", depends_on=[]),
        ],
    )
    
    step_registry = {
        "failing_step": failing_step,
    }
    
    # Create service WITHOUT error_event_service
    orch_service = OrchestrationService(orch_repo, step_registry, error_event_service=None)
    
    # Execute the pipeline - should not crash
    scope_key = "day:2026-03-29"
    run = await orch_service.execute_pipeline(
        pipeline,
        scope_key,
        metadata={"test": "no_error_service"},
    )
    
    # Verify orchestration run failed but didn't crash
    assert run.status == OrchestrationStatus.FAILED
    assert run.steps_failed == 1


@pytest.mark.asyncio
async def test_orchestration_error_stats_include_orchestration_source(
    initialized_db: Database,
) -> None:
    """Test that error stats correctly count orchestration errors."""
    conn = initialized_db.get_connection()
    
    # Setup repositories and services
    orch_repo = OrchestrationRepository(conn)
    error_repo = ErrorEventRepository(conn)
    error_service = ErrorEventService(error_repo)
    
    # Create a simple pipeline with one failing step
    pipeline = PipelineDefinition(
        pipeline_type="test_pipeline_stats",
        steps=[
            StepDefinition(name="failing_step", depends_on=[]),
        ],
    )
    
    step_registry = {
        "failing_step": failing_step,
    }
    
    orch_service = OrchestrationService(orch_repo, step_registry, error_service)
    
    # Count orchestration errors before
    count_before = await error_service.count_orchestration_errors()
    
    # Execute the pipeline
    scope_key = "day:2026-03-30"
    run = await orch_service.execute_pipeline(
        pipeline,
        scope_key,
        metadata={"test": "orchestration_stats"},
    )
    
    # Verify orchestration error count increased
    count_after = await error_service.count_orchestration_errors()
    assert count_after == count_before + 1
    
    # Verify by_source stats include orchestration
    by_source = await error_service.get_total_by_source()
    assert "orchestration" in by_source
    assert by_source["orchestration"] >= 1


@pytest.mark.asyncio
async def test_step_not_found_creates_error_event(initialized_db: Database) -> None:
    """Test that missing step functions create error events."""
    conn = initialized_db.get_connection()
    
    # Setup repositories and services
    orch_repo = OrchestrationRepository(conn)
    error_repo = ErrorEventRepository(conn)
    error_service = ErrorEventService(error_repo)
    
    # Create a pipeline with a step that doesn't exist in registry
    pipeline = PipelineDefinition(
        pipeline_type="test_pipeline_missing_step",
        steps=[
            StepDefinition(name="nonexistent_step", depends_on=[]),
        ],
    )
    
    step_registry = {}  # Empty registry
    
    orch_service = OrchestrationService(orch_repo, step_registry, error_service)
    
    # Execute the pipeline
    scope_key = "day:2026-03-31"
    run = await orch_service.execute_pipeline(
        pipeline,
        scope_key,
        metadata={"test": "missing_step"},
    )
    
    # Verify orchestration run failed
    assert run.status == OrchestrationStatus.FAILED
    assert run.steps_failed == 1
    
    # Verify error_events contains the failure
    run_events = await error_repo.list_error_events(
        ErrorEventQuery(correlation_id=run.run_id, limit=100)
    )
    
    assert len(run_events) >= 1
    event = run_events[0]
    
    assert event.error_type == "step_not_found"
    assert "not registered" in event.message
    assert event.context["step_name"] == "nonexistent_step"
