"""Settings repository (SQL only)."""

from datetime import datetime
from typing import Optional, List, Any
import json

import aiosqlite

from opti.domains.settings.models import Setting
from opti.core.errors import DatabaseError, NotFoundError


def _to_iso(dt: datetime) -> str:
    """Convert datetime to ISO string."""
    return dt.isoformat()


def _from_iso(value: str) -> datetime:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value)


class SettingsRepository:
    """Repository for settings data operations."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    def _row_to_setting(self, row: Any) -> Setting:
        """Helper to convert database row to Setting model."""
        return Setting(
            key=row["key"],
            value=row["value"],
            updated_at=_from_iso(row["updated_at"])
        )

    async def get_setting(self, key: str) -> Setting:
        """Get a specific setting by key."""
        try:
            query = """
                SELECT key, value, updated_at
                FROM settings
                WHERE key = ?
            """
            cursor = await self.connection.execute(query, (key,))
            row = await cursor.fetchone()
            
            if not row:
                raise NotFoundError(f"Setting not found", {"key": key})
            
            return self._row_to_setting(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to get setting: {e}", {"key": key})

    async def get_all_settings(self) -> List[Setting]:
        """Get all settings."""
        try:
            query = """
                SELECT key, value, updated_at
                FROM settings
                ORDER BY key
            """
            cursor = await self.connection.execute(query)
            rows = await cursor.fetchall()
            
            return [self._row_to_setting(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to get all settings: {e}")

    async def set_setting(self, key: str, value: str) -> Setting:
        """Set or update a setting."""
        try:
            now = _to_iso(datetime.now())
            
            query = """
                INSERT INTO settings (key, value, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = excluded.updated_at
                RETURNING key, value, updated_at
            """
            params = [key, value, now]
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            return self._row_to_setting(row)
        except Exception as e:
            raise DatabaseError(f"Failed to set setting: {e}")

    async def delete_setting(self, key: str) -> None:
        """Delete a setting by key."""
        try:
            query = "DELETE FROM settings WHERE key = ?"
            cursor = await self.connection.execute(query, (key,))
            await self.connection.commit()
            
            if cursor.rowcount == 0:
                raise NotFoundError(f"Setting not found", {"key": key})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to delete setting: {e}", {"key": key})