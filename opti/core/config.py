"""Application configuration management."""

from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings."""

    # Application
    app_name: str = "Opti"
    app_version: str = "0.1.0"
    debug: bool = False

    # Server
    host: str = "127.0.0.1"
    port: int = 8000

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:///./opti.db",
        description="Database connection URL"
    )

    # LLM Configuration
    llm_enabled: bool = Field(
        default=True,
        description="Enable LLM integration"
    )
    llm_base_url: Optional[str] = Field(
        default=None,
        description="OpenAI-compatible API base URL (e.g., http://127.0.0.1:20128/v1)"
    )
    llm_api_key: Optional[str] = Field(
        default=None,
        description="API key for LLM service (optional for local endpoints)"
    )
    llm_model: str = Field(
        default="simple-tasks",
        description="Model name to use for task extraction and suggestions"
    )
    llm_timeout: int = Field(
        default=8,
        description="LLM request timeout in seconds"
    )
    llm_max_retries: int = Field(
        default=2,
        description="Maximum number of retries for LLM requests"
    )

    # Security
    secret_key: str = Field(
        default="change-me-in-production",
        description="Secret key for cryptographic operations"
    )
    telegram_bot_token: Optional[str] = Field(
        default=None,
        description="Telegram bot token for WebApp authentication"
    )
    local_dev_bypass_enabled: bool = Field(
        default=False,
        description="Enable local development bypass for auth"
    )

    # Notifications
    notification_recipient: str = Field(
        default="105517177",
        description="Default notification recipient (Telegram chat ID or username)"
    )
    notification_channel: str = Field(
        default="telegram",
        description="Default notification channel (telegram, discord, etc.)"
    )
    notification_target_type: str = Field(
        default="chat_id",
        description="Target type: chat_id or username"
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings."""
    return settings
