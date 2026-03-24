"""Repository for suggestions."""
import json
from datetime import datetime
from typing import List, Optional

from .models import Suggestion, SuggestionStatus
from ...db.connection import Database
from ...shared.logging import get_logger

logger = get_logger(__name__)


class SuggestionRepository:
    """Repository for managing suggestions in the database."""
    
    def __init__(self, db: Database):
        self.db = db
    
    async def create(self, suggestion: Suggestion) -> Suggestion:
        """Create a new suggestion."""
        async with self.db.transaction() as conn:
            await conn.execute(
                """
                INSERT INTO suggestions (
                    id, user_id, trigger_context, suggested_task, suggested_slot,
                    reasoning, confidence, status, created_at, expires_at,
                    responded_at, response_action, metadata
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    suggestion.id,
                    suggestion.user_id,
                    json.dumps(suggestion.trigger_context),
                    json.dumps(suggestion.suggested_task) if suggestion.suggested_task else None,
                    json.dumps(suggestion.suggested_slot) if suggestion.suggested_slot else None,
                    suggestion.reasoning,
                    suggestion.confidence,
                    suggestion.status,
                    suggestion.created_at.isoformat(),
                    suggestion.expires_at.isoformat(),
                    suggestion.responded_at.isoformat() if suggestion.responded_at else None,
                    suggestion.response_action,
                    json.dumps(suggestion.metadata) if suggestion.metadata else None,
                ),
            )
        
        logger.info(f"Created suggestion {suggestion.id} for user {suggestion.user_id}")
        return suggestion
    
    async def get_by_id(self, suggestion_id: str, user_id: str) -> Optional[Suggestion]:
        """Get a suggestion by ID."""
        async with self.db.get_connection() as conn:
            cursor = await conn.execute(
                """
                SELECT id, user_id, trigger_context, suggested_task, suggested_slot,
                       reasoning, confidence, status, created_at, expires_at,
                       responded_at, response_action, metadata
                FROM suggestions
                WHERE id = ? AND user_id = ?
                """,
                (suggestion_id, user_id),
            )
            row = await cursor.fetchone()
        
        if not row:
            return None
        
        return self._row_to_suggestion(row)
    
    async def list_by_user(
        self,
        user_id: str,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Suggestion]:
        """List suggestions for a user."""
        query = """
            SELECT id, user_id, trigger_context, suggested_task, suggested_slot,
                   reasoning, confidence, status, created_at, expires_at,
                   responded_at, response_action, metadata
            FROM suggestions
            WHERE user_id = ?
        """
        params = [user_id]
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY created_at DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])
        
        async with self.db.get_connection() as conn:
            cursor = await conn.execute(query, params)
            rows = await cursor.fetchall()
        
        return [self._row_to_suggestion(row) for row in rows]
    
    async def update_status(
        self,
        suggestion_id: str,
        user_id: str,
        status: str,
        response_action: Optional[str] = None,
    ) -> Optional[Suggestion]:
        """Update suggestion status."""
        async with self.db.transaction() as conn:
            await conn.execute(
                """
                UPDATE suggestions
                SET status = ?, response_action = ?, responded_at = ?
                WHERE id = ? AND user_id = ?
                """,
                (
                    status,
                    response_action,
                    datetime.now().isoformat(),
                    suggestion_id,
                    user_id,
                ),
            )
        
        logger.info(f"Updated suggestion {suggestion_id} status to {status}")
        return await self.get_by_id(suggestion_id, user_id)
    
    async def expire_old_suggestions(self, user_id: str) -> int:
        """Mark expired suggestions as expired."""
        now = datetime.now().isoformat()
        
        async with self.db.transaction() as conn:
            cursor = await conn.execute(
                """
                UPDATE suggestions
                SET status = ?
                WHERE user_id = ? AND status = ? AND expires_at < ?
                """,
                (SuggestionStatus.EXPIRED, user_id, SuggestionStatus.PENDING, now),
            )
            count = cursor.rowcount
        
        if count > 0:
            logger.info(f"Expired {count} old suggestions for user {user_id}")
        
        return count
    
    def _row_to_suggestion(self, row) -> Suggestion:
        """Convert database row to Suggestion model."""
        return Suggestion(
            id=row[0],
            user_id=row[1],
            trigger_context=json.loads(row[2]),
            suggested_task=json.loads(row[3]) if row[3] else None,
            suggested_slot=json.loads(row[4]) if row[4] else None,
            reasoning=row[5],
            confidence=row[6],
            status=row[7],
            created_at=datetime.fromisoformat(row[8]),
            expires_at=datetime.fromisoformat(row[9]),
            responded_at=datetime.fromisoformat(row[10]) if row[10] else None,
            response_action=row[11],
            metadata=json.loads(row[12]) if row[12] else None,
        )
