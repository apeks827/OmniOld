
import pytest

pytestmark = [pytest.mark.manual, pytest.mark.asyncio]

import asyncio
import os
import tempfile
from pathlib import Path
from datetime import datetime
import aiosqlite

from opti.domains.orchestration.models import OrchestrationStatus
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.orchestration.registry import build_default_registry
from opti.domains.orchestration.pipeline_definitions import DAILY_PIPELINE
from opti.core.errors import DatabaseError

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

async def test_lock_blocking():
    print("\n=== Testing Orchestration Lock Blocking ===")
    conn, db_path = await setup_test_database()
    try:
        registry = await build_default_registry(conn)
        repository = OrchestrationRepository(conn)
        service = OrchestrationService(repository, registry.as_dict())
        
        scope_key = "test:lock"
        run_id_fake = "already-running-id"
        
        # Pre-acquire lock manually
        await repository.acquire_lock(scope_key, run_id_fake)
        print(f"Manually acquired lock for {scope_key} with run_id {run_id_fake}")
        
        # Try to execute pipeline on same scope
        print("Attempting to execute pipeline on locked scope...")
        try:
            await service.execute_pipeline(DAILY_PIPELINE, scope_key)
            print("❌ FAILED: Pipeline executed despite lock!")
        except DatabaseError as e:
            print(f"✅ PASSED: Caught expected error: {e}")
            
    finally:
        await conn.close()
        os.unlink(db_path)

if __name__ == "__main__":
    asyncio.run(test_lock_blocking())
