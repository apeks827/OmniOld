"""Orchestration CLI commands."""

import logging
import asyncio
from typing import Optional
from datetime import datetime

from opti.core.db import get_db
from opti.domains.orchestration.repository import OrchestrationRepository
from opti.domains.orchestration.service import OrchestrationService
from opti.domains.orchestration.registry import build_default_registry
from opti.domains.orchestration.pipeline_definitions import DAILY_PIPELINE

logger = logging.getLogger(__name__)

async def run_daily_orchestration(date_str: Optional[str] = None):
    """
    Run the daily orchestration pipeline for a specific date.
    
    Args:
        date_str: Date in YYYY-MM-DD format. Defaults to today.
    """
    if not date_str:
        date_str = datetime.now().date().isoformat()
    
    scope_key = f"day:{date_str}"
    
    db = get_db()
    await db.connect()
    
    try:
        connection = db.get_connection()
        
        # Build registry and repository
        registry = await build_default_registry(connection)
        repository = OrchestrationRepository(connection)
        
        # Create service
        service = OrchestrationService(repository, registry.as_dict())
        
        print(f"🚀 Starting daily orchestration for {date_str} (scope: {scope_key})...")
        
        # Run pipeline
        run = await service.execute_pipeline(
            DAILY_PIPELINE,
            scope_key,
            metadata={"source": "cli", "triggered_at": datetime.now().isoformat()}
        )
        
        print(f"✅ Daily orchestration {run.run_id} finished with status: {run.status}")
        print(f"📊 Progress: {run.steps_completed}/{run.steps_total} steps completed")
        
        if run.steps_failed > 0:
            print(f"❌ {run.steps_failed} steps failed. Check orchestration_step_attempts for details.")
            
        return run
        
    finally:
        await db.disconnect()

if __name__ == "__main__":
    # Simple execution for testing
    import sys
    d = sys.argv[1] if len(sys.argv) > 1 else None
    logging.basicConfig(level=logging.INFO)
    asyncio.run(run_daily_orchestration(d))
