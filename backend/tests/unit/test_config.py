"""Tests for application configuration."""

from __future__ import annotations

import pytest

from swingscan.config import Environment, Settings, get_settings


def test_defaults_are_development() -> None:
    settings = Settings()
    assert settings.environment is Environment.DEVELOPMENT
    assert settings.app_name == "SwingScan"
    assert settings.api_v1_prefix == "/api/v1"


def test_flat_alias_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@db:5432/x")
    settings = Settings()
    assert settings.database.url == "postgresql+asyncpg://u:p@db:5432/x"


def test_nested_env_delimiter(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE__POOL_SIZE", "25")
    settings = Settings()
    assert settings.database.pool_size == 25


def test_scan_exchanges_accepts_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SCAN__EXCHANGES", "NSE, BSE ,NYSE")
    settings = Settings()
    assert settings.scan.exchanges == ["NSE", "BSE", "NYSE"]


def test_cors_origins_accepts_csv(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://a.test, http://b.test")
    settings = Settings()
    assert settings.cors_origins == ["http://a.test", "http://b.test"]


def test_secret_is_masked_in_dump() -> None:
    settings = Settings()
    dumped = settings.model_dump(mode="json")
    # SecretStr renders as the masked placeholder, never the raw value.
    assert dumped["auth"]["secret_key"] == "**********"


def test_production_flag() -> None:
    settings = Settings(environment=Environment.PRODUCTION)
    assert settings.is_production is True
    assert settings.is_test is False


def test_get_settings_is_cached() -> None:
    get_settings.cache_clear()
    first = get_settings()
    second = get_settings()
    assert first is second
    get_settings.cache_clear()


def test_pool_size_bounds() -> None:
    with pytest.raises(ValueError):
        Settings(database={"pool_size": 0})  # type: ignore[arg-type]
