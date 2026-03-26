"""Orchestration repository (SQL only)."""

from datetime import datetime
from typing import Optional, List, Any
import logging
import aiosqlite

from opti.domains.orchestration.models import (
    OrchestrationRun,
    OrchestrationStep,
    OrchestrationStepAttempt,
    OrchestrationScopeLock,
    OrchestrationStatus
)
from opti.core.errors import DatabaseError, NotFoundError

logger = logging.getLogger(__name__)

def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None

def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None

class OrchestrationRepository:
    """Repository for orchestration data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    def _row_to_run(self, row: Any) -> OrchestrationRun:
        return OrchestrationRun(
            run_id=row["run_id"],
            pipeline_type=row["pipeline_type"],
            scope_key=row["scope_key"],
            status=OrchestrationStatus(row["status"]),
            started_at=_from_iso(row["started_at"]),
            finished_at=_from_iso(row["finished_at"]),
            steps_total=row["steps_total"],
            steps_completed=row["steps_completed"],
            steps_failed=row["steps_failed"],
            metadata_json=row["metadata_json"]
        )

    def _row_to_step(self, row: Any) -> OrchestrationStep:
        return OrchestrationStep(
            run_id=row["run_id"],
            step_name=row["step_name"],
            status=OrchestrationStatus(row["status"]),
            depends_on_json=row["depends_on_json"],
            idempotency_key=row["idempotency_key"],
            output_summary_json=row["output_summary_json"],
            started_at=_from_iso(row["started_at"]),
            finished_at=_from_iso(row["finished_at"]),
            attempt_count=row["attempt_count"]
        )

    def _row_to_attempt(self, row: Any) -> OrchestrationStepAttempt:
        return OrchestrationStepAttempt(
            attempt_id=row["attempt_id"],
            run_id=row["run_id"],
            step_name=row["step_name"],
            attempt_number=row["attempt_number"],
            status=OrchestrationStatus(row["status"]),
            error_code=row["error_code"],
            error_message=row["error_message"],
            error_details_json=row["error_details_json"],
            started_at=_from_iso(row["started_at"]),
            finished_at=_from_iso(row["finished_at"])
        )

    # --- Runs ---

    async def create_run(self, run: OrchestrationRun) -> OrchestrationRun:
        try:
            query = """
                INSERT INTO orchestration_runs (
                    run_id, pipeline_type, scope_key, status, started_at, 
                    steps_total, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                RETURNING *
            """
            params = [
                run.run_id, run.pipeline_type, run.scope_key, run.status.value,
                _to_iso(run.started_at), run.steps_total, run.metadata_json
            ]
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_run(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create orchestration run: {e}")

    async def get_run(self, run_id: str) -> OrchestrationRun:
        query = "SELECT * FROM orchestration_runs WHERE run_id = ?"
        cursor = await self.connection.execute(query, (run_id,))
        row = await cursor.fetchone()
        if not row:
            raise NotFoundError(f"Orchestration run {run_id} not found")
        return self._row_to_run(row)

    async def update_run(self, run_id: str, **kwargs) -> OrchestrationRun:
        try:
            updates = []
            params = []
            for field, value in kwargs.items():
                if field == "status" and isinstance(value, OrchestrationStatus):
                    value = value.value
                elif isinstance(value, datetime):
                    value = _to_iso(value)
                updates.append(f"{field} = ?")
                params.append(value)
            
            if not updates:
                return await self.get_run(run_id)
            
            params.append(run_id)
            query = f"UPDATE orchestration_runs SET {', '.join(updates)} WHERE run_id = ? RETURNING *"
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_run(row)
        except Exception as e:
            raise DatabaseError(f"Failed to update orchestration run {run_id}: {e}")

    async def find_active_run(self, scope_key: str) -> Optional[OrchestrationRun]:
        """Find an existing failed or running run for a scope key."""
        query = """
            SELECT * FROM orchestration_runs 
            WHERE scope_key = ? 
            AND status IN ('running', 'failed', 'pending')
            ORDER BY started_at DESC LIMIT 1
        """
        cursor = await self.connection.execute(query, (scope_key,))
        row = await cursor.fetchone()
        return self._row_to_run(row) if row else None

    # --- Steps ---

    async def create_step(self, step: OrchestrationStep) -> OrchestrationStep:
        try:
            query = """
                INSERT INTO orchestration_steps (
                    run_id, step_name, status, depends_on_json, idempotency_key
                ) VALUES (?, ?, ?, ?, ?)
                RETURNING *
            """
            params = [
                step.run_id, step.step_name, step.status.value, 
                step.depends_on_json, step.idempotency_key
            ]
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_step(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create orchestration step: {e}")

    async def get_step(self, run_id: str, step_name: str) -> OrchestrationStep:
        query = "SELECT * FROM orchestration_steps WHERE run_id = ? AND step_name = ?"
        cursor = await self.connection.execute(query, (run_id, step_name))
        row = await cursor.fetchone()
        if not row:
            raise NotFoundError(f"Orchestration step {step_name} in run {run_id} not found")
        return self._row_to_step(row)

    async def list_steps(self, run_id: str) -> List[OrchestrationStep]:
        query = "SELECT * FROM orchestration_steps WHERE run_id = ?"
        cursor = await self.connection.execute(query, (run_id,))
        rows = await cursor.fetchall()
        return [self._row_to_step(row) for row in rows]

    async def update_step(self, run_id: str, step_name: str, **kwargs) -> OrchestrationStep:
        try:
            updates = []
            params = []
            for field, value in kwargs.items():
                if field == "status" and isinstance(value, OrchestrationStatus):
                    value = value.value
                elif isinstance(value, datetime):
                    value = _to_iso(value)
                updates.append(f"{field} = ?")
                params.append(value)
            
            if not updates:
                return await self.get_step(run_id, step_name)
            
            params.extend([run_id, step_name])
            query = f"UPDATE orchestration_steps SET {', '.join(updates)} WHERE run_id = ? AND step_name = ? RETURNING *"
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_step(row)
        except Exception as e:
            raise DatabaseError(f"Failed to update orchestration step {step_name} in run {run_id}: {e}")

    # --- Attempts ---

    async def create_attempt(self, attempt: OrchestrationStepAttempt) -> OrchestrationStepAttempt:
        try:
            query = """
                INSERT INTO orchestration_step_attempts (
                    run_id, step_name, attempt_number, status, error_code, error_message, error_details_json, started_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING *
            """
            params = [
                attempt.run_id, attempt.step_name, attempt.attempt_number, 
                attempt.status.value, attempt.error_code, attempt.error_message,
                attempt.error_details_json, _to_iso(attempt.started_at)
            ]
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_attempt(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create orchestration step attempt: {e}")

    async def update_attempt(self, attempt_id: int, **kwargs) -> OrchestrationStepAttempt:
        try:
            updates = []
            params = []
            for field, value in kwargs.items():
                if field == "status" and isinstance(value, OrchestrationStatus):
                    value = value.value
                elif isinstance(value, datetime):
                    value = _to_iso(value)
                updates.append(f"{field} = ?")
                params.append(value)
            
            params.append(attempt_id)
            query = f"UPDATE orchestration_step_attempts SET {', '.join(updates)} WHERE attempt_id = ? RETURNING *"
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_attempt(row)
        except Exception as e:
            raise DatabaseError(f"Failed to update orchestration step attempt {attempt_id}: {e}")

    # --- Locks ---

    async def acquire_lock(self, scope_key: str, run_id: str, expiry_minutes: int = 60) -> bool:
        """
        Atomically acquire a lock for a scope.
        Returns True if acquired, False if already locked by another run.
        """
        now = datetime.now()
        expires_at = _to_iso(datetime.fromtimestamp(now.timestamp() + expiry_minutes * 60))
        
        try:
            # Wrap in IMMEDIATE transaction to prevent race conditions
            await self.connection.execute("BEGIN IMMEDIATE")
            
            # 1. Try to insert
            insert_query = """
                INSERT INTO orchestration_scope_locks (scope_key, run_id, heartbeat_at, expires_at)
                VALUES (?, ?, ?, ?)
            """
            await self.connection.execute(insert_query, (scope_key, run_id, _to_iso(now), expires_at))
            await self.connection.commit()
            return True
        except aiosqlite.IntegrityError:
            # Rollback on integrity error
            await self.connection.rollback()
            
            # 2. Check for zombie lock recovery
            await self.connection.execute("BEGIN IMMEDIATE")
            select_query = "SELECT expires_at, run_id FROM orchestration_scope_locks WHERE scope_key = ?"
            cursor = await self.connection.execute(select_query, (scope_key,))
            row = await cursor.fetchone()
            
            if row:
                if row["run_id"] == run_id:
                    await self.connection.commit()
                    return True # Already held by us
                
                exp = _from_iso(row["expires_at"])
                if exp and exp < now:
                    logger.warning(f"Clearing zombie lock for scope {scope_key} (expired at {exp})")
                    await self.connection.execute("DELETE FROM orchestration_scope_locks WHERE scope_key = ?", (scope_key,))
                    # Retry insert
                    try:
                        insert_retry_query = """
                            INSERT INTO orchestration_scope_locks (scope_key, run_id, heartbeat_at, expires_at)
                            VALUES (?, ?, ?, ?)
                        """
                        await self.connection.execute(insert_retry_query, (scope_key, run_id, _to_iso(now), expires_at))
                        await self.connection.commit()
                        return True
                    except aiosqlite.IntegrityError:
                        await self.connection.rollback()
                        return False
            await self.connection.commit()
            return False

    async def release_lock(self, scope_key: str, run_id: str) -> None:
        await self.connection.execute(
            "DELETE FROM orchestration_scope_locks WHERE scope_key = ? AND run_id = ?",
            (scope_key, run_id)
        )
        await self.connection.commit()

    async def heartbeat_lock(self, scope_key: str, run_id: str, expiry_minutes: int = 60) -> None:
        now = datetime.now()
        expires_at = _to_iso(datetime.fromtimestamp(now.timestamp() + expiry_minutes * 60))
        await self.connection.execute(
            "UPDATE orchestration_scope_locks SET heartbeat_at = ?, expires_at = ? WHERE scope_key = ? AND run_id = ?",
            (_to_iso(now), expires_at, scope_key, run_id)
        )
        await self.connection.commit()
