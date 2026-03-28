"""Repository for adaptive suggestions (Phase 7)."""

import json
from datetime import datetime, timedelta
from typing import Any, List, Optional

import aiosqlite

from opti.core.errors import DatabaseError, NotFoundError
from opti.domains.suggestions.models import (
    AdaptationActionSpec,
    AdaptationCandidate,
    AppliedAdaptationResult,
    BottleneckType,
    CandidateKind,
    DailyReview,
    SuggestionStatus,
    TaskCandidate,
    TaskPriority,
)


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    return datetime.fromisoformat(value) if value else None


def _serialize_list(items: List[Any]) -> str:
    # Handle list of enum values or strings
    raw_list = [item.value if hasattr(item, "value") else item for item in items]
    return json.dumps(raw_list)


def _deserialize_bottleneck_list(data: str) -> List[BottleneckType]:
    items = json.loads(data) if data else []
    return [BottleneckType(item) for item in items]


def _deserialize_str_list(data: str) -> List[str]:
    return json.loads(data) if data else []


def _serialize_model(model: Optional[Any]) -> Optional[str]:
    if model is None:
        return None
    if hasattr(model, "model_dump"):
        return json.dumps(model.model_dump())
    return json.dumps(model)


def _deserialize_model(data: Optional[str]) -> Optional[Any]:
    """Deserialize JSON string to dict or None."""
    if not data:
        return None
    return json.loads(data)


def _deserialize_action_spec(data: Optional[str]) -> Optional[AdaptationActionSpec]:
    if not data:
        return None
    return AdaptationActionSpec.model_validate(json.loads(data))


def _deserialize_applied_result(data: Optional[str]) -> Optional[AppliedAdaptationResult]:
    if not data:
        return None
    return AppliedAdaptationResult.model_validate(json.loads(data))


