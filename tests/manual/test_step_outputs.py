
import pytest

pytestmark = [pytest.mark.manual, pytest.mark.asyncio]
import asyncio
import os
import tempfile
from pathlib import Path
from datetime import datetime
import json
import aiosqlite

from opti.domains.orchestration.models import OrchestrationStatus
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.orchestration.registry import build_default_registry
from opti.domains.orchestration.pipeline_definitions import DAILY_PIPELINE
from opti.domains.inbox.service import InboxService
from opti.domains.inbox.repository import InboxRepository
from opti.domains.tasks.repository import TaskRepository
from opti.domains.tasks.service import TaskService

WORKSPACE_ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS_DIR = WORKSPACE_ROOT / "opti" / "db" / "migrations"
if not MIGRATIONS_DIR.exists():
    MIGRATIONS_DIR = WORKSPACE_ROOT / "opti" / "opti" / "db" / "migrations"

async def setup_test_database():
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

async def test_step_outputs():
    print("\n=== Testing Individual Step Outputs ===")
    conn, db_path = await setup_test_database()
    
    try:
        # Setup mock data
        inbox_service = InboxService(InboxRepository(conn))
        task_service = TaskService(TaskRepository(conn))
        
        await inbox_service.capture("Orchestration test item 1", "test")
        await inbox_service.capture("Orchestration test item 2", "test")
        
        from opti.domains.tasks.models import TaskPriority
        await task_service.create_task("Test task high priority", priority=TaskPriority.HIGH)
        await task_service.create_task("Test task low priority", priority=TaskPriority.LOW)
        
        # Build orchestration engine
        registry = await build_default_registry(conn)
        repository = OrchestrationRepository(conn)
        service = OrchestrationService(repository, registry.as_dict())
        
        # Execute daily pipeline
        date_str = "2026-03-26"
        scope_key = f"day:{date_str}"
        
        print(f"Running pipeline for {scope_key}...")
        run = await service.execute_pipeline(DAILY_PIPELINE, scope_key)
        
        # Check individual step outputs
        steps = await repository.list_steps(run.run_id)
        print(f"\nStep outputs:")
        for step in steps:
            print(f"Step {step.step_name}:")
            if step.output_summary_json:
                output = json.loads(step.output_summary_json)
                print(f"  Status: {step.status}")
                print(f"  Output: {json.dumps(output, indent=2)[:200]}...")
                print(f"  Output keys: {list(output.keys())}")
            else:
                print(f"  Status: {step.status}")
                print(f"  Output: None")
            print()
        
        # Verify locks are released
        locks = await conn.execute("SELECT * FROM orchestration_scope_locks")
        locks_rows = await locks.fetchall()
        print(f"Locks after execution: {len(locks_rows)} (should be 0)")
        
        print("\n✅ Step output verification completed!")
        
    finally:
        await conn.close()
        os.unlink(db_path)

if __name__ == "__main__":
    asyncio.run(test_step_outputs())
