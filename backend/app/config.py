"""
Application configuration using Pydantic Settings.
Loads configuration from environment variables.
"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # LLM API Keys
    anthropic_api_key: Optional[str] = Field(default=None, alias="ANTHROPIC_API_KEY")
    google_api_key: Optional[str] = Field(default=None, alias="GOOGLE_API_KEY")

    # Ollama Configuration
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_default_model: str = Field(default="deepseek-coder", alias="OLLAMA_DEFAULT_MODEL")

    # Database
    database_url: str = Field(
        default="sqlite+aiosqlite:////run/media/zarigata/42A0B8BDA0B8B8AD/ARTIFICIAL-INTELIGENCE/AutoCoder/data/autocoder.db",
        alias="DATABASE_URL"
    )

    # FastAPI Configuration
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_reload: bool = Field(default=True, alias="API_RELOAD")

    # Frontend URL (for CORS)
    frontend_url: str = Field(default="http://localhost:5173", alias="FRONTEND_URL")

    # Security
    secret_key: str = Field(
        default="dev-secret-key-change-in-production", alias="SECRET_KEY"
    )

    # Optional: Web Search API
    search_api_key: Optional[str] = Field(default=None, alias="SEARCH_API_KEY")
    search_engine: str = Field(default="google", alias="SEARCH_ENGINE")

    # Git Configuration Defaults
    git_auto_commit: bool = Field(default=True, alias="GIT_AUTO_COMMIT")
    git_auto_push: bool = Field(default=False, alias="GIT_AUTO_PUSH")
    git_push_interval: int = Field(default=3600, alias="GIT_PUSH_INTERVAL")

    # Logging
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    log_format: str = Field(default="json", alias="LOG_FORMAT")

    # Execution Engine
    max_retries: int = Field(default=3, alias="MAX_RETRIES")
    checkpoint_interval: int = Field(default=300, alias="CHECKPOINT_INTERVAL")
    execution_timeout: int = Field(default=3600, alias="EXECUTION_TIMEOUT")

    # LLM Router Configuration
    prefer_local_models: bool = Field(default=True, alias="PREFER_LOCAL_MODELS")
    max_cost_per_project: float = Field(default=10.0, alias="MAX_COST_PER_PROJECT")

    @property
    def cors_origins(self) -> list[str]:
        """Get list of allowed CORS origins."""
        return [
            self.frontend_url,
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ]


# Global settings instance
settings = Settings()