class SuggestionsRepository:
    """Repository for adaptive suggestions and daily review explanations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    # ------------------
    # Daily Review
    # ------------------

    def _row_to_review(self, row: aiosqlite.Row) -> DailyReview:
        return DailyReview(
            id=row["id"],
            date=row["date"],
            summary_text=row["summary_text"],
            primary_bottleneck=BottleneckType(row["primary_bottleneck"]),
            contributing_factors=_deserialize_bottleneck_list(row["contributing_factors_json"]),
            evidence_refs=_deserialize_str_list(row["evidence_refs_json"]),
            created_at=_from_iso(row["created_at"]) or datetime.now(),
            last_suggestions_generated_at=_from_iso(row["last_suggestions_generated_at"]),
            orchestration_run_id=row["orchestration_run_id"],
        )

    async def create_daily_review(self, review: DailyReview, *, commit: bool = True) -> DailyReview:
        try:
            query = """
                INSERT INTO daily_reviews (
                    id, date, summary_text, primary_bottleneck, 
                    contributing_factors_json, evidence_refs_json, created_at,
                    last_suggestions_generated_at, orchestration_run_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = [
                review.id,
                review.date,
                review.summary_text,
                review.primary_bottleneck.value,
                _serialize_list(review.contributing_factors),
                _serialize_list(review.evidence_refs),
                _to_iso(review.created_at),
                _to_iso(review.last_suggestions_generated_at),
                review.orchestration_run_id,
            ]

            await self.connection.execute(query, params)
            if commit:
                await self.connection.commit()

            return review
        except Exception as e:
            raise DatabaseError(f"Failed to create daily review: {e}")

    async def update_daily_review(self, review: DailyReview, *, commit: bool = True) -> DailyReview:
        try:
            query = """
                UPDATE daily_reviews
                SET summary_text = ?,
                    primary_bottleneck = ?,
                    contributing_factors_json = ?,
                    evidence_refs_json = ?,
                    last_suggestions_generated_at = ?,
                    orchestration_run_id = ?
                WHERE id = ?
            """
            params = [
                review.summary_text,
                review.primary_bottleneck.value,
                _serialize_list(review.contributing_factors),
                _serialize_list(review.evidence_refs),
                _to_iso(review.last_suggestions_generated_at),
                review.orchestration_run_id,
                review.id
            ]

            await self.connection.execute(query, params)
            if commit:
                await self.connection.commit()

            return review
        except Exception as e:
            raise DatabaseError(f"Failed to update daily review: {e}")

    async def get_daily_review_by_date(self, date_str: str) -> Optional[DailyReview]:
        try:
            query = "SELECT * FROM daily_reviews WHERE date = ?"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (date_str,))
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_review(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get daily review: {e}")

    async def get_daily_review_by_id(self, review_id: str) -> Optional[DailyReview]:
        try:
            query = "SELECT * FROM daily_reviews WHERE id = ?"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (review_id,))
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_review(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get daily review by id: {e}")

    # ------------------
    # Adaptation Candidate
    # ------------------

    def _row_to_adaptation(self, row: aiosqlite.Row) -> AdaptationCandidate:
        return AdaptationCandidate(
            id=row["id"],
            review_id=row["review_id"],
            candidate_kind=CandidateKind(row["candidate_kind"]),
            target_ref=row["target_ref"],
            proposed_change=row["proposed_change"],
            reason_summary=row["reason_summary"],
            status=SuggestionStatus(row["status"]),
            action_spec=_deserialize_action_spec(row["action_spec_json"]),
            applied_entity_type=row["applied_entity_type"],
            applied_entity_id=row["applied_entity_id"],
            applied_result=_deserialize_applied_result(row["applied_result_json"]),
            applied_at=_from_iso(row["applied_at"]),
            created_at=_from_iso(row["created_at"]) or datetime.now(),
        )

    async def create_adaptation_candidate(self, candidate: AdaptationCandidate, *, commit: bool = True) -> AdaptationCandidate:
        try:
            query = """
                INSERT INTO adaptation_candidates (
                    id, review_id, candidate_kind, target_ref,
                    proposed_change, reason_summary, status,
                    action_spec_json, applied_entity_type, applied_entity_id,
                    applied_result_json, applied_at, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = [
                candidate.id,
                candidate.review_id,
                candidate.candidate_kind.value,
                candidate.target_ref,
                candidate.proposed_change,
                candidate.reason_summary,
                candidate.status.value,
                _serialize_model(candidate.action_spec),
                candidate.applied_entity_type,
                candidate.applied_entity_id,
                _serialize_model(candidate.applied_result),
                _to_iso(candidate.applied_at),
                _to_iso(candidate.created_at)
            ]

            await self.connection.execute(query, params)
            if commit:
                await self.connection.commit()

            return candidate
        except Exception as e:
            raise DatabaseError(f"Failed to create adaptation candidate: {e}")

    async def list_adaptation_candidates(
        self,
        review_id: str,
        status: Optional[SuggestionStatus] = None
    ) -> List[AdaptationCandidate]:
        try:
            query = "SELECT * FROM adaptation_candidates WHERE review_id = ?"
            params: list[str] = [review_id]

            if status is not None:
                query += " AND status = ?"
                params.append(status.value)

            query += " ORDER BY created_at"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()

            return [self._row_to_adaptation(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list adaptation candidates: {e}")

    async def get_adaptation_candidate_by_id(self, candidate_id: str) -> Optional[AdaptationCandidate]:
        try:
            query = "SELECT * FROM adaptation_candidates WHERE id = ?"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (candidate_id,))
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_adaptation(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get adaptation candidate: {e}")

    async def delete_pending_candidates_for_review(self, review_id: str, *, commit: bool = True) -> None:
        """Delete only pending candidates when regenerating suggestions for a review."""
        try:
            await self.connection.execute(
                "DELETE FROM adaptation_candidates WHERE review_id = ? AND status = ?",
                (review_id, SuggestionStatus.PENDING.value),
            )
            await self.connection.execute(
                "DELETE FROM task_candidates WHERE review_id = ? AND status = ?",
                (review_id, SuggestionStatus.PENDING.value),
            )
            if commit:
                await self.connection.commit()
        except Exception as e:
            raise DatabaseError(f"Failed to delete pending candidates for review: {e}")

    async def update_adaptation_status(self, candidate_id: str, status: SuggestionStatus) -> None:
        try:
            query = "UPDATE adaptation_candidates SET status = ? WHERE id = ?"
            cursor = await self.connection.execute(query, (status.value, candidate_id))
            await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Adaptation candidate not found", {"candidate_id": candidate_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update adaptation status: {e}")

    async def update_adaptation_candidate_materialization(
        self,
        candidate_id: str,
        status: SuggestionStatus,
        applied_entity_type: Optional[str],
        applied_entity_id: Optional[str],
        applied_result: Optional[AppliedAdaptationResult],
        applied_at: Optional[datetime],
        *,
        commit: bool = True,
    ) -> None:
        try:
            query = """
                UPDATE adaptation_candidates
                SET status = ?,
                    applied_entity_type = ?,
                    applied_entity_id = ?,
                    applied_result_json = ?,
                    applied_at = ?
                WHERE id = ?
            """
            cursor = await self.connection.execute(
                query,
                (
                    status.value,
                    applied_entity_type,
                    applied_entity_id,
                    _serialize_model(applied_result),
                    _to_iso(applied_at),
                    candidate_id,
                ),
            )
            if commit:
                await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Adaptation candidate not found", {"candidate_id": candidate_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update adaptation materialization: {e}")

    # ------------------
    # Task Candidate
    # ------------------

    def _row_to_task_candidate(self, row: aiosqlite.Row) -> TaskCandidate:
        tags_raw = row["tags"] if "tags" in row.keys() else None
        tags = _deserialize_str_list(tags_raw) if tags_raw else None
        placement_raw = row["placement_json"] if "placement_json" in row.keys() else None
        placement_json = _deserialize_model(placement_raw) if placement_raw else None

        return TaskCandidate(
            id=row["id"],
            review_id=row["review_id"],
            text=row["text"],
            priority=TaskPriority(row["priority"]),
            reason_summary=row["reason_summary"],
            status=SuggestionStatus(row["status"]),
            materialized_task_id=row["materialized_task_id"],
            estimated_duration_minutes=row["estimated_duration_minutes"],
            tags=tags,
            placement_json=placement_json,
            created_at=_from_iso(row["created_at"]) or datetime.now()
        )

    def _validate_placement_json(self, placement_json: Optional[dict]) -> Optional[dict]:
        """Validate placement_json against strict mini-contract."""
        if placement_json is None:
            return None

        if not isinstance(placement_json, dict):
            raise ValueError("placement_json must be a dict")

        required_fields = ["recommended_start_time", "confidence", "reason"]
        for field in required_fields:
            if field not in placement_json:
                raise ValueError(f"placement_json missing required field: {field}")

        confidence = placement_json.get("confidence")
        if confidence not in ("high", "medium", "low"):
            raise ValueError("placement_json.confidence must be high, medium, or low")

        reason = placement_json.get("reason")
        if not isinstance(reason, str) or len(reason) > 200:
            raise ValueError("placement_json.reason must be a string <= 200 chars")

        context_hint = placement_json.get("context_hint")
        allowed_context_hints = (None, "after_meeting", "morning_block", "evening_slot", "afternoon_block", "before_meeting")
        if context_hint not in allowed_context_hints:
            raise ValueError(f"placement_json.context_hint must be one of {allowed_context_hints}")

        free_window = placement_json.get("free_window")
        if free_window is not None:
            if not isinstance(free_window, dict):
                raise ValueError("placement_json.free_window must be a dict")
            if "start" not in free_window or "end" not in free_window:
                raise ValueError("placement_json.free_window must contain start and end")

        return placement_json

    async def update_task_candidate_placement(
        self,
        candidate_id: str,
        placement_json: Optional[dict],
        *,
        commit: bool = True
    ) -> None:
        """Update task candidate placement recommendation."""
        try:
            validated_placement = self._validate_placement_json(placement_json)
            query = "UPDATE task_candidates SET placement_json = ? WHERE id = ?"
            cursor = await self.connection.execute(
                query,
                (_serialize_model(validated_placement), candidate_id)
            )
            if commit:
                await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update task candidate placement: {e}")

    async def get_calendar_slots_for_date(self, target_date: datetime) -> List[Any]:
        """Get calendar slots for the target date."""
        try:
            start_of_day = target_date.replace(hour=0, minute=0, second=0, microsecond=0)
            end_of_day = start_of_day + timedelta(days=1)
            query = """
                SELECT * FROM calendar_slots
                WHERE end_time > ? AND start_time < ?
                ORDER BY start_time ASC
            """
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(
                query,
                (start_of_day.isoformat(), end_of_day.isoformat())
            )
            return await cursor.fetchall()
        except Exception as e:
            raise DatabaseError(f"Failed to get calendar slots for date: {e}")

    async def find_recent_similar_tasks(
        self,
        task_id: str,
        cutoff_date: datetime,
        limit: int = 50
    ) -> List[Any]:
        """Find recent pending/in_progress tasks for duplicate comparison."""
        try:
            query = """
                SELECT id, title, created_at
                FROM tasks
                WHERE id != ?
                  AND status IN ('pending', 'in_progress')
                  AND created_at >= ?
                ORDER BY created_at DESC
                LIMIT ?
            """
            cursor = await self.connection.execute(
                query,
                (task_id, cutoff_date.isoformat(), limit)
            )
            return await cursor.fetchall()
        except Exception as e:
            raise DatabaseError(f"Failed to find recent similar tasks: {e}")

    async def find_task_by_id(self, task_id: str) -> Optional[Any]:
        """Find task by ID with title and created_at fields."""
        try:
            query = "SELECT id, title, created_at FROM tasks WHERE id = ? LIMIT 1"
            cursor = await self.connection.execute(query, (task_id,))
            row = await cursor.fetchone()
            if not row:
                return None
            return row
        except Exception as e:
            raise DatabaseError(f"Failed to find task by ID: {e}")

    async def find_task_candidate_by_materialized_task_id(self, task_id: str) -> Optional[TaskCandidate]:
        """Find task candidate by its materialized task ID."""
        try:
            query = "SELECT * FROM task_candidates WHERE materialized_task_id = ? LIMIT 1"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (task_id,))
            row = await cursor.fetchone()
            if not row:
                return None
            return self._row_to_task_candidate(row)
        except Exception as e:
            raise DatabaseError(f"Failed to find task candidate by materialized task ID: {e}")

    async def list_task_candidates_for_date(self, target_date: str) -> List[TaskCandidate]:
        """List task candidates associated with reviews for a specific date."""
        try:
            query = """
                SELECT tc.*
                FROM task_candidates tc
                JOIN daily_reviews dr ON tc.review_id = dr.id
                WHERE dr.date = ?
                ORDER BY tc.created_at ASC
            """
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (target_date,))
            rows = await cursor.fetchall()
            return [self._row_to_task_candidate(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list task candidates for date: {e}")

    async def create_task_candidate(self, candidate: TaskCandidate, *, commit: bool = True) -> TaskCandidate:
        try:
            query = """
                INSERT INTO task_candidates (
                    id, review_id, text, priority,
                    reason_summary, status, materialized_task_id,
                    estimated_duration_minutes, tags, placement_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """
            params = [
                candidate.id,
                candidate.review_id,
                candidate.text,
                candidate.priority.value,
                candidate.reason_summary,
                candidate.status.value,
                candidate.materialized_task_id,
                candidate.estimated_duration_minutes,
                _serialize_list(candidate.tags or []) if candidate.tags is not None else None,
                _serialize_model(candidate.placement_json),
                _to_iso(candidate.created_at)
            ]

            await self.connection.execute(query, params)
            if commit:
                await self.connection.commit()

            return candidate
        except Exception as e:
            raise DatabaseError(f"Failed to create task candidate: {e}")

    async def list_task_candidates(
        self,
        review_id: str,
        status: Optional[SuggestionStatus] = None
    ) -> List[TaskCandidate]:
        try:
            query = "SELECT * FROM task_candidates WHERE review_id = ?"
            params: list[str] = [review_id]

            if status is not None:
                query += " AND status = ?"
                params.append(status.value)

            query += " ORDER BY created_at"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()

            return [self._row_to_task_candidate(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list task candidates: {e}")

    async def update_task_candidate_status(self, candidate_id: str, status: SuggestionStatus) -> None:
        try:
            query = "UPDATE task_candidates SET status = ? WHERE id = ?"
            cursor = await self.connection.execute(query, (status.value, candidate_id))
            await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update task candidate status: {e}")

    async def get_task_candidate_by_id(self, candidate_id: str) -> Optional[TaskCandidate]:
        """Get a task candidate by ID."""
        try:
            query = "SELECT * FROM task_candidates WHERE id = ?"
            self.connection.row_factory = aiosqlite.Row
            cursor = await self.connection.execute(query, (candidate_id,))
            row = await cursor.fetchone()

            if not row:
                return None

            return self._row_to_task_candidate(row)
        except Exception as e:
            raise DatabaseError(f"Failed to get task candidate: {e}")

    async def update_task_candidate_materialization(
        self,
        candidate_id: str,
        status: SuggestionStatus,
        materialized_task_id: Optional[str],
        *,
        commit: bool = True,
    ) -> None:
        """Update task candidate status and materialized_task_id atomically."""
        try:
            query = "UPDATE task_candidates SET status = ?, materialized_task_id = ? WHERE id = ?"
            cursor = await self.connection.execute(
                query,
                (status.value, materialized_task_id, candidate_id)
            )
            if commit:
                await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update task candidate materialization: {e}")

    async def update_task_candidate_tags(
        self,
        candidate_id: str,
        tags: Optional[List[str]],
        *,
        commit: bool = True
    ) -> None:
        """Update task candidate tags."""
        try:
            query = "UPDATE task_candidates SET tags = ? WHERE id = ?"
            cursor = await self.connection.execute(
                query,
                (_serialize_list(tags) if tags is not None else None, candidate_id)
            )
            if commit:
                await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update task candidate tags: {e}")

    async def update_task_candidate_duration(
        self,
        candidate_id: str,
        duration_minutes: Optional[int],
        *,
        commit: bool = True
    ) -> None:
        """Update task candidate duration."""
        try:
            query = "UPDATE task_candidates SET estimated_duration_minutes = ? WHERE id = ?"
            cursor = await self.connection.execute(
                query,
                (duration_minutes, candidate_id)
            )
            if commit:
                await self.connection.commit()

            if cursor.rowcount == 0:
                raise NotFoundError("Task candidate not found", {"candidate_id": candidate_id})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update task candidate duration: {e}")

    async def find_task_by_title(self, title: str) -> Optional[Any]:
        """Find existing task by exact title match (case-insensitive) for duplicate guard."""
        try:
            query = "SELECT id FROM tasks WHERE LOWER(title) = LOWER(?) LIMIT 1"
            cursor = await self.connection.execute(query, (title,))
            row = await cursor.fetchone()
            if not row:
                return None
            # Return minimal object with id
            class TaskStub:
                def __init__(self, task_id: str):
                    self.id = task_id
            return TaskStub(row[0])
        except Exception as e:
            raise DatabaseError(f"Failed to find task by title: {e}")
