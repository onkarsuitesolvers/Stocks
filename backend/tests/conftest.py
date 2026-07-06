"""Shared pytest fixtures.

Provides an isolated app + HTTP client per test with test-scoped settings, so
tests never touch a developer's real ``.env`` or leak environment state.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from swingscan.config import Environment, Settings, get_settings


@pytest.fixture
def settings() -> Iterator[Settings]:
    """Return test settings and ensure the cached settings are cleared."""
    get_settings.cache_clear()
    test_settings = Settings(
        environment=Environment.TEST,
        log_format="console",
        log_level="WARNING",
        git_sha="test-sha",
    )
    yield test_settings
    get_settings.cache_clear()


@pytest_asyncio.fixture
async def client(settings: Settings) -> AsyncIterator[AsyncClient]:
    """An HTTPX client wired directly to the ASGI app (no network)."""
    from swingscan.main import create_app

    app = create_app(settings)
    transport = ASGITransport(app=app)
    # Trigger lifespan startup/shutdown around the client's use.
    async with (
        AsyncClient(transport=transport, base_url="http://test") as ac,
        app.router.lifespan_context(app),
    ):
        yield ac
