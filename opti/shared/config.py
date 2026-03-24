"""Configuration management using Pydantic settings."""
from pathlib import Path
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class ServerConfig(BaseSettings):
    """Server configuration."""
    
    host: str = "127.0.0.1"
    port: int = 8000
    workers: int = 1


class DatabaseConfig(BaseSettings):
    """Database configuration."""
    
    path: str = Field(default="~/.opti/opti.db")
    backup_enabled: bool = True
    backup_interval_hours: int = 24
    
    model_config = SettingsConfigDict(
        env_prefix="OPTI_DATABASE_",
        extra="ignore"
    )
    
    def get_path(self) -> Path:
        """Get expanded database path."""
        return Path(self.path).expanduser()


class LLMConfig(BaseSettings):
    """LLM provider configuration."""
    
    provider: str = "openrouter"
    api_key: str = Field(default="", validation_alias="OPENROUTER_API_KEY")
    default_model: str = "anthropic/claude-3.5-sonnet"
    timeout_seconds: int = 10
    max_retries: int = 3
    
    model_config = SettingsConfigDict(
        env_prefix="OPTI_LLM_",
        env_file=".env",
        extra="ignore"
    )


class LocalizationConfig(BaseSettings):
    """Localization configuration."""
    
    default_language: str = "ru"
    fallback_language: str = "en"


class Config(BaseSettings):
    """Main application configuration."""
    
    server: ServerConfig = Field(default_factory=ServerConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)
    llm: LLMConfig = Field(default_factory=LLMConfig)
    localization: LocalizationConfig = Field(default_factory=LocalizationConfig)
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_nested_delimiter="__",
        extra="ignore"
    )
    
    @classmethod
    def load(cls, config_path: Optional[Path] = None) -> "Config":
        """Load configuration from file and environment."""
        if config_path and config_path.exists():
            import tomli
            with open(config_path, "rb") as f:
                config_data = tomli.load(f)
            return cls(**config_data)
        return cls()


# Global config instance
_config: Optional[Config] = None


def get_config() -> Config:
    """Get global configuration instance."""
    global _config
    if _config is None:
        config_path = Path("config.toml")
        _config = Config.load(config_path if config_path.exists() else None)
    return _config
