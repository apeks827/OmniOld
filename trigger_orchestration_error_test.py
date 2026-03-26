#!/usr/bin/env python3
"""
Test script to trigger orchestration failure and verify it gets mirrored to error_events.
"""

import asyncio
import json
import sys
from datetime import datetime
from typing import Any, Dict

from opti.core.db import Database
from opti.core.config import settings
from opti.domains.orchestration.models import (
    OrchestrationStatus,
    PipelineDefinition,
    StepDefinition,
)
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.error_events.repository import ErrorEventRepository
from opti.domains.error_events.service import ErrorEventService
from opti.domains.error_events.models import ErrorSource, ErrorEventQuery


async def failing_step(run_id: str, scope_key: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """A step that always fails."""
    print(f"Step executing: run_id={run_id}, scope_key={scope_key}")
    raise ValueError("Intentional test failure for orchestration error mirroring verification")


async def run_test():
    print("Connecting to database...")
    db = Database(settings.database_url)
    await db.connect()
    conn = db.get_connection()

    print("Setting up repositories and services...")
    orch_repo = OrchestrationRepository(conn)
    error_repo = ErrorEventRepository(conn)
    error_service = ErrorEventService(error_repo)

    # Create a simple pipeline with one failing step
    pipeline = PipelineDefinition(
        pipeline_type="test_verification_pipeline",
        steps=[
            StepDefinition(name="failing_step", depends_on=[]),
        ],
    )

    step_registry = {
        "failing_step": failing_step,
    }

    orch_service = OrchestrationService(orch_repo, step_registry, error_event_service=error_service)

    print("Counting existing orchestration errors before test...")
    count_before = await error_repo.count_error_events(
        ErrorEventQuery(source=ErrorSource.ORCHESTRATION)
    )
    print(f"Orchestration errors before: {count_before}")

    print("Executing pipeline with failing step...")
    scope_key = f"day:{datetime.now().strftime('%Y-%m-%d')}"
    try:
        run = await orch_service.execute_pipeline(
            pipeline,
            scope_key,
            metadata={"test": "orchestration_error_mirroring_verification"},
        )
        print(f"Orchestration run completed with status: {run.status}")
        print(f"Steps failed: {run.steps_failed}")
    except Exception as e:
        print(f"Orchestration execution raised exception: {e}")

    print("Counting orchestration errors after test...")
    count_after = await error_repo.count_error_events(
        ErrorEventQuery(source=ErrorSource.ORCHESTRATION)
    )
    print(f"Orchestration errors after: {count_after}")

    if count_after > count_before:
        print("SUCCESS: Orchestration errors were created!")
        
        # Get the new orchestration errors
        new_events = await error_repo.list_error_events(
            ErrorEventQuery(source=ErrorSource.ORCHESTRATION, limit=100)
        )
        
        # Filter to only events from this test run
        test_events = [e for e in new_events if "test_verification_pipeline" in (e.context or {}).get("pipeline_type", "")]
        
        print(f"Found {len(test_events)} orchestration error events from test:")
        for i, event in enumerate(test_events):
            print(f"\nEvent {i+1}:")
            print(f"  ID: {event.id}")
            print(f"  Timestamp: {event.timestamp}")
            print(f"  Level: {event.level}")
            print(f"  Source: {event.source}")
            print(f"  Error Type: {event.error_type}")
            print(f"  Message: {event.message}")
            print(f"  Correlation ID: {event.correlation_id}")
            print(f"  Context: {json.dumps(event.context, indent=2, default=str)}")
            
            # Verify required fields
            assert event.source == ErrorSource.ORCHESTRATION, f"Expected source=orchestration, got {event.source}"
            assert event.context is not None, "Context should not be None"
            assert "run_id" in event.context, "Context should contain run_id"
            assert "step_name" in event.context, "Context should contain step_name"
            print("  ✓ All required fields present and correct")
        
        print("\n✅ VERIFICATION SUCCESSFUL: Orchestration failures are properly mirrored to error_events")
        return True
    else:
        print("❌ VERIFICATION FAILED: No new orchestration errors were created")
        # Show all current orchestration errors anyway
        all_events = await error_repo.list_error_events(
            ErrorEventQuery(source=ErrorSource.ORCHESTRATION, limit=100)
        )
        print(f"Total orchestration events in DB: {len(all_events)}")
        for event in all_events:
            print(f"  - {event.id}: {event.message}")
        return False


if __name__ == "__main__":
    success = asyncio.run(run_test())
    sys.exit(0 if success else 1)