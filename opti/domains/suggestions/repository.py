"""Repository for adaptive suggestions (Phase 7)."""

import json
from datetime import datetime
from typing import List, Optional, Any

import aiosqlite

from opti.domains.suggestions.models import (
    DailyReview,
    AdaptationCandidate,
    TaskCandidate,
    BottleneckType,
    CandidateKind,
    SuggestionStatus,
    TaskPriority,
    AdaptationActionSpec,
    AppliedAdaptationResult,
)
from opti.core.errors import DatabaseError, NotFoundError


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
            created_at=_from_iso(row["created_at"]) or datetime.now()
        )

    async def create_task_candidate(self, candidate: TaskCandidate, *, commit: bool = True) -> TaskCandidate:
        try:
            query = """
                INSERT INTO task_candidates (
                    id, review_id, text, priority,
                    reason_summary, status, materialized_task_id,
                    estimated_duration_minutes, tags, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
