from __future__ import annotations

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration loaded from environment variables and an optional local .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    dashscope_api_key: SecretStr | None = Field(
        default=None, validation_alias="DASHSCOPE_API_KEY"
    )
    qwen_base_url: str = Field(
        default="https://dashscope.aliyuncs.com/compatible-mode/v1",
        validation_alias="QWEN_BASE_URL",
    )
    qwen_model: str = Field(default="qwen-plus", validation_alias="QWEN_MODEL")

    ollama_base_url: str = Field(
        default="http://127.0.0.1:11434", validation_alias="OLLAMA_BASE_URL"
    )
    ollama_model: str = Field(default="qwen3:14b", validation_alias="OLLAMA_MODEL")

    connect_timeout_seconds: float = Field(
        default=5.0, gt=0, validation_alias="CONNECT_TIMEOUT_SECONDS"
    )
    read_timeout_seconds: float = Field(
        default=60.0, gt=0, validation_alias="READ_TIMEOUT_SECONDS"
    )
    total_timeout_seconds: float = Field(
        default=120.0, gt=0, validation_alias="TOTAL_TIMEOUT_SECONDS"
    )
    retry_attempts: int = Field(default=3, ge=1, validation_alias="RETRY_ATTEMPTS")
    retry_min_seconds: float = Field(default=0.25, ge=0, validation_alias="RETRY_MIN_SECONDS")
    retry_max_seconds: float = Field(default=4.0, ge=0, validation_alias="RETRY_MAX_SECONDS")
    run_live_tests: bool = Field(default=False, validation_alias="RUN_LIVE_TESTS")

    def api_key_value(self) -> str | None:
        return self.dashscope_api_key.get_secret_value() if self.dashscope_api_key else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
