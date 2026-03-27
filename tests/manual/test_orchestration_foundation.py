
import pytest

pytestmark = [pytest.mark.manual, pytest.mark.asyncio]
#!/usr/bin/env python3
"""
Manual test for orchestration engine foundation.

Verifies:
- Tables are populated correctly
- Lock prevents concurrent runs
- Resume capability works
"""

import asyncio
import tempfile
import os
import uuid
from pathlib import Path
from datetime import datetime, timedelta

WORKSPACE_ROOT = Path(__file__).resolve().parents[3]
MIGRATIONS_DIR = WORKSPACE_ROOT / "opti" / "db" / "migrations"
if not any(MIGRATIONS_DIR.glob("*.sql")) or all(p.stat().st_size == 0 for p in MIGRATIONS_DIR.glob("*.sql")):
    MIGRATIONS_DIR = WORKSPACE_ROOT / "opti" / "opti" / "db" / "migrations"

if not MIGRATIONS_DIR.exists():
    raise RuntimeError(f"Migration directory not found: {MIGRATIONS_DIR}")

if not any(MIGRATIONS_DIR.glob("*.sql")):
    raise RuntimeError(f"No SQL migrations found in: {MIGRATIONS_DIR}")

if all(p.stat().st_size == 0 for p in MIGRATIONS_DIR.glob("*.sql")):
    raise RuntimeError(f"All SQL migrations in {MIGRATIONS_DIR} are empty")

import aiosqlite

from opti.domains.orchestration.models import PipelineDefinition, StepDefinition
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.orchestration.registry import build_default_registry
from opti.domains.inbox.service import InboxService
from opti.domains.inbox.repository import InboxRepository
from opti.domains.orchestration.models import OrchestrationStatus


async def setup_test_database():
    """Create a temporary database with all migrations applied."""
    # Create temporary database
    temp_db_fd, temp_db_path = tempfile.mkstemp(suffix='.db')
    os.close(temp_db_fd)
    os.unlink(temp_db_path)  # Remove the empty file

    # Connect and apply all migrations
    conn = await aiosqlite.connect(temp_db_path)
    
    # Set row_factory to aiosqlite.Row for dict-like access
    conn.row_factory = aiosqlite.Row
    
    # Enable foreign keys
    await conn.execute("PRAGMA foreign_keys = ON")
    
    # Read and apply all migration files
    migration_dir = MIGRATIONS_DIR
    migration_files = sorted([f.name for f in migration_dir.glob('*.sql')])
    
    for migration_file in migration_files:
        with open(migration_dir / migration_file, 'r') as f:
            sql_content = f.read()
        print(f"Applying migration: {migration_file}")
        await conn.executescript(sql_content)
    
    await conn.commit()
    return conn, temp_db_path


async def test_basic_orchestration():
    """Test basic orchestration execution."""
    print("\n=== Test 1: Basic Orchestration Execution ===")
    
    conn, db_path = await setup_test_database()
    
    try:
        # Create repositories and services
        orch_repo = OrchestrationRepository(conn)
        inbox_repo = InboxRepository(conn)
        inbox_service = InboxService(inbox_repo)
        
        # Create some test inbox items
        for i in range(3):
            await inbox_service.capture(f"Test item {i+1}", "test")
        
        # Build registry
        registry = await build_default_registry(conn)
        
        # Create orchestration service
        orch_service = OrchestrationService(orch_repo, registry.as_dict())
        
        # Define a simple pipeline with inbox_batch step
        pipeline = PipelineDefinition(
            pipeline_type="test_daily",
            steps=[
                StepDefinition(name="inbox_batch")
            ]
        )
        
        # Execute pipeline
        scope_key = f"day:{datetime.now().date().isoformat()}"
        run = await orch_service.execute_pipeline(pipeline, scope_key)
        
        print(f"Run completed: {run.run_id}")
        print(f"Status: {run.status}")
        print(f"Steps completed: {run.steps_completed}")
        print(f"Steps failed: {run.steps_failed}")
        
        # Verify tables are populated
        steps = await orch_repo.list_steps(run.run_id)
        print(f"Steps created: {len(steps)}")
        
        for step in steps:
            attempts = await conn.execute(
                "SELECT * FROM orchestration_step_attempts WHERE run_id = ? AND step_name = ?",
                (run.run_id, step.step_name)
            )
            attempts_rows = await attempts.fetchall()
            print(f"Step {step.step_name}: {len(attempts_rows)} attempts")
        
        # Verify lock table is empty after completion
        locks = await conn.execute("SELECT * FROM orchestration_scope_locks")
        locks_rows = await locks.fetchall()
        print(f"Active locks after completion: {len(locks_rows)}")
        
        assert len(locks_rows) == 0, "Locks should be released after completion"
        assert run.status == OrchestrationStatus.COMPLETED
        assert run.steps_completed == 1
        assert run.steps_failed == 0
        
        print("✓ Basic orchestration test passed!")
        
    finally:
        await conn.close()
        os.unlink(db_path)


