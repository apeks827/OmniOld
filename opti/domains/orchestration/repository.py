"""Orchestration repository (SQL only)."""

from datetime import datetime
from typing import Any, Dict, List, Optional
import logging

import aiosqlite

from opti.core.errors import DatabaseError, NotFoundError
from opti.domains.orchestration.models import (
    OrchestrationRun,
    OrchestrationScopeLock,
    OrchestrationStatus,
    OrchestrationStep,
    OrchestrationStepAttempt,
)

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
            metadata_json=row["metadata_json"],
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
            attempt_count=row["attempt_count"],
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
            finished_at=_from_iso(row["finished_at"]),
        )

    def _row_to_lock(self, row: Any) -> OrchestrationScopeLock:
        return OrchestrationScopeLock(
            scope_key=row["scope_key"],
            run_id=row["run_id"],
            heartbeat_at=_from_iso(row["heartbeat_at"]),
            expires_at=_from_iso(row["expires_at"]),
        )

    # --- Runs ---

    async def create_run(self, run: OrchestrationRun) -> OrchestrationRun:
        try:
            query = """
                INSERT INTO orchestration_runs (
                    run_id, pipeline_type, scope_key, status, started_at,
                    finished_at, steps_total, steps_completed, steps_failed, metadata_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING *
            """
            params = [
                run.run_id,
                run.pipeline_type,
                run.scope_key,
                run.status.value,
                _to_iso(run.started_at),
                _to_iso(run.finished_at),
                run.steps_total,
                run.steps_completed,
                run.steps_failed,
                run.metadata_json,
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
            updates: list[str] = []
            params: list[Any] = []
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

    async def get_latest_run(self, pipeline_type: str = "daily_orchestration") -> Optional[OrchestrationRun]:
        query = """
            SELECT * FROM orchestration_runs
            WHERE pipeline_type = ?
            ORDER BY started_at DESC, rowid DESC
            LIMIT 1
        """
        cursor = await self.connection.execute(query, (pipeline_type,))
        row = await cursor.fetchone()
        return self._row_to_run(row) if row else None

    async def list_runs(
        self,
        limit: int = 20,
        offset: int = 0,
        status_filter: Optional[str] = None,
        pipeline_type: str = "daily_orchestration",
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
    ) -> tuple[List[OrchestrationRun], int]:
        where = ["pipeline_type = ?"]
        params: list[Any] = [pipeline_type]

        if status_filter:
            where.append("status = ?")
            params.append(status_filter)

        if from_date:
            where.append("started_at >= ?")
            params.append(f"{from_date} 00:00:00")

        if to_date:
            where.append("started_at <= ?")
            params.append(f"{to_date} 23:59:59")

        where_sql = " AND ".join(where)

        list_query = f"""
            SELECT * FROM orchestration_runs
            WHERE {where_sql}
            ORDER BY started_at DESC, rowid DESC
            LIMIT ? OFFSET ?
        """
        list_params = [*params, limit, offset]
        cursor = await self.connection.execute(list_query, list_params)
        rows = await cursor.fetchall()

        count_query = f"SELECT COUNT(*) AS count FROM orchestration_runs WHERE {where_sql}"
        count_cursor = await self.connection.execute(count_query, params)
        count_row = await count_cursor.fetchone()
        total = count_row["count"] if count_row else 0

        return [self._row_to_run(row) for row in rows], total

    async def get_run_stats(
        self,
        days_back: int = 7,
        pipeline_type: str = "daily_orchestration",
    ) -> Dict[str, Any]:
        """Get aggregated statistics for orchestration runs."""
        query = """
            WITH date_range AS (
                SELECT datetime('now', '-{} days') as cutoff_date
            ),
            run_stats AS (
                SELECT 
                    COUNT(*) as total_runs,
                    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as successful_runs,
                    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) as failed_runs,
                    AVG(
                        CASE 
                            WHEN finished_at IS NOT NULL AND started_at IS NOT NULL 
                            THEN CAST((julianday(finished_at) - julianday(started_at)) * 86400 AS REAL)
                            ELSE NULL 
                        END
                    ) as avg_duration_seconds
                FROM orchestration_runs
                WHERE pipeline_type = ?
                  AND started_at >= (SELECT cutoff_date FROM date_range)
            )
            SELECT 
                total_runs,
                successful_runs,
                failed_runs,
                avg_duration_seconds,
                CASE 
                    WHEN total_runs > 0 
                    THEN CAST(successful_runs AS REAL) * 100 / total_runs 
                    ELSE 0 
                END as success_rate_percent
            FROM run_stats
        """.format(days_back)
        
        cursor = await self.connection.execute(query, (pipeline_type,))
        row = await cursor.fetchone()
        
        if not row:
            return {
                "period_days": days_back,
                "total_runs": 0,
                "successful_runs": 0,
                "failed_runs": 0,
                "avg_duration_seconds": None,
                "success_rate_percent": 0,
                "failure_reasons": {}
            }
        
        # Get failure reasons breakdown
        failure_reasons_query = """
            SELECT 
                sea.error_code,
                COUNT(*) as count
            FROM orchestration_runs r
            LEFT JOIN orchestration_steps s ON r.run_id = s.run_id
            LEFT JOIN orchestration_step_attempts sea ON s.run_id = sea.run_id AND s.step_name = sea.step_name
            WHERE r.pipeline_type = ?
              AND r.started_at >= datetime('now', '-{} days')
              AND r.status = 'failed'
              AND sea.error_code IS NOT NULL
            GROUP BY sea.error_code
            ORDER BY count DESC
        """.format(days_back)
        
        failure_cursor = await self.connection.execute(failure_reasons_query, (pipeline_type,))
        failure_rows = await failure_cursor.fetchall()
        failure_reasons = {row["error_code"]: row["count"] for row in failure_rows}
        
        return {
            "period_days": days_back,
            "total_runs": row["total_runs"],
            "successful_runs": row["successful_runs"],
            "failed_runs": row["failed_runs"],
            "avg_duration_seconds": round(row["avg_duration_seconds"], 2) if row["avg_duration_seconds"] else None,
            "success_rate_percent": round(row["success_rate_percent"], 2),
            "failure_reasons": failure_reasons
        }

    # --- Steps ---

    async def create_step(self, step: OrchestrationStep) -> OrchestrationStep:
        try:
            query = """
                INSERT INTO orchestration_steps (
                    run_id, step_name, status, depends_on_json, idempotency_key,
                    output_summary_json, started_at, finished_at, attempt_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING *
            """
            params = [
                step.run_id,
                step.step_name,
                step.status.value,
                step.depends_on_json,
                step.idempotency_key,
                step.output_summary_json,
                _to_iso(step.started_at),
                _to_iso(step.finished_at),
                step.attempt_count,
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
            updates: list[str] = []
            params: list[Any] = []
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
            query = (
                f"UPDATE orchestration_steps SET {', '.join(updates)} "
                "WHERE run_id = ? AND step_name = ? RETURNING *"
            )
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_step(row)
        except Exception as e:
            raise DatabaseError(f"Failed to update orchestration step {step_name} in run {run_id}: {e}")

    async def bulk_update_step_statuses(
        self,
        run_id: str,
        step_names: List[str],
        status: OrchestrationStatus,
        finished_at: Optional[datetime] = None,
    ) -> None:
        if not step_names:
            return

        try:
            placeholders = ", ".join(["?"] * len(step_names))
            params: list[Any] = [status.value, _to_iso(finished_at), run_id, *step_names]
            query = f"""
                UPDATE orchestration_steps
                SET status = ?, finished_at = COALESCE(finished_at, ?)
                WHERE run_id = ?
                  AND step_name IN ({placeholders})
                  AND status IN ('pending', 'running')
            """
            await self.connection.execute(query, params)
            await self.connection.commit()
        except Exception as e:
            raise DatabaseError(f"Failed to bulk update orchestration steps in run {run_id}: {e}")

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
                attempt.run_id,
                attempt.step_name,
                attempt.attempt_number,
                attempt.status.value,
                attempt.error_code,
                attempt.error_message,
                attempt.error_details_json,
                _to_iso(attempt.started_at),
            ]
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_attempt(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create orchestration step attempt: {e}")

    async def update_attempt(self, attempt_id: int, **kwargs) -> OrchestrationStepAttempt:
        try:
            updates: list[str] = []
            params: list[Any] = []
            for field, value in kwargs.items():
                if field == "status" and isinstance(value, OrchestrationStatus):
                    value = value.value
                elif isinstance(value, datetime):
                    value = _to_iso(value)
                updates.append(f"{field} = ?")
                params.append(value)

            params.append(attempt_id)
            query = (
                f"UPDATE orchestration_step_attempts SET {', '.join(updates)} "
                "WHERE attempt_id = ? RETURNING *"
            )
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            return self._row_to_attempt(row)
        except Exception as e:
            raise DatabaseError(f"Failed to update orchestration step attempt {attempt_id}: {e}")

    async def list_attempts_for_run(self, run_id: str) -> List[OrchestrationStepAttempt]:
        query = """
            SELECT * FROM orchestration_step_attempts
            WHERE run_id = ?
            ORDER BY step_name ASC, attempt_number ASC, attempt_id ASC
        """
        cursor = await self.connection.execute(query, (run_id,))
        rows = await cursor.fetchall()
        return [self._row_to_attempt(row) for row in rows]

    def group_attempts_by_step(
        self,
        attempts: List[OrchestrationStepAttempt],
    ) -> Dict[str, List[OrchestrationStepAttempt]]:
        grouped: Dict[str, List[OrchestrationStepAttempt]] = {}
        for attempt in attempts:
            grouped.setdefault(attempt.step_name, []).append(attempt)
        return grouped

    # --- Locks ---

    async def acquire_lock(self, scope_key: str, run_id: str, expiry_minutes: int = 60) -> bool:
        """
        Atomically acquire a lock for a scope.
        Returns True if acquired, False if already locked by another run.
        """
        now = datetime.now()
        expires_at = _to_iso(datetime.fromtimestamp(now.timestamp() + expiry_minutes * 60))

        try:
            await self.connection.execute("BEGIN IMMEDIATE")
            insert_query = """
                INSERT INTO orchestration_scope_locks (scope_key, run_id, heartbeat_at, expires_at)
                VALUES (?, ?, ?, ?)
            """
            await self.connection.execute(insert_query, (scope_key, run_id, _to_iso(now), expires_at))
            await self.connection.commit()
            return True
        except aiosqlite.IntegrityError:
            await self.connection.rollback()
            await self.connection.execute("BEGIN IMMEDIATE")
            select_query = "SELECT expires_at, run_id FROM orchestration_scope_locks WHERE scope_key = ?"
            cursor = await self.connection.execute(select_query, (scope_key,))
            row = await cursor.fetchone()

            if row:
                if row["run_id"] == run_id:
                    await self.connection.commit()
                    return True

                exp = _from_iso(row["expires_at"])
                if exp and exp < now:
                    logger.warning(f"Clearing zombie lock for scope {scope_key} (expired at {exp})")
                    await self.connection.execute(
                        "DELETE FROM orchestration_scope_locks WHERE scope_key = ?",
                        (scope_key,),
                    )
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
            (scope_key, run_id),
        )
        await self.connection.commit()

    async def heartbeat_lock(self, scope_key: str, run_id: str, expiry_minutes: int = 60) -> None:
        now = datetime.now()
        expires_at = _to_iso(datetime.fromtimestamp(now.timestamp() + expiry_minutes * 60))
        await self.connection.execute(
            "UPDATE orchestration_scope_locks SET heartbeat_at = ?, expires_at = ? WHERE scope_key = ? AND run_id = ?",
            (_to_iso(now), expires_at, scope_key, run_id),
        )
        await self.connection.commit()


__all__ = ["OrchestrationRepository"]
