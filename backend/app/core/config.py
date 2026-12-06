"""Environment-backed application configuration for ForgeVoice."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Typed application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="ForgeVoice")
    app_env: Literal["development", "staging", "production", "test"] = Field(
        default="development"
    )
    app_version: str = Field(default="0.1.0")
    log_level: str = Field(default="INFO")

    backend_host: str = Field(default="127.0.0.1")
    backend_port: int = Field(default=8000, ge=1, le=65535)
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )

    # Foundation guard: external APIs are disabled by default until integration phases.
    use_mock_services: bool = Field(default=True)

    # Integration placeholders (never hardcode real secrets)
    gemini_api_key: str | None = Field(default=None)
    gemini_text_model: str = Field(default="gemini-2.5-flash")
    gemini_live_model: str = Field(default="gemini-3.8-live")
    gemini_embedding_model: str = Field(default="text-embedding-004")
    gemini_timeout_seconds: float = Field(default=30.0, gt=0, le=120)
    gemini_live_timeout_seconds: float = Field(default=30.0, gt=0, le=120)

    database_url: str | None = Field(default=None)

    # Local Phase 3 knowledge index settings.
    knowledge_embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2"
    )
    knowledge_chunk_size: int = Field(default=800, ge=200, le=4000)
    knowledge_chunk_overlap: int = Field(default=120, ge=0, le=1000)

    github_token: str | None = Field(default=None)
    github_repo_owner: str | None = Field(default=None)
    github_repo_name: str | None = Field(default=None)
    github_api_timeout_seconds: float = Field(default=15.0, gt=0, le=120)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        """Support comma-separated CORS origins in environment variables."""
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
