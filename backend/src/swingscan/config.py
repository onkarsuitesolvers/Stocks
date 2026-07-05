"""Application configuration.

All configuration is twelve-factor: values come from environment variables (or a
local ``.env`` file in development). Settings are grouped into nested models so
each subsystem owns its own configuration surface, and the whole tree is loaded
once and cached via :func:`get_settings`.

Environment variables use a double-underscore delimiter for nesting, e.g.::

    DATABASE__URL=postgresql+asyncpg://...
    REDIS__URL=redis://localhost:6379/0
    PROVIDERS__POLYGON_API_KEY=...

Flat aliases are provided for the most common vars (``DATABASE_URL``,
``REDIS_URL``, ``SECRET_KEY``) so operators do not have to learn the nesting for
day-to-day settings.
"""

from __future__ import annotations

from enum import StrEnum
from functools import lru_cache
from typing import Annotated

from pydantic import AliasChoices, Field, RedisDsn, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Environment(StrEnum):
    """Deployment environment."""

    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TEST = "test"


class LogLevel(StrEnum):
    """Supported log levels."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogFormat(StrEnum):
    """Log rendering format."""

    JSON = "json"
    CONSOLE = "console"


class DatabaseSettings(BaseSettings):
    """PostgreSQL / TimescaleDB connection settings."""

    model_config = SettingsConfigDict(env_prefix="DATABASE__", extra="ignore")

    url: str = Field(
        default="postgresql+asyncpg://swingscan:swingscan@localhost:5432/swingscan",
        validation_alias=AliasChoices("DATABASE__URL", "DATABASE_URL"),
        description="SQLAlchemy async database URL.",
    )
    pool_size: int = Field(default=10, ge=1, le=100)
    max_overflow: int = Field(default=20, ge=0, le=100)
    pool_pre_ping: bool = True
    echo: bool = False


class RedisSettings(BaseSettings):
    """Redis settings — broker, cache, and pub/sub."""

    model_config = SettingsConfigDict(env_prefix="REDIS__", extra="ignore")

    url: RedisDsn = Field(
        default=RedisDsn("redis://localhost:6379/0"),
        validation_alias=AliasChoices("REDIS__URL", "REDIS_URL"),
    )
    cache_ttl_default: int = Field(default=60, ge=1, description="Default cache TTL in seconds.")


class ProviderSettings(BaseSettings):
    """Market-data provider credentials and toggles.

    Yahoo Finance requires no key. Every other provider is disabled until a key
    is supplied. Adding a provider means adding fields here plus an adapter.
    """

    model_config = SettingsConfigDict(env_prefix="PROVIDERS__", extra="ignore")

    yahoo_enabled: bool = True

    alpha_vantage_api_key: SecretStr | None = None
    polygon_api_key: SecretStr | None = None
    twelve_data_api_key: SecretStr | None = None
    finnhub_api_key: SecretStr | None = None

    nse_enabled: bool = False
    bse_enabled: bool = False

    default_provider: str = "yahoo"


class AuthSettings(BaseSettings):
    """Authentication and token settings."""

    model_config = SettingsConfigDict(env_prefix="AUTH__", extra="ignore")

    secret_key: SecretStr = Field(
        default=SecretStr("change-me-in-production-this-is-not-secure"),
        validation_alias=AliasChoices("AUTH__SECRET_KEY", "SECRET_KEY"),
    )
    algorithm: str = "HS256"
    access_token_ttl_seconds: int = Field(default=900, ge=60)
    refresh_token_ttl_seconds: int = Field(default=60 * 60 * 24 * 30, ge=3600)


class ScanSettings(BaseSettings):
    """Scan universe and scheduling settings."""

    model_config = SettingsConfigDict(env_prefix="SCAN__", extra="ignore")

    # NoDecode: take the raw env string and let the validator split it, rather
    # than pydantic-settings attempting a JSON decode first.
    exchanges: Annotated[list[str], NoDecode] = Field(default_factory=lambda: ["NSE"])
    timezone: str = "Asia/Kolkata"
    lookback_bars_daily: int = Field(default=500, ge=60)
    max_workers: int = Field(default=4, ge=1, le=64)

    @field_validator("exchanges", mode="before")
    @classmethod
    def _split_csv(cls, value: object) -> object:
        """Allow ``SCAN__EXCHANGES=NSE,BSE`` as a comma-separated string."""
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


class LLMSettings(BaseSettings):
    """Optional LLM enrichment for AI narratives (Tier-2)."""

    model_config = SettingsConfigDict(env_prefix="LLM__", extra="ignore")

    provider: str = "anthropic"
    api_key: SecretStr | None = None
    model: str = "claude-haiku-4-5-20251001"
    enabled: bool = False


class FeatureFlags(BaseSettings):
    """Runtime feature toggles."""

    model_config = SettingsConfigDict(env_prefix="FEATURE__", extra="ignore")

    enable_intraday: bool = False
    enable_ml_rank: bool = False
    enable_llm_narratives: bool = False


class Settings(BaseSettings):
    """Top-level application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
        case_sensitive=False,
        populate_by_name=True,
    )

    app_name: str = "SwingScan"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False

    log_level: LogLevel = LogLevel.INFO
    log_format: LogFormat = LogFormat.JSON

    # API surface
    api_v1_prefix: str = "/api/v1"
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )

    # git SHA of the running build — injected at container build time for provenance
    git_sha: str = Field(default="unknown", validation_alias=AliasChoices("GIT_SHA"))

    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    providers: ProviderSettings = Field(default_factory=ProviderSettings)
    auth: AuthSettings = Field(default_factory=AuthSettings)
    scan: ScanSettings = Field(default_factory=ScanSettings)
    llm: LLMSettings = Field(default_factory=LLMSettings)
    features: FeatureFlags = Field(default_factory=FeatureFlags)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_cors(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.environment is Environment.PRODUCTION

    @property
    def is_test(self) -> bool:
        return self.environment is Environment.TEST


# The settings tree is expensive to construct and immutable at runtime, so cache it.
SettingsDep = Annotated[Settings, "cached application settings"]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached application settings.

    Cached so the environment is parsed exactly once per process. Tests that need
    to change the environment call :func:`get_settings.cache_clear` first.
    """
    return Settings()
