"""Explanation repository (SQLite implementations)."""

import json
import uuid
from datetime import datetime
from typing import Optional, List

import aiosqlite

from opti.domains.explanation.models import (
    DayExecutionExplanation,
    ReplanExplanation,
    PrimaryBottleneck
)


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


def _serialize_list(items: List[str]) -> str:
    """Serialize list to JSON string."""
    return json.dumps(items)


def _deserialize_list(data: str) -> List[str]:
    """Deserialize JSON string to list."""
    return json.loads(data) if data else []


def _row_to_day_explanation(row: tuple) -> DayExecutionExplanation:
    """Convert SQLite row to DayExecutionExplanation model."""
    return DayExecutionExplanation(
        day_key=row[0],
        summary_text=row[1],
        primary_bottleneck=PrimaryBottleneck(row[2]),
        contributing_factors=_deserialize_list(row[3]),
        adaptation_suggestions=_deserialize_list(row[4]),
        evidence_refs=_deserialize_list(row[5]),
        created_at=_from_iso(row[6])
    )


def _row_to_replan_explanation(row: tuple) -> ReplanExplanation:
    """Convert SQLite row to ReplanExplanation model."""
    return ReplanExplanation(
        replan_id=row[0],
        plan_before_ref=row[1],
        plan_after_ref=row[2],
        summary_text=row[3],
        primary_reason=row[4],
        evidence_refs=_deserialize_list(row[5]),
        created_at=_from_iso(row[6])
    )


class ExplanationRepository:
    """SQLite implementation of explanation repository."""

    def __init__(self, connection: aiosqlite.Connection):
        self.connection = connection

    async def create_day_explanation(self, explanation: DayExecutionExplanation) -> DayExecutionExplanation:
        """Create a new day execution explanation."""
        query = """
            INSERT INTO day_explanations (
                day_key, summary_text, primary_bottleneck, contributing_factors, 
                adaptation_suggestions, evidence_refs, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            RETURNING *
        """
        
        cursor = await self.connection.execute(
            query,
            (
                explanation.day_key,
                explanation.summary_text,
                explanation.primary_bottleneck.value,
                _serialize_list(explanation.contributing_factors),
                _serialize_list(explanation.adaptation_suggestions),
                _serialize_list(explanation.evidence_refs),
                _to_iso(explanation.created_at)
            )
        )
        row = await cursor.fetchone()
        if not row:
            raise RuntimeError("Failed to create day explanation: No row returned")
        
        await self.connection.commit()
        return _row_to_day_explanation(row)

    async def get_day_explanation(self, day_key: str) -> Optional[DayExecutionExplanation]:
        """Get day explanation by day key."""
        query = "SELECT * FROM day_explanations WHERE day_key = ?"
        
        cursor = await self.connection.execute(query, (day_key,))
        row = await cursor.fetchone()
        if not row:
            return None
        return _row_to_day_explanation(row)

    async def create_replan_explanation(self, explanation: ReplanExplanation) -> ReplanExplanation:
        """Create a new replan explanation."""
        query = """
            INSERT INTO replan_explanations (
                replan_id, plan_before_ref, plan_after_ref, summary_text, 
                primary_reason, evidence_refs, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            RETURNING *
        """
        
        cursor = await self.connection.execute(
            query,
            (
                explanation.replan_id,
                explanation.plan_before_ref,
                explanation.plan_after_ref,
                explanation.summary_text,
                explanation.primary_reason,
                _serialize_list(explanation.evidence_refs),
                _to_iso(explanation.created_at)
            )
        )
        row = await cursor.fetchone()
        if not row:
            raise RuntimeError("Failed to create replan explanation: No row returned")
        
        await self.connection.commit()
        return _row_to_replan_explanation(row)

    async def get_replan_explanation(self, replan_id: str) -> Optional[ReplanExplanation]:
        """Get replan explanation by ID."""
        query = "SELECT * FROM replan_explanations WHERE replan_id = ?"
        
        cursor = await self.connection.execute(query, (replan_id,))
        row = await cursor.fetchone()
        if not row:
            return None
        return _row_to_replan_explanation(row)