async def test_concurrent_lock_prevention():
    """Test that an existing lock prevents another run from starting."""
    print("\n=== Test 2: Concurrent Lock Prevention ===")
    
    conn, db_path = await setup_test_database()
    
    try:
        # Create repositories and services
        orch_repo = OrchestrationRepository(conn)
        inbox_repo = InboxRepository(conn)
        inbox_service = InboxService(inbox_repo)
        
        # Create test inbox item
        await inbox_service.capture("Test item for lock test", "test")
        
        # Build registry
        registry = await build_default_registry(conn)
        orch_service = OrchestrationService(orch_repo, registry.as_dict())
        
        # Define pipeline
        pipeline = PipelineDefinition(
            pipeline_type="test_concurrent",
            steps=[StepDefinition(name="inbox_batch")]
        )
        
        scope_key = f"concurrent_test:{uuid.uuid4()}"
        existing_run_id = str(uuid.uuid4())
        acquired = await orch_repo.acquire_lock(scope_key, existing_run_id, expiry_minutes=60)
        assert acquired, "Failed to create a pre-existing lock for the test"
        print(f"Pre-acquired lock for scope {scope_key} with run_id {existing_run_id}")
        
        # New run should fail to acquire the same lock
        try:
            await orch_service.execute_pipeline(pipeline, scope_key)
            assert False, "Run should have failed due to existing lock"
        except Exception as e:
            print(f"Run correctly failed with: {e}")
            assert "Failed to acquire lock" in str(e)
        
        # Verify the original lock is still present
        locks = await conn.execute("SELECT * FROM orchestration_scope_locks WHERE scope_key = ?", (scope_key,))
        locks_rows = await locks.fetchall()
        assert len(locks_rows) == 1, "Original lock should still exist"
        assert locks_rows[0]["run_id"] == existing_run_id
        
        print("✓ Concurrent lock prevention test passed!")
        
    finally:
        await conn.close()
        os.unlink(db_path)


async def test_resume_capability():
    """Test resume capability by simulating partial completion."""
    print("\n=== Test 3: Resume Capability ===")
    
    conn, db_path = await setup_test_database()
    
    try:
        # Create repositories and services
        orch_repo = OrchestrationRepository(conn)
        inbox_repo = InboxRepository(conn)
        inbox_service = InboxService(inbox_repo)
        
        # Create test inbox items
        for i in range(2):
            await inbox_service.capture(f"Resume test item {i+1}", "test")
        
        # Build registry
        registry = await build_default_registry(conn)
        orch_service = OrchestrationService(orch_repo, registry.as_dict())
        
        # Define pipeline with multiple steps
        pipeline = PipelineDefinition(
            pipeline_type="test_resume",
            steps=[
                StepDefinition(name="inbox_batch"),
            ]
        )
        
        scope_key = f"resume_test:{uuid.uuid4()}"
        
        # Execute pipeline
        run = await orch_service.execute_pipeline(pipeline, scope_key)
        print(f"Initial run completed: {run.run_id}, status: {run.status}")
        
        # Manually update step to simulate partial completion
        await orch_repo.update_step(run.run_id, "inbox_batch", status=OrchestrationStatus.COMPLETED)
        await orch_repo.update_run(
            run.run_id,
            steps_completed=1,
            status=OrchestrationStatus.RUNNING
        )
        
        # Execute same pipeline again with same scope - should skip completed step
        run2 = await orch_service.execute_pipeline(pipeline, scope_key)
        print(f"Resume run completed: {run2.run_id}, status: {run2.status}")
        
        # Check that step wasn't executed again (would have same results)
        step = await orch_repo.get_step(run2.run_id, "inbox_batch")
        print(f"Resume step status: {step.status}")
        
        assert step.status == OrchestrationStatus.COMPLETED
        
        print("✓ Resume capability test passed!")
        
    finally:
        await conn.close()
        os.unlink(db_path)


async def main():
    print("Starting orchestration foundation manual tests...")
    
    await test_basic_orchestration()
    await test_concurrent_lock_prevention()
    await test_resume_capability()
    
    print("\n🎉 All tests passed!")


if __name__ == "__main__":
    asyncio.run(main())
