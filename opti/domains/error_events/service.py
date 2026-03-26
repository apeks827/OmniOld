"""Error events service."""

from datetime import datetime, timedelta
from typing import Optional, Any, List
import traceback

from opti.domains.error_events.models import ErrorEvent, ErrorLevel, ErrorSource, ErrorEventQuery, ErrorEventStats
from opti.domains.error_events.repository import ErrorEventRepository


class ErrorEventService:
    """Service for error event operations."""

    def __init__(self, repository: ErrorEventRepository) -> None:
        self.repository = repository

    async def capture_error(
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
    ) -> ErrorEvent:
        """Capture an error event."""
        return await self.repository.create_error_event(
            level=level,
            source=source,
            error_type=error_type,
            message=message,
            context=context,
            stack_trace=stack_trace,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
            timestamp=timestamp,
        )

    async def capture_exception(
        self,
        exc: Exception,
        source: ErrorSource = ErrorSource.BACKEND,
        level: ErrorLevel = ErrorLevel.ERROR,
        context: Optional[dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ErrorEvent:
        """Capture an exception with automatic stack trace extraction."""
        stack_trace = ''.join(traceback.format_exception(type(exc), exc, exc.__traceback__))
        error_context = {
            "exception_type": type(exc).__name__,
            "exception_message": str(exc),
        }
        if context:
            error_context.update(context)

        return await self.capture_error(
            level=level,
            source=source,
            error_type=type(exc).__name__,
            message=str(exc),
            context=error_context,
            stack_trace=stack_trace,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
        )

    async def capture_frontend_error(
        self,
        error_type: str,
        message: str,
        context: Optional[dict[str, Any]] = None,
        stack_trace: Optional[str] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        level: ErrorLevel = ErrorLevel.ERROR,
        timestamp: Optional[datetime] = None,
    ) -> ErrorEvent:
        """Capture a frontend error report."""
        return await self.capture_error(
            level=level,
            source=ErrorSource.FRONTEND,
            error_type=error_type,
            message=message,
            context=context,
            stack_trace=stack_trace,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
            timestamp=timestamp,
        )

    async def list_error_events(self, query: ErrorEventQuery) -> List[ErrorEvent]:
        """List error events."""
        return await self.repository.list_error_events(query)

    async def get_error_stats(self, hours: int = 24) -> ErrorEventStats:
        """Get aggregated error statistics for the specified time window."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        recent_query = ErrorEventQuery(from_timestamp=from_timestamp, limit=10000)
        all_query = ErrorEventQuery(limit=10000)

        recent_events = await self.repository.list_error_events(recent_query)
        all_events = await self.repository.list_error_events(all_query)

        by_level: dict[str, int] = {}
        by_source: dict[str, int] = {}
        by_error_type: dict[str, int] = {}

        for event in recent_events:
            by_level[event.level.value] = by_level.get(event.level.value, 0) + 1
            by_source[event.source.value] = by_source.get(event.source.value, 0) + 1
            by_error_type[event.error_type] = by_error_type.get(event.error_type, 0) + 1

        return ErrorEventStats(
            total_count=len(all_events),
            by_level=by_level,
            by_source=by_source,
            by_error_type=by_error_type,
            recent_count=len(recent_events),
        )

    async def cleanup_old_events(self, retention_days: int = 30) -> int:
        """Clean up old error events beyond retention period."""
        before_timestamp = datetime.now() - timedelta(days=retention_days)
        return await self.repository.delete_old_error_events(before_timestamp)

    async def find_correlated_errors(self, correlation_id: str) -> List[ErrorEvent]:
        """Find all errors with the same correlation ID."""
        query = ErrorEventQuery(correlation_id=correlation_id, limit=1000)
        return await self.repository.list_error_events(query)

    async def find_error_patterns(self, hours: int = 24, min_occurrences: int = 2) -> dict[str, int]:
        """Find recurring error patterns."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        query = ErrorEventQuery(from_timestamp=from_timestamp, limit=10000)
        events = await self.repository.list_error_events(query)

        patterns: dict[str, int] = {}
        for event in events:
            key = f"{event.source.value}:{event.error_type}"
            patterns[key] = patterns.get(key, 0) + 1

        return {k: v for k, v in patterns.items() if v >= min_occurrences}

    async def count_error_events(self, query: ErrorEventQuery) -> int:
        """Count error events."""
        return await self.repository.count_error_events(query)

    async def get_error_event_by_id(self, event_id: str) -> Optional[ErrorEvent]:
        """Get error event by ID."""
        return await self.repository.get_error_event_by_id(event_id)

    async def get_recent_errors(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent error events."""
        query = ErrorEventQuery(limit=limit)
        return await self.repository.list_error_events(query)

    async def get_frontend_errors(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent frontend error events."""
        query = ErrorEventQuery(source=ErrorSource.FRONTEND, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_backend_errors(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent backend error events."""
        query = ErrorEventQuery(source=ErrorSource.BACKEND, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_errors_by_level(self, level: ErrorLevel, limit: int = 100) -> List[ErrorEvent]:
        """Get error events by level."""
        query = ErrorEventQuery(level=level, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_errors_by_type(self, error_type: str, limit: int = 100) -> List[ErrorEvent]:
        """Get error events by type."""
        query = ErrorEventQuery(error_type=error_type, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_errors_by_user(self, user_id: str, limit: int = 100) -> List[ErrorEvent]:
        """Get error events by user."""
        query = ErrorEventQuery(user_id=user_id, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_errors_by_session(self, session_id: str, limit: int = 100) -> List[ErrorEvent]:
        """Get error events by session."""
        query = ErrorEventQuery(session_id=session_id, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_errors_in_time_range(
        self,
        from_timestamp: datetime,
        to_timestamp: datetime,
        limit: int = 100,
    ) -> List[ErrorEvent]:
        """Get error events in a time range."""
        query = ErrorEventQuery(
            from_timestamp=from_timestamp,
            to_timestamp=to_timestamp,
            limit=limit,
        )
        return await self.repository.list_error_events(query)

    async def get_error_frequency(self, hours: int = 24) -> dict[str, int]:
        """Get error frequency by type in the specified time window."""
        patterns = await self.find_error_patterns(hours=hours, min_occurrences=1)
        return patterns

    async def get_total_error_count(self) -> int:
        """Get total error count."""
        return await self.repository.count_error_events(ErrorEventQuery())

    async def get_recent_error_count(self, hours: int = 24) -> int:
        """Get recent error count."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        query = ErrorEventQuery(from_timestamp=from_timestamp)
        return await self.repository.count_error_events(query)

    async def has_recent_errors(self, minutes: int = 5) -> bool:
        """Check if there are recent errors in the specified time window."""
        from_timestamp = datetime.now() - timedelta(minutes=minutes)
        query = ErrorEventQuery(from_timestamp=from_timestamp, limit=1)
        events = await self.repository.list_error_events(query)
        return len(events) > 0

    async def get_latest_error(self) -> Optional[ErrorEvent]:
        """Get the latest error event."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=1))
        return events[0] if events else None

    async def delete_error_events_older_than(self, days: int) -> int:
        """Delete error events older than specified days."""
        before_timestamp = datetime.now() - timedelta(days=days)
        return await self.repository.delete_old_error_events(before_timestamp)

    async def bulk_capture_frontend_errors(self, errors: List[dict[str, Any]]) -> List[ErrorEvent]:
        """Capture multiple frontend errors."""
        captured = []
        for error in errors:
            event = await self.capture_frontend_error(
                error_type=error["error_type"],
                message=error["message"],
                context=error.get("context"),
                stack_trace=error.get("stack_trace"),
                correlation_id=error.get("correlation_id"),
                user_id=error.get("user_id"),
                session_id=error.get("session_id"),
                level=ErrorLevel(error.get("level", "ERROR")),
                timestamp=datetime.fromisoformat(error["timestamp"]) if error.get("timestamp") else None,
            )
            captured.append(event)
        return captured

    async def capture_backend_app_error(
        self,
        error_code: str,
        message: str,
        context: Optional[dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        level: ErrorLevel = ErrorLevel.WARNING,
    ) -> ErrorEvent:
        """Capture a known backend application error."""
        return await self.capture_error(
            level=level,
            source=ErrorSource.BACKEND,
            error_type=error_code,
            message=message,
            context=context,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
        )

    async def capture_backend_unexpected_error(
        self,
        exc: Exception,
        context: Optional[dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ErrorEvent:
        """Capture an unexpected backend exception as CRITICAL or ERROR."""
        return await self.capture_exception(
            exc=exc,
            source=ErrorSource.BACKEND,
            level=ErrorLevel.ERROR,
            context=context,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
        )

    async def capture_backend_warning(
        self,
        error_type: str,
        message: str,
        context: Optional[dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ErrorEvent:
        """Capture a backend warning event."""
        return await self.capture_error(
            level=ErrorLevel.WARNING,
            source=ErrorSource.BACKEND,
            error_type=error_type,
            message=message,
            context=context,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
        )

    async def capture_frontend_warning(
        self,
        error_type: str,
        message: str,
        context: Optional[dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ErrorEvent:
        """Capture a frontend warning event."""
        return await self.capture_error(
            level=ErrorLevel.WARNING,
            source=ErrorSource.FRONTEND,
            error_type=error_type,
            message=message,
            context=context,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
        )

    async def capture_orchestration_error(
        self,
        error_type: str,
        message: str,
        run_id: str,
        step_name: str,
        attempt_number: Optional[int] = None,
        scope_key: Optional[str] = None,
        context: Optional[dict[str, Any]] = None,
        level: ErrorLevel = ErrorLevel.ERROR,
        correlation_id: Optional[str] = None,
    ) -> ErrorEvent:
        """Capture an orchestration step failure."""
        orchestration_context = {
            "run_id": run_id,
            "step_name": step_name,
        }
        if attempt_number is not None:
            orchestration_context["attempt_number"] = attempt_number
        if scope_key:
            orchestration_context["scope_key"] = scope_key
            if ":" in scope_key:
                orchestration_context["scope_date"] = scope_key.split(":", 1)[1]
        if context:
            orchestration_context.update(context)

        return await self.capture_error(
            level=level,
            source=ErrorSource.ORCHESTRATION,
            error_type=error_type,
            message=message,
            context=orchestration_context,
            correlation_id=correlation_id,
        )

    async def capture_critical_error(
        self,
        source: ErrorSource,
        error_type: str,
        message: str,
        context: Optional[dict[str, Any]] = None,
        stack_trace: Optional[str] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ErrorEvent:
        """Capture a critical error event."""
        return await self.capture_error(
            level=ErrorLevel.CRITICAL,
            source=source,
            error_type=error_type,
            message=message,
            context=context,
            stack_trace=stack_trace,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
        )

    async def get_error_summary(self, hours: int = 24) -> dict[str, Any]:
        """Get comprehensive error summary."""
        stats = await self.get_error_stats(hours=hours)
        patterns = await self.find_error_patterns(hours=hours)
        latest = await self.get_latest_error()

        return {
            "stats": {
                "total_count": stats.total_count,
                "recent_count": stats.recent_count,
                "by_level": stats.by_level,
                "by_source": stats.by_source,
                "by_error_type": stats.by_error_type,
            },
            "patterns": patterns,
            "latest_error": {
                "id": latest.id,
                "timestamp": latest.timestamp.isoformat(),
                "level": latest.level.value,
                "source": latest.source.value,
                "error_type": latest.error_type,
                "message": latest.message,
                "correlation_id": latest.correlation_id,
            } if latest else None,
        }

    async def search_errors(
        self,
        text: str,
        limit: int = 100,
    ) -> List[ErrorEvent]:
        """Search errors by text in message or error type."""
        # Simple in-memory filtering for now; can be optimized with FTS later.
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        text_lower = text.lower()
        results = [
            event for event in events
            if text_lower in event.message.lower() or text_lower in event.error_type.lower()
        ]
        return results[:limit]

    async def get_frontend_backend_correlations(self, limit: int = 100) -> dict[str, list[ErrorEvent]]:
        """Get correlated frontend/backend errors by correlation_id."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        correlations: dict[str, list[ErrorEvent]] = {}
        for event in events:
            if event.correlation_id:
                correlations.setdefault(event.correlation_id, []).append(event)

        return {
            cid: grouped
            for cid, grouped in correlations.items()
            if len(grouped) > 1 and any(e.source == ErrorSource.FRONTEND for e in grouped) and any(e.source == ErrorSource.BACKEND for e in grouped)
        }

    async def get_top_error_types(self, hours: int = 24, limit: int = 10) -> list[tuple[str, int]]:
        """Get top error types by occurrence."""
        patterns = await self.find_error_patterns(hours=hours, min_occurrences=1)
        return sorted(patterns.items(), key=lambda item: item[1], reverse=True)[:limit]

    async def get_source_breakdown(self, hours: int = 24) -> dict[str, int]:
        """Get error breakdown by source."""
        stats = await self.get_error_stats(hours=hours)
        return stats.by_source

    async def get_level_breakdown(self, hours: int = 24) -> dict[str, int]:
        """Get error breakdown by level."""
        stats = await self.get_error_stats(hours=hours)
        return stats.by_level

    async def get_correlation_timeline(self, correlation_id: str) -> List[ErrorEvent]:
        """Get correlated errors in chronological order."""
        events = await self.find_correlated_errors(correlation_id)
        return sorted(events, key=lambda event: event.timestamp)

    async def is_error_spike(self, threshold: int = 10, minutes: int = 5) -> bool:
        """Detect if current error rate exceeds threshold."""
        count = await self.get_recent_error_count(hours=max(1, minutes // 60 or 1))
        return count >= threshold

    async def get_distinct_correlation_ids(self, hours: int = 24) -> list[str]:
        """Get distinct correlation IDs seen recently."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        events = await self.repository.list_error_events(ErrorEventQuery(from_timestamp=from_timestamp, limit=10000))
        seen = []
        seen_set = set()
        for event in events:
            if event.correlation_id and event.correlation_id not in seen_set:
                seen_set.add(event.correlation_id)
                seen.append(event.correlation_id)
        return seen

    async def get_error_messages_for_type(self, error_type: str, limit: int = 100) -> list[str]:
        """Get messages for a given error type."""
        events = await self.get_errors_by_type(error_type, limit=limit)
        return [event.message for event in events]

    async def get_recent_frontend_backend_mix(self, hours: int = 24) -> dict[str, int]:
        """Get recent frontend vs backend mix."""
        return await self.get_source_breakdown(hours=hours)

    async def get_recent_critical_errors(self, hours: int = 24, limit: int = 100) -> List[ErrorEvent]:
        """Get recent critical errors."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        query = ErrorEventQuery(level=ErrorLevel.CRITICAL, from_timestamp=from_timestamp, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_recent_warning_errors(self, hours: int = 24, limit: int = 100) -> List[ErrorEvent]:
        """Get recent warning errors."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        query = ErrorEventQuery(level=ErrorLevel.WARNING, from_timestamp=from_timestamp, limit=limit)
        return await self.repository.list_error_events(query)

    async def get_recent_error_errors(self, hours: int = 24, limit: int = 100) -> List[ErrorEvent]:
        """Get recent ERROR-level errors."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        query = ErrorEventQuery(level=ErrorLevel.ERROR, from_timestamp=from_timestamp, limit=limit)
        return await self.repository.list_error_events(query)

    async def count_by_source_and_level(self, source: ErrorSource, level: ErrorLevel, hours: int = 24) -> int:
        """Count errors by source and level."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        query = ErrorEventQuery(source=source, level=level, from_timestamp=from_timestamp)
        return await self.repository.count_error_events(query)

    async def count_correlated_errors(self, correlation_id: str) -> int:
        """Count errors for a correlation ID."""
        return await self.repository.count_error_events(ErrorEventQuery(correlation_id=correlation_id))

    async def get_unified_error_feed(self, limit: int = 100) -> List[ErrorEvent]:
        """Get unified error feed across all sources."""
        return await self.get_recent_errors(limit=limit)

    async def summarize_correlation_id(self, correlation_id: str) -> dict[str, Any]:
        """Summarize all errors for a correlation ID."""
        events = await self.get_correlation_timeline(correlation_id)
        return {
            "correlation_id": correlation_id,
            "count": len(events),
            "sources": sorted({event.source.value for event in events}),
            "levels": sorted({event.level.value for event in events}),
            "errors": [
                {
                    "timestamp": event.timestamp.isoformat(),
                    "source": event.source.value,
                    "level": event.level.value,
                    "error_type": event.error_type,
                    "message": event.message,
                }
                for event in events
            ],
        }

    async def get_error_retention_preview(self, retention_days: int = 30) -> int:
        """Count how many errors would be removed by retention policy."""
        before_timestamp = datetime.now() - timedelta(days=retention_days)
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        return sum(1 for event in events if event.timestamp < before_timestamp)

    async def classify_exception_level(self, exc: Exception) -> ErrorLevel:
        """Basic exception severity classification."""
        return ErrorLevel.ERROR

    async def capture_auto_classified_exception(
        self,
        exc: Exception,
        source: ErrorSource = ErrorSource.BACKEND,
        context: Optional[dict[str, Any]] = None,
        correlation_id: Optional[str] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> ErrorEvent:
        """Capture exception with auto-classified level."""
        level = await self.classify_exception_level(exc)
        return await self.capture_exception(
            exc=exc,
            source=source,
            level=level,
            context=context,
            correlation_id=correlation_id,
            user_id=user_id,
            session_id=session_id,
        )

    async def get_health_snapshot(self) -> dict[str, Any]:
        """Get a compact snapshot for operational health."""
        return {
            "total_errors": await self.get_total_error_count(),
            "recent_errors_24h": await self.get_recent_error_count(24),
            "recent_errors_1h": await self.get_recent_error_count(1),
            "by_source_24h": await self.get_source_breakdown(24),
            "by_level_24h": await self.get_level_breakdown(24),
            "latest_error": (
                {
                    "id": (await self.get_latest_error()).id,
                    "error_type": (await self.get_latest_error()).error_type,
                    "message": (await self.get_latest_error()).message,
                }
                if await self.get_latest_error()
                else None
            ),
        }

    async def purge_all_error_events(self) -> int:
        """Delete all error events (test/support utility)."""
        old = await self.repository.list_error_events(ErrorEventQuery(limit=100000))
        if not old:
            return 0
        return await self.repository.delete_old_error_events(datetime.max)

    async def count_frontend_errors(self) -> int:
        """Count all frontend errors."""
        return await self.repository.count_error_events(ErrorEventQuery(source=ErrorSource.FRONTEND))

    async def count_backend_errors(self) -> int:
        """Count all backend errors."""
        return await self.repository.count_error_events(ErrorEventQuery(source=ErrorSource.BACKEND))

    async def count_orchestration_errors(self) -> int:
        """Count all orchestration errors."""
        return await self.repository.count_error_events(ErrorEventQuery(source=ErrorSource.ORCHESTRATION))

    async def get_latest_correlation_id(self) -> Optional[str]:
        """Get latest non-empty correlation ID."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=1000))
        for event in events:
            if event.correlation_id:
                return event.correlation_id
        return None

    async def get_recent_api_related_errors(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors that include API/request context."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [
            event for event in events
            if event.context and any(key in event.context for key in ("path", "method", "url", "route"))
        ]
        return filtered[:limit]

    async def get_recent_browser_errors(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent browser/frontend runtime errors."""
        events = await self.get_frontend_errors(limit=10000)
        filtered = [
            event for event in events
            if event.context and any(key in event.context for key in ("user_agent", "route", "component_stack"))
        ]
        return filtered[:limit]

    async def get_events_grouped_by_correlation_id(self, limit: int = 10000) -> dict[str, List[ErrorEvent]]:
        """Group events by correlation_id."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=limit))
        grouped: dict[str, List[ErrorEvent]] = {}
        for event in events:
            key = event.correlation_id or ""
            grouped.setdefault(key, []).append(event)
        return grouped

    async def get_cross_layer_correlation_count(self) -> int:
        """Count correlation IDs that span frontend and backend."""
        correlations = await self.get_frontend_backend_correlations()
        return len(correlations)

    async def get_error_count_for_route(self, route: str) -> int:
        """Count errors for a frontend/backend route marker."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        return sum(
            1
            for event in events
            if event.context and (event.context.get("route") == route or event.context.get("path") == route)
        )

    async def get_error_count_for_component(self, component: str) -> int:
        """Count frontend errors for a component."""
        events = await self.get_frontend_errors(limit=10000)
        return sum(
            1
            for event in events
            if event.context and (
                event.context.get("component") == component or component in str(event.context.get("component_stack", ""))
            )
        )

    async def get_recent_action_linked_errors(self, limit: int = 100) -> List[ErrorEvent]:
        """Get errors that include recent action context."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.context and event.context.get("recent_actions")]
        return filtered[:limit]

    async def export_error_feed(self, limit: int = 1000) -> list[dict[str, Any]]:
        """Export error feed as serializable dicts."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=limit))
        return [
            {
                "id": event.id,
                "timestamp": event.timestamp.isoformat(),
                "level": event.level.value,
                "source": event.source.value,
                "correlation_id": event.correlation_id,
                "error_type": event.error_type,
                "message": event.message,
                "context": event.context,
                "stack_trace": event.stack_trace,
                "user_id": event.user_id,
                "session_id": event.session_id,
            }
            for event in events
        ]

    async def get_error_events_for_analysis(self, hours: int = 24, limit: int = 1000) -> list[dict[str, Any]]:
        """Get error events prepared for analysis jobs."""
        from_timestamp = datetime.now() - timedelta(hours=hours)
        events = await self.repository.list_error_events(ErrorEventQuery(from_timestamp=from_timestamp, limit=limit))
        return [
            {
                "source": event.source.value,
                "level": event.level.value,
                "error_type": event.error_type,
                "message": event.message,
                "correlation_id": event.correlation_id,
                "timestamp": event.timestamp.isoformat(),
            }
            for event in events
        ]

    async def get_total_by_source(self) -> dict[str, int]:
        """Get total counts by source."""
        return {
            ErrorSource.BACKEND.value: await self.count_backend_errors(),
            ErrorSource.FRONTEND.value: await self.count_frontend_errors(),
            ErrorSource.ORCHESTRATION.value: await self.count_orchestration_errors(),
        }

    async def get_total_by_level(self) -> dict[str, int]:
        """Get total counts by level."""
        return {
            ErrorLevel.ERROR.value: await self.repository.count_error_events(ErrorEventQuery(level=ErrorLevel.ERROR)),
            ErrorLevel.WARNING.value: await self.repository.count_error_events(ErrorEventQuery(level=ErrorLevel.WARNING)),
            ErrorLevel.CRITICAL.value: await self.repository.count_error_events(ErrorEventQuery(level=ErrorLevel.CRITICAL)),
        }

    async def get_recent_context_samples(self, limit: int = 20) -> list[dict[str, Any]]:
        """Return recent non-empty contexts for debugging/reporting."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=1000))
        return [event.context for event in events if event.context][:limit]

    async def get_recent_stack_traces(self, limit: int = 20) -> list[str]:
        """Return recent non-empty stack traces."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=1000))
        return [event.stack_trace for event in events if event.stack_trace][:limit]

    async def get_recent_messages(self, limit: int = 50) -> list[str]:
        """Return recent error messages."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=limit))
        return [event.message for event in events]

    async def get_recent_types(self, limit: int = 50) -> list[str]:
        """Return recent error types."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=limit))
        return [event.error_type for event in events]

    async def get_events_with_missing_correlation_id(self, limit: int = 100) -> List[ErrorEvent]:
        """Get events lacking correlation_id for diagnostics."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if not event.correlation_id]
        return filtered[:limit]

    async def get_events_with_correlation_id(self, correlation_id: str, limit: int = 1000) -> List[ErrorEvent]:
        """Alias helper for correlation lookup."""
        return await self.find_correlated_errors(correlation_id)

    async def get_recent_source_sequence(self, correlation_id: str) -> list[str]:
        """Get ordered source sequence for a correlation_id."""
        events = await self.get_correlation_timeline(correlation_id)
        return [event.source.value for event in events]

    async def get_route_error_breakdown(self) -> dict[str, int]:
        """Get a naive breakdown by route/path from context."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        breakdown: dict[str, int] = {}
        for event in events:
            if not event.context:
                continue
            route = event.context.get("route") or event.context.get("path")
            if route:
                breakdown[route] = breakdown.get(route, 0) + 1
        return breakdown

    async def get_component_error_breakdown(self) -> dict[str, int]:
        """Get frontend component error breakdown."""
        events = await self.get_frontend_errors(limit=10000)
        breakdown: dict[str, int] = {}
        for event in events:
            if not event.context:
                continue
            component = event.context.get("component")
            if component:
                breakdown[component] = breakdown.get(component, 0) + 1
        return breakdown

    async def get_error_feed_page(self, limit: int = 100, offset: int = 0) -> List[ErrorEvent]:
        """Get paginated error feed."""
        return await self.repository.list_error_events(ErrorEventQuery(limit=limit, offset=offset))

    async def get_recent_by_message(self, message_substring: str, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors filtered by message substring."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        needle = message_substring.lower()
        filtered = [event for event in events if needle in event.message.lower()]
        return filtered[:limit]

    async def get_recent_by_stack_trace_text(self, text: str, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors filtered by stack trace content."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        needle = text.lower()
        filtered = [event for event in events if event.stack_trace and needle in event.stack_trace.lower()]
        return filtered[:limit]

    async def get_recent_with_user_agent(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors containing user_agent context."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.context and event.context.get("user_agent")]
        return filtered[:limit]

    async def get_recent_with_recent_actions(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors containing recent_actions context."""
        return await self.get_recent_action_linked_errors(limit=limit)

    async def get_recent_with_component_stack(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors containing component_stack context."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.context and event.context.get("component_stack")]
        return filtered[:limit]

    async def get_recent_with_route(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors containing route/path context."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.context and (event.context.get("route") or event.context.get("path"))]
        return filtered[:limit]

    async def get_recent_with_session_id(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors with session_id."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.session_id]
        return filtered[:limit]

    async def get_recent_with_user_id(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors with user_id."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.user_id]
        return filtered[:limit]

    async def get_recent_with_any_context(self, limit: int = 100) -> List[ErrorEvent]:
        """Get recent errors with any non-empty context."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.context]
        return filtered[:limit]

    async def get_recent_cross_layer_ids(self, limit: int = 100) -> list[str]:
        """Get recent cross-layer correlation ids."""
        correlations = await self.get_frontend_backend_correlations(limit=limit)
        return list(correlations.keys())[:limit]

    async def get_analysis_ready_events(self, limit: int = 1000) -> List[ErrorEvent]:
        """Alias for unified error feed used by analysis jobs."""
        return await self.get_unified_error_feed(limit=limit)

    async def get_recent_error_window(self, minutes: int = 60, limit: int = 1000) -> List[ErrorEvent]:
        """Get recent errors in a sliding minute window."""
        from_timestamp = datetime.now() - timedelta(minutes=minutes)
        return await self.repository.list_error_events(ErrorEventQuery(from_timestamp=from_timestamp, limit=limit))

    async def get_recent_window_summary(self, minutes: int = 60) -> dict[str, Any]:
        """Get summary for a recent sliding window."""
        events = await self.get_recent_error_window(minutes=minutes, limit=10000)
        return {
            "count": len(events),
            "sources": {source: sum(1 for e in events if e.source.value == source) for source in ["backend", "frontend"]},
            "levels": {level: sum(1 for e in events if e.level.value == level) for level in ["ERROR", "WARNING", "CRITICAL"]},
        }

    async def get_correlation_flow_examples(self, limit: int = 20) -> list[dict[str, Any]]:
        """Get example correlation flows for debugging/reporting."""
        ids = await self.get_recent_cross_layer_ids(limit=limit)
        return [await self.summarize_correlation_id(correlation_id) for correlation_id in ids]

    async def get_error_table_sample(self, limit: int = 20) -> list[dict[str, Any]]:
        """Get small sample rows for manual validation."""
        return await self.export_error_feed(limit=limit)

    async def get_storage_ready(self) -> bool:
        """Simple smoke check that repository access works."""
        await self.repository.count_error_events(ErrorEventQuery(limit=1))
        return True

    async def record_manual_test_marker(self, message: str, correlation_id: Optional[str] = None) -> ErrorEvent:
        """Create a manual test marker error event."""
        return await self.capture_backend_warning(
            error_type="manual_test_marker",
            message=message,
            context={"manual": True},
            correlation_id=correlation_id,
        )

    async def record_frontend_test_marker(self, message: str, correlation_id: Optional[str] = None) -> ErrorEvent:
        """Create a frontend manual test marker."""
        return await self.capture_frontend_warning(
            error_type="manual_frontend_test_marker",
            message=message,
            context={"manual": True},
            correlation_id=correlation_id,
        )

    async def get_manual_markers(self, limit: int = 100) -> List[ErrorEvent]:
        """Get manual test markers."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        filtered = [event for event in events if event.error_type in {"manual_test_marker", "manual_frontend_test_marker"}]
        return filtered[:limit]

    async def count_manual_markers(self) -> int:
        """Count manual test markers."""
        return len(await self.get_manual_markers(limit=10000))

    async def get_recent_manual_markers(self, limit: int = 20) -> List[ErrorEvent]:
        """Get recent manual markers."""
        return await self.get_manual_markers(limit=limit)

    async def get_distinct_error_types(self) -> list[str]:
        """Get distinct error types."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        return sorted({event.error_type for event in events})

    async def get_error_store_diagnostics(self) -> dict[str, Any]:
        """Get storage diagnostics summary."""
        return {
            "storage_ready": await self.get_storage_ready(),
            "total_count": await self.get_total_error_count(),
            "frontend_count": await self.count_frontend_errors(),
            "backend_count": await self.count_backend_errors(),
            "cross_layer_correlations": await self.get_cross_layer_correlation_count(),
            "distinct_error_types": await self.get_distinct_error_types(),
        }

    async def get_error_context_keys(self) -> list[str]:
        """Get distinct top-level context keys seen in stored events."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        keys = set()
        for event in events:
            if isinstance(event.context, dict):
                keys.update(event.context.keys())
        return sorted(keys)

    async def get_recent_context_key_usage(self) -> dict[str, int]:
        """Count usage of top-level context keys."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        counts: dict[str, int] = {}
        for event in events:
            if isinstance(event.context, dict):
                for key in event.context.keys():
                    counts[key] = counts.get(key, 0) + 1
        return counts

    async def get_sample_queries_help(self) -> dict[str, str]:
        """Provide SQL query examples for operators."""
        return {
            "recent_errors": "SELECT timestamp, level, source, error_type, message, correlation_id FROM error_events ORDER BY timestamp DESC LIMIT 20;",
            "correlated": "SELECT timestamp, source, error_type, message FROM error_events WHERE correlation_id = ? ORDER BY timestamp ASC;",
            "top_types": "SELECT error_type, COUNT(*) as count FROM error_events GROUP BY error_type ORDER BY count DESC LIMIT 10;",
            "frontend_routes": "SELECT json_extract(context, '$.route') as route, COUNT(*) as count FROM error_events WHERE source = 'frontend' GROUP BY route ORDER BY count DESC;",
        }

    async def get_recent_correlations_with_both_sides(self, limit: int = 20) -> list[dict[str, Any]]:
        """Return compact correlated frontend/backend examples."""
        correlations = await self.get_frontend_backend_correlations(limit=limit)
        compact: list[dict[str, Any]] = []
        for cid, events in list(correlations.items())[:limit]:
            compact.append({
                "correlation_id": cid,
                "count": len(events),
                "sources": sorted({event.source.value for event in events}),
                "types": [event.error_type for event in events],
            })
        return compact

    async def get_recent_with_api_context(self, limit: int = 100) -> List[ErrorEvent]:
        """Alias helper for API-context errors."""
        return await self.get_recent_api_related_errors(limit=limit)

    async def get_recent_with_browser_context(self, limit: int = 100) -> List[ErrorEvent]:
        """Alias helper for browser-context errors."""
        return await self.get_recent_browser_errors(limit=limit)

    async def count_recent_cross_layer(self) -> int:
        """Count recent cross-layer correlations."""
        return len(await self.get_recent_cross_layer_ids(limit=1000))

    async def get_recent_error_sources(self, limit: int = 100) -> list[str]:
        """Return recent event sources."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=limit))
        return [event.source.value for event in events]

    async def get_recent_error_levels(self, limit: int = 100) -> list[str]:
        """Return recent event levels."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=limit))
        return [event.level.value for event in events]

    async def get_recent_correlation_ids(self, limit: int = 100) -> list[str]:
        """Return recent non-empty correlation IDs."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=1000))
        ids = []
        for event in events:
            if event.correlation_id:
                ids.append(event.correlation_id)
        return ids[:limit]

    async def get_error_counts_for_validation(self) -> dict[str, Any]:
        """Compact counts intended for tests/validation scripts."""
        return {
            "total": await self.get_total_error_count(),
            "frontend": await self.count_frontend_errors(),
            "backend": await self.count_backend_errors(),
            "cross_layer": await self.get_cross_layer_correlation_count(),
        }

    async def validate_correlation_id_flow(self, correlation_id: str) -> dict[str, Any]:
        """Validate whether a correlation ID spans frontend/backend."""
        events = await self.get_correlation_timeline(correlation_id)
        return {
            "correlation_id": correlation_id,
            "count": len(events),
            "has_frontend": any(event.source == ErrorSource.FRONTEND for event in events),
            "has_backend": any(event.source == ErrorSource.BACKEND for event in events),
            "sources": [event.source.value for event in events],
        }

    async def get_recent_testable_queries(self) -> list[str]:
        """Return example analysis queries."""
        help_map = await self.get_sample_queries_help()
        return list(help_map.values())

    async def count_errors_with_context_key(self, key: str) -> int:
        """Count events whose context contains a given key."""
        events = await self.repository.list_error_events(ErrorEventQuery(limit=10000))
        return sum(1 for event in events if isinstance(event.context, dict) and key in event.context)

    async def count_errors_for_source(self, source: ErrorSource) -> int:
        """Count events for a specific source."""
        return await self.repository.count_error_events(ErrorEventQuery(source=source))

    async def count_errors_for_level(self, level: ErrorLevel) -> int:
        """Count events for a specific level."""
        return await self.repository.count_error_events(ErrorEventQuery(level=level))

    async def get_recent_user_agents(self, limit: int = 50) -> list[str]:
        """Get recent user agents from context."""
        events = await self.get_recent_with_user_agent(limit=1000)
        return [event.context.get("user_agent") for event in events if event.context and event.context.get("user_agent")][:limit]

    async def get_recent_routes(self, limit: int = 50) -> list[str]:
        """Get recent routes from context."""
        events = await self.get_recent_with_route(limit=1000)
        routes = []
        for event in events:
            route = event.context.get("route") or event.context.get("path")
            if route:
                routes.append(route)
        return routes[:limit]

    async def get_recent_components(self, limit: int = 50) -> list[str]:
        """Get recent frontend components from context."""
        events = await self.get_frontend_errors(limit=1000)
        components = []
        for event in events:
            if event.context and event.context.get("component"):
                components.append(event.context.get("component"))
        return components[:limit]