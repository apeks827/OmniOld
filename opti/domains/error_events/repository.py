"""Error events repository."""

from datetime import datetime
from typing import Optional, List, Any
import json
import uuid

import aiosqlite

from opti.domains.error_events.models import ErrorEvent, ErrorLevel, ErrorSource, ErrorEventQuery
from opti.core.errors import DatabaseError


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


class ErrorEventRepository:
    """Repository for error event data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    def _row_to_error_event(self, row: Any) -> ErrorEvent:
        """Helper to convert database row to ErrorEvent model."""
        context_json = row["context"]
        context = None
        if context_json:
            try:
                context = json.loads(context_json)
            except (json.JSONDecodeError, TypeError):
                context = None

        return ErrorEvent(
            id=row["id"],
            timestamp=_from_iso(row["timestamp"]),
            level=ErrorLevel(row["level"]),
            source=ErrorSource(row["source"]),
            error_type=row["error_type"],
            message=row["message"],
            context=context,
            stack_trace=row["stack_trace"],
            correlation_id=row["correlation_id"],
            user_id=row["user_id"],
            session_id=row["session_id"],
            created_at=_from_iso(row["created_at"]),
        )

    async def create_error_event(
        self,
        level: ErrorLevel,
        source: ErrorSource,
        error_type: str,
        message: str,
        context: Optional[dict[str, Any]] = None,
        stack_trace: Optional[str] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        timestamp: Optional[datetime] = None,
        commit: bool = True,
    ) -> ErrorEvent:
        """Create a new error event."""
        try:
            event_id = str(uuid.uuid4())
            now = _to_iso(datetime.now())
            event_timestamp = _to_iso(timestamp) if timestamp else now

            query = """
                INSERT INTO error_events (
                    id, timestamp, level, source, error_type, message,
                    context, stack_trace, correlation_id, user_id, session_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                RETURNING id, timestamp, level, source, error_type, message,
                          context, stack_trace, correlation_id, user_id, session_id, created_at
            """
            params = [
                event_id,
                event_timestamp,
                level.value,
                source.value,
                error_type,
                message,
                json.dumps(context) if context else None,
                stack_trace,
                correlation_id,
                user_id,
                session_id,
                now,
            ]

            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            if commit:
                await self.connection.commit()

            return self._row_to_error_event(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create error event: {e}")

    async def list_error_events(self, query: ErrorEventQuery) -> List[ErrorEvent]:
        """Get list of error events with filtering."""
        try:
            sql = """
                SELECT id, timestamp, level, source, error_type, message,
                       context, stack_trace, correlation_id, user_id, session_id, created_at
                FROM error_events
                WHERE 1=1
            """
            params = []

            if query.level:
                sql += " AND level = ?"
                params.append(query.level.value)

            if query.source:
                sql += " AND source = ?"
                params.append(query.source.value)

            if query.correlation_id:
                sql += " AND correlation_id = ?"
                params.append(query.correlation_id)

            if query.error_type:
                sql += " AND error_type = ?"
                params.append(query.error_type)

            if query.user_id:
                sql += " AND user_id = ?"
                params.append(query.user_id)

            if query.session_id:
                sql += " AND session_id = ?"
                params.append(query.session_id)

            if query.from_timestamp:
                sql += " AND timestamp >= ?"
                params.append(_to_iso(query.from_timestamp))

            if query.to_timestamp:
                sql += " AND timestamp <= ?"
                params.append(_to_iso(query.to_timestamp))

            sql += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
            params.extend([query.limit, query.offset])

            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(sql, params)
            rows = await cursor.fetchall()

            return [self._row_to_error_event(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list error events: {e}")

    async def count_error_events(self, query: ErrorEventQuery) -> int:
        """Count error events with filtering."""
        try:
            sql = "SELECT COUNT(*) FROM error_events WHERE 1=1"
            params = []

            if query.level:
                sql += " AND level = ?"
                params.append(query.level.value)

            if query.source:
                sql += " AND source = ?"
                params.append(query.source.value)

            if query.correlation_id:
                sql += " AND correlation_id = ?"
                params.append(query.correlation_id)

            if query.error_type:
                sql += " AND error_type = ?"
                params.append(query.error_type)

            if query.from_timestamp:
                sql += " AND timestamp >= ?"
                params.append(_to_iso(query.from_timestamp))

            if query.to_timestamp:
                sql += " AND timestamp <= ?"
                params.append(_to_iso(query.to_timestamp))

            cursor = await self.connection.execute(sql, params)
            result = await cursor.fetchone()
            return result[0]
        except Exception as e:
            raise DatabaseError(f"Failed to count error events: {e}")

    async def get_error_event_by_id(self, event_id: str) -> Optional[ErrorEvent]:
        """Get error event by ID."""
        try:
            query = """
                SELECT id, timestamp, level, source, error_type, message,
                       context, stack_trace, correlation_id, user_id, session_id, created_at
                FROM error_events
                WHERE id = ?
            """
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (event_id,))
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_error_event(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get error event: {e}", {"event_id": event_id})

    async def delete_old_error_events(self, before_timestamp: datetime, commit: bool = True) -> int:
        """Delete error events older than specified timestamp."""
        try:
            query = "DELETE FROM error_events WHERE timestamp < ?"
            cursor = await self.connection.execute(query, (_to_iso(before_timestamp),))
            if commit:
                await self.connection.commit()
            return cursor.rowcount
        except Exception as e:
            raise DatabaseError(f"Failed to delete old error events: {e}")
