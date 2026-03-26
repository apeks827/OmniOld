"""iOS sync repository."""

import json
import uuid
from datetime import datetime
from typing import Optional, List, Any

import aiosqlite

from opti.domains.sync.models import (
    SyncConfig,
    SyncHistory,
    ServiceType,
    SyncType,
    SyncHistoryStatus,
)
from opti.core.errors import DatabaseError, NotFoundError


def _to_iso(dt: Optional[datetime]) -> Optional[str]:
    """Convert datetime to ISO string."""
    return dt.isoformat() if dt else None


def _from_iso(value: Optional[str]) -> Optional[datetime]:
    """Convert ISO string to datetime."""
    return datetime.fromisoformat(value) if value else None


class SyncRepository:
    """Repository for sync configuration and history."""

    def __init__(self, connection: aiosqlite.Connection) -> None:
        self.connection = connection

    # Sync Config methods

    async def get_config(self, service_type: ServiceType) -> Optional[SyncConfig]:
        """Get sync config for a service type."""
        try:
            query = """
                SELECT id, service_type, config_data, enabled, last_sync_at, created_at, updated_at
                FROM sync_config
                WHERE service_type = ?
            """
            cursor = await self.connection.execute(query, (service_type.value,))
            row = await cursor.fetchone()
            
            if not row:
                return None
            
            return SyncConfig(
                id=row["id"],
                service_type=ServiceType(row["service_type"]),
                config_data=row["config_data"],
                enabled=bool(row["enabled"]),
                last_sync_at=_from_iso(row["last_sync_at"]),
                created_at=_from_iso(row["created_at"]),
                updated_at=_from_iso(row["updated_at"]),
            )
        except Exception as e:
            raise DatabaseError(f"Failed to get sync config: {e}")

    async def create_config(
        self,
        service_type: ServiceType,
        config_data: str,
        enabled: bool = True,
    ) -> SyncConfig:
        """Create sync configuration."""
        try:
            config_id = str(uuid.uuid4())
            now = _to_iso(datetime.now())
            
            query = """
                INSERT INTO sync_config (id, service_type, config_data, enabled, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                RETURNING id, service_type, config_data, enabled, last_sync_at, created_at, updated_at
            """
            params = [config_id, service_type.value, config_data, 1 if enabled else 0, now, now]
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            return SyncConfig(
                id=row["id"],
                service_type=ServiceType(row["service_type"]),
                config_data=row["config_data"],
                enabled=bool(row["enabled"]),
                last_sync_at=_from_iso(row["last_sync_at"]),
                created_at=_from_iso(row["created_at"]),
                updated_at=_from_iso(row["updated_at"]),
            )
        except Exception as e:
            raise DatabaseError(f"Failed to create sync config: {e}")

    async def update_config(
        self,
        service_type: ServiceType,
        config_data: Optional[str] = None,
        enabled: Optional[bool] = None,
        last_sync_at: Optional[datetime] = None,
    ) -> SyncConfig:
        """Update sync configuration."""
        try:
            updates = []
            params = []
            
            if config_data is not None:
                updates.append("config_data = ?")
                params.append(config_data)
            
            if enabled is not None:
                updates.append("enabled = ?")
                params.append(1 if enabled else 0)
            
            if last_sync_at is not None:
                updates.append("last_sync_at = ?")
                params.append(_to_iso(last_sync_at))
            
            if not updates:
                config = await self.get_config(service_type)
                if not config:
                    raise NotFoundError(f"Sync config not found", {"service_type": service_type.value})
                return config
            
            updates.append("updated_at = ?")
            params.append(_to_iso(datetime.now()))
            params.append(service_type.value)
            
            query = f"""
                UPDATE sync_config 
                SET {', '.join(updates)} 
                WHERE service_type = ?
                RETURNING id, service_type, config_data, enabled, last_sync_at, created_at, updated_at
            """
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            if not row:
                raise NotFoundError(f"Sync config not found", {"service_type": service_type.value})
            
            return SyncConfig(
                id=row["id"],
                service_type=ServiceType(row["service_type"]),
                config_data=row["config_data"],
                enabled=bool(row["enabled"]),
                last_sync_at=_from_iso(row["last_sync_at"]),
                created_at=_from_iso(row["created_at"]),
                updated_at=_from_iso(row["updated_at"]),
            )
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update sync config: {e}")

    async def delete_config(self, service_type: ServiceType) -> None:
        """Delete sync configuration."""
        try:
            query = "DELETE FROM sync_config WHERE service_type = ?"
            cursor = await self.connection.execute(query, (service_type.value,))
            await self.connection.commit()
            
            if cursor.rowcount == 0:
                raise NotFoundError(f"Sync config not found", {"service_type": service_type.value})
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to delete sync config: {e}")

    # Sync History methods

    async def create_history(
        self,
        service_type: ServiceType,
        sync_type: SyncType,
        correlation_id: Optional[str] = None,
    ) -> SyncHistory:
        """Create sync history record."""
        try:
            history_id = str(uuid.uuid4())
            now = datetime.now()
            now_iso = _to_iso(now)
            
            query = """
                INSERT INTO sync_history (
                    id, service_type, sync_type, started_at, status, 
                    correlation_id, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                RETURNING id, service_type, sync_type, started_at, completed_at, 
                          duration_seconds, status, result_data, details_data,
                          error_code, error_message, correlation_id, created_at
            """
            params = [
                history_id,
                service_type.value,
                sync_type.value,
                now_iso,
                SyncHistoryStatus.RUNNING.value,
                correlation_id,
                now_iso,
            ]
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            return self._row_to_history(row)
        except Exception as e:
            raise DatabaseError(f"Failed to create sync history: {e}")

    async def update_history(
        self,
        history_id: str,
        status: Optional[SyncHistoryStatus] = None,
        result_data: Optional[str] = None,
        details_data: Optional[str] = None,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
        duration_seconds: Optional[int] = None,
    ) -> SyncHistory:
        """Update sync history record."""
        try:
            updates = []
            params = []
            
            if status is not None:
                updates.append("status = ?")
                params.append(status.value)
                
                if status in {SyncHistoryStatus.SUCCESS, SyncHistoryStatus.FAILED, SyncHistoryStatus.CANCELLED}:
                    updates.append("completed_at = ?")
                    params.append(_to_iso(datetime.now()))
            
            if result_data is not None:
                updates.append("result_data = ?")
                params.append(result_data)
            
            if details_data is not None:
                updates.append("details_data = ?")
                params.append(details_data)
            
            if error_code is not None:
                updates.append("error_code = ?")
                params.append(error_code)
            
            if error_message is not None:
                updates.append("error_message = ?")
                params.append(error_message)
            
            if duration_seconds is not None:
                updates.append("duration_seconds = ?")
                params.append(duration_seconds)
            
            if not updates:
                return await self.get_history(history_id)
            
            params.append(history_id)
            
            query = f"""
                UPDATE sync_history 
                SET {', '.join(updates)} 
                WHERE id = ?
                RETURNING id, service_type, sync_type, started_at, completed_at, 
                          duration_seconds, status, result_data, details_data,
                          error_code, error_message, correlation_id, created_at
            """
            
            cursor = await self.connection.execute(query, params)
            row = await cursor.fetchone()
            await self.connection.commit()
            
            if not row:
                raise NotFoundError(f"Sync history not found", {"history_id": history_id})
            
            return self._row_to_history(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to update sync history: {e}")

    async def get_history(self, history_id: str) -> SyncHistory:
        """Get sync history by ID."""
        try:
            query = """
                SELECT id, service_type, sync_type, started_at, completed_at, 
                       duration_seconds, status, result_data, details_data,
                       error_code, error_message, correlation_id, created_at
                FROM sync_history
                WHERE id = ?
            """
            cursor = await self.connection.execute(query, (history_id,))
            row = await cursor.fetchone()
            
            if not row:
                raise NotFoundError(f"Sync history not found", {"history_id": history_id})
            
            return self._row_to_history(row)
        except NotFoundError:
            raise
        except Exception as e:
            raise DatabaseError(f"Failed to get sync history: {e}")

    async def list_history(
        self,
        service_type: Optional[ServiceType] = None,
        status: Optional[SyncHistoryStatus] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> List[SyncHistory]:
        """List sync history with optional filtering."""
        try:
            query = """
                SELECT id, service_type, sync_type, started_at, completed_at, 
                       duration_seconds, status, result_data, details_data,
                       error_code, error_message, correlation_id, created_at
                FROM sync_history
            """
            params = []
            conditions = []
            
            if service_type:
                conditions.append("service_type = ?")
                params.append(service_type.value)
            
            if status:
                conditions.append("status = ?")
                params.append(status.value)
            
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            
            query += " ORDER BY started_at DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])
            
            cursor = await self.connection.execute(query, params)
            rows = await cursor.fetchall()
            
            return [self._row_to_history(row) for row in rows]
        except Exception as e:
            raise DatabaseError(f"Failed to list sync history: {e}")

    async def count_history(
        self,
        service_type: Optional[ServiceType] = None,
        status: Optional[SyncHistoryStatus] = None,
    ) -> int:
        """Count sync history records."""
        try:
            query = "SELECT COUNT(*) FROM sync_history"
            params = []
            conditions = []
            
            if service_type:
                conditions.append("service_type = ?")
                params.append(service_type.value)
            
            if status:
                conditions.append("status = ?")
                params.append(status.value)
            
            if conditions:
                query += " WHERE " + " AND ".join(conditions)
            
            cursor = await self.connection.execute(query, params)
            result = await cursor.fetchone()
            return result[0]
        except Exception as e:
            raise DatabaseError(f"Failed to count sync history: {e}")

    def _row_to_history(self, row: Any) -> SyncHistory:
        """Convert database row to SyncHistory model."""
        return SyncHistory(
            id=row["id"],
            service_type=ServiceType(row["service_type"]),
            sync_type=SyncType(row["sync_type"]),
            started_at=_from_iso(row["started_at"]),
            completed_at=_from_iso(row["completed_at"]),
            duration_seconds=row["duration_seconds"],
            status=SyncHistoryStatus(row["status"]),
            result_data=row["result_data"],
            details_data=row["details_data"],
            error_code=row["error_code"],
            error_message=row["error_message"],
            correlation_id=row["correlation_id"],
            created_at=_from_iso(row["created_at"]),
        )
