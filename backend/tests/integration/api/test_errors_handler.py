"""Tests for the error-handling middleware via temporary routes."""

from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from swingscan.config import Environment, Settings
from swingscan.errors import NotFoundError
from swingscan.main import create_app

pytestmark = pytest.mark.integration


def _app_with_error_routes() -> object:
    settings = Settings(environment=Environment.TEST, log_level="CRITICAL", log_format="console")
    app = create_app(settings)

    @app.get("/_test/app-error")
    async def _app_error() -> None:
        raise NotFoundError("nope", details={"k": "v"})

    @app.get("/_test/boom")
    async def _boom() -> None:
        raise RuntimeError("leaky-internal-detail-xyz")

    return app


async def test_app_error_renders_envelope() -> None:
    app = _app_with_error_routes()
    transport = ASGITransport(app=app)  # type: ignore[arg-type]
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/_test/app-error")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "not_found"
    assert body["error"]["message"] == "nope"
    assert body["error"]["details"] == {"k": "v"}


async def test_unexpected_error_is_masked() -> None:
    app = _app_with_error_routes()
    transport = ASGITransport(app=app, raise_app_exceptions=False)  # type: ignore[arg-type]
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        resp = await ac.get("/_test/boom")
    assert resp.status_code == 500
    body = resp.json()
    assert body["error"]["code"] == "internal_error"
    # The raw exception text must never leak to the client.
    assert "leaky-internal-detail-xyz" not in body["error"]["message"]
    assert body["error"]["details"] == {}
