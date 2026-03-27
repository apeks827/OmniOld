"""Manual test for the current daily orchestration pipeline."""

import asyncio
import os
import tempfile
from pathlib import Path

import aiosqlite
import pytest

from opti.domains.inbox.repository import InboxRepository
from opti.domains.inbox.service import InboxService
from opti.domains.orchestration.models import OrchestrationStatus
from opti.domains.orchestration.pipeline_definitions import DAILY_PIPELINE
from opti.domains.orchestration.registry import build_default_registry
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService

pytestmark = [pytest.mark.manual, pytest.mark.asyncio]

# Import setup from foundation test or replicate
WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = WORKSPACE_ROOT / "opti" / "db" / "migrations"
if not MIGRATIONS_DIR.exists():
    MIGRATIONS_DIR = WORKSPACE_ROOT / "opti" / "opti" / "db" / "migrations"

async def setup_test_database():
    """Create a temporary database with all migrations applied."""
    temp_db_fd, temp_db_path = tempfile.mkstemp(suffix='.db')
    os.close(temp_db_fd)
    os.unlink(temp_db_path)

    conn = await aiosqlite.connect(temp_db_path)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA foreign_keys = ON")
    
    migration_files = sorted([f.name for f in MIGRATIONS_DIR.glob('*.sql')])
    for migration_file in migration_files:
        with open(MIGRATIONS_DIR / migration_file, 'r') as f:
            await conn.executescript(f.read())
    
    await conn.commit()
    return conn, temp_db_path

async def test_daily_pipeline():
    """Test the complete current daily pipeline with truthful step expectations."""
    print("\n=== Testing Daily Orchestration Pipeline ===")

    conn, db_path = await setup_test_database()

    try:
        # 1. Setup mock data
        inbox_service = InboxService(InboxRepository(conn))
        task_service = TaskService(TaskRepository(conn))

        await inbox_service.capture("Orchestration test item 1", "test")
        await inbox_service.capture("Orchestration test item 2", "test")

        from opti.domains.tasks.models import TaskPriority
        await task_service.create_task("Test task high priority", priority=TaskPriority.HIGH)
        await task_service.create_task("Test task low priority", priority=TaskPriority.LOW)

        # 2. Build orchestration engine
        registry = await build_default_registry(conn)
        repository = OrchestrationRepository(conn)
        service = OrchestrationService(repository, registry.as_dict())

        # 3. Execute daily pipeline
        date_str = "2026-03-26"
        scope_key = f"day:{date_str}"
        expected_step_names = [step.name for step in DAILY_PIPELINE.steps]

        print(f"Running pipeline for {scope_key}...")
        print(f"Expected steps ({len(expected_step_names)}): {', '.join(expected_step_names)}")
        run = await service.execute_pipeline(DAILY_PIPELINE, scope_key)

        # 4. Verification
        print(f"Run ID: {run.run_id}")
        print(f"Status: {run.status}")
        print(f"Steps: {run.steps_completed}/{run.steps_total}")

        assert run.status == OrchestrationStatus.COMPLETED
        assert run.steps_total == len(expected_step_names)
        assert run.steps_completed == len(expected_step_names)
        assert run.steps_failed == 0

        # Verify specific step outputs and that the executed steps match the active pipeline definition.
        steps = await repository.list_steps(run.run_id)
        actual_step_names = [step.step_name for step in steps]
        assert actual_step_names == expected_step_names

        for step in steps:
            print(f"Step {step.step_name}: {step.status}")
            assert step.status == OrchestrationStatus.COMPLETED
            assert step.output_summary_json is not None

        # Verify scope locking
        locks = await conn.execute("SELECT * FROM orchestration_scope_locks")
        locks_rows = await locks.fetchall()
        assert len(locks_rows) == 0, "Locks should be released"

        print("\n✅ Daily pipeline manual test passed!")

    finally:
        await conn.close()
        os.unlink(db_path)

if __name__ == "__main__":
    asyncio.run(test_daily_pipeline())
