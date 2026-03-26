"""Settings service (business rules only)."""

from datetime import datetime
from typing import List, Optional

from opti.domains.settings.models import Setting
from opti.domains.settings.repository import SettingsRepository
from opti.domains.settings.schemas import SettingUpdate


class SettingsService:
    """Service for settings business logic."""

    def __init__(self, repository: SettingsRepository) -> None:
        self.repository = repository

    async def get_setting(self, key: str) -> Setting:
        """Get a setting by key."""
        return await self.repository.get_setting(key)

    async def get_all_settings(self) -> List[Setting]:
        """Get all settings."""
        return await self.repository.get_all_settings()

    async def update_setting(self, key: str, payload: SettingUpdate) -> Setting:
        """Update a setting value."""
        # Ensure setting exists (or create it if not exists)
        try:
            # Try to get existing setting
            await self.repository.get_setting(key)
        except Exception:
            # If not found, we'll create it via set_setting (which handles insert or update)
            pass
        
        # Update the setting
        return await self.repository.set_setting(key, payload.value)

    async def set_default_settings(self) -> None:
        """Set default settings if they don't exist."""
        defaults = {
            "theme": "system",  # system, light, dark
            "notifications_enabled": "true",
            "notification_channel": "telegram",
            "notification_recipient": "105517177",
            "language": "en",
            "date_format": "YYYY-MM-DD",
            "time_format": "24h",
        }
        
        for key, value in defaults.items():
            try:
                await self.repository.get_setting(key)
                # Setting exists, skip
            except Exception:
                # Setting doesn't exist, create it
                await self.repository.set_setting(key, value)